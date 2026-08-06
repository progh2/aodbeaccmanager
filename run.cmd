@echo off
chcp 65001 >nul
setlocal

set SCRIPT_DIR=%~dp0

if not exist "%SCRIPT_DIR%.venv\Scripts\activate.bat" (
    echo 가상환경이 없습니다. 생성 중...
    python -m venv "%SCRIPT_DIR%.venv"
    call "%SCRIPT_DIR%.venv\Scripts\activate.bat"
    pip install -r "%SCRIPT_DIR%requirements.txt"
) else (
    call "%SCRIPT_DIR%.venv\Scripts\activate.bat"
)

python "%SCRIPT_DIR%src\main.py"
endlocal
