@echo off
REM power_mods_server.bat - turns the legendary power mods ON or OFF on the server, then restarts the game server.
REM Log everyone out first. Each client also needs tools\power_mods\power_mods_client.bat for the tooltips.
cd /d "%~dp0..\.."
echo.
echo  Legendary power mods (server side)
echo    Core of Fire       +10 Fire Resistance penalty (target, 18s)
echo    Great Rod Blow     Poison Resistance penalty 5 -^> 10
echo    Rumble of Thunder  +10 Lightning Resistance penalty (target, 18s)
echo    The Preying Falcon +15 Lightning Resistance penalty (18s) - NOT shown in its tooltip
echo    Cloud Spread Palm  +5 Cold, +5 Fire, +5 Physical Resistance and 15%% Defence penalties (12s)
echo.
echo  1 = ON    2 = OFF (original game)    anything else = quit
set /p C= Choice: 
if "%C%"=="1" set F=09_power_mods_ON.sql
if "%C%"=="2" set F=09_power_mods_OFF.sql
if not defined F exit /b 0
docker exec -i fwo-db mysql -u root -pejair0xx < "database\power_mods\%F%"
docker-compose restart fwo-server
echo Done. Wait about 90 seconds before logging in.
pause
