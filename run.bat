@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM ============================================
REM 请先设置环境变量，或在此处填入你的密钥
REM 注意：不要将此文件提交到公开仓库！
REM ============================================
REM set GITHUB_TOKEN=ghp_xxx
REM set ANTHROPIC_API_KEY=tp_xxx
REM set ANTHROPIC_BASE_URL=https://token-plan-cn.xiaomimimo.com/anthropic

if "%GITHUB_TOKEN%"=="" (
    echo [错误] 请设置环境变量 GITHUB_TOKEN
    echo 参考 .env.example 文件
    pause
    exit /b 1
)
if "%ANTHROPIC_API_KEY%"=="" (
    echo [错误] 请设置环境变量 ANTHROPIC_API_KEY
    echo 参考 .env.example 文件
    pause
    exit /b 1
)

echo [1/5] Setting up environment...
if "%ANTHROPIC_BASE_URL%"=="" (
    set ANTHROPIC_BASE_URL=https://token-plan-cn.xiaomimimo.com/anthropic
)

echo [2/5] Installing dependencies...
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt -q

echo [3/5] Cleaning old data...
if exist data\tracker.db del data\tracker.db
if exist output rmdir /s /q output

echo [4/5] Running AI tracker...
echo.
python run.py

echo.
echo [5/5] Done. Open output\index.html to view results.
pause
