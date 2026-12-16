# power_tooltips_v19.ps1 - makes power tooltips in map.bin match what the server really does (FWOPP v19).
# Only where the server is STRONGER than the tooltip said (no power is changed - only its description),
# plus Preying Falcon (Physical -> Lightning) and Sheng Ling Stance 21 (wording). Does not touch the 4 powers
# handled by power_mods_client (Core of Fire, Great Rod Blow, Rumble of Thunder, Cloud Spread Palm).
# Finds each power by its PowerID, checks every line holds exactly the expected old value, edits in place
# (file size never changes). Run via power_tooltips_v19.bat.
$ErrorActionPreference = 'Stop'
$dir  = Split-Path -Parent $MyInvocation.MyCommand.Path
$file = Join-Path $dir 'map.bin'
$bak  = Join-Path $dir 'map.bin.before_v19_tooltips'
if (-not (Test-Path $file)) { Write-Host "map.bin not found here. Put this tool in your game client folder (next to FWOPP.exe)."; exit 1 }

$powers = @(
  @{ PowerId=1005; Name='lll'; Stance=4; Rank=100; Edits=@(
       @{ Line=5; Orig=@(0,0,0); New=@(249,0,0); Label='Inflicts Stun' } ) },
  @{ PowerId=1007; Name='lll'; Stance=4; Rank=100; Edits=@(
       @{ Line=5; Orig=@(0,0,0); New=@(281,15,0); Label='Inflicts 15 points penalty to Cold Resistance.' } ) },
  @{ PowerId=1010; Name='Sword''s Power'; Stance=4; Rank=67; Edits=@(
       @{ Line=6; Orig=@(261,82,164); New=@(261,150,200); Label='Inflicts 150 ~ 200 Cold Damage.' },
       @{ Line=7; Orig=@(0,0,0); New=@(264,150,200); Label='Inflicts 150 ~ 200 Chi Damage.' } ) },
  @{ PowerId=1015; Name='True Strike'; Stance=4; Rank=100; Edits=@(
       @{ Line=5; Orig=@(0,0,0); New=@(261,75,132); Label='Inflicts 75 ~ 132 Cold Damage.' } ) },
  @{ PowerId=1023; Name='Nerve Strike'; Stance=5; Rank=26; Edits=@(
       @{ Line=5; Orig=@(0,0,0); New=@(280,2,0); Label='Inflicts 2 points penalty to Fire Resistance.' },
       @{ Line=8; Orig=@(0,0,0); New=@(279,2,0); Label='Inflicts 2 points penalty to Physical Resistance.' } ) },
  @{ PowerId=1032; Name='Subdue the Body'; Stance=5; Rank=100; Edits=@(
       @{ Line=6; Orig=@(0,0,0); New=@(280,2,0); Label='Inflicts 2 points penalty to Fire Resistance.' },
       @{ Line=7; Orig=@(0,0,0); New=@(279,2,0); Label='Inflicts 2 points penalty to Physical Resistance.' } ) },
  @{ PowerId=1137; Name='Ba Stance'; Stance=4; Rank=88; Edits=@(
       @{ Line=3; Orig=@(583,12,0); New=@(243,12,0); Label='Duration: 12 seconds.' } ) },
  @{ PowerId=1146; Name='Razing Storm Kick'; Stance=5; Rank=82; Edits=@(
       @{ Line=6; Orig=@(261,82,164); New=@(261,150,200); Label='Inflicts 150 ~ 200 Cold Damage.' },
       @{ Line=5; Orig=@(0,0,0); New=@(264,300,400); Label='Inflicts 300 ~ 400 Chi Damage.' },
       @{ Line=8; Orig=@(0,0,0); New=@(278,6,0); Label='Inflicts 6% penalty to Defense Rating.' },
       @{ Line=9; Orig=@(0,0,0); New=@(279,10,0); Label='Inflicts 10 points penalty to Physical Resistance.' },
       @{ Line=3; Orig=@(243,12,0); New=@(243,30,0); Label='Duration: 30 seconds.' } ) },
  @{ PowerId=1192; Name='Dragon''s Strike'; Stance=1; Rank=75; Edits=@(
       @{ Line=8; Orig=@(0,0,0); New=@(256,10,0); Label='Inflicts 10 Chi Constant Damage.' },
       @{ Line=9; Orig=@(0,0,0); New=@(251,10,0); Label='Inflicts 10 Physical Constant Damage.' } ) },
  @{ PowerId=1194; Name='Flaming Heart'; Stance=2; Rank=75; Edits=@(
       @{ Line=6; Orig=@(280,5,0); New=@(280,10,0); Label='Inflicts 10 points penalty to Fire Resistance.' } ) },
  @{ PowerId=1200; Name='Soul''s Fury'; Stance=4; Rank=65; Edits=@(
       @{ Line=5; Orig=@(260,76,184); New=@(260,100,186); Label='Inflicts 100 ~ 186 Fire Damage.' },
       @{ Line=6; Orig=@(264,62,125); New=@(264,95,200); Label='Inflicts 95 ~ 200 Chi Damage.' } ) },
  @{ PowerId=1201; Name='Soul Destruction'; Stance=4; Rank=75; Edits=@(
       @{ Line=6; Orig=@(0,0,0); New=@(256,8,0); Label='Inflicts 8 Chi Constant Damage.' } ) },
  @{ PowerId=1223; Name='The Preying Falcon'; Stance=1; Rank=96; Edits=@(
       @{ Line=5; Orig=@(259,78,124); New=@(262,78,124); Label='Inflicts 78 ~ 124 Lightning Damage.' } ) },
  @{ PowerId=1224; Name='Sheng Ling Stance 21'; Stance=4; Rank=93; Edits=@(
       @{ Line=4; Orig=@(196,57,102); New=@(259,57,102); Label='Inflicts 57 ~ 102 Physical Damage.' },
       @{ Line=5; Orig=@(199,43,96); New=@(262,43,96); Label='Inflicts 43 ~ 96 Lightning Damage.' } ) }
)

