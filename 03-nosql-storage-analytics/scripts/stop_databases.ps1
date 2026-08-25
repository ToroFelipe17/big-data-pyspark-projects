$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $projectRoot 'runtime'

foreach ($serviceName in @('mongodb', 'cassandra')) {
    $pidFile = Join-Path $runtimeDir "$serviceName.pid"
    if (-not (Test-Path -LiteralPath $pidFile)) {
        Write-Output "No hay PID registrado para $serviceName."
        continue
    }
    $processId = [int](Get-Content -Raw -LiteralPath $pidFile).Trim()
    $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
    if ($null -ne $process) {
        $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $processId"
        $expected = if ($serviceName -eq 'cassandra') { 'apache-cassandra' } else { 'mongod' }
        if ($processInfo.CommandLine -notlike "*$expected*") {
            throw "El PID $processId no corresponde al proceso esperado para $serviceName; no se detuvo."
        }
        Stop-Process -Id $processId
        Write-Output "$serviceName detenido (PID $processId)."
    } else {
        Write-Output "$serviceName ya no estaba ejecutándose (PID registrado: $processId)."
    }
    Remove-Item -LiteralPath $pidFile -Force
}
