param([string]$Version = '11.11.0')
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw 'La version debe tener tres componentes numericos.' }
if ($env:OS -ne 'Windows_NT') { throw 'La compilacion requiere Windows x64.' }
function Ejecutar {
    param([string]$Comando, [string[]]$Argumentos)
    & $Comando @Argumentos
    if ($LASTEXITCODE -ne 0) { throw "Fallo $Comando con codigo $LASTEXITCODE" }
}

$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Push-Location $root
try {
    $commit = (git rev-parse HEAD)
    if ($LASTEXITCODE -ne 0 -or $commit -notmatch '^[0-9a-f]{40}$') {
        throw 'No se pudo identificar el commit.'
    }
    if (git status --porcelain=v1 --untracked-files=all) {
        throw 'Compila desde una copia limpia del commit candidato.'
    }
    $fecha = [DateTime]::UtcNow.ToString('yyyyMMdd')
    $nombre = "PanelEstacionamientos-Setup-$Version-$fecha-$($commit.Substring(0,12))-win-x64"
    $build = Join-Path $root 'build\win'
    $output = Join-Path $root 'dist\windows'
    New-Item -ItemType Directory -Force $build, $output | Out-Null
    Ejecutar 'py' @('-3.12', '-c', "import platform, struct; assert struct.calcsize('P') == 8 and platform.machine().lower() == 'amd64'")
    Ejecutar 'py' @('-3.12', '-m', 'venv', (Join-Path $build 'venv'))
    $python = Join-Path $build 'venv\Scripts\python.exe'
    Ejecutar $python @('-m', 'pip', 'install', '-r', 'requirements.txt', 'pyinstaller==6.17.0')
    Ejecutar $python @('-m', 'pip', 'check')
    Ejecutar $python @('-m', 'unittest', 'discover', '-s', 'tests', '-v')
    $imagenes = Join-Path $root 'Public\Images'
    Ejecutar $python @('-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir',
        '--windowed', '--name', 'PanelEstacionamientos', '--distpath', (Join-Path $build 'payload'),
        '--workpath', (Join-Path $build 'pyinstaller'), '--specpath', $build, '--paths', $root,
        '--add-data', "$imagenes;Public/Images", '--collect-all', 'ttkthemes',
        '--collect-data', 'tkcalendar', '--hidden-import', 'babel.numbers',
        'empaquetado/windows/panel_windows.py')
    $payload = Join-Path $build 'payload\PanelEstacionamientos'
    $instaladorApp = Join-Path $payload 'PanelEstacionamientos.exe'
    foreach ($archivo in @('user_settings.json', 'database_connection_configuration.json',
                           'system_settings.json', 'path_files_settings.json')) {
        if (Get-ChildItem -LiteralPath $payload -Filter $archivo -Recurse) {
            throw "El paquete contiene un archivo de configuracion local: $archivo"
        }
    }
    # Se prueba el EXE en una copia descartable. Sus JSON no entran al instalador.
    $smoke = Join-Path $build ('smoke-' + [Guid]::NewGuid().ToString('N'))
    Copy-Item -LiteralPath $payload -Destination $smoke -Recurse
    $smokeExe = Join-Path $smoke (Split-Path $instaladorApp -Leaf)
    $proceso = Start-Process -FilePath $smokeExe -ArgumentList '--verificar-instalacion' -Wait -PassThru
    if ($proceso.ExitCode -ne 0) { throw 'El EXE no pudo preparar los JSON de prueba.' }

    $iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
    Ejecutar $iscc @("/DVersion=$Version", "/DPayload=$payload", "/DSalida=$output", "/DNombre=$nombre",
                     (Join-Path $PSScriptRoot 'panel.iss'))
    $exe = Join-Path $output "$nombre.exe"
    $prueba = Join-Path $build ('Instalación de prueba ' + [Guid]::NewGuid().ToString('N'))
    $argumentosSetup = @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/DIR=`"$prueba`"")
    $proceso = Start-Process -FilePath $exe -ArgumentList $argumentosSetup -Wait -PassThru
    if ($proceso.ExitCode -ne 0) { throw 'Fallo la instalacion silenciosa de prueba.' }
    $appInstalada = Join-Path $prueba 'PanelEstacionamientos.exe'
    $proceso = Start-Process -FilePath $appInstalada -ArgumentList '--verificar-instalacion' -Wait -PassThru
    if ($proceso.ExitCode -ne 0) { throw 'Fallo la preparacion de configuracion de prueba.' }
    $config = Join-Path $prueba 'Config\config_files'
    $json = @(Get-ChildItem -LiteralPath $config -Filter '*.json')
    if ($json.Count -ne 4) { throw 'Faltan configuraciones instaladas.' }
    $antes = @{}
    foreach ($archivo in $json) {
        $antes[$archivo.FullName] = @(
            (Get-FileHash -Algorithm SHA256 -LiteralPath $archivo.FullName).Hash,
            (Get-Acl -LiteralPath $archivo.FullName).Sddl
        ) -join ' '
    }
    $proceso = Start-Process -FilePath $exe -ArgumentList $argumentosSetup -Wait -PassThru
    if ($proceso.ExitCode -ne 0) { throw 'Fallo la reinstalacion silenciosa de prueba.' }
    foreach ($ruta in $antes.Keys) {
        $actual = @(
            (Get-FileHash -Algorithm SHA256 -LiteralPath $ruta).Hash,
            (Get-Acl -LiteralPath $ruta).Sddl
        ) -join ' '
        if ($actual -ne $antes[$ruta]) { throw "La reinstalacion altero $ruta" }
    }
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $exe).Hash.ToLowerInvariant()
    "$hash  $nombre.exe" | Set-Content -Encoding ascii "$exe.sha256"
    [ordered]@{version=$Version; fecha_utc=$fecha; commit=$commit; sha256=$hash; bytes=(Get-Item -LiteralPath $exe).Length; instalacion="aprobada"; reinstalacion="aprobada"; archivo="$nombre.exe"} |
        ConvertTo-Json | Set-Content -Encoding ascii "$exe.json"
    Write-Output "$exe"
}
finally {
    Pop-Location
}
