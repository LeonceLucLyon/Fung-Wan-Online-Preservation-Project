-- FWO v18 patch: turn off the Phoenix Creek Besiege (game event 17)
-- Siege spawns off (10826 included; the game's own end script skips it),
-- town HQ guards on, event status off.
USE fwworlddevdb;
UPDATE spawnptdyn SET IsOn=0 WHERE SpawnPtID BETWEEN 10815 AND 10827 OR SpawnPtID BETWEEN 10831 AND 10836;
UPDATE spawnptdyn SET IsOn=1 WHERE SpawnPtID BETWEEN 12472 AND 12479;
UPDATE gameevent SET Status=0 WHERE ID=17;
