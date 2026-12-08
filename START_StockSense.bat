@echo off
cd /d "%~dp0"
echo ==========================================
echo       StockSense AI - Django Launcher
echo ==========================================
if not exist "venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -m venv venv
  if errorlevel 1 goto error
)
echo Installing/checking packages...
"venv\Scripts\python.exe" -m pip install --upgrade pip
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo Applying database migrations...
"venv\Scripts\python.exe" manage.py migrate
if errorlevel 1 goto error
echo Starting StockSense AI at http://127.0.0.1:8000/
echo Keep this window open while using the application.
"venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
exit /b 0
:error
echo.
echo Startup failed. Read the error above and share it for help.
pause
exit /b 1
