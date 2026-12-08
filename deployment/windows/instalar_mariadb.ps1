[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Paquete,
    [Security.SecureString]$Clave,
    [ValidateRange(1024,65535)][int]$Puerto = 3317
)
$ErrorActionPreference = 'Stop'
$servicio = 'PanelMariaDB1011'
$raiz = Join-Path $env:ProgramFiles 'PanelMariaDB1011'
$datos = Join-Path $raiz 'datos'
$perfil = Join-Path $datos 'my.ini'
$creado = $false
$registrado = $false
$fase = 'comprobación previa'
try {
    if ((Get-Service -Name $servicio -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath $raiz)) {
        throw 'La instancia del panel ya existe o requiere revisión.'
    }
    if (Get-NetTCPConnection -LocalPort $Puerto -State Listen -ErrorAction SilentlyContinue) {
        throw 'El puerto dedicado está ocupado.'
    }
    if (!$Clave) {
        $Clave = Read-Host 'Contraseña nueva de administración de MariaDB (mínimo 16 caracteres)' -AsSecureString
        $confirmacion = Read-Host 'Repite la contraseña' -AsSecureString
        if ([Net.NetworkCredential]::new('', $Clave).Password -cne [Net.NetworkCredential]::new('', $confirmacion).Password) {
            throw 'Las contraseñas no coinciden.'
        }
    }
    if ($Clave.Length -lt 16) { throw 'Contraseña demasiado corta.' }

    $fase = 'extracción del paquete'
    New-Item -ItemType Directory -Path $raiz | Out-Null
    $creado = $true
    & icacls.exe $raiz /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' '*S-1-5-19:(OI)(CI)RX' | Out-Null
    if ($LASTEXITCODE) { throw 'No se pudo restringir la carpeta.' }
    Expand-Archive -LiteralPath $Paquete -DestinationPath $raiz
    $programa = Join-Path $raiz 'mariadb-10.11.20-winx64'
    $bin = Join-Path $programa 'bin'
    $servidor = Join-Path $bin 'mariadbd.exe'
    $inicializador = Join-Path $bin 'mariadb-install-db.exe'
    if (!(Test-Path -LiteralPath $inicializador)) { $inicializador = Join-Path $bin 'mysql_install_db.exe' }
    $fase = 'inicialización sin servicio'
    & $inicializador "--datadir=$datos" "--port=$Puerto" 2>&1 | Out-Null
    if ($LASTEXITCODE) { throw 'Falló la inicialización.' }

    # El servidor aún no escucha. Enviar solo el verificador nativo por stdin.
    $fase = 'protección de la cuenta local'
    $sha = [Security.Cryptography.SHA1]::Create()
    try {
        $bytes = [Text.Encoding]::UTF8.GetBytes([Net.NetworkCredential]::new('', $Clave).Password)
        $primero = $sha.ComputeHash($bytes)
        $hash = '*' + [BitConverter]::ToString($sha.ComputeHash($primero)).Replace('-', '')
    } finally {
        if ($bytes) { [Array]::Clear($bytes, 0, $bytes.Length) }
        if ($primero) { [Array]::Clear($primero, 0, $primero.Length) }
        $sha.Dispose()
    }
    $sql = "UPDATE mysql.global_priv SET Priv=JSON_REMOVE(JSON_SET(Priv,'$.plugin','mysql_native_password','$.authentication_string','$hash'),'$.auth_or') WHERE User='root' AND Host='localhost';`nDELETE FROM mysql.global_priv WHERE User='' OR (User='root' AND Host<>'localhost');`n-- fin"
    $sql | & $servidor --no-defaults "--basedir=$programa" "--datadir=$datos" --bootstrap --skip-networking 2>&1 | Out-Null
    $codigo = $LASTEXITCODE
    Remove-Variable sql,hash,Clave -ErrorAction SilentlyContinue
    if ($codigo) { throw 'Falló el bootstrap protegido.' }

    $fase = 'configuración del servicio local'
    @"
[mariadbd]
basedir=$($programa.Replace('\','/'))
datadir=$($datos.Replace('\','/'))
bind-address=127.0.0.1
port=$Puerto
local-infile=0
general-log=0
slow-query-log=0
"@ | Set-Content -LiteralPath $perfil -Encoding ASCII
    & icacls.exe $datos /grant:r '*S-1-5-19:(OI)(CI)M' | Out-Null
    if ($LASTEXITCODE) { throw 'No se pudo autorizar la cuenta del servicio.' }
    # CIM mantiene las comillas del binario y del archivo de configuración.
    $resultado = Invoke-CimMethod -ClassName Win32_Service -MethodName Create -Arguments @{
        Name=$servicio; DisplayName='MariaDB 10.11 del Panel'; PathName="`"$servidor`" `"--defaults-file=$perfil`" $servicio"
        ServiceType=[byte]16; ErrorControl=[byte]1; StartMode='Automatic'; DesktopInteract=$false
        StartName='NT AUTHORITY\LocalService'; StartPassword=''
    }
    if ($resultado.ReturnValue) { throw 'No se pudo registrar el servicio.' }
    $registrado = $true
    Start-Service -Name $servicio
    if (!(Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $Puerto -State Listen -ErrorAction SilentlyContinue)) {
        throw 'MariaDB no abrió el puerto dedicado.'
    }
    Write-Host "MariaDB del Panel disponible en 127.0.0.1:$Puerto."
} catch {
    if ($registrado) {
        Stop-Service -Name $servicio -ErrorAction SilentlyContinue
        & sc.exe delete $servicio | Out-Null
    }
    if ($creado) { Remove-Item -LiteralPath $raiz -Recurse -Force -ErrorAction SilentlyContinue }
    throw "No se pudo instalar MariaDB durante: $fase. Revisa permisos, puerto y estado del servicio."
}
