# Opens the coach in its own app window, set up so it can talk and listen straight away
# (no button to find and press first). Used by start.bat.
#
# The window uses its own separate browser profile (in %LOCALAPPDATA%\TheCoachApp), so these
# settings only apply to the coach, never to your normal browsing:
#   --autoplay-policy=no-user-gesture-required  lets the coach speak as soon as it opens
#   --use-fake-ui-for-media-stream              allows the microphone without a pop-up a blind
#                                               person may not be able to find
#   --app                                       a plain app window with no address bar

$url = "http://localhost:5000"   # localhost, not 127.0.0.1: face unlock (passkeys) needs a site name

# Wait (up to 60 seconds) until the coach's server is ready. If it never starts, open
# nothing: the black start window shows the reason instead of an "unable to reach" page.
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
  try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 "http://127.0.0.1:5000/api/config" | Out-Null; $ready = $true; break }
  catch { Start-Sleep -Seconds 1 }
}
if (-not $ready) { exit 1 }

$candidates = @(
  "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
  "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
  "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
  "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)
$browser = $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1

if ($browser) {
  $dataDir = Join-Path $env:LOCALAPPDATA "TheCoachApp"
  $arguments = @(
    "--app=$url",
    "--user-data-dir=`"$dataDir`"",
    "--autoplay-policy=no-user-gesture-required",
    "--use-fake-ui-for-media-stream",
    "--window-size=470,960",
    "--no-first-run",
    "--no-default-browser-check"
  )
  Start-Process -FilePath $browser -ArgumentList $arguments
  # The very first time, the browser sets up the new profile and can close itself.
  # If no coach window is running a few seconds later, open it once more.
  Start-Sleep -Seconds 5
  $running = Get-CimInstance Win32_Process -Filter "Name='msedge.exe' OR Name='chrome.exe'" |
    Where-Object { $_.CommandLine -match "TheCoachApp" }
  if (-not $running) { Start-Process -FilePath $browser -ArgumentList $arguments }
} else {
  # No Edge or Chrome: open the normal browser. The app then asks for one key press first.
  Start-Process $url
}
