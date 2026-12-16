@echo off
REM Applies patches 06, 07 and 08 (stables + auction house), then restarts the game server.
REM Run from C:\fwo-docker\database\v18_patches with the server running and nobody logged in.
cd /d "%~dp0..\.."
for %%p in (06_stable_routes_old_starters 07_stable_routes_start2_start3 08_auction_slots) do (
  echo === %%p
  docker exec -i fwo-db mysql -u root -pejair0xx < "database\v18_patches\%%p.sql"
)
docker-compose restart fwo-server
echo Done. Wait about 90 seconds before logging in.
pause
