# power_mods_client.ps1 - tooltip half of the legendary power mods (server half: database\power_mods\09_power_mods_ON/OFF.sql)
# Edits 7 tooltip lines in map.bin in place (same file size). Run via power_mods_client.bat from the game client folder.
$ErrorActionPreference = 'Stop'
$dir  = Split-Path -Parent $MyInvocation.MyCommand.Path
$file = Join-Path $dir 'map.bin'
$bak  = Join-Path $dir 'map.bin.before_power_mods'
$edits = @(
  @{Off=2789212; Orig='000000000000'; Mod='18010a000000'; Label='Core of Fire: -10 Fire Resistance'},
  @{Off=2769004; Orig='1b0105000000'; Mod='1b010a000000'; Label='Great Rod Blow: Poison Resistance penalty 5 -> 10'},
  @{Off=2788986; Orig='000000000000'; Mod='1a010a000000'; Label='Rumble of Thunder: -10 Lightning Resistance'},
  @{Off=2773054; Orig='000000000000'; Mod='190105000000'; Label='Cloud Spread Palm: -5 Cold Resistance'},
  @{Off=2773060; Orig='000000000000'; Mod='180105000000'; Label='Cloud Spread Palm: -5 Fire Resistance'},
  @{Off=2773066; Orig='000000000000'; Mod='170105000000'; Label='Cloud Spread Palm: -5 Physical Resistance'},
  @{Off=2773072; Orig='000000000000'; Mod='16010f000000'; Label='Cloud Spread Palm: -15% Defence Rating'}
)
function HexToBytes($h) { $r = New-Object byte[] ($h.Length/2); for ($i=0; $i -lt $r.Length; $i++) { $r[$i] = [Convert]::ToByte($h.Substring(2*$i,2),16) }; return $r }
function BytesToHex($b,$o,$n) { ($b[$o..($o+$n-1)] | ForEach-Object { $_.ToString('x2') }) -join '' }
if (-not (Test-Path $file)) { Write-Host "map.bin not found here. Put this tool in your game client folder (next to FWOPP.exe)."; exit 1 }
$data = [IO.File]::ReadAllBytes($file)
if ($data.Length -ne 3284668) { Write-Host "This map.bin is a different size ($($data.Length) bytes) than the client these mods were made for. Nothing changed."; exit 1 }
$on=0; $off=0; $bad=@()
foreach ($e in $edits) { $cur = BytesToHex $data $e.Off 6; if ($cur -eq $e.Mod) {$on++} elseif ($cur -eq $e.Orig) {$off++} else {$bad += $e.Label} }
Write-Host ""
Write-Host "Legendary power mods - client tooltips"
Write-Host "--------------------------------------"
foreach ($e in $edits) { $cur = BytesToHex $data $e.Off 6; $s = if ($cur -eq $e.Mod) {'ON '} elseif ($cur -eq $e.Orig) {'off'} else {'???'}; Write-Host " [$s] $($e.Label)" }
Write-Host ""
Write-Host " NOTE: The Preying Falcon's -15 Lightning Resistance works in game (server side)"
Write-Host "       but is NOT shown in its tooltip - its client record has no free line."
Write-Host ""
if ($bad.Count -gt 0) { Write-Host "Unexpected data in map.bin for: $($bad -join ', '). This client is different from the one the mods were made for. Nothing changed."; exit 1 }
Write-Host " 1 = Turn tooltips ON    2 = Turn tooltips OFF (original game)    anything else = quit"
$c = Read-Host " Choice"
if ($c -ne '1' -and $c -ne '2') { exit 0 }
if (-not (Test-Path $bak)) { Copy-Item $file $bak; Write-Host " Backup saved: map.bin.before_power_mods" }
foreach ($e in $edits) { $src = if ($c -eq '1') {$e.Mod} else {$e.Orig}; $nb = HexToBytes $src; [Array]::Copy($nb,0,$data,$e.Off,6) }
[IO.File]::WriteAllBytes($file,$data)
$check = [IO.File]::ReadAllBytes($file); $ok = $true
foreach ($e in $edits) { $want = if ($c -eq '1') {$e.Mod} else {$e.Orig}; if ((BytesToHex $check $e.Off 6) -ne $want) {$ok=$false} }
if ($ok) { if ($c -eq '1') {Write-Host " Done: tooltips ON."} else {Write-Host " Done: tooltips back to the original game."} ; Write-Host " Restart the game client to see the change." }
else { Write-Host " Check failed - restoring the backup."; Copy-Item $bak $file -Force }
