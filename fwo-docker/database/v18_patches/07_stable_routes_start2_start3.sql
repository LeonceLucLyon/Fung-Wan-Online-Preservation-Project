-- 07: Restore the missing stable routes in the old starter zones Start2 and Start3.
-- Their six stablemasters (lists 70186,70190,70194,70198,70202,70206) had no rows, so they greeted you but listed nothing.
-- Routes follow the 2004 designers' 'Stable Routes' sheet: each village's direct neighbours.
--   Hu (70194):        Qing Hai, Quan Shui, Xin Yi
--   Kang Tian (70186): An De, Rock Mouth Hill, Xu
--   Zhun Ping (70190): Bi Sha, Yan An
--   Quan Shui (70206): Hu, Le Yang, Xin Yi
--   An De (70202):     An Shan, Kang Tian, Xu
--   Bi Sha (70198):    Nan An, Yan An, Zhun Ping
-- Needs patch 06 (arrival points MapID 304-312 for the old villages). 100 gold each.
-- Safe to run more than once. Restart afterwards:  docker-compose restart fwo-server
-- Undo: 07_stable_routes_start2_start3_UNDO.sql
USE fwworlddevdb;
DELETE FROM zoneconnect WHERE Label IN (70186,70190,70194,70198,70202,70206);
INSERT INTO zoneconnect (Label,MapID,ToSceneID,X1,X2,Z1,Z2,Y,Facing,LocString,Price,ShowCost,Type,MinLevel,MaxLevel) VALUES
 (70194,55,5,-7111.00000,-7161.00000,-18150.00000,-18200.00000,1543.00000,0.00000,1656,100,0,0,30,50),  -- Hu stable -> Qing Hai
 (70194,310,3,36225.13672,36175.13672,11511.14746,11461.14746,1639.38464,4.71239,1663,100,0,0,0,0),  -- Hu stable -> Quan Shui
 (70194,306,1,-14092.31738,-14142.31738,27213.52344,27163.52344,3013.29761,1.36136,1633,100,0,0,0,0),  -- Hu stable -> Xin Yi
 (70186,311,3,-32818.54297,-32868.54297,-35765.93359,-35815.93359,1626.42383,1.53589,1662,100,0,0,0,0),  -- Kang Tian stable -> An De
 (70186,3,12,8529.00000,8479.00000,17671.00000,17621.00000,107.00000,0.00000,1651,100,0,0,20,40),  -- Kang Tian stable -> Rock Mouth Hill
 (70186,304,1,28867.22266,28817.22266,917.20197,867.20197,1536.66150,3.97935,1631,100,0,0,0,0),  -- Kang Tian stable -> Xu
 (70190,312,3,-32029.68359,-32079.68359,34219.22656,34169.22656,1663.52527,4.78220,1661,100,0,0,0,0),  -- Zhun Ping stable -> Bi Sha
 (70190,305,1,-9763.23438,-9813.23438,-29904.41211,-29954.41211,1538.67188,4.04916,1632,100,0,0,0,0),  -- Zhun Ping stable -> Yan An
 (70206,307,2,21981.93945,21931.93945,23976.91406,23926.91406,1536.45923,3.52557,1616,100,0,0,0,0),  -- Quan Shui stable -> Hu
 (70206,44,52,34949.00000,34899.00000,16865.00000,16815.00000,133.00000,0.00000,1684,100,0,0,20,40),  -- Quan Shui stable -> Le Yang
 (70206,306,1,-14092.31738,-14142.31738,27213.52344,27163.52344,3013.29761,1.36136,1633,100,0,0,0,0),  -- Quan Shui stable -> Xin Yi
 (70202,44,43,-14378.00000,-14428.00000,27542.00000,27492.00000,-858.00000,0.00000,1635,100,0,0,20,40),  -- An De stable -> An Shan
 (70202,308,2,2149.61841,2099.61841,14213.91504,14163.91504,1836.42737,5.82940,1614,100,0,0,0,0),  -- An De stable -> Kang Tian
 (70202,304,1,28867.22266,28817.22266,917.20197,867.20197,1536.66150,3.97935,1631,100,0,0,0,0),  -- An De stable -> Xu
 (70198,54,71,3694.00000,3644.00000,-1806.00000,-1856.00000,2300.00000,0.00000,1689,100,0,0,60,90),  -- Bi Sha stable -> Nan An
 (70198,305,1,-9763.23438,-9813.23438,-29904.41211,-29954.41211,1538.67188,4.04916,1632,100,0,0,0,0),  -- Bi Sha stable -> Yan An
 (70198,309,2,-23489.76172,-23539.76172,-17895.86328,-17945.86328,1978.04822,0.24435,1615,100,0,0,0,0);  -- Bi Sha stable -> Zhun Ping
SELECT Label,MapID,ToSceneID,LocString FROM zoneconnect WHERE Label IN (70186,70190,70194,70198,70202,70206) ORDER BY Label,Indx;
