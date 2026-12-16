@echo off
REM Step 1 after the disk filled up: backs up the raw database files, then CHECKS every table.
REM Repairs nothing. Writes the report to C:\fwo-docker\tools\db_check.txt for Claude to read.
REM Put this in C:\fwo-docker\tools and double-click. Close the game client first.
cd /d "%~dp0.."
echo === Stopping the game server and the database...
docker-compose stop fwo-server fwo-db
echo === Copying the database files to C:\fwo-docker\db_backup_after_diskfull (a few minutes)...
if exist "db_backup_after_diskfull" (
  echo A backup folder already exists - keeping it, not copying again.
) else (
  docker cp fwo-db:/usr/local/mysql/data "db_backup_after_diskfull"
  if errorlevel 1 (
    echo The backup copy FAILED. Stopping here - nothing else was done. Tell Claude.
    docker-compose start fwo-db
    pause
    exit /b 1
  )
)
echo === Starting the database only and checking every table...
docker-compose start fwo-db
timeout /t 20 >nul
docker exec fwo-db mysqlcheck -u root -pejair0xx --all-databases --check > "tools\db_check.txt" 2>&1
findstr /V /C:"OK" "tools\db_check.txt"
echo.
echo Above: every table that is NOT OK (empty = all fine). Full report: tools\db_check.txt
echo The game server is still STOPPED on purpose. Tell Claude what it says.
pause
