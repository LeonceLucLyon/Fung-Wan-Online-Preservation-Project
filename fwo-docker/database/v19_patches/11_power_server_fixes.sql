-- 11: v19 power fixes on the server (no nerfs).
-- Whirlwind of Rods (1127): the client says +10 Physical Resistance, the server gave +5.
--   Its effect 1025 is shared with powers 603, 1025 and 1030, so it is NOT edited. Instead a copy
--   (EffectID 8029, unused anywhere, not in any script) gets +10, and only Whirlwind of Rods points at it.
-- Everything else in the power audit already matched or the server was stronger (tooltips fixed client-side).
-- Safe to run twice. Undo: 11_power_server_fixes_UNDO.sql. Restart fwo-server afterwards.
USE `fwworlddevdb`;
DROP TABLE IF EXISTS fwo_eff11;
CREATE TEMPORARY TABLE fwo_eff11 SELECT * FROM `effects` WHERE EffectID=1025;
UPDATE fwo_eff11 SET EffectID=8029, PhysicalResistPlus=10;
DELETE FROM `effects` WHERE EffectID=8029;
INSERT INTO `effects` SELECT * FROM fwo_eff11;
DROP TABLE fwo_eff11;
UPDATE `powers` SET EffectID1=8029 WHERE PowerID=1127 AND EffectID1=1025;
SELECT PowerID, EffectID1, Duration1 FROM `powers` WHERE PowerID=1127;
SELECT EffectID, PhysicalResistPlus FROM `effects` WHERE EffectID IN (1025,8029);
