# Local dev startup for native Windows PowerShell.
# Requires Ollama already running (it auto-starts as a background service on Windows)
# and a model pulled, e.g.:  ollama pull llama3

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Created .env from .env.example - edit it if needed."
}

pip install -r requirements.txt --quiet

$backend = Start-Process -PassThru -NoNewWindow powershell -ArgumentList "-Command", "uvicorn app.main:app --reload --port 8000"
Start-Sleep -Seconds 2
$frontend = Start-Process -PassThru -NoNewWindow powershell -ArgumentList "-Command", "streamlit run frontend/streamlit_app.py"

Write-Host "Backend PID: $($backend.Id)  Frontend PID: $($frontend.Id)"
Write-Host "Press Ctrl+C to stop both, or close this window."

try {
    Wait-Process -Id $backend.Id, $frontend.Id
} finally {
    Stop-Process -Id $backend.Id -ErrorAction SilentlyContinue
    Stop-Process -Id $frontend.Id -ErrorAction SilentlyContinue
}
