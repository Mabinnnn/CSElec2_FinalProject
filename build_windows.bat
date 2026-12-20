@echo off
REM Builds the standalone Windows desktop application.  Run by double-clicking, or from a terminal in this folder.
REM Needs Python 3.11+ installed (python.org, tick "Add python to PATH").  Output: dist\DataAnalyticsApp\DataAnalyticsApp.exe
setlocal
cd /d "%~dp0"

echo [1/4] Creating build environment (.buildenv) ...
if not exist .buildenv\Scripts\python.exe ( python -m venv .buildenv || goto :fail )

echo [2/4] Installing libraries ...
.buildenv\Scripts\python -m pip install --upgrade pip >nul
.buildenv\Scripts\python -m pip install -r requirements-build.txt || goto :fail

echo [3/4] Building the application (a few minutes) ...
.buildenv\Scripts\python -m PyInstaller --noconfirm --clean DataAnalyticsApp.spec || goto :fail

echo [4/4] Checking that the built program starts and finds its logos and sample data ...
REM cmd does not wait for GUI programs, so "start /wait" is needed to get the exit code (0 = OK).
start "" /wait dist\DataAnalyticsApp\DataAnalyticsApp.exe --self-test
if errorlevel 1 goto :fail

echo.
echo Done.  Your program is in:  dist\DataAnalyticsApp\DataAnalyticsApp.exe
echo Zip the whole dist\DataAnalyticsApp folder to share it (the exe needs the files next to it).
pause
exit /b 0

:fail
echo.
echo BUILD FAILED - read the messages above.
pause
exit /b 1
