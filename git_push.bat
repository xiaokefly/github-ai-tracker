@echo off
cd /d "%~dp0"

echo ============================================
echo Git Push to GitHub
echo ============================================

REM 1. Init repo
echo [1/6] Init git repo...
git init

REM 2. Add files
echo [2/6] Staging files...
git add .

REM 3. Safety check - only check non-bat staged files
echo [3/6] Safety check: scanning for hardcoded keys...
set FOUND=0
for /f "tokens=*" %%f in ('git diff --cached --name-only ^| findstr /v /i "\.bat"') do (
    findstr /i "ghp_uKNnkEmSlPU tp-ckb7oi95xr6 sk-d24b68b7e050" "%%f" >nul 2>&1
    if not errorlevel 1 (
        echo   [FOUND] %%f
        set FOUND=1
    )
)

if %FOUND%==1 (
    echo.
    echo [WARNING] Hardcoded keys found! Clean them first.
    pause
    exit /b 1
)
echo   Safety check passed. No keys found.

REM 4. Show what will be committed
echo [4/6] Files to be committed:
git status

REM 5. Confirm
echo.
set /p CONFIRM="Continue commit? (y/n): "
if /i not "%CONFIRM%"=="y" (
    echo Cancelled.
    git reset HEAD >nul 2>&1
    pause
    exit /b 0
)

REM 6. Commit
echo [5/6] Committing...
git commit -m "feat: AI project trend tracker - scan GitHub AI repos, analyze with LLM, generate HTML reports"

REM 7. Push instructions
echo.
echo [6/6] Done. Now push to GitHub. Choose one:
echo.
echo Option A - gh CLI:
echo   gh repo create github-ai-tracker --public --source=. --push
echo.
echo Option B - manual:
echo   1. Create public repo 'github-ai-tracker' on GitHub
echo   2. Run:
echo      git remote add origin https://github.com/YOUR_USERNAME/github-ai-tracker.git
echo      git branch -M main
echo      git push -u origin main
echo.
pause
