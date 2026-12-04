@echo off
rem Drop pictures (or a folder) onto this file to check them.
rem Double-click it to check every picture in frames\.
rem The answers open as a web page in your browser (report.html).
cd /d "%~dp0"
python report.py %*
if errorlevel 1 pause
