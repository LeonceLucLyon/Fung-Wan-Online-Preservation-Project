"""
FWO Jade Hall - GM tool for the offline preservation server (v0.5.4, 2026-12-14)
(formerly the FWO Item Mall; the Forge tool fwo_admin.py is merged in)

Run with:  py fwo_jade_hall.py        (Windows; needs Flask:  py -m pip install flask)
Open:      http://localhost:5001  (the old Forge tool used port 5000)

WHAT IT DOES
  Search every named item in the game, add it to a cart, and deliver it into
  empty bag slots (SlotNum 86-133) of a character's inventory. All prices 0.

RULES IT FOLLOWS (learned the hard way, see the project handoffs)
  * The character must be logged OUT. The zone server keeps characters in
    memory and would overwrite the change. A row in `authenticated` for the
    character counts as online, and delivery is refused.
  * It only fills empty rows (ItemID=0) with UPDATE. It never INSERTs or
    DELETEs inventory rows (deleting rows locks slots).
  * Instance fields copy what the game itself does for a fresh item:
    Quantity 1, Identified 1, Durability 100, Level 1, XP 0,
    Hardness = item.Hardness, Field1-5 = item.Field4-8 where those hold
    component item IDs (value > 65535), else 0.
  * /legendaries lists who holds every tracked legendary (player, deleted
    "ghost" character, NPC, or unassigned). Only items in `uniqueitem` are
    one-of-a-kind; any other item can be handed out any number of times.
  * Legendary items (rows in `uniqueitem`) are handed over by moving
    ownership: uniqueitem.CharID -> the character, DecayCounter -> full
    (item.DecayValue). They decay and recharge exactly like a legendary
    won in game. A legendary held by an existing player is refused; one held by a
    deleted ("ghost") character is taken over.
    Taking a legendary from its NPC may make its quest unavailable until
    the item decays back.

POWERS (v0.3)
  /powers/<CharID> lists every power with its stance and required stance rank,
  marks quest-reward powers, and learns a power (or changes its rank) by
  filling an empty row of powerlist_<CharID % 10>. Free, no power points used.

CHARACTER EDITOR (v0.4)
  /editor/<CharID> shows and edits base stats (1-255), unspent points,
  gold, every stance, skill and known power rank (1-255; 1-100 is normal,
  101-255 is highlighted and asks to confirm), and can learn a missing
  stance. Each change is one UPDATE guarded by the old value, read back,
  and logged with its undo SQL.

FORGE (v0.5, from fwo_admin.py)
  /forge/<CharID>: pick a weapon the character holds and any 5 components
  from the catalogue (group 15 forge components, or any item); writes the
  component ItemIDs into Field1-Field5 of the weapon's row, nothing used up.
  The old action-tray method (weapon in tray slot 1, parts in 2-6, parts
  used up) is still there. Both refuse logged-in characters, read back,
  and log undo SQL. Component rows are emptied with UPDATE, never DELETE.

DEBUG
  /debug lists every SQL statement this tool ran, its result, a read-back of
  every changed row, and the SQL to undo each delivery. "Copy report" gives
  a text block to paste to Claude. Everything is also appended to
  fwo_jade_hall_debug.log next to this file.
"""

import datetime
import json
import os
import platform
import subprocess
import sys

from flask import Flask, render_template_string, request, redirect, url_for, jsonify
from urllib.parse import quote

app = Flask(__name__)

DB_PASSWORD = "ejair0xx"
CONTAINER = "fwo-db"
BAG_FIRST, BAG_LAST = 86, 133          # tINVENTORY in header 1
PLAYER_CHARID_MIN = 1073741824         # CharIDs at or above this are players
LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fwo_jade_hall_debug.log")

DEBUG_EVENTS = []                      # in-memory copy of the log for /debug
ITEMS = None                           # item catalogue, loaded once


# ---------------------------------------------------------------------------
# Database access (same method as fwo_admin.py: docker exec into fwo-db)
# ---------------------------------------------------------------------------

def log_event(kind, text):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {"time": stamp, "kind": kind, "text": text}
    DEBUG_EVENTS.append(entry)
    if len(DEBUG_EVENTS) > 2000:
        del DEBUG_EVENTS[:500]
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] {kind}: {text}\n")
    except OSError:
        pass


def run_sql(sql, db="fwworlddevdb", quiet=False):
    """Run SQL via docker exec. Returns raw stdout (mysql -B, tab separated)."""
    cmd = ["docker", "exec", CONTAINER, "mysql", "-u", "root",
           f"-p{DB_PASSWORD}", "-B", "-e", sql, db]
    result = subprocess.run(cmd, capture_output=True, text=True)
    err = "\n".join(l for l in result.stderr.splitlines() if "Using a password" not in l)
    if not quiet:
        short = sql if len(sql) < 400 else sql[:400] + " ..."
        log_event("SQL", f"{short}  -> rc={result.returncode}" + (f" ERR={err}" if err else ""))
    if result.returncode != 0:
        raise RuntimeError(f"SQL error: {err}")
    return result.stdout


def parse_tsv(output):
    lines = output.strip("\n").split("\n")
    if len(lines) < 2 or not lines[0]:
        return []
    headers = lines[0].split("\t")
    return [dict(zip(headers, line.split("\t"))) for line in lines[1:]]


def decode_utf16_hex(hex_str):
    try:
        return bytes.fromhex(hex_str).decode("utf-16-le").split("\x00")[0].strip()
    except Exception:
        return ""


def is_player(charid):
    return int(charid) >= PLAYER_CHARID_MIN


# ---------------------------------------------------------------------------
# Item catalogue
# ---------------------------------------------------------------------------

def load_items():
    """Names come from gmadm.string (type 'item', UTF-16LE), stats from item."""
    global ITEMS
    names = {}
    for r in parse_tsv(run_sql(
            "SELECT id, HEX(value) AS v FROM string WHERE type='item'",
            db="gmadm", quiet=True)):
        name = decode_utf16_hex(r["v"])
        if name:
            names[int(r["id"])] = name
    uniques = {}
    for r in parse_tsv(run_sql(
            "SELECT ItemID, CharID, revertToID, DecayCounter FROM uniqueitem", quiet=True)):
        uniques[int(r["ItemID"])] = r
    existing = {r["CharID"] for r in parse_tsv(run_sql("SELECT CharID FROM pcharacter", quiet=True))}
    items = []
    for r in parse_tsv(run_sql(
            "SELECT ItemID, Hardness, DecayValue, DecayRate, PopLimit, "
            "Field4, Field5, Field6, Field7, Field8 FROM item", quiet=True)):
        iid = int(r["ItemID"])
        if iid not in names:
            continue
        u = uniques.get(iid)
        items.append({
            "id": iid,
            "name": names[iid],
            "group": iid >> 16,
            "legendary": u is not None,
            # a player holder that no longer exists (ghost) counts as free
            "holder": (int(u["CharID"]) if u and (not is_player(u["CharID"]) or u["CharID"] in existing)
                       else (0 if u else None)),
        })
    items.sort(key=lambda x: x["name"].lower())
    ITEMS = items
    log_event("INFO", f"catalogue loaded: {len(items)} named items, {len(uniques)} legendary rows")
    return items


# ---------------------------------------------------------------------------
# Item stats (read-only): what the SERVER applies for an item, in plain words
# ---------------------------------------------------------------------------
EFFECTS = None                          # EffectID -> {lowercased column: int}, loaded once
EQUIP_FIELDS = {1: 5, 2: 5, 3: 5, 4: 5, 10: 5, 18: 4, 20: 5, 104: 5}   # type -> Field1..N are effects
LOOK_FIELDS = {2: (9, 10, 11, 12), 3: (9, 10, 11, 12), 20: (9, 10, 11, 12), 4: (11, 12), 18: (11, 12)}
CONSUMABLE_GROUP = 6
ELEM = [("physical", "Physical"), ("unarmed", "Unarmed"), ("fire", "Fire"), ("cold", "Cold"),
        ("poison", "Poison"), ("lightning", "Lightning"), ("direct", "Force"), ("chi", "Chi")]
STATUS = [("stun", "Stun"), ("slow", "Slow"), ("entangle", "Entangle"), ("blind", "Blind"),
          ("confusion", "Confusion"), ("bezerk", "Berserk"), ("knockdown", "Knockdown")]
IMMUNITY_BITS = [(1, "Slow"), (2, "Stun"), (8, "Physical damage"), (32, "Poison damage"),
                 (128, "Fire damage"), (256, "Entangle"), (512, "Blind"), (1024, "Confusion"), (2048, "Berserk")]
SIMPLE = [("attackplus", "Attack Rating {:+d}"), ("attackperc", "Attack Rating {:+d}%"),
          ("defenseplus", "Defense Rating {:+d}"), ("defenseperc", "Defense Rating {:+d}%"),
          ("maxhitpointsplus", "Max HP {:+d}"), ("maxhitpointsperc", "Max HP {:+d}%"),
          ("maxchiplus", "Max Chi {:+d}"), ("maxchiperc", "Max Chi {:+d}%"),
          ("hitpointsregenplus", "HP regeneration {:+d}"), ("chipointsregenplus", "Chi regeneration {:+d}"),
          ("hitpointplus", "Heals {} HP"), ("hitpointperc", "Heals {}% of max HP"),
          ("chiplus", "Restores {} Chi"), ("chiperc", "Restores {}% of max Chi"),
          ("consthpplus", "Heals {} HP over time"), ("constchiplus", "Restores {} Chi over time"),
          ("strengthplus", "Strength {:+d}"), ("constitutionplus", "Constitution {:+d}"),
          ("agilityplus", "Agility {:+d}"), ("mindplus", "Mind {:+d}"), ("perceptionplus", "Perception {:+d}"),
          ("blockchangeplus", "Block chance {:+d}"), ("weightplus", "Carry weight {:+d}"),
          ("weightperc", "Carry weight {:+d}%"), ("weaponspeed", "Weapon speed {:+d}"),
          ("criticalchance", "Critical chance {:+d}"), ("criticalhit", "Critical damage {:+d}"),
          ("powerrankplusone", "Power rank {:+d}"), ("hardendefense", "Harden Defense"),
          ("penetrate", "Penetrate"), ("strength", "Strength (status) {}"), ("weakness", "Weakness {}")]


def load_effects():
    global EFFECTS
    eff = {}
    for r in parse_tsv(run_sql("SELECT * FROM effects", quiet=True)):
        row = {}
        for k, v in r.items():
            try:
                row[k.lower()] = int(v)
            except (TypeError, ValueError):
                row[k.lower()] = 0
        eff[row.get("effectid", 0)] = row
    EFFECTS = eff
    log_event("INFO", f"effects loaded: {len(eff)}")
    return eff


