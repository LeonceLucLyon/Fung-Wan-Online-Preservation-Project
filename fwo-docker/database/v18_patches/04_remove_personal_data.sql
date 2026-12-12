-- FWO v18 patch: remove 2014-15 personal data (Claude for James, 2026-12-12)
-- Empties history logs that nothing in the game reads back (the servers only
-- append to them) and clears the old web-panel login. Characters, accounts,
-- items and the world are not touched. Also empty server-files\wctrlr\deletechar.log.
DELETE FROM gmadm.wc_login_log;   -- 2014-15 logins: usernames, character IDs, client IPs
DELETE FROM gmadm.act_log;        -- 2014-15 GM web-panel actions with IPs
DELETE FROM fwcharlog.logInfo;    -- 2014-15 trade/kill/quest event history
UPDATE gmadm.admin SET name='admin', email='', password='fwopass';
UPDATE gmadm.gm_server SET ip='127.0.0.1';
