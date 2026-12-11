@echo off
rem Drop pictures (or a folder) onto this file to check them.
rem Double-click it to check every picture in frames\.
rem The answers open as a web page in your browser (report.html).
rem First run: if numpy/OpenCV are missing it offers to set them up in .venv\.
setlocal
cd /d "%~dp0"

rem --- 1. Find a working Python 3.9+ (project .venv first, then py launcher, then python) ---
set "PY="
call :try ".venv\Scripts\python.exe"
if not defined PY call :try py -3
if not defined PY call :try python
if not defined PY goto :nopython

rem --- 2. Make sure numpy and OpenCV are there ---
%PY% -c "import cv2, numpy" >nul 2>&1
if not errorlevel 1 goto :run

echo numpy and OpenCV are not installed for this Python.
choice /c YN /m "Set them up now in a local .venv folder (about 100 MB, one time only)"
if errorlevel 2 exit /b 1
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
if not exist ".venv\Scripts\python.exe" goto :setupfailed
set PY=".venv\Scripts\python.exe"
%PY% -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 (
    echo The exact versions are not available for this Python, trying the newest ones...
    %PY% -m pip install --disable-pip-version-check --only-binary=:all: numpy opencv-python-headless
)
%PY% -c "import cv2, numpy" >nul 2>&1
if errorlevel 1 goto :setupfailed
echo Setup done.

rem --- 3. Check the pictures ---
:run
%PY% report.py %*
if errorlevel 1 pause
exit /b

:try
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
if not errorlevel 1 set PY=%*
exit /b

:nopython
echo Python 3.9 or newer was not found on this computer.
echo Install it from https://www.python.org/downloads/
echo   and tick "Add python.exe to PATH" in the installer,
echo or type this in a terminal:  winget install Python.Python.3.12
echo Then drop the pictures on this file again.
pause
exit /b 1

:setupfailed
echo Setup failed. See "How to run" in readme.md, or ask for help.
pause
exit /b 1