def effect_lines(eid):
    """Plain-language lines for one effects row, or a note if the number is not an effect."""
    e = (EFFECTS if EFFECTS is not None else load_effects()).get(int(eid))
    if e is None:
        return [f"(effect {eid} does not exist)"]
    out = []
    for key, label in ELEM:
        lo, hi = e.get(f"min{key}dmgplus", 0), e.get(f"max{key}dmgplus", 0)
        if lo or hi:
            out.append(f"{label} damage +{lo}~{hi}")
    for key, label in ELEM:
        lo, hi = e.get(f"mininst{key}dmg", 0), e.get(f"maxinst{key}dmg", 0)
        if lo or hi:
            out.append(f"Inflicts {lo}~{hi} {label} damage")
    for key, label in ELEM:
        v = e.get(f"const{key}dmg", 0)
        if v:
            out.append(f"{v} {label} damage over time")
    for key, label in (("physical", "Physical"), ("fire", "Fire"), ("cold", "Cold"),
                       ("poison", "Poison"), ("lightning", "Lightning")):
        v = e.get(f"{key}resistplus", 0)
        if v:
            out.append(f"{label} resistance {v:+d}")
    for key, fmt in SIMPLE:
        v = e.get(key, 0)
        if v:
            out.append(fmt.format(v) if "{" in fmt else fmt)
    d, c = e.get("thorndrain", 0), e.get("thornchi", 0)
    if d > 0: out.append(f"Reflects {d}% of damage")
    if d < 0: out.append(f"Drains {-d}% of damage to HP")
    if c > 0: out.append(f"Reflects {c}% of damage to Chi")
    if c < 0: out.append(f"Drains {-c}% of damage to Chi")
    for key, label in STATUS:
        v = e.get(key, 0)
        if v == 255: out.append(f"Removes {label}")
        elif v: out.append(f"{label}")
    for col, word in (("immunityid", "Immune to"), ("removeimmunityid", "Removes immunity to")):
        bits = e.get(col, 0)
        if bits:
            names = [n for b, n in IMMUNITY_BITS if bits & b]
            rest = bits & ~sum(b for b, _ in IMMUNITY_BITS)
            out.append(f"{word} " + ", ".join(names + ([f"bits {rest}"] if rest else [])))
    return out or [f"(effect {eid} has no stat values)"]


def item_stats(item_id, names=None):
    """Read-only description of an item from the item + effects tables."""
    names = names or {}
    iid = int(item_id)
    rows = parse_tsv(run_sql(f"SELECT * FROM item WHERE ItemID={iid}", quiet=True))
    if not rows:
        return {"id": iid, "sections": [["Not on the server", ["This item has no row in the item table."]]]}
    it = {k: int(v) if v.lstrip("-").isdigit() else 0 for k, v in rows[0].items()}
    f = lambda n: it.get(f"Field{n}", 0)
    t = iid >> 16
    sections = []
    basics = [f"Level {it.get('LevelGroup', 0)}", f"Weight {it.get('Weight', 0)}",
              f"Shop price {it.get('BuyPrice', 0)}", f"Durability (hardness) {it.get('Hardness', 0)}"]
    if it.get("DecayRate"):
        basics.append(f"Decays: value {it['DecayValue']}, rate {it.get('DecayRate', 0)}")
    if it.get("NoTransFlag"):
        basics.append("Cannot be traded")
    sections.append(["Basics", basics])
    if t in WEAPON_GROUPS:
        sections.append(["Weapon", [f"Base damage {f(9)}~{f(10)}",
                                    f"Needs Strength {f(1)}, Agility {f(2)}, Perception {f(3)}"]])
        for n in range(4, 9):
            cid = f(n)
            if not cid:
                continue
            crow = parse_tsv(run_sql(f"SELECT Field4, Field5, Field7 FROM item WHERE ItemID={int(cid)}", quiet=True))
            title = f"Built-in: {names.get(cid, 'component')} ({cid})"
            if not crow:
                sections.append([title, ["(component has no item row)"]]); continue
            c4, c5, c7 = (int(crow[0][k] or 0) for k in ("Field4", "Field5", "Field7"))
            when = f"on hit, lasts {c7}s" if c5 == 1 else "always on"
            sections.append([f"{title} - {when}", effect_lines(c4) if c4 else ["(no effect)"]])
    elif t == COMPONENT_GROUP:
        when = f"on hit, lasts {f(7)}s" if f(5) == 1 else "always on"
        sections.append([f"Component (level {f(1)}) - {when}", effect_lines(f(4)) if f(4) else ["(no effect)"]])
    elif t == CONSUMABLE_GROUP:
        for n in range(2, 7):
            if f(n):
                dur = f(n + 5)
                sections.append([f"Effect {f(n)}" + ("" if dur in (0, 9999) else f" - lasts {dur}s"),
                                 effect_lines(f(n))])
    elif t in EQUIP_FIELDS:
        lines = []
        for n in range(1, EQUIP_FIELDS[t] + 1):
            if f(n):
                lines += effect_lines(f(n))
        sections.append(["While equipped", lines or ["(no stats)"]])
        if t in LOOK_FIELDS:
            sections.append(["Look (model numbers)", [", ".join(str(f(n)) for n in LOOK_FIELDS[t])]])
    else:
        raw = [f"Field{n} = {f(n)}" for n in range(1, 13) if f(n)]
        sections.append(["Raw fields (this item type has no stat layout)", raw or ["(all zero)"]])
    if it.get("SetID"):
        sl = []
        for n in range(1, 7):
            e = it.get(f"SetEffID{n}", 0)
            if e:
                sl += effect_lines(e)
        sections.append([f"Set {it['SetID']} bonus (full set of {it.get('SetCount', 0)} pieces)",
                         sl or ["(no set effects)"]])
    return {"id": iid, "sections": sections}


def item_row(item_id):
    rows = parse_tsv(run_sql(
        f"SELECT ItemID, Hardness, DecayValue, DecayRate, Field4, Field5, Field6, Field7, Field8 "
        f"FROM item WHERE ItemID={int(item_id)}"))
    return rows[0] if rows else None


def instance_fields(it):
    """Field1-5 of a fresh inventory row = item.Field4-8 when they are item IDs."""
    out = []
    for k in ("Field4", "Field5", "Field6", "Field7", "Field8"):
        v = int(it[k])
        out.append(v if v > 65535 else 0)
    return out


# ---------------------------------------------------------------------------
# Characters
# ---------------------------------------------------------------------------

def list_chars():
    chars = parse_tsv(run_sql(
        "SELECT CharID, Username, HEX(CharacterName) AS NameHex FROM pcharacter ORDER BY Username, CharID",
        quiet=True))
    online = {r["CharID"] for r in parse_tsv(run_sql(
        "SELECT CharID FROM authenticated WHERE CharID<>0", quiet=True))}
    for c in chars:
        c["Name"] = decode_utf16_hex(c["NameHex"]) or f"CharID {c['CharID']}"
        c["online"] = c["CharID"] in online
    return chars


def char_online(charid):
    return bool(parse_tsv(run_sql(
        f"SELECT CharID FROM authenticated WHERE CharID={int(charid)}")))


def char_exists(charid):
    return bool(parse_tsv(run_sql(
        f"SELECT CharID FROM pcharacter WHERE CharID={int(charid)}")))


def legendary_scan():
    """Every uniqueitem row with its holder classified: npc / pool / player / ghost."""
    chars = {c["CharID"]: c for c in list_chars()}
    names = {i["id"]: i["name"] for i in (ITEMS if ITEMS is not None else load_items())}
    out = []
    for r in parse_tsv(run_sql(
            "SELECT ItemID, CharID, revertToID, NPCFlag, DecayCounter FROM uniqueitem ORDER BY ItemID",
            quiet=True)):
        holder = int(r["CharID"])
        if holder == 0:
            kind, who = "pool", "unassigned (CharID 0)"
        elif holder < PLAYER_CHARID_MIN:
            kind, who = "npc", f"NPC {holder}"
        elif str(holder) in chars:
            c = chars[str(holder)]
            kind, who = "player", f"{c['Name']} ({c['Username']})"
        else:
            kind, who = "ghost", f"deleted character {holder}"
        out.append({"id": int(r["ItemID"]), "name": names.get(int(r["ItemID"]), "(no name)"),
                    "kind": kind, "who": who, "holder": holder, "revert": r["revertToID"], "decay": r["DecayCounter"]})
    locs = legendary_locations([o["id"] for o in out])
    cnames = {cid: c["Name"] for cid, c in chars.items()}
    for o in out:
        places = locs.get(o["id"], [])
        o["where"] = "; ".join(place_label(p, cnames) for p in places)
        if o["kind"] in ("player", "ghost"):
            mine = [p for p in places if p["CharID"] == o["holder"]]
            o["status"] = "ok" if mine and len(places) == 1 else ("lost" if not places else "mismatch")
        else:
            o["status"] = "stray" if places else "ok"
        o["recall"] = o["status"] != "ok" or o["kind"] in ("player", "ghost")
    return out


INV_EMPTY = ("ItemID=0, Quantity=0, Identified=0, Durability=100, Hardness=0, Level=1, XP=0, "
             "Field1=0, Field2=0, Field3=0, Field4=0, Field5=0")


def legendary_locations(item_ids):
    """Where legendary items physically are: {ItemID: [{'table','Indx','CharID','SlotNum'}]}."""
    ids = ",".join(str(int(i)) for i in item_ids) or "0"
    found = {}
    for kind in ("charinv", "stash"):
        for n in range(10):
            t = f"{kind}_{n}"
            for r in parse_tsv(run_sql(f"SELECT Indx, CharID, ItemID, SlotNum FROM {t} WHERE ItemID IN ({ids})",
                                       quiet=True)):
                found.setdefault(int(r["ItemID"]), []).append(
                    {"table": t, "Indx": int(r["Indx"]), "CharID": int(r["CharID"]), "SlotNum": int(r["SlotNum"])})
    for t in ("auctionitems", "oldauctionitems"):
        for r in parse_tsv(run_sql(f"SELECT Indx, OwnerID, ItemID FROM {t} WHERE ItemID IN ({ids})", quiet=True)):
            found.setdefault(int(r["ItemID"]), []).append(
                {"table": t, "Indx": int(r["Indx"]), "CharID": int(r["OwnerID"]), "SlotNum": -1})
    return found


def place_label(p, names):
    who = names.get(str(p["CharID"]), f"CharID {p['CharID']}")
    if p["table"].startswith("charinv"):
        return f"{who}: {slot_label(p['SlotNum'])}"
    if p["table"].startswith("stash"):
        return f"{who}: stash"
    return f"{who}: auction house"


