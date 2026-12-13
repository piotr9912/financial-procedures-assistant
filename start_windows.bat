@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python -m assistant serve --demo
) else (
    py -m assistant serve --demo
)
pause
