-- FWO v18 patch: level cap 254
-- The engine enforces the LOWEST Caps row, so both rows are set.
-- v17 ships with 165/200. 255 is the engine's 0xFF sentinel (breaks zone loading),
-- so 254 is the highest safe cap. Needs leveladv rows to 255 (patch 01).
-- Server owners can still change it with ServerConfiguration.bat option 9.
USE fwworlddevdb;
UPDATE Caps SET Level=254;
