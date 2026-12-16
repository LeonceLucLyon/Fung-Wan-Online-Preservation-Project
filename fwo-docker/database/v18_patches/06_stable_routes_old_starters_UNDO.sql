-- Removes the routes added by 06_stable_routes_old_starters.sql (and the earlier Xu test rows).
-- Restart afterwards:  docker-compose restart fwo-server
USE fwworlddevdb;
DELETE FROM zoneconnect WHERE MapID BETWEEN 304 AND 312 AND ToSceneID IN (1,2,3) AND Label IN (70174,70178,70182,70374,70375,70376);
SELECT COUNT(*) AS routes_left FROM zoneconnect WHERE MapID BETWEEN 304 AND 312;
