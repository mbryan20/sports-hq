# Ground-up g08 (Michael's Yes, Dec 1): read the private ESPN leagues (Stempak, Bro-vid19, Ball is Life) with a plain
# program instead of Claude clicking through Chrome.
#
# ESPN only opens a private league to a signed-in reader (checked Dec 1: all 3 answer 401 without a sign-in). A plain
# program signs in with two values from Michael's own ESPN sign-in in Chrome: espn_s2 and SWID. A sign-in is a
# credential, so ONLY Michael runs this script, in his own PowerShell window (not from a Claude chat):
#
#   powershell -ExecutionPolicy Bypass -File C:\Claude\sports-hq\ops\espn-signin.ps1
#
# How to find the two values: in Chrome, open https://fantasy.espn.com (signed in), press F12, open the Application
# tab, then Cookies > https://fantasy.espn.com, and copy the Value of "espn_s2" and of "SWID" (SWID looks like {ABC-...}).
#
# What it does, in one run:
#   1. saves the two values to C:\Claude\sports-hq\.private\espn_cookies.json (never committed; Claude never opens it)
#   2. reads the 3 leagues once with them, saves the snapshots and pushes them to Sports HQ, so you see right away
#      whether it worked ("Saved: ..." or the problem)
#   3. adds the Windows task \SportsHQ\ESPN read: 7:20am and 4:20pm daily, `py -m shq.save_espn --direct`. That's
#      the same times as the Claude laptop sync, so the two can be compared for 2 days before the Chrome part is dropped
#      (with your "apply staged jobs").
# The values last about a year. If ESPN signs you out, the read fails with 401: run this again.
$ErrorActionPreference = "Continue"
$repo = "C:\Claude\sports-hq"
$dir = Join-Path $repo ".private"
New-Item -ItemType Directory -Force $dir | Out-Null
$s2 = (Read-Host "Paste espn_s2").Trim()
$swid = (Read-Host "Paste SWID (with the { })").Trim()
if (-not $s2 -or $swid -notmatch '^\{.+\}$') { Write-Host "One of the values looks wrong; nothing saved. Run it again."; exit 1 }
@{ espn_s2 = $s2; SWID = $swid } | ConvertTo-Json | Set-Content -Path (Join-Path $dir "espn_cookies.json") -Encoding ascii
Write-Host "Saved. Reading your 3 private leagues now..."
Push-Location $repo
& py -m shq.save_espn --direct
$ok = $LASTEXITCODE -eq 0
Pop-Location
if (-not $ok) { Write-Host "The read failed (see the line above). The sign-in is saved; fix and run again."; exit 1 }
$action = New-ScheduledTaskAction -Execute "py" -Argument "-m shq.save_espn --direct" -WorkingDirectory $repo
$trig = @((New-ScheduledTaskTrigger -Daily -At 7:20am), (New-ScheduledTaskTrigger -Daily -At 4:20pm))
Register-ScheduledTask -TaskPath "\SportsHQ\" -TaskName "ESPN read" -Action $action -Trigger $trig -Force | Out-Null
Write-Host "Done: \SportsHQ\ESPN read runs at 7:20am and 4:20pm. No Chrome needed for ESPN any more."
