@echo off
setlocal
title Puzzle Book Maker
cd /d "%~dp0"

if "%~1"=="" (
    set "ARGS=--ui"
) else (
    set "ARGS=%*"
)

where py >nul 2>nul
if not errorlevel 1 goto run_py

where python >nul 2>nul
if not errorlevel 1 goto run_python

echo Python 3 is needed but was not found on this computer.
echo Install it from https://www.python.org/downloads/ and tick
echo "Add python.exe to PATH" during setup.
echo.
pause
exit /b 1

:run_py
py -3 wordfind.py %ARGS%
goto finished

:run_python
python wordfind.py %ARGS%

:finished
if errorlevel 1 (
    echo.
    echo The puzzle maker stopped with an error.
    pause
    exit /b 1
)
