$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $projectRoot 'runtime'
$logDir = Join-Path $runtimeDir 'logs'
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'

New-Item -ItemType Directory -Path $runtimeDir,$logDir -Force | Out-Null
$existing = Get-NetTCPConnection -State Listen -LocalPort 8501 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($null -ne $existing) {
    Set-Content -LiteralPath (Join-Path $runtimeDir 'dashboard.pid') -Value $existing.OwningProcess
    Write-Output "Streamlit ya está disponible en http://127.0.0.1:8501 (PID $($existing.OwningProcess))."
    exit 0
}

$process = Start-Process -FilePath $python -ArgumentList '-m streamlit run dashboard/app.py --server.headless=true --server.address=127.0.0.1 --server.port=8501' -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDir 'streamlit-stdout.log') -RedirectStandardError (Join-Path $logDir 'streamlit-stderr.log') -PassThru
$deadline = (Get-Date).AddSeconds(45)
do {
    Start-Sleep -Seconds 1
    $listener = Get-NetTCPConnection -State Listen -LocalPort 8501 -ErrorAction SilentlyContinue | Select-Object -First 1
} until ($null -ne $listener -or (Get-Date) -gt $deadline)
if ($null -eq $listener) {
    throw 'Streamlit no abrió el puerto 8501. Revise runtime\logs\streamlit-stderr.log.'
}
Set-Content -LiteralPath (Join-Path $runtimeDir 'dashboard.pid') -Value $listener.OwningProcess
Write-Output "Dashboard disponible en http://127.0.0.1:8501 (PID $($listener.OwningProcess))."
