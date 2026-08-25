$ErrorActionPreference = 'Stop'

$version = '3.11.19'
$projectRoot = Split-Path -Parent $PSScriptRoot
$toolsDir = Join-Path $projectRoot 'tools'
$installDir = Join-Path $toolsDir "apache-cassandra-$version"
$archive = Join-Path $toolsDir "apache-cassandra-$version-bin.tar.gz"
$checksumFile = "$archive.sha512"
$baseUrl = "https://downloads.apache.org/cassandra/$version"

function Apply-WindowsCompatibilityPatch {
    param([string]$CassandraDirectory)

    # SIGAR incluido en Cassandra 3.11 puede provocar EXCEPTION_ACCESS_VIOLATION
    # en Windows actuales. Cassandra funciona sin esa métrica nativa opcional.
    foreach ($relativePath in @('bin\cassandra.bat', 'bin\cassandra.in.bat')) {
        $target = Join-Path $CassandraDirectory $relativePath
        $content = Get-Content -Raw -LiteralPath $target
        $content = $content -replace '(?m)^.*-Djava\.library\.path=.*sigar-bin.*\r?\n', ''
        $content = $content -replace '-Xms2G', '-Xms1G'
        $content = $content -replace '-Xmx2G', '-Xmx1G'
        Set-Content -LiteralPath $target -Value $content -Encoding ASCII -NoNewline
    }
    Write-Output 'Compatibilidad Windows aplicada: SIGAR nativo deshabilitado y heap limitado a 1 GB.'
}

if (Test-Path -LiteralPath $installDir) {
    Apply-WindowsCompatibilityPatch -CassandraDirectory $installDir
    Write-Output "Apache Cassandra $version ya está disponible en $installDir"
    exit 0
}

New-Item -ItemType Directory -Path $toolsDir -Force | Out-Null
Write-Output "Descargando Apache Cassandra $version desde Apache..."
Invoke-WebRequest -Uri "$baseUrl/apache-cassandra-$version-bin.tar.gz" -OutFile $archive
Invoke-WebRequest -Uri "$baseUrl/apache-cassandra-$version-bin.tar.gz.sha512" -OutFile $checksumFile

$checksumText = Get-Content -Raw -LiteralPath $checksumFile
$match = [regex]::Match($checksumText, '(?i)[0-9a-f]{128}')
if (-not $match.Success) {
    throw "No se encontró un SHA-512 válido en $checksumFile"
}
$expected = $match.Value.ToUpperInvariant()
$actual = (Get-FileHash -Algorithm SHA512 -LiteralPath $archive).Hash.ToUpperInvariant()
if ($actual -ne $expected) {
    throw "Checksum SHA-512 inválido para $archive. Esperado: $expected; obtenido: $actual"
}

Write-Output "SHA-512 verificado: $actual"
tar -xzf $archive -C $toolsDir
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $installDir)) {
    throw 'No fue posible extraer la distribución de Cassandra.'
}
Apply-WindowsCompatibilityPatch -CassandraDirectory $installDir
Write-Output "Apache Cassandra $version preparado en $installDir"
