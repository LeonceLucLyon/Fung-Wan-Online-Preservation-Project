@echo off
REM diag_lan.bat - collects server status and logs into tools\diag_out.txt (read-only, changes nothing)
cd /d "%~dp0.."
set OUT=%~dp0diag_out.txt
echo FWO diagnostics %DATE% %TIME% > "%OUT%"
echo ===== supervisor >> "%OUT%"
docker exec fwo-server supervisorctl status >> "%OUT%" 2>&1
echo ===== wctrlr log >> "%OUT%"
docker exec fwo-server sh -c "tail -80 /var/log/wctrlr.log; tail -30 /var/log/wctrlr-error.log" >> "%OUT%" 2>&1
echo ===== authsys log >> "%OUT%"
docker exec fwo-server sh -c "ls -la /var/log; tail -40 /var/log/authsys.log; tail -20 /var/log/authsys-error.log; tail -40 /var/log/syslog 2>/dev/null" >> "%OUT%" 2>&1
echo ===== zoneserver log >> "%OUT%"
docker exec fwo-server sh -c "tail -40 /var/log/zoneserver.log" >> "%OUT%" 2>&1
echo ===== container ports >> "%OUT%"
docker exec fwo-server sh -c "netstat -lntup 2>/dev/null; netstat -ntu 2>/dev/null | tail -30" >> "%OUT%" 2>&1
echo ===== host ports >> "%OUT%"
netstat -an | findstr ":7778 :8888 :9998 :9999" >> "%OUT%" 2>&1
echo ===== database >> "%OUT%"
docker exec fwo-db mysql -u root -pejair0xx -e "SELECT * FROM server; SELECT * FROM authorized" fwsubdevdb >> "%OUT%" 2>&1
docker exec fwo-db mysql -u root -pejair0xx -e "SELECT Ticket,Username,CharID,ClientAddr,Expire FROM authenticated; SELECT DISTINCT Address FROM scene" fwworlddevdb >> "%OUT%" 2>&1
echo ===== docker containers >> "%OUT%"
docker ps -a >> "%OUT%" 2>&1
echo Done. Results saved to tools\diag_out.txt - tell Claude.
pause
