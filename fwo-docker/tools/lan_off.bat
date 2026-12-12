@echo off
REM lan_off.bat - back to single-PC mode (everything at 127.0.0.1). Run as administrator.
setlocal
cd /d "%~dp0.."
net session >nul 2>&1
if errorlevel 1 (
  echo Please right-click lan_off.bat and choose "Run as administrator".
  pause
  exit /b 1
)
powershell -NoProfile -Command "$f='server-files\wctrlr\WC.conf'; $t=Get-Content $f; $t=$t -replace '^WorldAddr .*','WorldAddr 127.0.0.1'; Set-Content -Path $f -Value $t -Encoding Ascii"
docker exec fwo-db mysql -uroot -pejair0xx fwsubdevdb -e "UPDATE server SET Address='127.0.0.1'; DELETE FROM authorized;"
docker exec fwo-db mysql -uroot -pejair0xx fwworlddevdb -e "UPDATE scene SET Address='127.0.0.1'; DELETE FROM authenticated;"
netsh advfirewall firewall delete rule name="FWO LAN TCP" >nul 2>&1
netsh advfirewall firewall delete rule name="FWO LAN UDP" >nul 2>&1
docker-compose restart fwo-server
if exist "%~dp0LAN_MODE.txt" del "%~dp0LAN_MODE.txt"
echo Done. Back to single-PC mode. Clients should use 127.0.0.1 again.
pause
