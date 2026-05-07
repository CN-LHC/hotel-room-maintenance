@echo off
cd /d "%~dp0"

set "HOTEL_ROOM_HOST=127.0.0.1"
if "%HOTEL_ROOM_PORT%"=="" set "HOTEL_ROOM_PORT=8000"

where python >nul 2>nul
if %errorlevel%==0 (
  set "PYTHON_CMD=python"
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    set "PYTHON_CMD=py -3"
  ) else (
    echo Python 3.10 or newer is required.
    echo Download: https://www.python.org/downloads/
    pause
    exit /b 1
  )
)

echo Starting Hotel Room Maintenance...
echo URL: http://127.0.0.1:%HOTEL_ROOM_PORT%
start "" "http://127.0.0.1:%HOTEL_ROOM_PORT%"
%PYTHON_CMD% app.py
pause
