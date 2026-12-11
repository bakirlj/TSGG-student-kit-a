@echo off
rem Drop pictures (or a folder) onto this file to check them.
rem Double-click it to check every picture in frames\.
rem The answers open as a web page in your browser (report.html).
rem It always runs in the project's own .venv with the exact versions from requirements.txt,
rem so it behaves the same on every PC. The first run sets that up.
setlocal
cd /d "%~dp0"
set "VENV=.venv\Scripts\python.exe"

rem --- 1. Already set up with the current requirements.txt? Then just run. ---
if not exist "%VENV%" goto :setup
fc /b requirements.txt .venv\requirements.installed >nul 2>&1
if errorlevel 1 goto :setup
goto :run

rem --- 2. Find a supported Python: 3.11 to 3.14 (3.12 first, that is what CI uses) ---
:setup
set "PY="
for %%v in (3.12 3.13 3.14 3.11) do if not defined PY call :try py -%%v
if not defined PY call :try python
if not defined PY goto :nopython

if exist ".venv" echo The setup in .venv is missing or out of date, so it will be made again.
echo This installs numpy and OpenCV (exact versions from requirements.txt, about 100 MB)
echo into a .venv folder inside this project. Nothing else on your computer changes.
choice /c YN /m "Set it up now"
if errorlevel 2 exit /b 1

rem --- 3. Make .venv and install the exact versions ---
if exist ".venv" rmdir /s /q .venv
%PY% -m venv .venv
if not exist "%VENV%" goto :setupfailed
"%VENV%" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto :setupfailed
copy /y requirements.txt .venv\requirements.installed >nul
echo Setup done.
echo.

rem --- 4. Check the pictures ---
:run
"%VENV%" report.py %*
if errorlevel 1 pause
exit /b

:try
%* -c "import sys; sys.exit(0 if (3, 11) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>&1
if not errorlevel 1 set PY=%*
exit /b

:nopython
echo This needs Python 3.11, 3.12, 3.13 or 3.14, and none of them was found.
echo To see which Pythons you have, type in a terminal:  py --list
echo Install Python 3.12 from https://www.python.org/downloads/
echo   and tick "Add python.exe to PATH" in the installer,
echo or type in a terminal:  winget install Python.Python.3.12
echo Then run this file again.
pause
exit /b 1

:setupfailed
echo Setup failed. Check your internet connection and run this file again.
echo If it keeps failing, delete the .venv folder and try once more.
pause
exit /b 1
