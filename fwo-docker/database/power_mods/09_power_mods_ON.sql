-- 09 Legendary power mods: ON (server side). Restart afterwards:  docker-compose restart fwo-server
-- Players also need the client tooltip patch: client tool power_mods_client.bat (in tools).
-- Turn off with 09_power_mods_OFF.sql. Safe to run more than once.
--   Core of Fire: -10 Fire Resistance, target, 18s
--   Great Rod Blow: -5 -> -10 Poison Resistance, area, 12s
--   Rumble of Thunder: -10 Lightning Resistance, target, 18s
--   The Preying Falcon: -15 Lightning Resistance, arc, 18s (tooltip will NOT show it)
--   Cloud Spread Palm: -5 Cold Resistance, arc, 12s
--   Cloud Spread Palm: -5 Fire Resistance, arc, 12s
--   Cloud Spread Palm: -5 Physical Resistance, arc, 12s
--   Cloud Spread Palm: -15% Defence Rating, arc, 12s
-- WARNING: The Preying Falcon's new penalty works on the server, but its tooltip in game does not show it
--          (its client record has no free line). Every other change shows in the tooltip.
USE fwworlddevdb;
-- New effect rows 9101-9108, each a copy of Great Rod Blow's existing penalty effect 1040 with exactly ONE penalty set
-- (all six penalty values are set every time - the first version let earlier values leak into later rows, fixed 2026-12-14).
DELETE FROM effects WHERE EffectID BETWEEN 9101 AND 9108;
CREATE TEMPORARY TABLE fwo_eff SELECT * FROM effects WHERE EffectID=1040;
UPDATE fwo_eff SET EffectID=9101, FireResistPlus=-10, ColdResistPlus=0, LightningResistPlus=0, PoisonResistPlus=0, PhysicalResistPlus=0, DefensePerc=0, Icon=67108864; INSERT INTO effects SELECT * FROM fwo_eff;
UPDATE fwo_eff SET EffectID=9102, FireResistPlus=0, ColdResistPlus=0, LightningResistPlus=0, PoisonResistPlus=-10, PhysicalResistPlus=0, DefensePerc=0, Icon=268435456; INSERT INTO effects SELECT * FROM fwo_eff;
UPDATE fwo_eff SET EffectID=9103, FireResistPlus=0, ColdResistPlus=0, LightningResistPlus=-10, PoisonResistPlus=0, PhysicalResistPlus=0, DefensePerc=0, Icon=536870912; INSERT INTO effects SELECT * FROM fwo_eff;
UPDATE fwo_eff SET EffectID=9104, FireResistPlus=0, ColdResistPlus=0, LightningResistPlus=-15, PoisonResistPlus=0, PhysicalResistPlus=0, DefensePerc=0, Icon=536870912; INSERT INTO effects SELECT * FROM fwo_eff;
UPDATE fwo_eff SET EffectID=9105, FireResistPlus=0, ColdResistPlus=-5, LightningResistPlus=0, PoisonResistPlus=0, PhysicalResistPlus=0, DefensePerc=0, Icon=134217728; INSERT INTO effects SELECT * FROM fwo_eff;
UPDATE fwo_eff SET EffectID=9106, FireResistPlus=-5, ColdResistPlus=0, LightningResistPlus=0, PoisonResistPlus=0, PhysicalResistPlus=0, DefensePerc=0, Icon=67108864; INSERT INTO effects SELECT * FROM fwo_eff;
UPDATE fwo_eff SET EffectID=9107, FireResistPlus=0, ColdResistPlus=0, LightningResistPlus=0, PoisonResistPlus=0, PhysicalResistPlus=-5, DefensePerc=0, Icon=1073741824; INSERT INTO effects SELECT * FROM fwo_eff;
UPDATE fwo_eff SET EffectID=9108, FireResistPlus=0, ColdResistPlus=0, LightningResistPlus=0, PoisonResistPlus=0, PhysicalResistPlus=0, DefensePerc=-15, Icon=16777216; INSERT INTO effects SELECT * FROM fwo_eff;
DROP TEMPORARY TABLE fwo_eff;
-- Point the powers at them (each change only happens if the slot still holds its original value).
UPDATE powers SET EffectID4=9101, Affecting4=1, EFFID4=0, Duration4=18 WHERE PowerID=1221 AND EffectID4=0;
UPDATE powers SET EffectID3=9102, Affecting3=5, EFFID3=0, Duration3=12 WHERE PowerID=1130 AND EffectID3=1040;
UPDATE powers SET EffectID4=9103, Affecting4=1, EFFID4=0, Duration4=18 WHERE PowerID=1220 AND EffectID4=0;
UPDATE powers SET EffectID4=9104, Affecting4=3, EFFID4=0, Duration4=18 WHERE PowerID=1223 AND EffectID4=0;
UPDATE powers SET EffectID2=9105, Affecting2=2, EFFID2=0, Duration2=12 WHERE PowerID=1148 AND EffectID2=0;
UPDATE powers SET EffectID3=9106, Affecting3=2, EFFID3=0, Duration3=12 WHERE PowerID=1148 AND EffectID3=0;
UPDATE powers SET EffectID4=9107, Affecting4=2, EFFID4=0, Duration4=12 WHERE PowerID=1148 AND EffectID4=0;
UPDATE powers SET EffectID5=9108, Affecting5=2, EFFID5=0, Duration5=12 WHERE PowerID=1148 AND EffectID5=0;
SELECT PowerID, EffectID1,EffectID2,EffectID3,EffectID4,EffectID5 FROM powers WHERE PowerID IN (1130,1148,1220,1221,1223);
SELECT EffectID, FireResistPlus AS fire, ColdResistPlus AS cold, LightningResistPlus AS lightning, PoisonResistPlus AS poison, PhysicalResistPlus AS physical, DefensePerc AS def_pct, Icon FROM effects WHERE EffectID BETWEEN 9101 AND 9108;