$data = [IO.File]::ReadAllBytes($file)
$enc  = [Text.Encoding]::GetEncoding(28591)
$text = $enc.GetString($data)
function U16([int]$o) { return [int][BitConverter]::ToUInt16($data, $o) }
function Triple([int]$o) { return @((U16 $o), (U16 ($o+2)), (U16 ($o+4))) }
function SameTriple($a, $b) { return ($a[0] -eq $b[0]) -and ($a[1] -eq $b[1]) -and ($a[2] -eq $b[2]) }

# Returns the byte offset of tooltip line 0 of a power, or a text reason.
function Find-Lines($p) {
  $pat = $enc.GetString([byte[]](([BitConverter]::GetBytes([uint32]$p.PowerId)) + [byte[]](2,0,0,0)))
  $k = $text.IndexOf($pat, [StringComparison]::Ordinal)
  if ($k -lt 0) { return 'power not found in this map.bin' }
  if ($text.IndexOf($pat, $k + 1, [StringComparison]::Ordinal) -ge 0) { return 'power found twice - unexpected layout' }
  $q = $k + 24
  for ($i = 0; $i -lt 8; $i++) { $n = U16 $q; if ($n -gt 400) { return 'unexpected name layout' }; $q += 2 + 2*$n }
  $len = U16 $q
  if ((U16 ($q+2)) -ne 182) { return 'record has no tooltip block' }
  if ((U16 ($q+4)) -ne $p.Stance -or (U16 ($q+6)) -ne $p.Rank) { return 'stance/rank do not match' }
  $max = [int](($len - 6) / 6)
  foreach ($e in $p.Edits) { if ($e.Line -ge $max) { return 'record is shorter than expected' } }
  return ($q + 8)
}

Write-Host ""
Write-Host "FWOPP v19 - power tooltips match the server   (map.bin: $($data.Length) bytes)"
Write-Host "------------------------------------------------------------------------------"
$ready = @()
foreach ($p in $powers) {
  $r = Find-Lines $p
  if ($r -is [string]) { Write-Host " [skip] $($p.Name): $r"; continue }
  $on = 0; $off = 0; $bad = 0
  foreach ($e in $p.Edits) { $cur = Triple ($r + 6*$e.Line)
    if (SameTriple $cur $e.New) { $on++ } elseif (SameTriple $cur $e.Orig) { $off++ } else { $bad++ } }
  $st = if ($bad) { '???' } elseif ($off -eq 0) { 'NEW' } elseif ($on -eq 0) { 'old' } else { 'mix' }
  Write-Host (" [{0}] {1}: {2}" -f $st, $p.Name, (($p.Edits | ForEach-Object { $_.Label }) -join '; '))
  if ($bad) { Write-Host "        unexpected data in those lines - this power will be left alone." } else { $ready += ,@($p, $r) }
}
Write-Host ""
if ($ready.Count -eq 0) { Write-Host " Nothing in this map.bin can be changed safely. Nothing changed."; exit 1 }
Write-Host " 1 = Apply the v19 tooltips    2 = Put the original tooltips back    anything else = quit"
$c = Read-Host " Choice"
if ($c -ne '1' -and $c -ne '2') { exit 0 }
if (-not (Test-Path $bak)) { Copy-Item $file $bak; Write-Host " Backup saved: map.bin.before_v19_tooltips" }
foreach ($pr in $ready) { foreach ($e in $pr[0].Edits) {
  $t = if ($c -eq '1') { $e.New } else { $e.Orig }; $o = $pr[1] + 6*$e.Line
  for ($j = 0; $j -lt 3; $j++) { $b = [BitConverter]::GetBytes([uint16]$t[$j]); $data[$o+2*$j] = $b[0]; $data[$o+2*$j+1] = $b[1] } } }
[IO.File]::WriteAllBytes($file, $data)
$check = [IO.File]::ReadAllBytes($file); $ok = ($check.Length -eq $data.Length)
foreach ($pr in $ready) { foreach ($e in $pr[0].Edits) {
  $o = $pr[1] + 6*$e.Line; $t = if ($c -eq '1') { $e.New } else { $e.Orig }
  for ($j = 0; $j -lt 3; $j++) { if ([BitConverter]::ToUInt16($check, $o+2*$j) -ne $t[$j]) { $ok = $false } } } }
if ($ok) { Write-Host (" Done ({0} powers). Restart the game client to see the change." -f $ready.Count) }
else { Write-Host " Check failed - restoring the backup."; Copy-Item $bak $file -Force }