def recall_legendary(item_id):
    """Take a legendary out of every bag/stash/auction slot (UPDATE only) and give ownership back to its
    original NPC (uniqueitem.revertToID) with a full charge. Refuses if anyone involved is logged in."""
    item_id = int(item_id)
    uq = parse_tsv(run_sql(f"SELECT ItemID, CharID, revertToID, DecayCounter FROM uniqueitem WHERE ItemID={item_id}"))
    if not uq:
        return False, "Not a tracked legendary (no uniqueitem row)."
    uq = uq[0]
    holder, revert = int(uq["CharID"]), int(uq["revertToID"] or 0)
    places = legendary_locations([item_id]).get(item_id, [])
    involved = {holder} | {p["CharID"] for p in places}
    online = [c for c in involved if is_player(c) and char_online(c)]
    if online:
        return False, f"Refused: character(s) {online} logged in (or stale login row). Log them out first."
    undo = []
    for p in places:
        t, ix = p["table"], p["Indx"]
        if t.startswith(("charinv", "stash")):
            old = parse_tsv(run_sql(f"SELECT * FROM {t} WHERE Indx={ix} AND ItemID={item_id}"))
            run_sql(f"UPDATE {t} SET {INV_EMPTY} WHERE Indx={ix} AND ItemID={item_id}")
            if old:
                o = old[0]
                undo.append(f"UPDATE {t} SET ItemID={item_id}, Quantity={o['Quantity']}, Identified={o['Identified']}, "
                            f"Durability={o['Durability']}, Hardness={o['Hardness']}, Level={o['Level']}, XP={o['XP']}, "
                            + ", ".join(f"Field{k}={o[f'Field{k}']}" for k in range(1, 6))
                            + f" WHERE Indx={ix} AND ItemID=0;")
        elif t == "auctionitems":
            run_sql(f"UPDATE auctionitems SET ItemID=0, BidAmount=0, BidderID=0, OwnerID=0, AuctionDate=0, SoldFlag=0, "
                    f"Field1=0, Field2=0, Field3=0, Field4=0, Field5=0, FixedPrice=0 WHERE Indx={ix} AND ItemID={item_id}")
        else:
            run_sql(f"UPDATE oldauctionitems SET ItemID=0, LastDate=0, OwnerID=0, "
                    f"Field1=0, Field2=0, Field3=0, Field4=0, Field5=0 WHERE Indx={ix} AND ItemID={item_id}")
    it = item_row(item_id)
    full = int(it["DecayValue"]) if it and int(it["DecayValue"]) > 1 else int(uq["DecayCounter"])
    run_sql(f"UPDATE uniqueitem SET CharID={revert}, DecayCounter={full} WHERE ItemID={item_id} AND CharID={holder}")
    undo.append(f"UPDATE uniqueitem SET CharID={holder}, DecayCounter={int(uq['DecayCounter'])} "
                f"WHERE ItemID={item_id} AND CharID={revert};")
    left = legendary_locations([item_id]).get(item_id, [])
    now = parse_tsv(run_sql(f"SELECT CharID FROM uniqueitem WHERE ItemID={item_id}"))
    log_event("RECALL", f"{item_id}: holder {holder} -> {revert}; removed from {len(places)} slot(s); left {len(left)}")
    log_event("UNDO", " ".join(undo))
    if left or not now or int(now[0]["CharID"]) != revert:
        return False, f"Recall incomplete (still in {len(left)} slot(s), holder now {now}). See /debug."
    where = f" Removed from {len(places)} slot(s)." if places else " It was not in any bag, stash or auction."
    return True, (f"Recalled: ownership returned to {('NPC ' + str(revert)) if revert else 'the unassigned pool'}, "
                  f"charge {full}.{where} Restart the server (docker-compose restart fwo-server) so it forgets "
                  f"the old owner, then deliver it from the item shop.")


def empty_bag_rows(charid):
    table = f"charinv_{int(charid) % 10}"
    return parse_tsv(run_sql(
        f"SELECT Indx, SlotNum FROM {table} WHERE CharID={int(charid)} "
        f"AND SlotNum BETWEEN {BAG_FIRST} AND {BAG_LAST} AND ItemID=0 ORDER BY SlotNum"))


# ---------------------------------------------------------------------------
# Delivery
# ---------------------------------------------------------------------------

def deliver(charid, item_ids):
    charid = int(charid)
    table = f"charinv_{charid % 10}"
    results = []
    log_event("DELIVER", f"start: CharID={charid} items={item_ids}")

    if char_online(charid):
        log_event("DELIVER", "refused: character has a row in authenticated (online or stale)")
        return [{"item": i, "ok": False, "msg": "Character is logged in (or has a stale login row). Log out first."}
                for i in item_ids]

    free = empty_bag_rows(charid)
    log_event("DELIVER", f"empty bag slots: {[r['SlotNum'] for r in free]}")

    for item_id in item_ids:
        item_id = int(item_id)
        it = item_row(item_id)
        if not it:
            results.append({"item": item_id, "ok": False, "msg": "Item not in item table."})
            continue

        uq = parse_tsv(run_sql(
            f"SELECT ItemID, CharID, revertToID, NPCFlag, DecayCounter FROM uniqueitem WHERE ItemID={item_id}"))
        uq = uq[0] if uq else None
        if uq and is_player(uq["CharID"]) and char_exists(uq["CharID"]):
            results.append({"item": item_id, "ok": False,
                            "msg": f"Legendary already held by player CharID {uq['CharID']}."})
            continue
        if uq and is_player(uq["CharID"]):
            log_event("DELIVER", f"{item_id}: holder {uq['CharID']} no longer exists (ghost); taking it over")

        if not free:
            results.append({"item": item_id, "ok": False, "msg": "No empty bag slot left (slots 86-133)."})
            continue
        slot = free.pop(0)
        f1, f2, f3, f4, f5 = instance_fields(it)

        # MySQL 4.1 has no ROW_COUNT(); the WHERE ItemID=0 guard plus a read-back
        # of the row confirms the slot was empty and now holds this item.
        run_sql(
            f"UPDATE {table} SET ItemID={item_id}, Quantity=1, Identified=1, Durability=100, "
            f"Hardness={int(it['Hardness'])}, Level=1, XP=0, "
            f"Field1={f1}, Field2={f2}, Field3={f3}, Field4={f4}, Field5={f5} "
            f"WHERE Indx={int(slot['Indx'])} AND CharID={charid} AND ItemID=0")
        check = parse_tsv(run_sql(
            f"SELECT ItemID, Field1 FROM {table} WHERE Indx={int(slot['Indx'])} AND CharID={charid}"))
        if not check or int(check[0]["ItemID"]) != item_id or int(check[0]["Field1"]) != f1:
            results.append({"item": item_id, "ok": False,
                            "msg": f"Slot {slot['SlotNum']} did not take the item (read-back: {check})."})
            continue

        undo = [f"UPDATE {table} SET ItemID=0, Quantity=0, Identified=0, Durability=100, Hardness=0, "
                f"Level=1, XP=0, Field1=0, Field2=0, Field3=0, Field4=0, Field5=0 "
                f"WHERE Indx={int(slot['Indx'])} AND CharID={charid} AND ItemID={item_id};"]
        note = ""
        if uq:
            full = int(it["DecayValue"])
            run_sql(f"UPDATE uniqueitem SET CharID={charid}, DecayCounter={full} "
                    f"WHERE ItemID={item_id} AND CharID={int(uq['CharID'])}")
            undo.append(f"UPDATE uniqueitem SET CharID={int(uq['CharID'])}, DecayCounter={int(uq['DecayCounter'])} "
                        f"WHERE ItemID={item_id} AND CharID={charid};")
            note = f" Legendary: ownership moved from {uq['CharID']} (charge set to {full})."

        readback = run_sql(f"SELECT * FROM {table} WHERE Indx={int(slot['Indx'])}").strip().replace("\n", " | ")
        log_event("READBACK", readback)
        if uq:
            rb2 = run_sql(f"SELECT * FROM uniqueitem WHERE ItemID={item_id}").strip().replace("\n", " | ")
            log_event("READBACK", rb2)
        log_event("UNDO", " ".join(undo))
        results.append({"item": item_id, "ok": True,
                        "msg": f"Put in bag slot {slot['SlotNum']}.{note}"})
    log_event("DELIVER", "done: " + json.dumps(results))
    return results


# ---------------------------------------------------------------------------
# Powers (v0.3)
# ---------------------------------------------------------------------------
# A character's learned powers are rows in powerlist_<CharID % 10>: 60 rows per
# character, created by the game, an empty row has PowerID=0. Like the bag, the
# mall only fills an empty row or changes the Rank of a row it already has.
# Powers handed out by quest scripts (AddPower calls in 80388 and 830xx/831xx):
QUEST_POWERS = {
    1109: "quest", 1110: "quest", 1117: "quest", 1120: "quest", 1129: "quest",
    1130: "quest", 1136: "quest", 1140: "quest", 1146: "quest", 1147: "quest",
    1148: "quest", 1220: "quest", 1221: "quest", 1223: "quest", 1224: "quest",
    1101: "starter", 1111: "starter", 1121: "starter", 1131: "starter", 1141: "starter",
}
STANCE_NAMES = {1: "Bow", 2: "Saber", 3: "Staff", 4: "Sword", 5: "Unarmed"}   # gmadm.string type stance
POWERS = None


def load_powers():
    global POWERS
    names = {}
    for r in parse_tsv(run_sql(
            "SELECT id, HEX(value) AS v FROM string WHERE type='power'", db="gmadm", quiet=True)):
        n = decode_utf16_hex(r["v"])
        if n:
            names[int(r["id"])] = n
    out = []
    for r in parse_tsv(run_sql(
            "SELECT PowerID, StanceID, StanceRank, ClanID, BuyPrice FROM powers", quiet=True)):
        pid = int(r["PowerID"])
        out.append({
            "id": pid,
            "name": names.get(pid, f"Power {pid}"),
            "stance": int(r["StanceID"]),
            "stance_name": STANCE_NAMES.get(int(r["StanceID"]), f"Stance {r['StanceID']}"),
            "need": int(r["StanceRank"]),
            "clan": int(r["ClanID"]),
            "quest": QUEST_POWERS.get(pid, ""),
            # NPC-only powers: BuyPrice 9999 (all 406 of them have PowerID < 1001).
            # The client has no icon for them, so they don't show up in game.
            "npc": int(r["BuyPrice"]) == 9999,
        })
    out.sort(key=lambda x: (x["stance"], x["need"], x["name"].lower()))
    POWERS = out
    log_event("INFO", f"powers loaded: {len(out)}")
    return out


def char_powers(charid):
    t = f"powerlist_{int(charid) % 10}"
    return parse_tsv(run_sql(
        f"SELECT Indx, PowerID, Rank FROM {t} WHERE CharID={int(charid)} ORDER BY Indx", quiet=True))


def char_stances(charid):
    t = f"stancelist_{int(charid) % 10}"
    return {int(r["StanceID"]): int(r["Rank"]) for r in parse_tsv(run_sql(
        f"SELECT StanceID, Rank FROM {t} WHERE CharID={int(charid)} AND StanceID<>0", quiet=True))}


def learn_power(charid, power_id, rank):
    charid, power_id, rank = int(charid), int(power_id), int(rank)
    t = f"powerlist_{charid % 10}"
    log_event("POWER", f"start: CharID={charid} PowerID={power_id} Rank={rank}")
    if not 1 <= rank <= 5:
        return False, "Rank must be 1 to 5."
    if char_online(charid):
        log_event("POWER", "refused: character has a row in authenticated")
        return False, "Character is logged in (or has a stale login row). Log out first."
    if not parse_tsv(run_sql(f"SELECT PowerID FROM powers WHERE PowerID={power_id}")):
        return False, "That power does not exist."
    rows_ = char_powers(charid)
    have = [r for r in rows_ if int(r["PowerID"]) == power_id]
    if have:
        r = have[0]
        old = int(r["Rank"])
        run_sql(f"UPDATE {t} SET Rank={rank} WHERE Indx={int(r['Indx'])} AND CharID={charid} AND PowerID={power_id}")
        undo = f"UPDATE {t} SET Rank={old} WHERE Indx={int(r['Indx'])} AND CharID={charid} AND PowerID={power_id};"
        msg = f"Already known; rank changed {old} -> {rank}."
        indx = int(r["Indx"])
    else:
        empty = [r for r in rows_ if int(r["PowerID"]) == 0]
        if not empty:
            return False, "No free power slot (all 60 used)."
        indx = int(empty[0]["Indx"])
        run_sql(f"UPDATE {t} SET PowerID={power_id}, Rank={rank} WHERE Indx={indx} AND CharID={charid} AND PowerID=0")
        undo = f"UPDATE {t} SET PowerID=0, Rank=0 WHERE Indx={indx} AND CharID={charid} AND PowerID={power_id};"
        msg = f"Learned at rank {rank}."
    check = parse_tsv(run_sql(f"SELECT Indx, CharID, PowerID, Rank FROM {t} WHERE Indx={indx}"))
    if not check or int(check[0]["PowerID"]) != power_id or int(check[0]["Rank"]) != rank:
        log_event("POWER", f"read-back mismatch: {check}")
        return False, f"The write did not stick (read-back: {check})."
    log_event("READBACK", json.dumps(check))
    log_event("UNDO", undo)
    return True, msg


