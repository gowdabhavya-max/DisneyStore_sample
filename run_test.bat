@echo off
REM ============================================================
REM  Double-click this file to run the Mickey ears checkout test.
REM  A Chromium window opens so you can watch the automation,
REM  then the result is shown here and the video opens in Edge.
REM ============================================================
cd /d "%~dp0"
REM Use Python 3.14 from the usual per-user install folder if it is there,
REM otherwise whatever "python" is on PATH.
set PY=%LOCALAPPDATA%\Programs\Python\Python314\python.exe
if not exist "%PY%" set PY=python

echo Running the Disney Store test - watch the browser window...
echo.
"%PY%" -m pytest tests\test_mickey_ears_checkout.py -v -s

echo.
echo ============================================================
echo  Result is above (PASSED or FAILED).
echo  Screenshots: %~dp0screenshots
echo  Video/trace: %~dp0test-results
echo ============================================================

for /f "delims=" %%V in ('dir /s /b /o:d "test-results\video.webm" 2^>nul') do set VIDEO=%%V
if defined VIDEO (
    echo Opening the video: %VIDEO%
    start "" msedge "%VIDEO%"
) else (
    echo No video was found.
)
echo.
pause
