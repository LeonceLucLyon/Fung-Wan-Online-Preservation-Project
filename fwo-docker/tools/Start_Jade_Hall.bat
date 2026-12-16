@echo off
title FWO Jade Hall
REM Starts the Jade Hall GM tool and opens it in your browser.
REM Lives in C:\fwo-docker\tools next to fwo_jade_hall.py. Close this window to stop Jade Hall.
cd /d "%~dp0"

if not exist "fwo_jade_hall.py" (
  echo Cannot find fwo_jade_hall.py - put this file in C:\fwo-docker\tools
  pause
  exit /b 1
)

REM Already running? Then just open the page.
netstat -ano | findstr /R /C:":5001 .*LISTENING" >nul
if not errorlevel 1 (
  echo Jade Hall is already running - opening it. To reload the item list, close its window and run this again.
  start "" http://localhost:5001
  timeout /t 3 >nul
  exit /b 0
)

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher "py" not found. Install Python from python.org first.
  pause
  exit /b 1
)

py -c "import flask" >nul 2>nul
if errorlevel 1 (
  echo Flask is missing - installing it once...
  py -m pip install flask
)

REM Open the browser a few seconds after the server starts.
start "" cmd /c "timeout /t 4 >nul & start "" http://localhost:5001"
py fwo_jade_hall.py
echo.
echo Jade Hall stopped.
pause