# ---------------------------------------------------------------------------
# Character editor (v0.4)
# ---------------------------------------------------------------------------
# Limits come from the server program (zoneserver debug info, 2026-12-12):
#   base stats are 8-bit in memory (0-255); stance, power and skill ranks are
#   16-bit in the character tables but an active effect stores its power rank
#   in 8 bits, so 255 is the real ceiling. The GM character runs at 255 in
#   everything. Stances only have bonus data for ranks 1-100 (stanceprog),
#   so anything over 100 gets a warning.
RANK_MAX, RANK_SOFT = 255, 100
STAT_MAX = 255
POINTS_MAX = 9999
GOLD_MAX = 2000000000
BASE_STATS = ["Strength", "Constitution", "Agility", "Mind", "Perception"]
POINT_FIELDS = ["AttributePoints", "StancePoints", "PowerPoints", "SkillPoints"]
GOLD_FIELDS = ["CharGold", "StashGold"]
NAMES = {}                             # 'stance' / 'skill' -> {id: name}


def game_names(kind):
    if kind not in NAMES:
        d = {}
        for r in parse_tsv(run_sql(
                f"SELECT id, HEX(value) AS v FROM string WHERE type='{kind}'", db="gmadm", quiet=True)):
            n = decode_utf16_hex(r["v"])
            if n:
                d[int(r["id"])] = n
        NAMES[kind] = d
    return NAMES[kind]


def real_stances():
    """Stances that exist in the stances table (1-5; 6 is 'None')."""
    names = game_names("stance")
    ids = [int(r["StanceID"]) for r in parse_tsv(run_sql("SELECT StanceID FROM stances ORDER BY StanceID", quiet=True))]
    return [(i, names.get(i, f"Stance {i}")) for i in ids if names.get(i, "") != "None"]


def char_sheet(charid):
    charid = int(charid)
    n = charid % 10
    cols = ",".join(["Level", "Experience"] + BASE_STATS + POINT_FIELDS + GOLD_FIELDS)
    st = parse_tsv(run_sql(f"SELECT {cols} FROM pcharstats_{n} WHERE CharID={charid}", quiet=True))
    if not st:
        return None
    snames, knames = dict(real_stances()), game_names("skill")
    real_skills = {int(r["SkillID"]) for r in parse_tsv(run_sql("SELECT SkillID FROM skills", quiet=True))}
    pnames = {p["id"]: p["name"] + (" [NPC, no icon]" if p["npc"] else "") for p in (POWERS if POWERS is not None else load_powers())}
    stances = [{"indx": int(r["Indx"]), "id": int(r["StanceID"]), "rank": int(r["Rank"]),
                "name": snames.get(int(r["StanceID"]), f"Stance {r['StanceID']}")}
               for r in parse_tsv(run_sql(f"SELECT Indx, StanceID, Rank FROM stancelist_{n} WHERE CharID={charid} ORDER BY Indx", quiet=True))]
    skills = [{"indx": int(r["Indx"]), "id": int(r["SkillID"]), "rank": int(r["Rank"] or 0),
               "name": knames.get(int(r["SkillID"]), f"Skill {r['SkillID']}")}
              for r in parse_tsv(run_sql(f"SELECT Indx, SkillID, Rank FROM skilllist_{n} WHERE CharID={charid} ORDER BY SkillID", quiet=True))
              if int(r["SkillID"]) in real_skills]
    powers = [{"indx": int(r["Indx"]), "id": int(r["PowerID"]), "rank": int(r["Rank"] or 0),
               "name": pnames.get(int(r["PowerID"]), f"Power {r['PowerID']}")}
              for r in char_powers(charid) if int(r["PowerID"])]
    powers.sort(key=lambda p: p["name"].lower())
    return {"stats": {k: int(v or 0) for k, v in st[0].items()}, "stances": stances,
            "skills": skills, "powers": powers}


def _num(form, key, lo, hi, label):
    raw = form.get(key, "").strip()
    if not raw.isdigit():
        raise ValueError(f"{label}: '{raw}' is not a whole number.")
    v = int(raw)
    if not lo <= v <= hi:
        raise ValueError(f"{label} must be {lo} to {hi} (got {v}).")
    return v


def remove_power(charid, indx, power_id):
    """Empty one powerlist row (PowerID=0, Rank=0), like the game's unused slots. Never DELETE."""
    charid, indx, power_id = int(charid), int(indx), int(power_id)
    t = f"powerlist_{charid % 10}"
    log_event("POWER", f"remove: CharID={charid} Indx={indx} PowerID={power_id}")
    if char_online(charid):
        return False, "Character is logged in (or has a stale login row). Log out first."
    row = parse_tsv(run_sql(f"SELECT Indx, PowerID, Rank FROM {t} WHERE Indx={indx} AND CharID={charid}"))
    if not row or int(row[0]["PowerID"]) != power_id:
        return False, "That power is not in that slot any more. Reload the page."
    old = int(row[0]["Rank"] or 0)
    run_sql(f"UPDATE {t} SET PowerID=0, Rank=0 WHERE Indx={indx} AND CharID={charid} AND PowerID={power_id}")
    got = parse_tsv(run_sql(f"SELECT PowerID, Rank FROM {t} WHERE Indx={indx} AND CharID={charid}"))
    if not got or int(got[0]["PowerID"]) != 0:
        log_event("POWER", f"remove read-back mismatch: {got}")
        return False, f"The removal did not stick (read-back {got})."
    log_event("UNDO", f"UPDATE {t} SET PowerID={power_id}, Rank={old} WHERE Indx={indx} AND CharID={charid} AND PowerID=0;")
    return True, f"Removed (was rank {old})."


def save_sheet(charid, form):
    """Apply every changed field. Each UPDATE is guarded by the old value, then read back."""
    charid = int(charid)
    n = charid % 10
    log_event("EDITOR", f"start: CharID={charid}")
    if char_online(charid):
        log_event("EDITOR", "refused: character has a row in authenticated")
        return False, ["Character is logged in (or has a stale login row). Log out first."]
    sheet = char_sheet(charid)
    if not sheet:
        return False, [f"No pcharstats row for CharID {charid}."]
    changes = []                       # (sql, undo, check_sql, expected, label)
    try:
        for f in BASE_STATS + POINT_FIELDS + GOLD_FIELDS:
            hi = STAT_MAX if f in BASE_STATS else (POINTS_MAX if f in POINT_FIELDS else GOLD_MAX)
            lo = 1 if f in BASE_STATS else 0
            new, old = _num(form, "s_" + f, lo, hi, f), sheet["stats"][f]
            if new != old:
                changes.append((f"UPDATE pcharstats_{n} SET {f}={new} WHERE CharID={charid} AND {f}={old}",
                                f"UPDATE pcharstats_{n} SET {f}={old} WHERE CharID={charid};",
                                f"SELECT {f} AS v FROM pcharstats_{n} WHERE CharID={charid}", new, f"{f} {old} -> {new}"))
        for kind, table, idcol, pre in (("stances", "stancelist", "StanceID", "t"), ("skills", "skilllist", "SkillID", "k"),
                                        ("powers", "powerlist", "PowerID", "p")):
            for row in sheet[kind]:
                if not row["id"]:
                    continue
                key = f"{pre}_{row['indx']}"
                if key not in form:
                    continue
                new, old = _num(form, key, 1, RANK_MAX, row["name"]), row["rank"]
                if new != old:
                    w = f"Indx={row['indx']} AND CharID={charid} AND {idcol}={row['id']}"
                    changes.append((f"UPDATE {table}_{n} SET Rank={new} WHERE {w} AND Rank={old}",
                                    f"UPDATE {table}_{n} SET Rank={old} WHERE {w};",
                                    f"SELECT Rank AS v FROM {table}_{n} WHERE {w}", new, f"{row['name']} {old} -> {new}"))
        add = form.get("add_stance", "").strip()
        if add.isdigit() and int(add):
            sid = int(add)
            if sid not in dict(real_stances()):
                raise ValueError("That stance does not exist.")
            if any(s["id"] == sid for s in sheet["stances"]):
                raise ValueError("The character already has that stance.")
            empty = [s for s in sheet["stances"] if s["id"] == 0]
            if not empty:
                raise ValueError("No free stance row.")
            rank = _num(form, "add_stance_rank", 1, RANK_MAX, "New stance rank")
            ix = empty[0]["indx"]
            w = f"Indx={ix} AND CharID={charid}"
            changes.append((f"UPDATE stancelist_{n} SET StanceID={sid}, Rank={rank} WHERE {w} AND StanceID=0",
                            f"UPDATE stancelist_{n} SET StanceID=0, Rank=0 WHERE {w} AND StanceID={sid};",
                            f"SELECT Rank AS v FROM stancelist_{n} WHERE {w} AND StanceID={sid}", rank,
                            f"learned stance {dict(real_stances())[sid]} at {rank}"))
    except ValueError as e:
        log_event("EDITOR", f"refused: {e}")
        return False, [str(e)]
    if not changes:
        return True, ["Nothing changed."]
    done, failed = [], []
    for sql, undo, check, expected, label in changes:
        run_sql(sql)
        got = parse_tsv(run_sql(check))
        if got and int(got[0]["v"]) == expected:
            log_event("UNDO", undo)
            done.append(label)
        else:
            log_event("EDITOR", f"read-back mismatch for {label}: {got}")
            failed.append(f"{label} did not stick (read-back {got})")
    log_event("EDITOR", f"done: {len(done)} changed, {len(failed)} failed")
    return not failed, done + failed


# ---------------------------------------------------------------------------
# Forge (merged from fwo_admin.py, 2026-12-12)
# ---------------------------------------------------------------------------
# A forged weapon is an ordinary charinv row whose Field1-Field5 hold the
# ItemIDs of its 5 components. Weapons: item groups (ItemID >> 16) 11 bow,
# 12 saber, 13 staff, 14 sword, 22 blade, 111-114 legendary weapons.
# Components: group 15 (every forged weapon in the 2015/live data uses them).
WEAPON_GROUPS = {11, 12, 13, 14, 22, 111, 112, 113, 114}
COMPONENT_GROUP = 15
TRAY_WEAPON, TRAY_COMPS = 151, [152, 153, 154, 155, 156]   # action tray slots 1 and 2-6
INV_COLS = "Indx, ItemID, SlotNum, Quantity, Identified, Durability, Field1, Field2, Field3, Field4, Field5, Hardness, Level, XP"


