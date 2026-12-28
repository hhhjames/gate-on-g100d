@echo off
chcp 65001 >nul
set "PY=python"
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
"%PY%" -X utf8 "%~dp0make_luts.py" %1
pause
