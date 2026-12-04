@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo No encuentro el entorno virtual. Sigue primero las instrucciones del README.md.
    pause
    exit /b 1
)
.venv\Scripts\python.exe app.py
pause
