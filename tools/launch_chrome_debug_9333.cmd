@echo off
setlocal
set "CHROME_EXE=C:\Program Files\Google\Chrome\Application\chrome.exe"
set "DEBUG_DIR=E:\chrome_debug_profile"
set "DEBUG_PORT=9333"

if not exist "%DEBUG_DIR%" mkdir "%DEBUG_DIR%"

if "%~1"=="" (
    start "" "%CHROME_EXE%" --user-data-dir="%DEBUG_DIR%" --remote-debugging-port=%DEBUG_PORT% --no-first-run --no-default-browser-check
) else (
    start "" "%CHROME_EXE%" --user-data-dir="%DEBUG_DIR%" --remote-debugging-port=%DEBUG_PORT% --no-first-run --no-default-browser-check %*
)
