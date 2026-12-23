@echo off
setlocal
set "ROOT=%~dp0"

if not exist "%ROOT%backend\venv\Scripts\python.exe" (
  echo [CreditRisk] Environnement Python introuvable : backend\venv\Scripts\python.exe
  echo Suis les instructions du README pour creer le venv et installer les dependances.
  pause
  exit /b 1
)

start "CreditRisk backend (8000)" cmd /k "cd /d "%ROOT%backend" && venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
start "CreditRisk frontend (5174)" cmd /k "cd /d "%ROOT%frontend" && npm run dev"

echo [CreditRisk] Backend : http://localhost:8000
echo [CreditRisk] Frontend : http://localhost:5174
echo [CreditRisk] Ouverture du navigateur dans quelques secondes...
timeout /t 4 /nobreak >nul
start "" "http://localhost:5174"
endlocal
