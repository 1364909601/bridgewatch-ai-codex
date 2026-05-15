@echo off
setlocal

set ROOT=%~dp0

echo [BridgeWatch AI] Seeding local SQLite demo data...
pushd "%ROOT%backend"
call venv\Scripts\python.exe -m app.seed.seed_data
if errorlevel 1 (
  echo Failed to seed demo data.
  pause
  exit /b 1
)

echo [BridgeWatch AI] Starting backend at http://localhost:8000 ...
start "BridgeWatch Backend" cmd /k "cd /d %ROOT%backend && venv\Scripts\python.exe run.py"

echo [BridgeWatch AI] Starting frontend at http://127.0.0.1:5174 ...
start "BridgeWatch Frontend" cmd /k "cd /d %ROOT%bridgewatch-ai && npm run dev -- --host 127.0.0.1 --port 5174"

popd

echo.
echo Demo URL: http://127.0.0.1:5174
echo Login: admin / admin123
echo.
pause
