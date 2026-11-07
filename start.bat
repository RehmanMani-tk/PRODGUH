@echo off
rem Double-click this file to start the coach and open it in your browser.
rem Keep this window open while you use the app. Close it to stop the app.

cd /d "%~dp0"
title The coach - keep this window open

rem Already running? Just open the app window instead of starting a second copy.
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 http://127.0.0.1:5000/api/config | Out-Null; exit 0 } catch { exit 1 }"
if %errorlevel%==0 (
  echo The coach is already running. Opening it.
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0open-app.ps1"
  timeout /t 3 >nul
  exit /b 0
)

rem A .venv that does not work (for example copied from another computer) is rebuilt.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys" >nul 2>&1
  if errorlevel 1 (
    echo The Python environment is broken. Rebuilding it...
    rmdir /s /q ".venv"
  )
)

rem First run on a new computer: create the Python environment.
if not exist ".venv\Scripts\python.exe" (
  echo Setting up for the first time. This can take a minute...
  py -m venv .venv >nul 2>&1 || python -m venv .venv
  if not exist ".venv\Scripts\python.exe" (
    echo.
    echo  Could not find Python. Please install Python 3.11 or newer from python.org
    echo  ^(tick "Add python.exe to PATH" during the install^), then double-click start again.
    pause
    exit /b 1
  )
)

rem Every time: make sure all the packages in requirements.txt are installed. New ones get
rem added as the app grows (for example webauthn), so an older setup would be missing them.
rem When nothing has changed this only takes a second or two.
echo Checking the app's packages...
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
".venv\Scripts\python.exe" -c "import flask, google.genai, dotenv, webauthn" >nul 2>&1
if errorlevel 1 (
  echo.
  echo  Some packages the coach needs could not be installed.
  echo  Check the internet connection, then double-click start again.
  echo  If it still fails, send a screenshot of this window to the team.
  pause
  exit /b 1
)

rem The API keys come from team.env (shared in the repo) or a personal .env.
if not exist "team.env" if not exist ".env" (
  echo  Warning: no API key file found ^(team.env or .env^). Try  git pull  first.
  echo  The app will open, but the coach cannot answer without a key.
  echo.
)

rem Open the coach in its own window once the server is running. It greets you out loud
rem and starts listening by itself (see open-app.ps1). If the server cannot start, no
rem window opens and the reason is shown here instead.
start "" /b powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0open-app.ps1"

echo Starting the coach at http://localhost:5000
echo Close this window to stop it.
".venv\Scripts\python.exe" server.py

rem The server only gets here if it stopped. Keep the window open so the reason can be read.
echo.
echo  The coach has stopped. If there is an error above:
echo   - "address already in use" means another program is using port 5000. Close it, or restart the computer.
echo   - Anything else: send a screenshot of this window to the team.
pause
