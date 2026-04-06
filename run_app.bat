@echo off
REM ── EdTech Author — Windows launcher ──────────────────────────────────
REM Double-click this file to launch the application.

title EdTech Author

REM Try common Python locations
set PYTHON_EXE=

IF EXIST "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    set PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe
) ELSE IF EXIST "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    set PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe
) ELSE IF EXIST "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (
    set PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python310\python.exe
) ELSE (
    REM Fall back to PATH
    set PYTHON_EXE=python
)

echo Starting EdTech Author...
echo.

REM Install dependencies if needed
%PYTHON_EXE% -m pip install -r requirements.txt -q --no-warn-script-location
%PYTHON_EXE% -m pip install -r app\requirements_app.txt -q --no-warn-script-location

REM Launch
%PYTHON_EXE% app\main.py

IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Application failed to start. Check above for details.
    echo Make sure Python 3.10+ is installed and requirements are met.
    pause
)
