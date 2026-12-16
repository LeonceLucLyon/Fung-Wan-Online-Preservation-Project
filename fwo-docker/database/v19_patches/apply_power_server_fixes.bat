@echo off
REM FWOPP v19 - patch 11: power fixes on the server (Whirlwind of Rods +5 -> +10 Physical Resistance).
REM Put this file and 11_power_server_fixes.sql in C:\fwo-docker\database\v19_patches. Server running.
cd /d "%~dp0..\.."
docker exec -i fwo-db mysql -u root -pejair0xx < "database\v19_patches\11_power_server_fixes.sql"
echo You should see PowerID 1127 with EffectID1 8029, and effect 8029 with PhysicalResistPlus 10.
docker-compose restart fwo-server
echo Done. Wait about 90 seconds before logging in.
pause
