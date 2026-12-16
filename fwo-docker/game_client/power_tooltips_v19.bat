@echo off
REM power_tooltips_v19.bat - makes 14 power tooltips match what the server does (v19). Reversible.
REM Put power_tooltips_v19.bat and power_tooltips_v19.ps1 in the game client folder (next to FWOPP.exe),
REM close the game, double-click.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0power_tooltips_v19.ps1"
pause
