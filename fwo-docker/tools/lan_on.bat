@echo off
REM ============================================================================
REM lan_on.bat - let other PCs on your home network play on this server
REM   - points the server list, zone servers and world server at this PC's
REM     home-network address instead of 127.0.0.1
REM   - opens the game ports in Windows Firewall for your home network only
REM   - restarts the game server
REM Undo everything with lan_off.bat.
REM Must be run as administrator (right-click > Run as administrator).
REM ============================================================================
setlocal
cd /d "%~dp0.."
net session >nul 2>&1
if errorlevel 1 (
  echo Please right-click lan_on.bat and choose "Run as administrator".
  pause
  exit /b 1
)
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { ($_.IPAddress -like '192.168.*' -or $_.IPAddress -like '10.*') -and $_.InterfaceAlias -notlike '*vEthernet*' } | Select-Object -First 1).IPAddress"`) do set IP=%%i
echo This PC's home-network address looks like: %IP%
set /p ANS=Press Enter to use it, or type a different address: 
if not "%ANS%"=="" set IP=%ANS%
if "%IP%"=="" (
  echo No address. Stopping.
  pause
  exit /b 1
)
echo.
echo [1/4] Saving a copy of WC.conf...
if not exist "server-files\wctrlr\WC.conf.before_lan" copy /y "server-files\wctrlr\WC.conf" "server-files\wctrlr\WC.conf.before_lan" >nul
echo [2/4] Pointing the server at %IP%...
REM WC.conf is read by a Linux program: keep Linux (LF) line endings.
powershell -NoProfile -Command "$f=(Resolve-Path 'server-files\wctrlr\WC.conf').Path; $t=[IO.File]::ReadAllText($f).Replace([string][char]13,''); $t=$t -replace '(?m)^WorldAddr .*$','WorldAddr %IP%'; [IO.File]::WriteAllText($f,$t)"
docker exec fwo-db mysql -uroot -pejair0xx fwsubdevdb -e "UPDATE server SET Address='%IP%'; DELETE FROM authorized;"
docker exec fwo-db mysql -uroot -pejair0xx fwworlddevdb -e "UPDATE scene SET Address='%IP%'; DELETE FROM authenticated;"
echo [3/4] Opening game ports for your home network...
netsh advfirewall firewall delete rule name="FWO LAN TCP" >nul 2>&1
netsh advfirewall firewall delete rule name="FWO LAN UDP" >nul 2>&1
netsh advfirewall firewall add rule name="FWO LAN TCP" dir=in action=allow protocol=TCP localport=7778,8888 remoteip=localsubnet profile=any >nul
netsh advfirewall firewall add rule name="FWO LAN UDP" dir=in action=allow protocol=UDP localport=9998,9999,40000-40100 remoteip=localsubnet profile=any >nul
echo [4/4] Restarting the game server...
docker-compose restart fwo-server
> "%~dp0LAN_MODE.txt" echo LAN mode ON, server address %IP%, since %DATE% %TIME%
echo.
echo Done. LAN mode is ON at %IP%.
echo Wait about 90 seconds for the zone server to load.
echo Every client (this PC too) must now use %IP% in ServerList.txt,
echo forumdatas.txt and dlserver.ini. Use set_server_ip.bat in the client folder.
pause
