@echo off
REM Starts the API (port 8001) and the website (port 3000). Run the setup steps from README.md once first.
cd /d "%~dp0"
start "CardioScan API" cmd /k "cd backend && .venv\Scripts\python -m uvicorn app.main:app --reload --port 8001"
start "CardioScan UI" cmd /k "cd frontend && npm.cmd run dev"
timeout /t 6 >nul
start http://localhost:3000
