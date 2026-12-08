$ErrorActionPreference = 'Stop'
$version = '10.11.16'
$archivo = "mariadb-$version-winx64.zip"
$base = "https://archive.mariadb.org/mariadb-$version"
$directorio = New-Item -ItemType Directory -Force build/mariadb
$ruta = Join-Path $directorio.FullName $archivo
# Usar únicamente sumas publicadas por MariaDB. No continuar sin coincidencia exacta.
$hash = $null
foreach ($url in @("$base/winx64-packages/sha256sums.txt", "$base/sha256sums.txt", "$base/winx64-packages/$archivo.sha256")) {
    try {
        $sumas = (Invoke-WebRequest -Uri $url).Content
    } catch {
        continue
    }
    $patron = '(?im)^([0-9a-f]{64})\s+\*?(?:[\w.-]+/)*' + [regex]::Escape($archivo) + '\s*$'
    if ($sumas -match $patron) { $hash = $Matches[1]; break }
    if ($url.EndsWith('.sha256') -and $sumas.Trim() -match '^[0-9a-fA-F]{64}$') { $hash = $sumas.Trim(); break }
}
if (!$hash) { throw 'No está disponible la suma SHA-256 oficial del ZIP de MariaDB.' }
Invoke-WebRequest -Uri "$base/winx64-packages/$archivo" -OutFile $ruta
if ((Get-FileHash -LiteralPath $ruta -Algorithm SHA256).Hash -ne $hash) {
    throw 'La suma SHA-256 del ZIP de MariaDB no coincide.'
}
@{version=$version; archivo=$archivo; sha256=$hash; url="$base/winx64-packages/$archivo"} |
    ConvertTo-Json | Set-Content (Join-Path $directorio.FullName 'mariadb.json')
