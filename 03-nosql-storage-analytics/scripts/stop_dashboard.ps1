$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $projectRoot 'runtime\dashboard.pid'
if (-not (Test-Path -LiteralPath $pidFile)) {
    Write-Output 'No hay PID registrado para el dashboard.'
    exit 0
}
$processId = [int](Get-Content -Raw -LiteralPath $pidFile).Trim()
$process = Get-Process -Id $processId -ErrorAction SilentlyContinue
if ($null -ne $process) {
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $processId"
    if ($processInfo.CommandLine -notlike '*streamlit*' -or $processInfo.CommandLine -notlike '*ecomtech-nosql-dashboard*') {
        throw "El PID $processId no corresponde al dashboard eComTech; no se detuvo."
    }
    Stop-Process -Id $processId
    Write-Output "Dashboard detenido (PID $processId)."
}
Remove-Item -LiteralPath $pidFile -Force
