@echo off
rem Double-click for a DEMO run of the Disney Store QA (lower environment) test:
rem visible browser, slowed down, recorded; the video opens at the end.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_qa_test.ps1" %*
set RESULT=%ERRORLEVEL%
pause
exit /b %RESULT%
