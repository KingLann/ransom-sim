@echo off
chcp 65001 >nul 2>nul
setlocal enabledelayedexpansion
title Ransomware Simulator - Build Tool v2

echo ============================================================
echo   Ransomware Simulator - PyInstaller Build Tool v2
echo   All dependencies bundled. Standalone exe output.
echo ============================================================
echo.

:: ------------------------------------------------------------
:: Check Python
:: ------------------------------------------------------------
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.8+
    pause
    exit /b 1
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do (
    echo [INFO] Python version: %%v
)
echo.

:: ------------------------------------------------------------
:: Install dependencies
:: ------------------------------------------------------------
echo [1/4] Installing Python packages...
pip install pyaes flask pyinstaller --upgrade
if errorlevel 1 (
    echo [ERROR] pip install failed
    pause
    exit /b 1
)
echo [1/4] Done.
echo.

echo.

:: Clean old build artifacts
if not exist "dist" mkdir dist
if exist "build" rmdir /s /q build
if exist "*.spec" del /q *.spec 2>nul

:: ------------------------------------------------------------
:: Build encryptor.exe
:: ------------------------------------------------------------
echo [2/4] Building encryptor.exe ...
pyinstaller --onefile ^
    --icon bg.ico ^
    --name encryptor ^
    --hidden-import config ^
    --hidden-import pyaes ^
    --hidden-import tkinter ^
    --exclude-module tkinter.tix ^
    encryptor.py

if errorlevel 1 (
    echo [ERROR] encryptor.exe build FAILED
    pause
    exit /b 1
)
echo [2/4] encryptor.exe OK
echo.

:: ------------------------------------------------------------
:: Build decryptor.exe
:: ------------------------------------------------------------
echo [3/4] Building decryptor.exe ...
pyinstaller --onefile ^
    --icon bg.ico ^
    --name decryptor ^
    --hidden-import config ^
    --hidden-import pyaes ^
    decryptor.py

if errorlevel 1 (
    echo [ERROR] decryptor.exe build FAILED
    pause
    exit /b 1
)
echo [3/4] decryptor.exe OK
echo.

:: ------------------------------------------------------------
:: Build c2_server.exe
:: ------------------------------------------------------------
echo [4/4] Building c2_server.exe ...
pyinstaller --onefile ^
    --icon bg.ico ^
    --name c2_server ^
    --hidden-import config ^
    --hidden-import pyaes ^
    --hidden-import flask ^
    --hidden-import flask.json ^
    --hidden-import jinja2 ^
    --hidden-import jinja2.ext ^
    --hidden-import werkzeug ^
    --hidden-import werkzeug.serving ^
    --hidden-import werkzeug.debug ^
    --hidden-import markupsafe ^
    --hidden-import itsdangerous ^
    --hidden-import click ^
    --collect-submodules flask ^
    --collect-submodules jinja2 ^
    --collect-submodules werkzeug ^
    --collect-submodules markupsafe ^
    --collect-data flask ^
    --collect-data jinja2 ^
    --collect-data werkzeug ^
    c2_server.py

if errorlevel 1 (
    echo [ERROR] c2_server.exe build FAILED
    pause
    exit /b 1
)
echo [4/4] c2_server.exe OK
echo.

:: ------------------------------------------------------------
:: Verify output
:: ------------------------------------------------------------
echo ============================================================
echo   Build complete. Output files:
echo.

set OK=1
if exist "dist\encryptor.exe" (
    for %%f in (dist\encryptor.exe) do echo   [OK] encryptor.exe   - %%~zf bytes
) else (
    echo   [FAIL] encryptor.exe not found
    set OK=0
)
if exist "dist\decryptor.exe" (
    for %%f in (dist\decryptor.exe) do echo   [OK] decryptor.exe   - %%~zf bytes
) else (
    echo   [FAIL] decryptor.exe not found
    set OK=0
)
if exist "dist\c2_server.exe" (
    for %%f in (dist\c2_server.exe) do echo   [OK] c2_server.exe   - %%~zf bytes
) else (
    echo   [FAIL] c2_server.exe not found
    set OK=0
)

echo.
if "%OK%"=="1" (
    echo   All exe files built successfully.
    echo   Popup is built into encryptor.exe (no separate popup.exe needed).
    echo.
    echo   Deploy: copy 3 exe files to target machine.
    echo   - encryptor.exe + decryptor.exe on the attack machine
    echo   - c2_server.exe on the C2 server
) else (
    echo   Some files failed. Check errors above.
)

echo.
echo ============================================================

:: Cleanup
if exist "build" rmdir /s /q build
if exist "*.spec" del /q *.spec 2>nul

echo.
pause
