-- 09 Legendary power mods: OFF. Puts the five powers back exactly as the original game had them.
-- The new effect rows 9101-9108 are left in place (unused) so effects still active on a character never point at nothing.
-- Restart afterwards:  docker-compose restart fwo-server   and run power_mods_client.bat on each client to restore tooltips.
USE fwworlddevdb;
UPDATE powers SET EffectID4=0, Affecting4=0, EFFID4=0, Duration4=0 WHERE PowerID=1221 AND EffectID4=9101;
UPDATE powers SET EffectID3=1040, Affecting3=5, EFFID3=0, Duration3=12 WHERE PowerID=1130 AND EffectID3=9102;
UPDATE powers SET EffectID4=0, Affecting4=0, EFFID4=0, Duration4=0 WHERE PowerID=1220 AND EffectID4=9103;
UPDATE powers SET EffectID4=0, Affecting4=0, EFFID4=0, Duration4=0 WHERE PowerID=1223 AND EffectID4=9104;
UPDATE powers SET EffectID2=0, Affecting2=0, EFFID2=0, Duration2=0 WHERE PowerID=1148 AND EffectID2=9105;
UPDATE powers SET EffectID3=0, Affecting3=0, EFFID3=0, Duration3=0 WHERE PowerID=1148 AND EffectID3=9106;
UPDATE powers SET EffectID4=0, Affecting4=0, EFFID4=0, Duration4=0 WHERE PowerID=1148 AND EffectID4=9107;
UPDATE powers SET EffectID5=0, Affecting5=0, EFFID5=0, Duration5=0 WHERE PowerID=1148 AND EffectID5=9108;
SELECT PowerID, EffectID1,EffectID2,EffectID3,EffectID4,EffectID5 FROM powers WHERE PowerID IN (1130,1148,1220,1221,1223);
