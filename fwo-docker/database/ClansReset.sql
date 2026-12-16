/* Reset Server for Clans */



/* Flush guildlist/clanlist/intdata 0-9 */
UPDATE `fwworlddevdb`.`guildlist_0` SET `CharID`=0 WHERE `CharID`>1;  -- added in v19: the original skipped guildlist_0 (left 73 ghost members)
UPDATE `fwworlddevdb`.`guildlist_1` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_2` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_3` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_4` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_5` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_6` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_7` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_8` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`guildlist_9` SET `CharID`=0 WHERE `CharID`>1;

UPDATE `fwworlddevdb`.`guildlist_0` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_1` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_2` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_3` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_4` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_5` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_6` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_7` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_8` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`guildlist_9` SET `Job`=0 WHERE `Job`>0;

UPDATE `fwworlddevdb`.`guildlist_0` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_1` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_2` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_3` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_4` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_5` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_6` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_7` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_8` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`guildlist_9` SET `Status`=0 WHERE `Status`>0;



UPDATE `fwworlddevdb`.`clanlist_1` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_2` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_3` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_4` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_5` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_6` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_7` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_8` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_9` SET `CharID`=0 WHERE `CharID`>1;
UPDATE `fwworlddevdb`.`clanlist_all` SET `CharID`=0 WHERE `CharID`>1;

UPDATE `fwworlddevdb`.`clanlist_0` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_1` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_2` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_3` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_4` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_5` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_6` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_7` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_8` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_9` SET `Job`=0 WHERE `Job`>0;
UPDATE `fwworlddevdb`.`clanlist_all` SET `Job`=0 WHERE `Job`>0;

UPDATE `fwworlddevdb`.`clanlist_0` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_1` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_2` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_3` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_4` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_5` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_6` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_7` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_8` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_9` SET `ClanID`=0 WHERE `ClanID`>0;
UPDATE `fwworlddevdb`.`clanlist_all` SET `ClanID`=0 WHERE `ClanID`>0;

UPDATE `fwworlddevdb`.`clanlist_0` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_1` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_2` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_3` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_4` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_5` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_6` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_7` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_8` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_9` SET `Status`=0 WHERE `Status`>0;
UPDATE `fwworlddevdb`.`clanlist_all` SET `Status`=0 WHERE `Status`>0;



/* Update Clan SNPC to alive  ssc1 koh2 mxc3 swc4 smc5 */
UPDATE `fwworlddevdb`.`npcattribdyn` SET `IsDead`='0' WHERE  `AttribID`=384;  
UPDATE `fwworlddevdb`.`npcattribdyn` SET `IsDead`='0' WHERE  `AttribID`=395; 
UPDATE `fwworlddevdb`.`npcattribdyn` SET `IsDead`='0' WHERE  `AttribID`=382; 
UPDATE `fwworlddevdb`.`npcattribdyn` SET `IsDead`='0' WHERE  `AttribID`=387;
UPDATE `fwworlddevdb`.`npcattribdyn` SET `IsDead`='0' WHERE  `AttribID`=400; 

/* Update Clan NPC Leader */
UPDATE `fwworlddevdb`.`clan` SET `Type`='384' WHERE  `ClanID`=1;
UPDATE `fwworlddevdb`.`clan` SET `Type`='395' WHERE  `ClanID`=2;
UPDATE `fwworlddevdb`.`clan` SET `Type`='382' WHERE  `ClanID`=3;
UPDATE `fwworlddevdb`.`clan` SET `Type`='387' WHERE  `ClanID`=4;
UPDATE `fwworlddevdb`.`clan` SET `Type`='400' WHERE  `ClanID`=5;

/* Update Prestiege */
UPDATE `fwworlddevdb`.`clan` SET `Prestige`='2000' WHERE  `ClanID`=1;
UPDATE `fwworlddevdb`.`clan` SET `Prestige`='2000' WHERE  `ClanID`=2;
UPDATE `fwworlddevdb`.`clan` SET `Prestige`='2000' WHERE  `ClanID`=3;
UPDATE `fwworlddevdb`.`clan` SET `Prestige`='2000' WHERE  `ClanID`=4;
UPDATE `fwworlddevdb`.`clan` SET `Prestige`='2000' WHERE  `ClanID`=5;

/* Update Gold */
UPDATE `fwworlddevdb`.`clan` SET `Gold`='0' WHERE  `ClanID`=1;
UPDATE `fwworlddevdb`.`clan` SET `Gold`='0' WHERE  `ClanID`=2;
UPDATE `fwworlddevdb`.`clan` SET `Gold`='0' WHERE  `ClanID`=4;
UPDATE `fwworlddevdb`.`clan` SET `Gold`='0' WHERE  `ClanID`=3;
UPDATE `fwworlddevdb`.`clan` SET `Gold`='0' WHERE  `ClanID`=5;

/* Update Relics */
UPDATE `fwworlddevdb`.`clan` SET `Relic1`='1376257' WHERE  `ClanID`=1;
UPDATE `fwworlddevdb`.`clan` SET `Relic1`='1376258' WHERE  `ClanID`=2;
UPDATE `fwworlddevdb`.`clan` SET `Relic1`='1376259' WHERE  `ClanID`=4;
UPDATE `fwworlddevdb`.`clan` SET `Relic1`='1376260' WHERE  `ClanID`=3;
UPDATE `fwworlddevdb`.`clan` SET `Relic1`='1376261' WHERE  `ClanID`=5;

/* Update Towns */

