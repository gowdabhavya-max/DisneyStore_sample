# Runs the Disney Store journey test and opens the video.
#
# The test starts logged in using auth.json (your saved session).
# If there's no auth.json yet, this first runs save_login.py so you can
# log in once by hand. No password is typed or stored by the scripts.

Set-Location $PSScriptRoot

$py = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314\python.exe'
if (-not (Test-Path $py)) { $py = 'python' }

if (Test-Path (Join-Path $PSScriptRoot 'auth.json')) {
    Write-Host "`nUsing your saved login (auth.json) - the test runs LOGGED IN." -ForegroundColor Green
} else {
    Write-Host "`nNo saved login (auth.json) - the test runs as a GUEST." -ForegroundColor Yellow
    Write-Host "To test logged in, run 'python save_login.py' once first." -ForegroundColor Yellow
}

Write-Host "`nRunning the Disney Store test - watch the browser window...`n" -ForegroundColor Cyan
& $py -m pytest tests/test_mickey_ears_checkout.py -v -s

$video = Get-ChildItem test-results -Recurse -Filter video.webm -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime | Select-Object -Last 1
if ($video) {
    # Keep a copy: pytest-playwright empties test-results\ every time pytest
    # starts (VS Code's test discovery too), which would delete the video.
    New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot 'videos') | Out-Null
    $keep = Join-Path $PSScriptRoot ("videos\run-{0}.webm" -f (Get-Date -Format 'yyyy-MM-dd_HH-mm-ss'))
    # Re-package the video with a proper index and length (Playwright's raw
    # WebM confuses Windows Media Player); fall back to a plain copy.
    $ff = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'ms-playwright') -Recurse -Filter 'ffmpeg*.exe' -ErrorAction SilentlyContinue |
        Select-Object -First 1 -ExpandProperty FullName
    if ($ff) { & $ff -hide_banner -loglevel error -y -i $video.FullName -c copy -cues_to_front 1 $keep }
    if (-not (Test-Path $keep)) { Copy-Item $video.FullName $keep }
    Write-Host "`nVideo saved: $keep" -ForegroundColor Green
    Start-Process msedge $keep
}
