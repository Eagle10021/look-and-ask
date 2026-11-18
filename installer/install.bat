@echo off
rem Look & Ask installer for Windows: installs Python 3.12 with winget if it is missing,
rem then opens the setup page (installer.py + page.html) in the browser.
setlocal
cd /d "%~dp0"

py -3.12 -c "pass" >nul 2>nul && goto run

where winget >nul 2>nul || (
  echo winget was not found. Install "App Installer" from the Microsoft Store, then run this again.
  pause
  exit /b 1
)
echo Installing Python 3.12 with winget...
winget install --id Python.Python.3.12 -e --silent --accept-package-agreements --accept-source-agreements
set "PATH=%LOCALAPPDATA%\Programs\Python\Launcher;%PATH%"
py -3.12 -c "pass" >nul 2>nul || (
  echo Python 3.12 did not install. Install it from python.org, then run this again.
  pause
  exit /b 1
)

:run
echo Opening the Look ^& Ask setup page. Keep this window open until setup is finished.
py -3.12 "%~dp0installer.py"
if errorlevel 1 pause
