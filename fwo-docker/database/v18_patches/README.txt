FWO v18 database patches
========================
A fresh v18 install (install.bat) already contains all of these; they are kept as the
record of what v18 changed and to upgrade an existing v17 server.

To upgrade a v17 server: start it, log out of the game, run apply_v18_patches.bat from this folder.

01_leveladv_xp_curve.sql   original 2004 XP curve (fixes the shifted, damaged 2015 rows 186-210),
                           extended to level 254 (adds rows 222-255 on v17)
02_phoenix_creek_off.sql   Phoenix Creek Besiege off, town HQ guards on
03_level_cap_254.sql       level cap 254 (v17 shipped capped at 165); needs patch 01 first
04_remove_personal_data.sql  empties 2014-15 login/GM/event logs, clears the old web-panel login
leveladv_2004_designer_table.json  source for 01: FWO Game Data (Alf collection),
                           Level Advancement sheet, 22 Oct 2004
