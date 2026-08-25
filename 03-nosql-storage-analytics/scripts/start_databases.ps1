$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $projectRoot 'runtime'
$logDir = Join-Path $runtimeDir 'logs'
$mongoData = Join-Path $runtimeDir 'mongodb\data'
$cassandraHome = Join-Path $projectRoot 'tools\apache-cassandra-3.11.19'

New-Item -ItemType Directory -Path $runtimeDir,$logDir,$mongoData -Force | Out-Null

function Test-LocalPort([int]$Port) {
    return $null -ne (Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -First 1)
}

function Wait-LocalPort([int]$Port, [int]$TimeoutSeconds) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-LocalPort $Port) { return }
        Start-Sleep -Seconds 2
    }
    throw "El puerto $Port no quedó disponible dentro de $TimeoutSeconds segundos. Revise runtime\logs."
}

if (Test-LocalPort 27017) {
    $mongoListener = Get-NetTCPConnection -State Listen -LocalPort 27017 | Select-Object -First 1
    Set-Content -LiteralPath (Join-Path $runtimeDir 'mongodb.pid') -Value $mongoListener.OwningProcess
    Write-Output "MongoDB ya está escuchando en 127.0.0.1:27017 (PID $($mongoListener.OwningProcess))."
} else {
    $mongod = Get-Command mongod -ErrorAction Stop
    $mongoLog = Join-Path $logDir 'mongodb.log'
    $mongoProcess = Start-Process -FilePath $mongod.Source -ArgumentList @(
        '--dbpath', $mongoData,
        '--bind_ip', '127.0.0.1',
        '--port', '27017',
        '--logpath', $mongoLog,
        '--logappend',
        '--quiet'
    ) -WindowStyle Hidden -PassThru
    Set-Content -LiteralPath (Join-Path $runtimeDir 'mongodb.pid') -Value $mongoProcess.Id
    Wait-LocalPort 27017 30
    Write-Output "MongoDB iniciado (PID $($mongoProcess.Id))."
}

if (Test-LocalPort 9042) {
    $cassandraListener = Get-NetTCPConnection -State Listen -LocalPort 9042 | Select-Object -First 1
    Set-Content -LiteralPath (Join-Path $runtimeDir 'cassandra.pid') -Value $cassandraListener.OwningProcess
    Write-Output "Cassandra ya está escuchando en 127.0.0.1:9042 (PID $($cassandraListener.OwningProcess))."
} else {
    if (-not (Test-Path -LiteralPath $cassandraHome)) {
        throw 'Cassandra portátil no está preparado. Ejecute primero .\scripts\setup_cassandra.ps1'
    }
    $java8Root = Get-ChildItem -LiteralPath 'C:\Program Files\Java' -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like 'jre1.8.0_*' } |
        Sort-Object Name -Descending |
        Select-Object -First 1
    if ($null -eq $java8Root) {
        throw 'Apache Cassandra 3.11 en Windows requiere Java 8 y no se encontró un JRE 8 local.'
    }
    $env:JAVA_HOME = $java8Root.FullName
    $env:CASSANDRA_HOME = $cassandraHome
    $env:CASSANDRA_CONF = Join-Path $cassandraHome 'conf'
    $env:MAX_HEAP_SIZE = '1G'
    $env:HEAP_NEWSIZE = '256M'
    $cassandraBatch = Join-Path $cassandraHome 'bin\cassandra.bat'
    if (-not (Test-Path -LiteralPath $cassandraBatch)) {
        throw "No existe el lanzador Windows esperado: $cassandraBatch"
    }
    $cassandraOut = Join-Path $logDir 'cassandra-stdout.log'
    $cassandraError = Join-Path $logDir 'cassandra-stderr.log'
    $batchArguments = "/c `"`"$cassandraBatch`" -f`""
    $cassandraProcess = Start-Process -FilePath 'cmd.exe' -ArgumentList $batchArguments -WorkingDirectory $cassandraHome -WindowStyle Hidden -RedirectStandardOutput $cassandraOut -RedirectStandardError $cassandraError -PassThru
    Wait-LocalPort 9042 180
    $cassandraListener = Get-NetTCPConnection -State Listen -LocalPort 9042 | Select-Object -First 1
    Set-Content -LiteralPath (Join-Path $runtimeDir 'cassandra.pid') -Value $cassandraListener.OwningProcess
    Write-Output "Cassandra iniciado (PID $($cassandraListener.OwningProcess))."
}

Write-Output 'MongoDB y Cassandra están disponibles.'
