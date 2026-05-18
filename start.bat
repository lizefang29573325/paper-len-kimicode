@echo off
chcp 65001 >nul
REM Paper-Lens for Kimi Code — Windows Startup Script

cd /d "%~dp0"

REM ── Auto-detect Kimi CLI path ───────────────────────────────────────
if not defined KIMI_CLI_PATH (
    REM Try common VS Code installation paths
    if exist "%USERPROFILE%\AppData\Roaming\Code\User\globalStorage\moonshot-ai.kimi-code\bin\kimi\kimi.exe" (
        set "KIMI_CLI_PATH=%USERPROFILE%\AppData\Roaming\Code\User\globalStorage\moonshot-ai.kimi-code\bin\kimi\kimi.exe"
    ) else if exist "%USERPROFILE%\.vscode\extensions\moonshot-ai.kimi-code-0.5.10-win32-x64\bin\uv-wrapper\kimi" (
        set "KIMI_CLI_PATH=%USERPROFILE%\.vscode\extensions\moonshot-ai.kimi-code-0.5.10-win32-x64\bin\uv-wrapper\kimi"
    ) else (
        echo [ERROR] 找不到 Kimi CLI。请手动设置环境变量 KIMI_CLI_PATH
        echo 例如：set KIMI_CLI_PATH=C:\Users\你的用户名\AppData\Roaming\Code\User\globalStorage\moonshot-ai.kimi-code\bin\kimi\kimi.exe
        pause
        exit /b 1
    )
)

if not defined PAPER_LENS_BACKEND_PORT set "PAPER_LENS_BACKEND_PORT=8765"
if not defined PORT set "PORT=3000"

echo ==============================================
echo   Paper-Lens for Kimi Code
echo ==============================================
echo   Kimi CLI: %KIMI_CLI_PATH%
echo   Backend:  http://localhost:%PAPER_LENS_BACKEND_PORT%
echo   Frontend: http://localhost:%PORT%
echo ==============================================
echo.

REM ── Start backend ───────────────────────────────────────────────────
echo [1/2] Starting backend...
start "PaperLens Backend" cmd /k "cd /d %~dp0paper-lens-backend && ..\venv\Scripts\python.exe server.py"

REM Wait a moment for backend to start
timeout /t 3 /nobreak >nul

REM ── Start frontend ──────────────────────────────────────────────────
echo [2/2] Starting frontend...
cd paper-lens-web
npm run dev
