@echo off
REM ============================================================
REM  Double-click this file to run the Disney Store test.
REM  It starts logged in from auth.json (first time: log in once by hand),
REM  opens a Chromium window so you can watch the automation,
REM  shows PASSED / FAILED and then opens the video in Edge.
REM ============================================================
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_test.ps1"
echo.
pause
