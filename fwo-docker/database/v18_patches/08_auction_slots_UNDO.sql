-- Removes the EMPTY auction slots added by 08. Slots holding an item are left alone.
-- Run with nobody online, then:  docker-compose restart fwo-server
USE fwworlddevdb;
DELETE FROM auctionitems    WHERE SetID IN (1,2,3,4,5,6,10,11,12,13,14,15,16,18,20,24,25) AND ItemID=0 AND OwnerID=0 AND BidderID=0;
DELETE FROM oldauctionitems WHERE SetID IN (1,2,3,4,5,6,10,11,12,13,14,15,16,18,20,24,25) AND ItemID=0 AND OwnerID=0;
SELECT COUNT(*) AS live_slots_left FROM auctionitems;
SELECT COUNT(*) AS collection_slots_left FROM oldauctionitems;
