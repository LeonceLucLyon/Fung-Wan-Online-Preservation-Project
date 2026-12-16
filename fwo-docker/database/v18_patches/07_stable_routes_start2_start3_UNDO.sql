-- Removes the Start2/Start3 stable routes added by 07 (these lists had no rows before).
-- Restart afterwards:  docker-compose restart fwo-server
USE fwworlddevdb;
DELETE FROM zoneconnect WHERE Label IN (70186,70190,70194,70198,70202,70206);
SELECT COUNT(*) AS rows_left FROM zoneconnect WHERE Label IN (70186,70190,70194,70198,70202,70206);
