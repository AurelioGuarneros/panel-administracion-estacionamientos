$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path "$PSScriptRoot/../..")
$setup = (Resolve-Path dist/instaladores/PanelEstacionamientos-Windows-x64.exe).Path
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
    if ($p.ExitCode -ne 0) { throw "$Archivo terminó con código $($p.ExitCode)" }
}
Ejecutar $setup '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG="instalacion-prueba.log"'
if (!(Test-Path "$env:APPDATA/Microsoft/Windows/Start Menu/Programs/Panel de Estacionamientos/Panel de Estacionamientos.lnk")) { throw 'Falta acceso directo' }
if (!(Test-Path "$env:APPDATA/Microsoft/Windows/Start Menu/Programs/Panel de Estacionamientos/Configurar recuperación de respaldos.lnk")) { throw 'Falta acceso de recuperación' }
# Comprobar independencia del PATH de Python/Git; el runner sí tiene herramientas instaladas.
$pathOriginal = $env:PATH
try {
    $env:PATH = "$env:SystemRoot/system32;$env:SystemRoot"
    Ejecutar "$app/PanelEstacionamientos.exe" "--smoke-test `"$informe`""
} catch {
    $log = Join-Path $datos 'logs/errores.log'
    if (Test-Path $log) { Get-Content $log | Write-Host }
    throw
} finally { $env:PATH = $pathOriginal }
if (!(Test-Path $informe)) { throw 'Falta informe de prueba del ejecutable' }
Ejecutar "$app/unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
$anterior = Join-Path $env:RUNNER_TEMP 'anterior/PanelEstacionamientos-Windows-x64.exe'
gh run download 49484019368 -n panel-windows-x64 -D (Split-Path $anterior)
if ((Get-FileHash $anterior).Hash -ne '4F414CC25C40BB7DCBAAB07906993EC89109ADDF0CFE3B8AD2B0D6FDB526CFC7') { throw 'Versión anterior incorrecta' }
Ejecutar $anterior '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
New-Item -ItemType Directory -Force $datos | Out-Null
$testigo = Join-Path $datos 'conservar-prueba.txt'
Set-Content $testigo 'dato ficticio que debe conservarse'
$config = New-Item -ItemType Directory -Force (Join-Path $datos 'Config/config_files')
Get-ChildItem Config/config_files/*.example | ForEach-Object {
    Copy-Item $_.FullName (Join-Path $config.FullName ($_.Name -replace '\.example$', ''))
}
python deployment/windows/verificar_recuperacion_nativa.py "$app" inicial
if ($LASTEXITCODE -ne 0) { throw 'Falló la recuperación nativa' }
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

python deployment/windows/verificar_recuperacion_nativa.py "$app" continuar
if ($LASTEXITCODE -ne 0) { throw 'Fallaron actualizaciones consecutivas' }
python deployment/windows/verificar_recuperacion_nativa.py "$app" reinicio
if ($LASTEXITCODE -ne 0) { throw 'Falló la validación tras reiniciar' }
$informeNativo = Join-Path (Get-Location) 'dist/instaladores/prueba-base-reinstalada.json'
try {
    $env:PATH = "$env:SystemRoot/system32;$env:SystemRoot"
    Ejecutar "$app/PanelEstacionamientos.exe" "--verificar-recuperacion db_prueba_uno `"$informeNativo`""
} catch {
    $log = Join-Path $datos 'logs/errores.log'
    if (Test-Path $log) { Get-Content $log | Write-Host }
    throw
} finally { $env:PATH = $pathOriginal }
if ((Get-Content $informeNativo -Raw | ConvertFrom-Json).filas -ne 7) { throw 'Los datos reinstalados no coinciden' }
'OK: perfil DPAPI, dos estaciones y seis fechas desde correo ficticio, importación, consulta, deduplicación y persistencia tras reinstalar.' | Set-Content dist/instaladores/recuperacion-nativa.txt
