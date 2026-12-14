$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path "$PSScriptRoot/../..")
function ExigirExito { if ($LASTEXITCODE -ne 0) { throw "Comando terminó con código $LASTEXITCODE" } }
python -m pip install pip==25.2
ExigirExito
python -m pip install -r deployment/windows/requirements-build.txt
ExigirExito
python -m pip check
ExigirExito
python deployment/windows/pruebas.py
ExigirExito
python -m PyInstaller --noconfirm --clean deployment/windows/panel.spec
ExigirExito
if (Get-ChildItem dist/PanelEstacionamientos -Recurse -File | Where-Object { $_.Extension -in '.py','.pyw','.sql','.sqlite3' -or $_.Name -in 'recuperacion.json','user_settings.json','system_settings.json','database_connection_configuration.json','path_files_settings.json' }) { throw 'El paquete contiene archivos no distribuibles' }
$zip = Join-Path $env:RUNNER_TEMP 'mariadb-11.4.14-winx64.zip'
Invoke-WebRequest 'https://archive.mariadb.org/mariadb-11.4.14/winx64-packages/mariadb-11.4.14-winx64.zip' -OutFile $zip
if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne '9D9B410EB7B65F6616F29D933D76EE90CF7AF4BA179A2D437E0F09F5BF6650DF') { throw 'SHA256 de MariaDB incorrecto' }
Expand-Archive $zip (Join-Path $env:RUNNER_TEMP 'motor-mariadb')
$vendor = Get-ChildItem (Join-Path $env:RUNNER_TEMP 'motor-mariadb') -Directory | Select-Object -First 1
$motor = New-Item -ItemType Directory dist/PanelEstacionamientos/_internal/MariaDB
foreach ($carpeta in 'bin','lib','share') { Copy-Item (Join-Path $vendor.FullName $carpeta) $motor.FullName -Recurse }
Get-ChildItem $vendor.FullName -File | Where-Object { $_.Name -match 'COPYING|LICENSE|README|NOTICE' } | Copy-Item -Destination $motor.FullName
@'
MariaDB Community Server 11.4.14, distribución Windows x64.
Código fuente correspondiente publicado por MariaDB:
https://archive.mariadb.org/mariadb-11.4.14/source/mariadb-11.4.14.tar.gz
'@ | Set-Content (Join-Path $motor.FullName 'MariaDB-fuentes.txt')
$compilador = "${env:ProgramFiles(x86)}/Inno Setup 6/ISCC.exe"
if (!(Test-Path $compilador)) { throw 'Falta Inno Setup 6.' }
& $compilador deployment/windows/usuario.iss
ExigirExito
python -m pip freeze | Out-File dist/instaladores/dependencias.txt -Encoding utf8
@{commit=$env:GITHUB_SHA; python=(python --version); runner=$env:ImageVersion; inno=(Get-Item $compilador).VersionInfo.ProductVersion} | ConvertTo-Json | Out-File dist/instaladores/compilacion.json -Encoding utf8
Get-ChildItem dist/instaladores/*.exe | Get-FileHash -Algorithm SHA256 | ForEach-Object { "$($_.Hash)  $(Split-Path $_.Path -Leaf)" } | Out-File dist/instaladores/SHA256SUMS.txt -Encoding ascii