def slot_label(slot):
    slot = int(slot)
    if BAG_FIRST <= slot <= BAG_LAST:
        return f"bag {slot - BAG_FIRST + 1}"
    if 151 <= slot <= 156:
        return f"action tray {slot - 150}"
    return f"slot {slot}"


def char_inventory(charid):
    t = f"charinv_{int(charid) % 10}"
    return parse_tsv(run_sql(
        f"SELECT {INV_COLS} FROM {t} WHERE CharID={int(charid)} AND ItemID<>0 ORDER BY SlotNum", quiet=True))


def char_weapons(charid):
    return [r for r in char_inventory(charid) if int(r["ItemID"]) >> 16 in WEAPON_GROUPS]


def _write_forge(charid, row, comps, label):
    """Stamp comps into the weapon row, guarded by its current values, then read back."""
    t = f"charinv_{int(charid) % 10}"
    ix, wid = int(row["Indx"]), int(row["ItemID"])
    old = [int(row[f"Field{i}"]) for i in range(1, 6)]
    sets = ", ".join(f"Field{i}={c}" for i, c in enumerate(comps, 1))
    guard = " AND ".join(f"Field{i}={o}" for i, o in enumerate(old, 1))
    run_sql(f"UPDATE {t} SET {sets} WHERE Indx={ix} AND CharID={int(charid)} AND ItemID={wid} AND {guard}")
    got = parse_tsv(run_sql(f"SELECT Field1, Field2, Field3, Field4, Field5 FROM {t} WHERE Indx={ix} AND CharID={int(charid)}"))
    if not got or [int(got[0][f"Field{i}"]) for i in range(1, 6)] != comps:
        log_event("FORGE", f"read-back mismatch: {got}")
        return False
    undo_sets = ", ".join(f"Field{i}={o}" for i, o in enumerate(old, 1))
    log_event("UNDO", f"UPDATE {t} SET {undo_sets} WHERE Indx={ix} AND CharID={int(charid)} AND ItemID={wid};")
    log_event("FORGE", f"{label}: weapon Indx={ix} ItemID={wid} components {old} -> {comps}")
    return True


def forge_catalogue(charid, indx, comps):
    """Pick a weapon the character holds and any 5 components from the item list. Nothing is consumed."""
    charid, indx = int(charid), int(indx)
    log_event("FORGE", f"start (catalogue): CharID={charid} Indx={indx} comps={comps}")
    if char_online(charid):
        return False, "Character is logged in (or has a stale login row). Log out first."
    rows = [r for r in char_weapons(charid) if int(r["Indx"]) == indx]
    if not rows:
        return False, "That weapon is not in this character's inventory any more."
    if len(comps) != 5:
        return False, "Pick 5 components (leave a slot empty to clear it)."
    known = {it["id"] for it in (ITEMS if ITEMS is not None else load_items())}
    for c in comps:
        if c and c not in known:
            return False, f"Component {c} is not a known item."
    if not _write_forge(charid, rows[0], comps, "catalogue"):
        return False, "The write did not stick; see Debug."
    return True, "Forged. Log in to see it."


def forge_tray(charid):
    """The old Forge workflow: weapon in action tray slot 1, components in slots 2-6, components used up."""
    charid = int(charid)
    t = f"charinv_{charid % 10}"
    log_event("FORGE", f"start (tray): CharID={charid}")
    if char_online(charid):
        return False, "Character is logged in (or has a stale login row). Log out first."
    inv = {int(r["SlotNum"]): r for r in char_inventory(charid)}
    w = inv.get(TRAY_WEAPON)
    if not w or int(w["ItemID"]) >> 16 not in WEAPON_GROUPS:
        return False, "Action tray slot 1 does not hold a weapon."
    parts = [inv.get(s) for s in TRAY_COMPS]
    if not all(parts):
        return False, "Action tray slots 2-6 must all hold a component."
    comps = [int(p["ItemID"]) for p in parts]
    if not _write_forge(charid, w, comps, "tray"):
        return False, "The write did not stick; see Debug."
    for p in parts:
        ix = int(p["Indx"])
        run_sql(f"UPDATE {t} SET ItemID=0, Quantity=0, Identified=0, Field1=0, Field2=0, Field3=0, Field4=0, Field5=0, "
                f"Hardness=0, Durability=100, Level=1, XP=0 WHERE Indx={ix} AND CharID={charid} AND ItemID={int(p['ItemID'])}")
        cols = ["ItemID", "Quantity", "Identified", "Durability", "Field1", "Field2", "Field3", "Field4", "Field5", "Hardness", "Level", "XP"]
        log_event("UNDO", f"UPDATE {t} SET " + ", ".join(f"{c}={int(p[c])}" for c in cols) +
                  f" WHERE Indx={ix} AND CharID={charid} AND ItemID=0;")
    return True, "Forged from the action tray; the 5 components were used up."


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    try:
        chars = list_chars()
    except Exception as e:
        log_event("ERROR", f"list_chars: {e}")
        return render_template_string(ERROR_TMPL, error=str(e))
    return render_template_string(INDEX_TMPL, chars=chars)


@app.route("/shop/<int:charid>")
def shop(charid):
    try:
        items = ITEMS if ITEMS is not None else load_items()
        chars = {c["CharID"]: c for c in list_chars()}
    except Exception as e:
        log_event("ERROR", f"shop: {e}")
        return render_template_string(ERROR_TMPL, error=str(e))
    c = chars.get(str(charid))
    if not c:
        return render_template_string(ERROR_TMPL, error=f"No character with CharID {charid}.")
    free = len(empty_bag_rows(charid))
    return render_template_string(SHOP_TMPL, c=c, free=free, items_json=json.dumps(items))


@app.route("/item_stats/<int:item_id>")
def item_stats_route(item_id):
    try:
        names = {it["id"]: it["name"] for it in (ITEMS if ITEMS is not None else load_items())}
        return jsonify(item_stats(item_id, names))
    except Exception as e:
        log_event("ERROR", f"item_stats {item_id}: {e}")
        return jsonify({"id": item_id, "error": str(e)}), 500


@app.route("/deliver", methods=["POST"])
def do_deliver():
    charid = int(request.form["charid"])
    ids = [int(x) for x in request.form.get("items", "").split(",") if x.strip().isdigit()]
    if not ids:
        return redirect(url_for("shop", charid=charid))
    try:
        results = deliver(charid, ids)
    except Exception as e:
        log_event("ERROR", f"deliver: {e}")
        return render_template_string(ERROR_TMPL, error=str(e))
    global ITEMS
    ITEMS = None  # reload so legendary holders are current
    names = {}
    try:
        for it in load_items():
            names[it["id"]] = it["name"]
    except Exception:
        pass
    for r in results:
        r["name"] = names.get(r["item"], str(r["item"]))
    return render_template_string(RESULT_TMPL, charid=charid, results=results)


@app.route("/legendaries")
def legendaries():
    try:
        rows = legendary_scan()
    except Exception as e:
        log_event("ERROR", f"legendaries: {e}")
        return render_template_string(ERROR_TMPL, error=str(e))
    counts = {}
    for r in rows:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    order = {"player": 0, "ghost": 1, "pool": 2, "npc": 3}
    rows.sort(key=lambda r: ({"lost": 0, "mismatch": 0, "stray": 0}.get(r["status"], 1), order[r["kind"]], r["name"].lower()))
    return render_template_string(LEG_TMPL, rows=rows, counts=counts, flash=None, flash_ok=True)


@app.route("/recall_legendary", methods=["POST"])
def do_recall_legendary():
    item_id = int(request.form.get("item", "0") or 0)
    try:
        ok, msg = recall_legendary(item_id)
    except Exception as e:
        log_event("ERROR", f"recall {item_id}: {e}")
        ok, msg = False, str(e)
    global ITEMS
    ITEMS = None
    try:
        rows = legendary_scan()
    except Exception as e:
        return render_template_string(ERROR_TMPL, error=str(e))
    counts = {}
    for r in rows:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    order = {"player": 0, "ghost": 1, "pool": 2, "npc": 3}
    rows.sort(key=lambda r: ({"lost": 0, "mismatch": 0, "stray": 0}.get(r["status"], 1), order[r["kind"]], r["name"].lower()))
    return render_template_string(LEG_TMPL, rows=rows, counts=counts, flash=msg, flash_ok=ok)


@app.route("/powers/<int:charid>")
def powers_page(charid):
    try:
        plist = POWERS if POWERS is not None else load_powers()
        chars = {c["CharID"]: c for c in list_chars()}
        c = chars.get(str(charid))
        if not c:
            return render_template_string(ERROR_TMPL, error=f"No character with CharID {charid}.")
        owned = {int(r["PowerID"]): int(r["Rank"]) for r in char_powers(charid) if int(r["PowerID"])}
        free = sum(1 for r in char_powers(charid) if int(r["PowerID"]) == 0)
        stances = char_stances(charid)
    except Exception as e:
        log_event("ERROR", f"powers: {e}")
        return render_template_string(ERROR_TMPL, error=str(e))
    msg = request.args.get("msg", "")
    ok = request.args.get("ok", "")
    return render_template_string(POWERS_TMPL, c=c, free=free, msg=msg, ok=ok,
                                  powers_json=json.dumps(plist), owned_json=json.dumps(owned),
                                  stances_json=json.dumps(stances), stance_names=STANCE_NAMES)


@app.route("/learn_power", methods=["POST"])
def do_learn_power():
    charid = int(request.form["charid"])
    try:
        ok, msg = learn_power(charid, request.form["power"], request.form.get("rank", "1"))
    except Exception as e:
        log_event("ERROR", f"learn_power: {e}")
        ok, msg = False, str(e)
    name = request.form.get("pname", request.form["power"])
    return redirect(f"/powers/{charid}?ok={'1' if ok else '0'}&msg=" + quote(f"{name}: {msg}"))


@app.route("/remove_power/<int:charid>", methods=["POST"])
def do_remove_power(charid):
    try:
        ok, msg = remove_power(charid, request.form["indx"], request.form["power"])
    except Exception as e:
        log_event("ERROR", f"remove_power: {e}")
        ok, msg = False, str(e)
    return redirect(f"/editor/{charid}?rm_ok={'1' if ok else '0'}&rm_msg=" + quote(msg))


@app.route("/editor/<int:charid>", methods=["GET", "POST"])
def editor(charid):
    msgs, ok = [], None
    if request.args.get("rm_msg"):
        msgs, ok = [request.args["rm_msg"]], request.args.get("rm_ok") == "1"
    try:
        if request.method == "POST":
            ok, msgs = save_sheet(charid, request.form)
        chars = {c["CharID"]: c for c in list_chars()}
        c = chars.get(str(charid))
        sheet = char_sheet(charid) if c else None
        if not sheet:
            return render_template_string(ERROR_TMPL, error=f"No character with CharID {charid}.")
        known = {s["id"] for s in sheet["stances"]}
        missing = [(i, nm) for i, nm in real_stances() if i not in known]
    except Exception as e:
        log_event("ERROR", f"editor: {e}")
        return render_template_string(ERROR_TMPL, error=str(e))
    return render_template_string(EDITOR_TMPL, c=c, sh=sheet, msgs=msgs, ok=ok, missing=missing,
                                  base=BASE_STATS, points=POINT_FIELDS, golds=GOLD_FIELDS,
                                  RANK_MAX=RANK_MAX, RANK_SOFT=RANK_SOFT, STAT_MAX=STAT_MAX,
                                  POINTS_MAX=POINTS_MAX, GOLD_MAX=GOLD_MAX)


