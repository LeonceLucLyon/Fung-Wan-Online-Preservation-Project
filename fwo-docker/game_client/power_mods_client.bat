@echo off
REM power_mods_client.bat - turns the legendary power mod TOOLTIPS on or off in this game client.
REM Put power_mods_client.bat and power_mods_client.ps1 in your game client folder (next to FWOPP.exe), close the game, double-click.
REM The server half is database\power_mods\09_power_mods_ON.sql / 09_power_mods_OFF.sql.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0power_mods_client.ps1"
pause
