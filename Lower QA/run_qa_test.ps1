# DEMO run of the Disney Store QA (lower environment) test: visible browser,
# slowed down, always recorded, then opens the video.
#   powershell -ExecutionPolicy Bypass -File ".\Lower QA\run_qa_test.ps1"
#   powershell -ExecutionPolicy Bypass -File ".\Lower QA\run_qa_test.ps1" --seed 1234   (repeat a pick)
# Extra arguments are passed on to pytest. Exits with pytest's exit code
# (0 = passed), so it can also be used from CI or another script.
Set-Location $PSScriptRoot

# Python: the "py" launcher if installed, otherwise "python" from PATH,
# otherwise the newest per-user install (python.org installs there without
# always adding it to PATH).
$userPython = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*\python.exe') -ErrorAction SilentlyContinue |
    Sort-Object { [int]($_.Directory.Name -replace '\D', '') } -Descending | Select-Object -First 1 -ExpandProperty FullName
if (Get-Command py -ErrorAction SilentlyContinue) {
    $python = 'py'; $pyArgs = @('-3')
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $python = 'python'; $pyArgs = @()
} elseif ($userPython) {
    $python = $userPython; $pyArgs = @()
} else {
    Write-Host "Python not found: install Python 3 or add it to PATH." -ForegroundColor Red
    exit 1
}

Write-Host "QA environment: https://www.sfcc-qa.disneystore.com (runs as a GUEST)" -ForegroundColor Cyan
& $python @pyArgs -m pytest tests/test_mickey_ears_checkout_qa.py -v -s --headed --slowmo 300 --video on @args
$exitCode = $LASTEXITCODE

$video = Get-ChildItem (Join-Path $PSScriptRoot 'test-results') -Recurse -Filter video.webm -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($video) {
    # Keep a copy: test-results\ is emptied every time pytest starts.
    New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot 'videos') | Out-Null
    $keep = Join-Path $PSScriptRoot ("videos\qa-run-{0}.webm" -f (Get-Date -Format 'yyyy-MM-dd_HH-mm-ss'))
    # Re-package with a proper index and length so players read it correctly.
    $ff = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'ms-playwright') -Recurse -Filter 'ffmpeg*.exe' -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
    if ($ff) { & $ff -hide_banner -loglevel error -y -i $video.FullName -c copy -cues_to_front 1 $keep }
    if (-not (Test-Path $keep)) { Copy-Item $video.FullName $keep }
    Write-Host "`nVideo saved: $keep" -ForegroundColor Green

    # Open it in Edge when installed (best for .webm), otherwise the default app.
    $edgeInstalled = (Get-Command msedge -ErrorAction SilentlyContinue) -or
        (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe')
    if ($edgeInstalled) { Start-Process msedge $keep } else { Invoke-Item $keep }
}

$result = if ($exitCode -eq 0) { 'PASSED' } else { "FAILED (exit code $exitCode)" }
Write-Host "`nResult: $result" -ForegroundColor $(if ($exitCode -eq 0) { 'Green' } else { 'Red' })
exit $exitCode
