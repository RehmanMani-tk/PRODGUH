@echo off
rem Double-click this file to start the coach and open it in your browser.
rem Keep this window open while you use the app. Close it to stop the app.

cd /d "%~dp0"
title The coach - keep this window open

rem First run on a new computer: create the Python environment and install packages.
if not exist ".venv\Scripts\python.exe" (
  echo Setting up for the first time. This can take a minute...
  py -m venv .venv || python -m venv .venv
  if not exist ".venv\Scripts\python.exe" (
    echo Could not find Python. Please install Python 3.11 or newer from python.org
    pause
    exit /b 1
  )
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

if not exist ".env" (
  echo No .env file found. Copy .env.example to .env and put your API key in it.
  pause
  exit /b 1
)

rem Open the browser as soon as the server is ready (waits up to 30 seconds).
start "" /b powershell -NoProfile -WindowStyle Hidden -Command ^
  "for ($i = 0; $i -lt 30; $i++) { try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 http://127.0.0.1:5000/api/config | Out-Null; Start-Process 'http://127.0.0.1:5000'; break } catch { Start-Sleep -Seconds 1 } }"

echo Starting the coach at http://127.0.0.1:5000
echo Close this window to stop it.
".venv\Scripts\python.exe" server.py

rem If the server stops with an error, keep the window open so the message can be read.
pause
