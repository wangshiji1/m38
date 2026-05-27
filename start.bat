@echo off
echo ========================================
echo    Patent Analysis System
echo ========================================
echo.

echo [1/2] Starting Backend Server...
start cmd /k "cd backend && pip install -r requirements.txt && python main.py"

timeout /t 5 /nobreak >nul

echo [2/2] Starting Frontend Server...
start cmd /k "cd frontend && npm install && npm run dev"

echo.
echo ========================================
echo    Services Starting...
echo ========================================
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3000
echo API Docs: http://localhost:8000/docs
echo ========================================
echo.
pause