@app.route("/forge/<int:charid>", methods=["GET", "POST"])
def forge_page(charid):
    msg, ok = "", None
    try:
        items = ITEMS if ITEMS is not None else load_items()
        if request.method == "POST":
            if request.form.get("mode") == "tray":
                ok, msg = forge_tray(charid)
            else:
                comps = [int(x) if x.strip().isdigit() else 0 for x in request.form.getlist("comp")]
                ok, msg = forge_catalogue(charid, request.form.get("indx", "0"), comps)
        chars = {c["CharID"]: c for c in list_chars()}
        c = chars.get(str(charid))
        if not c:
            return render_template_string(ERROR_TMPL, error=f"No character with CharID {charid}.")
        names = {it["id"]: it["name"] for it in items}
        weapons = []
        for r in char_weapons(charid):
            weapons.append({"indx": int(r["Indx"]), "id": int(r["ItemID"]), "where": slot_label(r["SlotNum"]),
                            "name": names.get(int(r["ItemID"]), f"Item {r['ItemID']}"),
                            "comps": [int(r[f"Field{i}"]) for i in range(1, 6)]})
        inv = {int(r["SlotNum"]): r for r in char_inventory(charid)}
        tray = [names.get(int(inv[s]["ItemID"]), inv[s]["ItemID"]) if s in inv else "" for s in [TRAY_WEAPON] + TRAY_COMPS]
        comp_list = [{"id": it["id"], "name": it["name"]} for it in items if it["group"] == COMPONENT_GROUP]
        all_list = [{"id": it["id"], "name": it["name"]} for it in items]
    except Exception as e:
        log_event("ERROR", f"forge: {e}")
        return render_template_string(ERROR_TMPL, error=str(e))
    return render_template_string(FORGE_TMPL, c=c, msg=msg, ok=ok, weapons=weapons, tray=tray,
                                  names_json=json.dumps({str(k): v for k, v in names.items()}),
                                  comps_json=json.dumps(comp_list), all_json=json.dumps(all_list),
                                  weapons_json=json.dumps(weapons))


@app.route("/debug")
def debug():
    checks = []
    def check(label, fn):
        try:
            checks.append((label, "OK", fn()))
        except Exception as e:
            checks.append((label, "FAIL", str(e)))
    check("docker reachable", lambda: subprocess.run(["docker", "ps", "--format", "{{.Names}} {{.Status}}"],
                                                       capture_output=True, text=True).stdout.strip())
    check("mysql version", lambda: run_sql("SELECT VERSION() AS v", quiet=True).split("\n")[1])
    check("characters", lambda: str(len(list_chars())))
    check("logged-in CharIDs (authenticated)", lambda: run_sql(
        "SELECT CharID, Username, SceneID FROM authenticated", quiet=True).strip().replace("\n", " | "))
    check("named items", lambda: str(len(ITEMS if ITEMS is not None else load_items())))
    check("legendaries held by players", lambda: run_sql(
        f"SELECT ItemID, CharID, DecayCounter FROM uniqueitem WHERE CharID>={PLAYER_CHARID_MIN}",
        quiet=True).strip().replace("\n", " | "))
    env = f"python {sys.version.split()[0]} on {platform.platform()}; tool v0.3; log file {LOG_PATH}"
    report_lines = ["=== FWO Jade Hall debug report ===", env, ""]
    for label, status, out in checks:
        report_lines.append(f"[{status}] {label}: {out}")
    report_lines.append("")
    report_lines.append("--- last 200 events ---")
    for e in DEBUG_EVENTS[-200:]:
        report_lines.append(f"[{e['time']}] {e['kind']}: {e['text']}")
    return render_template_string(DEBUG_TMPL, checks=checks, env=env,
                                  events=list(reversed(DEBUG_EVENTS[-200:])),
                                  report="\n".join(report_lines))


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

BASE_CSS = """
<style>
body { font-family: system-ui, sans-serif; max-width: 1000px; margin: 1.5em auto; padding: 0 1em; color: #222; }
nav { margin-bottom: 1em; } nav a { margin-right: 1em; }
.statsbox { background: #f4f8ff; border-left: 4px solid #5b8def; padding: .6em 1em; margin: 1em 0; }
.statsbox h4 { margin: .6em 0 .2em; }
.statsbox ul { margin: 0; padding-left: 1.3em; }
.warning { background: #fff8dc; border-left: 4px solid #d4a017; padding: .7em 1em; margin: 1em 0; }
.error { background: #ffe5e5; border-left: 4px solid #c00; padding: .7em 1em; margin: 1em 0; }
.success { background: #e6f7e6; border-left: 4px solid #2c2; padding: .7em 1em; margin: 1em 0; }
table { border-collapse: collapse; width: 100%; } th, td { border: 1px solid #ddd; padding: .35em .5em; text-align: left; font-size: .95em; }
th { background: #f4f4f4; }
.cols { display: grid; grid-template-columns: 2fr 1fr; gap: 1.5em; }
#results { max-height: 60vh; overflow-y: auto; }
.leg { color: #a0522d; font-weight: 600; } .muted { color: #888; }
button { padding: .45em 1em; cursor: pointer; } .primary { background: #2c5aa0; color: #fff; border: none; border-radius: 3px; }
input[type=search] { width: 100%; padding: .5em; font-size: 1em; box-sizing: border-box; }
textarea { width: 100%; height: 18em; font-family: monospace; font-size: .85em; }
.ok { color: #1a7f1a; } .fail { color: #b00; }
</style>
"""

NAV = '<nav><a href="/">Characters</a><a href="/legendaries">Legendaries</a><a href="/debug">Debug</a></nav>'

INDEX_TMPL = """<!doctype html><html><head><title>FWO Jade Hall</title>{{ css|safe }}</head><body>""" + NAV + """
<h1>FWO Jade Hall</h1>
<p>Pick a character: Items, Powers, Editor or Forge. Everything is free.</p>
<table><tr><th>Character</th><th>Account</th><th>CharID</th><th>Status</th><th></th></tr>
{% for c in chars %}
<tr><td>{{ c.Name }}</td><td>{{ c.Username }}</td><td>{{ c.CharID }}</td>
<td>{% if c.online %}<span class="fail">logged in</span>{% else %}<span class="ok">logged out</span>{% endif %}</td>
<td><a href="/shop/{{ c.CharID }}">Items</a> &nbsp; <a href="/powers/{{ c.CharID }}">Powers</a> &nbsp; <a href="/editor/{{ c.CharID }}">Editor</a> &nbsp; <a href="/forge/{{ c.CharID }}">Forge</a></td></tr>
{% endfor %}</table>
<div class="warning">Log the character out before delivering. Items land in empty bag slots and appear at next login.</div>
</body></html>"""

SHOP_TMPL = """<!doctype html><html><head><title>Mall - {{ c.Name }}</title>{{ css|safe }}</head><body>""" + NAV + """
<h1>Items: {{ c.Name }}</h1>
<p><a href="/powers/{{ c.CharID }}">Powers for this character &rarr;</a></p>
<p class="muted">Account {{ c.Username }}, CharID {{ c.CharID }}. Empty bag slots: <b>{{ free }}</b>.
{% if c.online %}<span class="fail"><b>This character is logged in. Log out before delivering.</b></span>{% endif %}</p>
<div class="cols">
 <div>
  <input type="search" id="q" placeholder="Search items, e.g. heart of the kirin" autofocus>
  <p class="muted" id="count"></p>
  <div id="results"><table id="rt"></table></div>
  <div id="stats" class="statsbox" style="display:none"></div>
 </div>
 <div>
  <h3>Cart</h3>
  <table id="ct"></table>
  <p class="muted" id="cartinfo"></p>
  <form method="post" action="/deliver" onsubmit="return send();">
    <input type="hidden" name="charid" value="{{ c.CharID }}">
    <input type="hidden" name="items" id="items">
    <button class="primary" type="submit">Deliver (free)</button>
  </form>
  <div class="warning"><b>Legendary items</b> (marked) are moved from their NPC to you, fully charged.
  They decay like any legendary: recharge in PK zones or with charms. Taking one may make its quest
  unavailable until it decays back.</div>
 </div>
</div>
<script>
const ITEMS = {{ items_json|safe }};
const FREE = {{ free }};
const PLAYER_MIN = 1073741824;
let cart = [];
const q = document.getElementById('q');
function esc(s){return s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function render(){
  const t = q.value.trim().toLowerCase();
  let hits = t ? ITEMS.filter(i => i.name.toLowerCase().includes(t) || String(i.id)===t) : [];
  document.getElementById('count').textContent = t ? hits.length + ' matches' + (hits.length>300?' (showing 300)':'') : ITEMS.length + ' items. Type to search.';
  hits = hits.slice(0,300);
  let h = '<tr><th>Item</th><th>ID</th><th></th></tr>';
  for (const i of hits){
    let tag = '', btn = '<button onclick="add('+i.id+')">Add</button>';
    if (i.legendary){
      tag = ' <span class="leg">[Legendary]</span>';
      if (i.holder >= PLAYER_MIN){ tag += ' <span class="muted">held by player '+i.holder+'</span>'; btn = ''; }
    }
    h += '<tr><td>'+esc(i.name)+tag+'</td><td class="muted">'+i.id+'</td><td><button onclick="stats('+i.id+')">Stats</button> '+btn+'</td></tr>';
  }
  document.getElementById('rt').innerHTML = h;
}
function stats(id){
  const box = document.getElementById('stats'); const it = ITEMS.find(i=>i.id===id);
  box.style.display='block'; box.innerHTML = '<b>'+esc(it ? it.name : String(id))+'</b> <span class="muted">loading...</span>';
  fetch('/item_stats/'+id).then(r=>r.json()).then(d=>{
    let h = '<b>'+esc(it ? it.name : String(id))+'</b> <span class="muted">('+id+') - what the server applies</span>';
    if (d.error){ h += '<p class="fail">'+esc(d.error)+'</p>'; }
    for (const sec of (d.sections||[])){
      h += '<h4>'+esc(sec[0])+'</h4><ul>';
      for (const line of sec[1]) h += '<li>'+esc(line)+'</li>';
      h += '</ul>';
    }
    box.innerHTML = h;
  }).catch(e=>{ box.innerHTML = '<p class="fail">Could not load stats: '+esc(String(e))+'</p>'; });
}
function add(id){
  const it = ITEMS.find(i=>i.id===id);
  if (it.legendary && cart.includes(id)) return;
  if (cart.length >= FREE){ alert('Only '+FREE+' empty bag slots.'); return; }
  cart.push(id); drawCart();
}
function rm(ix){ cart.splice(ix,1); drawCart(); }
function drawCart(){
  let h = '';
  cart.forEach((id,ix)=>{ const it = ITEMS.find(i=>i.id===id);
    h += '<tr><td>'+esc(it.name)+(it.legendary?' <span class="leg">[L]</span>':'')+'</td><td><button onclick="rm('+ix+')">x</button></td></tr>'; });
  document.getElementById('ct').innerHTML = h || '<tr><td class="muted">empty</td></tr>';
  document.getElementById('cartinfo').textContent = cart.length + ' item(s), ' + (FREE-cart.length) + ' slots left after delivery.';
}
function send(){
  if (!cart.length){ alert('Cart is empty.'); return false; }
  const legs = cart.filter(id=>ITEMS.find(i=>i.id===id).legendary).length;
  if (legs && !confirm(legs+' legendary item(s) in cart. Taking a legendary may make its quest unavailable until it decays back. Continue?')) return false;
  document.getElementById('items').value = cart.join(','); return true;
}
q.addEventListener('input', render); render(); drawCart();
</script>
</body></html>"""

