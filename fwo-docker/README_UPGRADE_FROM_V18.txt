FWOPP - upgrading an existing v18 server to v19 (keeps your characters)
======================================================================

A fresh v19 install (install.bat) already has everything below - this is only for a v18 server
you want to keep. Server running, everyone logged out. Run every .bat from C:\fwo-docker.

1. database\v18_patches\apply_tonight.bat         stable routes (old starter villages, Start2, Start3)
                                                  + auction house slots. Restarts the server.
2. database\power_mods\power_mods_server.bat -> 1 the 5 legendary power mods (2 = original game)
3. database\v19_patches\apply_power_server_fixes.bat   Whirlwind of Rods +10 Physical Resistance
4. database\v19_patches\apply_clan_fix.bat -> 1   clan system fix (patch 13). Stops/starts the server.
     Check: ghost_slots_left 0, header 113 FIXED, scripts 57370/75024/75129 original 2015.
5. ServerConfiguration.bat                        new QOL options 10-13 (sets itself up on first open)
6. Game client: game_client\README_game_client.txt

Every patch has an _UNDO.sql (or an OFF / undo choice in its .bat).
