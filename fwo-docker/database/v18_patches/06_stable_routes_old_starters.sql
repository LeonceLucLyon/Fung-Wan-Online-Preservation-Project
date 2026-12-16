-- 06: Stable routes from the Starter towns to the old starter zones (Start1/2/3).
-- Each Starter town stable gets one village in each old zone. 100 gold, no level limit.
--   Jing Tian Town (70178):     Xu, Hu, Quan Shui
--   Chun Feng Town (70174):     Yan An, Kang Tian, An De
--   Jun Zhu Wu Village (70182): Xin Yi, Zhun Ping, Bi Sha
-- Start1's stablemasters share these lists, so they gain the Start2/Start3 villages too.
-- Arrival points recorded in game by standing in each village (MapID 304-312, new IDs).
-- Safe to run more than once: it first removes its own rows (MapID 304-312 into scenes 1-3).
-- The zoneserver reads this table at startup: run  docker-compose restart fwo-server  afterwards.
-- Undo: 06_stable_routes_old_starters_UNDO.sql
USE fwworlddevdb;
DELETE FROM zoneconnect WHERE MapID BETWEEN 304 AND 312 AND ToSceneID IN (1,2,3) AND Label IN (70174,70178,70182,70374,70375,70376);
INSERT INTO zoneconnect (Label,MapID,ToSceneID,X1,X2,Z1,Z2,Y,Facing,LocString,Price,ShowCost,Type,MinLevel,MaxLevel) VALUES
 (70178,304,1,28867.22266,28817.22266,917.20197,867.20197,1536.66150,3.97935,1631,100,0,0,0,0),  -- Jing Tian Town -> Xu Village (Start1)
 (70174,305,1,-9763.23438,-9813.23438,-29904.41211,-29954.41211,1538.67188,4.04916,1632,100,0,0,0,0),  -- Chun Feng Town -> Yan An Village (Start1)
 (70182,306,1,-14092.31738,-14142.31738,27213.52344,27163.52344,3013.29761,1.36136,1633,100,0,0,0,0),  -- Jun Zhu Wu Village -> Xin Yi Village (Start1)
 (70178,307,2,21981.93945,21931.93945,23976.91406,23926.91406,1536.45923,3.52557,1616,100,0,0,0,0),  -- Jing Tian Town -> Hu Village (Start2)
 (70174,308,2,2149.61841,2099.61841,14213.91504,14163.91504,1836.42737,5.82940,1614,100,0,0,0,0),  -- Chun Feng Town -> Kang Tian Village (Start2)
 (70182,309,2,-23489.76172,-23539.76172,-17895.86328,-17945.86328,1978.04822,0.24435,1615,100,0,0,0,0),  -- Jun Zhu Wu Village -> Zhun Ping Village (Start2)
 (70178,310,3,36225.13672,36175.13672,11511.14746,11461.14746,1639.38464,4.71239,1663,100,0,0,0,0),  -- Jing Tian Town -> Quan Shui Village (Start3)
 (70174,311,3,-32818.54297,-32868.54297,-35765.93359,-35815.93359,1626.42383,1.53589,1662,100,0,0,0,0),  -- Chun Feng Town -> An De Village (Start3)
 (70182,312,3,-32029.68359,-32079.68359,34219.22656,34169.22656,1663.52527,4.78220,1661,100,0,0,0,0);  -- Jun Zhu Wu Village -> Bi Sha Village (Start3)
SELECT Label,MapID,ToSceneID,LocString,Price FROM zoneconnect WHERE MapID BETWEEN 304 AND 312 ORDER BY Label,MapID;