RESULT_TMPL = """<!doctype html><html><head><title>Delivered</title>{{ css|safe }}</head><body>""" + NAV + """
<h1>Delivery result</h1>
<table><tr><th>Item</th><th>Result</th></tr>
{% for r in results %}<tr><td>{{ r.name }} <span class="muted">({{ r.item }})</span></td>
<td class="{{ 'ok' if r.ok else 'fail' }}">{{ r.msg }}</td></tr>{% endfor %}</table>
<div class="success">Log the character in to see the items. Undo SQL for each delivery is on the <a href="/debug">Debug</a> page.</div>
<p><a href="/shop/{{ charid }}">Back to the shop</a></p>
</body></html>"""

DEBUG_TMPL = """<!doctype html><html><head><title>Mall debug</title>{{ css|safe }}</head><body>""" + NAV + """
<h1>Debug</h1>
<p class="muted">{{ env }}</p>
<table><tr><th>Check</th><th></th><th>Result</th></tr>
{% for label, status, out in checks %}<tr><td>{{ label }}</td><td class="{{ 'ok' if status=='OK' else 'fail' }}">{{ status }}</td><td><code>{{ out }}</code></td></tr>{% endfor %}
</table>
<h2>Report to paste to Claude</h2>
<textarea id="rep" readonly>{{ report }}</textarea>
<p><button class="primary" onclick="navigator.clipboard.writeText(document.getElementById('rep').value).then(()=>this.textContent='Copied')">Copy report</button></p>
<h2>Events (newest first)</h2>
<table><tr><th>Time</th><th>Kind</th><th>Detail</th></tr>
{% for e in events %}<tr><td>{{ e.time }}</td><td>{{ e.kind }}</td><td><code>{{ e.text }}</code></td></tr>{% endfor %}
</table>
</body></html>"""

POWERS_TMPL = """<!doctype html><html><head><title>Powers - {{ c.Name }}</title>{{ css|safe }}</head><body>""" + NAV + """
<h1>Powers: {{ c.Name }}</h1>
<p><a href="/shop/{{ c.CharID }}">&larr; Items for this character</a></p>
<p class="muted">Account {{ c.Username }}, CharID {{ c.CharID }}. Free power slots: <b>{{ free }}</b> of 60.
{% if c.online %}<span class="fail"><b>This character is logged in. Log out first.</b></span>{% endif %}</p>
{% if msg %}<div class="{{ 'success' if ok=='1' else 'error' }}">{{ msg }}</div>{% endif %}
<p>
 <input type="search" id="q" placeholder="Search powers, e.g. preying falcon" style="width:50%">
 <select id="st"><option value="0">All stances</option>
 {% for k, v in stance_names.items() %}<option value="{{ k }}">{{ v }}</option>{% endfor %}</select>
 <label><input type="checkbox" id="qo"> Quest powers only</label>
 <label><input type="checkbox" id="ho"> Hide powers I know</label>
</p>
<p class="muted" id="count"></p>
<div id="results" style="max-height:65vh;overflow-y:auto"><h2>Player powers</h2><table id="pt"></table>
<h2 id="nph">NPC-only powers</h2>
<div class="warning" id="npw"><b>Warning:</b> these are monster powers. The client has no icon for them, so a learned
NPC power does not show in the character's power list or action tray and may not be usable. Some can also behave
oddly on a player. Learn them only to experiment, and remove them again in the Editor.</div>
<table id="npt"></table></div>
<div class="warning">Powers are free here and do not use power points. A power needs its stance at the
listed rank to be usable; the mall gives it anyway and marks it in red if this character's stance is too low.
Log out first; the power is there at next login. Undo SQL for every change is on the <a href="/debug">Debug</a> page.</div>
<form id="f" method="post" action="/learn_power" style="display:none">
 <input type="hidden" name="charid" value="{{ c.CharID }}"><input name="power" id="fp"><input name="rank" id="fr"><input name="pname" id="fn">
</form>
<script>
const P = {{ powers_json|safe }}, OWN = {{ owned_json|safe }}, ST = {{ stances_json|safe }};
const q = document.getElementById('q'), st = document.getElementById('st'), qo = document.getElementById('qo'), ho = document.getElementById('ho');
function esc(s){return s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function render(){
  const t = q.value.trim().toLowerCase(), s = +st.value;
  let hits = P.filter(p => (!t || p.name.toLowerCase().includes(t) || String(p.id)===t) && (!s || p.stance===s)
                         && (!qo.checked || p.quest) && (!ho.checked || !OWN[p.id]));
  const pl = hits.filter(p=>!p.npc), nn = hits.filter(p=>p.npc);
  document.getElementById('count').textContent = pl.length + ' player powers, ' + nn.length + ' NPC-only powers';
  document.getElementById('pt').innerHTML = rows(pl);
  document.getElementById('npt').innerHTML = rows(nn);
  ['nph','npw','npt'].forEach(id=>document.getElementById(id).style.display = nn.length ? '' : 'none');
}
function rows(list){
  let h = '<tr><th>Power</th><th>Stance</th><th>Needs</th><th>Known</th><th>Rank</th><th></th></tr>';
  for (const p of list.slice(0,400)){
    const mine = ST[p.stance] || 0, low = mine < p.need;
    let tag = p.quest==='quest' ? ' <span class="leg">[Quest]</span>' : (p.quest==='starter' ? ' <span class="muted">[Starter]</span>' : '');
    if (p.clan) tag += ' <span class="muted">[Clan '+p.clan+']</span>';
    if (p.npc) tag += ' <span class="fail">[NPC, no icon]</span>';
    const known = OWN[p.id] ? 'rank '+OWN[p.id] : '';
    let sel = '<select id="r'+p.id+'">'; for (let r=1;r<=5;r++) sel += '<option'+((OWN[p.id]?OWN[p.id]:5)===r?' selected':'')+'>'+r+'</option>'; sel += '</select>';
    h += '<tr><td>'+esc(p.name)+tag+' <span class="muted">('+p.id+')</span></td><td>'+esc(p.stance_name)+'</td>'
       + '<td class="'+(low?'fail':'ok')+'">'+p.need+' (you: '+mine+')</td><td>'+known+'</td><td>'+sel+'</td>'
       + '<td><button onclick="learn('+p.id+')">'+(OWN[p.id]?'Set rank':'Learn')+'</button></td></tr>';
  }
  return h;
}
function learn(id){
  const p = P.find(x=>x.id===id), r = document.getElementById('r'+id).value;
  if (p.npc && !confirm(p.name+' is an NPC-only power: no icon in the client, it will not show in game and may not work. Learn it anyway?')) return;
  if ((ST[p.stance]||0) < p.need && !confirm(p.name+' needs '+p.stance_name+' rank '+p.need+'. This character has '+(ST[p.stance]||0)+'. Give it anyway?')) return;
  document.getElementById('fp').value=id; document.getElementById('fr').value=r; document.getElementById('fn').value=p.name;
  document.getElementById('f').submit();
}
[q,st,qo,ho].forEach(e=>e.addEventListener(e===q?'input':'change',render)); render();
</script>
</body></html>"""

