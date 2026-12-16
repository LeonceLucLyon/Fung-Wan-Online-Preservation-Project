@echo off
REM FWOPP v19 - patch 13: clan system proper fix (ghost hall slots, hall-0 bug, original recruiters, auto-heal off).
REM Needs 13_clan_fix.sql and 13_clan_fix_UNDO.sql in this folder. Log every character out first.
cd /d "%~dp0..\.."
echo.
echo  Clan system fix (patch 13)
echo  Log every character out first. The game server is stopped while this runs.
echo.
echo   1 = turn the fix ON
echo   2 = UNDO (back to how it was before patch 13)
echo   3 = just show the current state
echo.
set /p CHOICE=Choice: 
if "%CHOICE%"=="1" goto on
if "%CHOICE%"=="2" goto off
if "%CHOICE%"=="3" goto state
goto end

:on
echo Saving a backup of the hall lists, scripts and header first...
docker exec fwo-db mysqldump -u root -pejair0xx fwworlddevdb guildlist_0 guildlist_1 guildlist_2 guildlist_3 guildlist_4 guildlist_5 guildlist_6 guildlist_7 guildlist_8 guildlist_9 > "database\v19_patches\before_13_guildlists.sql"
docker exec fwo-db mysqldump -u root -pejair0xx --no-create-info --where="ScriptID IN (113,57370,75024,75129)" fwworlddevdb headers script > "database\v19_patches\before_13_scripts.sql"
docker-compose stop fwo-server
docker exec -i fwo-db mysql -u root -pejair0xx < "database\v19_patches\13_clan_fix.sql"
if exist "database\auto_heal_clans_v2.sql.v18" goto healdone
ren "database\auto_heal_clans_v2.sql" "auto_heal_clans_v2.sql.v18"
echo -- auto-heal turned off by v19 patch 13 (original game: a clan never goes back to its NPC leader)> "database\auto_heal_clans_v2.sql"
:healdone
echo Auto-heal is off (the original file is kept as database\auto_heal_clans_v2.sql.v18).
docker-compose start fwo-server
echo.
echo You should see: ghost_slots_left 0, header 113 FIXED, 57370 / 75024 / 75129 original 2015.
echo Wait about 90 seconds before logging in.
goto end

:off
docker-compose stop fwo-server
docker exec -i fwo-db mysql -u root -pejair0xx < "database\v19_patches\13_clan_fix_UNDO.sql"
if not exist "database\auto_heal_clans_v2.sql.v18" goto undodone
del "database\auto_heal_clans_v2.sql"
ren "database\auto_heal_clans_v2.sql.v18" "auto_heal_clans_v2.sql"
:undodone
echo Auto-heal is back on.
docker-compose start fwo-server
echo Undo done.
echo Wait about 90 seconds before logging in.
goto end

:state
docker exec fwo-db mysql -u root -pejair0xx fwworlddevdb -e "SELECT ScriptID, Size, MD5(Data) FROM headers WHERE ScriptID=113; SELECT ScriptID, Size, MD5(Data) FROM script WHERE ScriptID IN (57370,75024,75129)"
if exist "database\auto_heal_clans_v2.sql.v18" (echo Auto-heal: OFF) else (echo Auto-heal: ON)

:end
pause
