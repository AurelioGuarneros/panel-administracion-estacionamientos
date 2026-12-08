$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path "$PSScriptRoot/../..")
$setup = (Resolve-Path dist/instaladores/PanelEstacionamientos-Usuarios-Prueba-Windows-x64.exe).Path
$app = Join-Path $env:LOCALAPPDATA 'Programs/PanelEstacionamientos'
$datos = Join-Path $env:LOCALAPPDATA 'PanelEstacionamientos/datos'
$informe = Join-Path (Get-Location) 'dist/instaladores/prueba-windows.json'
function Ejecutar($Archivo, $Argumentos) {
    $p = Start-Process -FilePath $Archivo -ArgumentList $Argumentos -PassThru
    if (!$p.WaitForExit(180000)) {
        Stop-Process -Id $p.Id -Force
        throw 'El proceso excedió tres minutos'
    }
    $p.Refresh()
    if ($p.ExitCode -ne 0) {
        $diagnostico = Join-Path (Get-Location) 'dist/instaladores/prueba-windows.diagnostico.txt'
        if (Test-Path $diagnostico) { Write-Host 'Diagnóstico seguro del ejecutable:'; Get-Content $diagnostico }
        throw "$Archivo terminó con código $($p.ExitCode)"
    }
}
Ejecutar $setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG="instalacion-prueba.log"'
if (!(Test-Path "$env:APPDATA/Microsoft/Windows/Start Menu/Programs/Panel de Estacionamientos/Panel de Estacionamientos.lnk")) { throw 'Falta acceso directo' }
# Comprobar independencia del PATH de Python/Git; el runner sí tiene herramientas instaladas.
$pathOriginal = $env:PATH
try {
    $env:PATH = "$env:SystemRoot/system32;$env:SystemRoot"
    Ejecutar "$app/PanelEstacionamientos.exe" "--smoke-test `"$informe`""
} finally { $env:PATH = $pathOriginal }
if (!(Test-Path $informe)) { throw 'Falta informe de prueba del ejecutable' }
New-Item -ItemType Directory -Force $datos | Out-Null
$testigo = Join-Path $datos 'conservar-prueba.txt'
Set-Content $testigo 'dato ficticio que debe conservarse'
$config = New-Item -ItemType Directory -Force (Join-Path $datos 'Config/config_files')
Get-ChildItem Config/config_files/*.example | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $config.FullName ($_.Name -replace '\.example$', ''))
}
$originales = @{}
Get-ChildItem $datos -Recurse -File | ForEach-Object { $originales[$_.FullName] = (Get-FileHash $_.FullName).Hash }
function ComprobarDatos {
    foreach ($ruta in $originales.Keys) {
        if (!(Test-Path $ruta) -or (Get-FileHash $ruta).Hash -ne $originales[$ruta]) { throw 'Instalación o desinstalación alteró datos/configuraciones' }
    }
}
Ejecutar $setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
ComprobarDatos
Ejecutar "$app/unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
ComprobarDatos
Ejecutar $setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
ComprobarDatos


# Instancia efímera dedicada, a partir del mismo ZIP y script incluidos en el instalador.
$paquete = Join-Path $app 'mariadb/mariadb-10.11.20-winx64.zip'
$aprovisionar = Join-Path $app 'mariadb/instalar_mariadb.ps1'
$clave = [Guid]::NewGuid().ToString('N') + [Guid]::NewGuid().ToString('N')
try {
    & $aprovisionar -Paquete $paquete -Clave (ConvertTo-SecureString $clave -AsPlainText -Force)
    $servicio = Get-CimInstance Win32_Service -Filter "Name='PanelMariaDB1011'"
    if ($servicio.StartMode -ne 'Auto' -or $servicio.State -ne 'Running') { throw 'Servicio local no automático.' }
    $escuchas = @(Get-NetTCPConnection -OwningProcess $servicio.ProcessId -State Listen)
    if ($escuchas.Count -ne 1 -or $escuchas[0].LocalAddress -ne '127.0.0.1' -or $escuchas[0].LocalPort -ne 3317) {
        throw 'MariaDB debe escuchar exclusivamente en el puerto local esperado.'
    }
    $env:PANEL_CI_MARIADB_CLAVE = $clave
    python deployment/windows/prueba_mariadb.py
    if ($LASTEXITCODE) { throw 'Falló autenticación, permisos o conservación de datos MariaDB.' }
    python deployment/windows/prueba_recuperacion.py --preparar
    if ($LASTEXITCODE) { throw 'Falló la recuperación IMAP, la activación o el reporte XLSX.' }
    $archivosEstado = Get-ChildItem (Join-Path $datos 'estado') -Recurse -File
    foreach ($archivo in $archivosEstado) { $originales[$archivo.FullName] = (Get-FileHash $archivo.FullName).Hash }
    $ini = Join-Path $env:ProgramFiles 'PanelMariaDB1011/datos/my.ini'
    $hashIni = (Get-FileHash -LiteralPath $ini).Hash
    Ejecutar $setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
    ComprobarDatos
    if ((Get-FileHash -LiteralPath $ini).Hash -ne $hashIni) { throw 'Se modificó my.ini al reinstalar.' }
    python deployment/windows/prueba_mariadb.py --despues-de-reinstalar
    if ($LASTEXITCODE) { throw 'Falló la comprobación de datos tras reinstalar.' }
    $despues = Get-CimInstance Win32_Service -Filter "Name='PanelMariaDB1011'"
    if ($despues.ProcessId -ne $servicio.ProcessId -or $despues.PathName -ne $servicio.PathName) {
        throw 'La reinstalación modificó la instancia MariaDB existente.'
    }
    python deployment/windows/prueba_recuperacion.py 3317
    if ($LASTEXITCODE) { throw 'No se conservó la base recuperada.' }

    # Cambiar exclusivamente la instancia efímera de CI al puerto habitual existente.
    if (Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue) {
        throw 'Puerto 3306 ocupado en CI.'
    }
    Stop-Service PanelMariaDB1011
    (Get-Content -LiteralPath $ini) -replace '^port=3317$', 'port=3306' | Set-Content -LiteralPath $ini -Encoding ASCII
    Start-Service PanelMariaDB1011
    python deployment/windows/prueba_recuperacion.py 3306
    if ($LASTEXITCODE) { throw 'Falló la consulta a una instancia en el puerto 3306.' }
} catch {
    $mensaje = $_.Exception.Message -replace '[\r\n]+', ' '
    Write-Output "::error title=Validación MariaDB::$mensaje"
    throw
} finally {
    Remove-Item Env:PANEL_CI_MARIADB_CLAVE -ErrorAction SilentlyContinue
    Remove-Variable clave -ErrorAction SilentlyContinue
}