EDITOR_TMPL = """<!doctype html><html><head><title>Editor - {{ c.Name }}</title>{{ css|safe }}
<style>.grid{display:grid;grid-template-columns:1fr 1fr;gap:1.5em} input.n{width:6em} .hi{background:#fff3cd}
.bar button{margin:0 .3em .3em 0}</style></head><body>""" + NAV + """
<h1>Character editor: {{ c.Name }}</h1>
<p><a href="/shop/{{ c.CharID }}">Items</a> &nbsp; <a href="/powers/{{ c.CharID }}">Learn powers</a> &nbsp; <a href="/forge/{{ c.CharID }}">Forge</a></p>
<p class="muted">Account {{ c.Username }}, CharID {{ c.CharID }}, level {{ sh.stats.Level }},
XP {{ "{:,}".format(sh.stats.Experience) }}.
{% if c.online %}<span class="fail"><b>This character is logged in. Log out first.</b></span>{% endif %}</p>
{% if msgs %}<div class="{{ 'success' if ok else 'error' }}">{% for m in msgs %}{{ m }}<br>{% endfor %}</div>{% endif %}
<div class="warning">Normal range is 1-{{ RANK_SOFT }}. Anything from {{ RANK_SOFT+1 }} to {{ RANK_MAX }} is allowed
(the GM runs at {{ RANK_MAX }}) but is highlighted: stances have no bonus data above {{ RANK_SOFT }}, and powers
normally stop at 5, so test before you rely on it. {{ RANK_MAX }} is the hard limit of the server.
Log out first. Undo SQL for every change is on the <a href="/debug">Debug</a> page.</div>
<form method="post" id="ed" onsubmit="return check()">
<div class="grid"><div>
<h2>Stats</h2><table>
{% for f in base %}<tr><td>{{ f }}</td><td><input class="n" name="s_{{ f }}" value="{{ sh.stats[f] }}" data-max="{{ STAT_MAX }}" data-min="1"></td></tr>{% endfor %}
{% for f in points %}<tr><td>{{ f }} (unspent)</td><td><input class="n" name="s_{{ f }}" value="{{ sh.stats[f] }}" data-max="{{ POINTS_MAX }}" data-min="0"></td></tr>{% endfor %}
{% for f in golds %}<tr><td>{{ f }}</td><td><input class="n" style="width:9em" name="s_{{ f }}" value="{{ sh.stats[f] }}" data-max="{{ GOLD_MAX }}" data-min="0"></td></tr>{% endfor %}
</table>
<h2>Stances</h2>
<p class="bar"><button type="button" onclick="setAll('t_',100)">All stances 100</button></p>
<table>{% for s in sh.stances if s.id %}<tr><td>{{ s.name }}</td>
<td><input class="n r" name="t_{{ s.indx }}" value="{{ s.rank }}" data-max="{{ RANK_MAX }}" data-min="1"></td></tr>{% endfor %}
{% if missing %}<tr><td><select name="add_stance"><option value="0">Learn a new stance...</option>
{% for i, nm in missing %}<option value="{{ i }}">{{ nm }}</option>{% endfor %}</select></td>
<td><input class="n" name="add_stance_rank" value="100"></td></tr>{% endif %}</table>
<h2>Skills</h2>
<p class="bar"><button type="button" onclick="setAll('k_',100)">All skills 100</button></p>
<table>{% for s in sh.skills %}<tr><td>{{ s.name }}</td>
<td><input class="n r" name="k_{{ s.indx }}" value="{{ s.rank if s.rank else 1 }}" data-max="{{ RANK_MAX }}" data-min="1">
{% if not s.rank %}<span class="muted">(not learned)</span>{% endif %}</td></tr>{% endfor %}</table>
</div><div>
<h2>Powers ({{ sh.powers|length }} known)</h2>
<p class="bar"><button type="button" onclick="setAll('p_',5)">All powers 5</button>
<button type="button" onclick="setAll('p_',10)">All powers 10</button>
<input type="search" id="pq" placeholder="Filter powers" style="width:12em" oninput="filt()"></p>
<table id="pt">{% for p in sh.powers %}<tr data-n="{{ p.name|lower }}"><td>{{ p.name }} <span class="muted">({{ p.id }})</span></td>
<td><input class="n r" name="p_{{ p.indx }}" value="{{ p.rank }}" data-max="{{ RANK_MAX }}" data-min="1">
<button type="button" onclick='rmPower({{ p.indx }}, {{ p.id }}, {{ p.name|tojson }})'>Remove</button></td></tr>{% endfor %}</table>
<p class="muted">To give a new power, use <a href="/powers/{{ c.CharID }}">Learn powers</a>, then set its rank here.</p>
</div></div>
<p><button class="primary" type="submit">Save changes</button> <span class="muted">Only fields you changed are written.</span></p>
</form>
<form id="rmf" method="post" action="/remove_power/{{ c.CharID }}" style="display:none"><input name="indx" id="rmi"><input name="power" id="rmp"></form>
<script>
const SOFT = {{ RANK_SOFT }};
const SKIP_UNLEARNED = new Set([...document.querySelectorAll('input[name^="k_"]')].filter(i=>i.nextElementSibling).map(i=>i.name));
const START = {}; document.querySelectorAll('#ed input.n').forEach(i=>START[i.name]=i.value);
function mark(i){ const v=+i.value; i.classList.toggle('hi', i.classList.contains('r') && v>(i.name.startsWith('p_')?5:SOFT)); }
function setAll(p,v){ document.querySelectorAll('input[name^="'+p+'"]').forEach(i=>{i.value=v;mark(i);}); }
function rmPower(indx, pid, name){
  if (!confirm('Remove '+name+' from this character?\\n\\nIts slot is emptied the same way the game stores an unused slot. '
      +'If it is on the action tray, that tray button will be empty at next login. Undo SQL goes on the Debug page.\\n\\n'
      +'Unsaved changes on this page will be lost. Remove it?')) return;
  document.getElementById('rmi').value = indx; document.getElementById('rmp').value = pid;
  document.getElementById('rmf').submit();
}
function filt(){ const t=document.getElementById('pq').value.toLowerCase(); document.querySelectorAll('#pt tr').forEach(r=>r.style.display=r.dataset.n.includes(t)?'':'none'); }
document.querySelectorAll('#ed input.n').forEach(i=>{mark(i); i.addEventListener('input',()=>mark(i));});
function check(){
  let bad=[], high=[];
  document.querySelectorAll('#ed input.n').forEach(i=>{
    if (SKIP_UNLEARNED.has(i.name) && i.value===START[i.name]) { i.disabled=true; return; }
    if (!i.dataset.max) return;
    const v=+i.value; if(!/^\\d+$/.test(i.value)||v<+i.dataset.min||v>+i.dataset.max) bad.push(i.name+' must be '+i.dataset.min+'-'+i.dataset.max);
    else if(i.classList.contains('hi') && i.value!==START[i.name]) high.push(i.closest('tr').cells[0].innerText.trim()+' = '+v);
  });
  if(bad.length){alert(bad.join('\\n')); document.querySelectorAll('#ed input').forEach(i=>i.disabled=false); return false;}
  if(high.length && !confirm('These go above the normal maximum:\\n\\n'+high.join('\\n')+'\\n\\nSave anyway?')){document.querySelectorAll('#ed input').forEach(i=>i.disabled=false); return false;}
  return true;
}
</script>
</body></html>"""

FORGE_TMPL = """<!doctype html><html><head><title>Forge - {{ c.Name }}</title>{{ css|safe }}
<style>.cin{width:22em}</style></head><body>""" + NAV + """
<h1>Forge: {{ c.Name }}</h1>
<p><a href="/shop/{{ c.CharID }}">Items</a> &nbsp; <a href="/powers/{{ c.CharID }}">Learn powers</a> &nbsp; <a href="/editor/{{ c.CharID }}">Editor</a></p>
{% if c.online %}<p class="fail"><b>This character is logged in. Log out first.</b></p>{% endif %}
{% if msg %}<div class="{{ 'success' if ok else 'error' }}">{{ msg }}</div>{% endif %}
<h2>1. Pick a weapon</h2>
{% if not weapons %}<p class="muted">This character has no weapons. Get one from <a href="/shop/{{ c.CharID }}">Items</a> first.</p>{% endif %}
<form method="post" id="ff">
<input type="hidden" name="mode" value="catalogue">
<table><tr><th></th><th>Weapon</th><th>Where</th><th>Current components</th></tr>
{% for w in weapons %}<tr><td><input type="radio" name="indx" value="{{ w.indx }}" onchange="pick({{ w.indx }})" {% if loop.first %}checked{% endif %}></td>
<td>{{ w.name }} <span class="muted">({{ w.id }})</span></td><td>{{ w.where }}</td><td class="muted" id="cur{{ w.indx }}"></td></tr>{% endfor %}
</table>
<h2>2. Pick 5 components</h2>
<p><label><input type="checkbox" id="anyitem" onchange="swap()"> Allow any item (normally only the 502 forge components)</label></p>
<datalist id="dl"></datalist>
<table>{% for i in range(5) %}<tr><td>Component {{ i+1 }}</td>
<td><input class="cin" list="dl" id="c{{ i }}" placeholder="type to search, empty = none" oninput="res({{ i }})">
<input type="hidden" name="comp" id="h{{ i }}"> <span class="muted" id="n{{ i }}"></span></td></tr>{% endfor %}</table>
<p><button class="primary" type="submit" {% if not weapons %}disabled{% endif %}>Forge</button>
<span class="muted">Components come from the catalogue and nothing is used up. Undo SQL is on the <a href="/debug">Debug</a> page.</span></p>
</form>
<h2>Or: forge from the action tray (old way)</h2>
<p class="muted">Weapon in tray slot 1, components in slots 2-6, log out. The 5 components are used up.<br>
Tray now: {% for t in tray %}<b>{{ loop.index }}</b>: {{ t if t else '(empty)' }}{% if not loop.last %}, {% endif %}{% endfor %}</p>
<form method="post"><input type="hidden" name="mode" value="tray"><button type="submit">Forge from tray</button></form>
<div class="warning">Log out before forging; the forged weapon shows at next login.</div>
<script>
const NAMES={{ names_json|safe }}, COMPS={{ comps_json|safe }}, ALL={{ all_json|safe }}, W={{ weapons_json|safe }};
const dl=document.getElementById('dl');
function fill(list){ dl.innerHTML=list.map(x=>'<option value="'+x.name.replace(/"/g,'&quot;')+' ('+x.id+')">').join(''); }
function swap(){ fill(document.getElementById('anyitem').checked?ALL:COMPS); }
function res(i){ const v=document.getElementById('c'+i).value, m=v.match(/\\((\\d+)\\)\\s*$/);
  document.getElementById('h'+i).value = m?m[1]:(/^\\d+$/.test(v.trim())?v.trim():'0');
  const id=document.getElementById('h'+i).value; document.getElementById('n'+i).textContent = (id!=='0'&&!NAMES[id])?'not a known item':''; }
function nm(id){ return id? (NAMES[id]||id) : '-'; }
function pick(ix){ const w=W.find(x=>x.indx===ix); if(!w) return;
  w.comps.forEach((c,i)=>{ const e=document.getElementById('c'+i); e.value=c?(NAMES[c]||'')+' ('+c+')':''; res(i); }); }
W.forEach(w=>document.getElementById('cur'+w.indx).textContent=w.comps.map(nm).join(', '));
fill(COMPS); if(W.length) pick(W[0].indx);
</script>
</body></html>"""

LEG_TMPL = """<!doctype html><html><head><title>Legendaries</title>{{ css|safe }}</head><body>""" + NAV + """
<h1>Who holds every legendary</h1>
{% if flash %}<div class="{{ 'warning' if flash_ok else 'warning fail' }}">{{ flash }}</div>{% endif %}
<p>Read live from <code>uniqueitem</code>. Players: {{ counts.get('player',0) }}, ghosts (deleted characters):
{{ counts.get('ghost',0) }}, unassigned: {{ counts.get('pool',0) }}, NPCs: {{ counts.get('npc',0) }}.</p>
<p class="muted">"Where it is" is checked in every bag, stash and auction slot. <b>LOST</b> = registered to a
character but not in any of their slots (for example dropped on death); <b>MISMATCH</b> = in someone else's slot;
<b>STRAY</b> = an NPC owns it but a copy sits in a slot.</p>
<div class="warning"><b>Recall</b> takes the item out of every bag, stash and auction slot it is in and gives it back to
its original NPC with a full charge (like a legendary nobody has won yet). Everyone involved must be logged out.
Restart the server afterwards, then deliver it from the item shop. Undo lines go to the debug log.</div>
<table><tr><th>Item</th><th>ID</th><th>Held by</th><th>Where it is</th><th>Returns to</th><th>Charge</th><th></th></tr>
{% for r in rows %}<tr><td>{{ r.name }}</td><td class="muted">{{ r.id }}</td>
<td class="{{ 'fail' if r.kind=='player' else ('leg' if r.kind=='ghost' else '') }}">{{ r.who }}</td>
<td>{% if r.status=='lost' %}<span class="fail"><b>LOST</b> - not in any slot</span>{% elif r.status=='mismatch' %}<span class="fail"><b>MISMATCH</b></span> {{ r.where }}{% elif r.status=='stray' %}<span class="leg"><b>STRAY</b></span> {{ r.where }}{% else %}<span class="muted">{{ r.where }}</span>{% endif %}</td>
<td class="muted">{{ r.revert }}</td><td class="muted">{{ r.decay }}</td>
<td>{% if r.recall %}<form method="post" action="/recall_legendary" data-n="{{ r.name }} ({{ r.id }})" onsubmit="return confirm('Recall ' + this.dataset.n + ' to its NPC? It is removed from every bag, stash and auction slot.');">
<input type="hidden" name="item" value="{{ r.id }}"><button type="submit">Recall</button></form>{% endif %}</td></tr>{% endfor %}
</table></body></html>"""

ERROR_TMPL = """<!doctype html><html><head><title>Error</title>{{ css|safe }}</head><body>""" + NAV + """
<div class="error"><b>Something went wrong:</b><br><code>{{ error }}</code></div>
<p>Is Docker Desktop running and the server up (<code>docker-compose up -d</code> in C:\\fwo-docker)?
The <a href="/debug">Debug</a> page has a report you can paste to Claude.</p>
</body></html>"""

for _name in list(globals()):
    if _name.endswith("_TMPL"):
        globals()[_name] = globals()[_name].replace("{{ css|safe }}", BASE_CSS)


if __name__ == "__main__":
    print("=" * 60)
    print("  FWO Jade Hall - http://localhost:5001")
    print("  Debug page:      http://localhost:5001/debug")
    print("=" * 60)
    print("  Needs fwo-db running. Ctrl+C to stop.")
    log_event("INFO", "mall started")
    app.run(host="127.0.0.1", port=5001, debug=False)
