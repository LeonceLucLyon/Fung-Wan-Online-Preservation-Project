@echo off
REM FWO v18 - upgrade an existing v17 server's database to v18 (patches 01-04).
REM NOT needed after a fresh v18 install.bat (BACKUP_v18_complete.sql already has them).
REM Backs up every table it touches first. Run with the server up. No admin needed.
cd /d "%~dp0"
echo.
echo  Upgrades a v17 database to v18: XP curve + levels to 255, Phoenix Creek siege off,
echo  level cap 254, 2014-15 personal data removed. Log out of the game first.
echo  The server restarts at the end.
echo.
pause
docker exec fwo-db mysql -uroot -pejair0xx -e "SELECT 1" >nul 2>&1
if errorlevel 1 (
  echo  fwo-db is not running. Start the server ^(docker-compose up -d in your fwo-docker folder^) and try again.
  pause
  exit /b 1
)
set STAMP=%DATE:~-4%%DATE:~4,2%%DATE:~7,2%_%TIME:~0,2%%TIME:~3,2%
set STAMP=%STAMP: =0%
echo  Backing up the tables these patches change to before_v18_%STAMP%.sql
docker exec fwo-db mysqldump -uroot -pejair0xx fwworlddevdb leveladv Caps spawnptdyn gameevent > "before_v18_%STAMP%.sql"
if errorlevel 1 (
  echo  Backup failed, nothing changed.
  pause
  exit /b 1
)
for %%F in (01_leveladv_xp_curve.sql 02_phoenix_creek_off.sql 03_level_cap_254.sql 04_remove_personal_data.sql) do (
  echo  Applying %%F
  docker exec -i fwo-db mysql -uroot -pejair0xx < "%%F"
  if errorlevel 1 (
    echo  %%F FAILED. Restore with:  docker exec -i fwo-db mysql -uroot -pejair0xx fwworlddevdb ^< before_v18_%STAMP%.sql
    pause
    exit /b 1
  )
)
type nul > "..\..\server-files\wctrlr\deletechar.log"
echo  Check: levels 255 rows, level 254 = 2737556234, cap = 254, event 17 status = 0
docker exec fwo-db mysql -uroot -pejair0xx fwworlddevdb -e "SELECT COUNT(*) AS levels, MAX(Level) AS top FROM leveladv; SELECT XP AS xp_254 FROM leveladv WHERE Level=254; SELECT MIN(Level) AS cap FROM Caps; SELECT Status AS event17 FROM gameevent WHERE ID=17"
echo  Restarting fwo-server...
docker restart fwo-server
echo  Done.
pause
