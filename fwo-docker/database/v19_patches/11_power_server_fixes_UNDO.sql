-- UNDO 11: Whirlwind of Rods back to the shared effect 1025 (+5). Effect 8029 is left in place on purpose
-- (a character may have it active); nothing else uses it. Restart fwo-server afterwards.
USE `fwworlddevdb`;
UPDATE `powers` SET EffectID1=1025 WHERE PowerID=1127 AND EffectID1=8029;
SELECT PowerID, EffectID1 FROM `powers` WHERE PowerID=1127;
