# FWO Offline Preservation Project

A self-contained, single-player offline server for **Fung Wan Online**, built on Docker for Windows. All original FWO server binaries (authsys, wctrlr, zoneserver, logserver) running against the original MySQL 4.1.22 in containers.

This is a preservation project. The original game went offline; this brings it back as a sandbox single-player experience.

## What's new in v19

- **Clan system fixed properly, no band-aids.** Two real bugs were behind the old clan workarounds: 73 "ghost" members left in the hall lists by the original operators' own clan-reset script, and blank alliance slots being picked as an "empty hall". Both are fixed in the database. Minister promotion, stepping down, automatic new leaders, the village recruiter and the Clan Advisor now all work with the **original 2015 clan scripts**. The old recruiter patches and the clan auto-heal are gone: as in the original game, a clan you take from its NPC stays player-led, and if it ever empties, the next person to join becomes its leader.
- **Stablemasters in every starter village.** The old starter villages (Jing Tian Town, Chun Feng Town, Jun Zhu Wu Village) and the Start2 / Start3 villages get their stable routes (100 gold).
- **Auction house works.** Its 850 listing slots are created.
- **Power fixes.** Whirlwind of Rods gives the +10 Physical Resistance its tooltip promises. Five legendary powers get their stronger "power mod" versions (Core of Fire, Great Rod Blow, Rumble of Thunder, The Preying Falcon, Cloud Spread Palm); `database\power_mods\power_mods_server.bat` turns them off again (2) if you want the original game.
- **Game client tooltips** to match: see `game_client\README_game_client.txt`.
- **More server options** in `ServerConfiguration.bat`: skill point and power point multipliers, skill cap and power cap.
- **Jade Hall 0.5.4**: item stats, and a Recall button for legendary items that got lost (for example dropped on death).
- Upgrading a v18 server instead of reinstalling: `README_UPGRADE_FROM_V18.txt`.

## What's new in v18

- **Original XP curve restored.** Levels 1-221 use the designers' own table (FWO Game Data, 22 October 2004). The 2015 database had levels 186-210 shifted and damaged, which caused the old "wall" around level 194-200. Levels 222-254 continue the same curve.
- **Level cap 254** out of the box (v17 was capped at 165). Change it any time with `ServerConfiguration.bat`.
- **Phoenix Creek is usable again.** The Besiege event is turned off, so the town and its clan HQ are no longer overrun by high-level siege mobs.
- **Multi-client.** Run several game clients on one PC (needs the patched multi-client `FWOPP.exe` from the client update). Faster recovery from failed logins.
- **LAN play.** `tools\lan_on.bat` lets other PCs on your home network join your server.
- **FWO Jade Hall.** A local GM webpage: hand out any item, learn any power, edit a character (stats, stances, skills, power ranks, gold) and forge weapons. Replaces the old Forge tool.
- **Personal data removed.** The 2014-15 login, GM and event logs are emptied. Player characters and accounts are untouched.

---

## Quick Start

### Download

The whole server as one zip (`fwo-docker.zip`, v19) — same files as this repository:
- **[fwo-docker.zip on MediaFire](https://www.mediafire.com/file/g3nc8ik547rt5m7/fwo-docker.zip/file)**
- **[fwo-docker.zip on Google Drive](https://drive.google.com/file/d/1YwX0hNdUDil5-Vzs9RvmuHKVQRI001J6/view)**

Please mirror these downloads (and the Docker images below) anywhere you can, so the game can't disappear again.

### Prerequisites

1. **Docker Desktop** for Windows — [download here](https://www.docker.com/products/docker-desktop/). Install, launch it once, wait for it to finish starting.

2. **The Docker images tarball** — `BACKUP_docker_images.tar` (~270MB). Too large for GitHub, so it lives at:
   - **[BACKUP_docker_images.tar on MediaFire](https://www.mediafire.com/file/lae9xo77k8gvc8c/BACKUP_docker_images.tar/file)**

   Save it to the same folder as `install.bat` (i.e. inside the extracted project root).

### Install

1. Extract this project to a folder. `C:\fwo-docker\` is recommended.
2. Drop `BACKUP_docker_images.tar` into that folder.
3. Make sure Docker Desktop is running.
4. Double-click `install.bat`.

The installer will:
- Verify Docker is up
- Load the FWO Docker images from the tarball
- Bring up the database container
- Restore the v19 database snapshot and create the database login the game servers use
- Bring up the game server container

Takes ~2-3 minutes total. When it's done, launch the FWO client and connect to `127.0.0.1`.

### Accounts

100 player accounts are pre-created: `Account1` through `Account100`, all with password `fwopass`.

The admin account is `admin` with password `fwopass`. The admin account has the in-game GM character.

---

## Optional Customization

After install, run either of these to tweak the server.

| Tool | What it does |
|---|---|
| `ServerConfiguration.bat` | Central config menu: hero-point multiplier, gold-drop bonus, the five rare loot-pool drop rates, NPC-kill XP rate (1-10000x), level cap (1-254), skill/power point multipliers and skill/power caps. |
| `tools\Start_Jade_Hall.bat` | FWO Jade Hall, the GM webpage: items (with stats), legendary recall, powers, character editor, forge. **Requires Python 3 — see the Jade Hall section below.** |
| `tools\lan_on.bat` / `tools\lan_off.bat` | Turn LAN play on or off (run as administrator). Home network only. |

Restart the server after use for changes to take effect:
```cmd
docker-compose restart fwo-server
```

---

## Daily Usage

```cmd
docker-compose up -d         REM start the server
docker-compose down          REM stop (preserves data)
docker-compose down -v       REM stop AND wipe database (full reset)
recover.bat                  REM run after a crash to unsuspend a stuck account
```

---

## FWO Jade Hall (Optional)

`tools\fwo_jade_hall.py` is a local-only webpage for the GM. Sandbox use only. For each character it has four pages:

- **Items**: search every item in the game and deliver it to the character's bag. Legendary items move ownership the same way the game does.
- **Powers**: learn any power at any rank, including quest powers.
- **Editor**: base stats, unspent points, gold, and every stance, skill and power rank. 1-100 is the normal range; up to 255 is allowed with a warning (255 is the engine's hard limit).
- **Forge**: pick a weapon the character holds and any 5 components from the item list. The old action-tray method (weapon in tray slot 1, components in slots 2-6) also still works.

Every change is checked by reading it back, refuses characters that are logged in, and records an undo on the Debug page.

### One-time setup

Install Python 3 from [python.org](https://www.python.org/downloads/). **Make sure to check "Add python.exe to PATH" during install.**

Then:
```cmd
py -m pip install flask
```

If `python` isn't recognized after install, Windows 11 has a default redirect to the Microsoft Store. Either:
- Use `py` instead of `python` (works without changes), OR
- Open Settings → App execution aliases → toggle off `python.exe` and `python3.exe`

### Running it

Double-click `tools\Start_Jade_Hall.bat`, or:
```cmd
cd C:\fwo-docker\tools
py fwo_jade_hall.py
```

Open `http://localhost:5001` in a browser and pick a character. **Log the character out of the game first**; changes show at the next login.

---

## Upgrading an existing v18 server

You don't need to reinstall: follow `README_UPGRADE_FROM_V18.txt`. Your characters are kept.

---

## Troubleshooting

**Names of other players show as old/wrong characters after a wipe**
The client caches CharID→Name mappings in `userdata\` files. After any DB wipe, delete the contents:
```cmd
del /q "<your-client-folder>\userdata\*"
```

**MOTD shows old text after a server-side change**
The client caches the MOTD in `motd.dat`. Delete it and log in fresh:
```cmd
del "<your-client-folder>\motd.dat"
```

**Account auto-suspends after a server crash**
Run `recover.bat`. Original FWO had this as a cron job; we use a manual command.

**`python` command not recognized on Windows 11**
See the Jade Hall section above.

**Docker Desktop won't start / install fails**
Ensure WSL2 is enabled, Hyper-V is enabled, and your Windows version is 10 build 19041+ or any Windows 11.

---

## Architecture

- **fwo-db**: MySQL 4.1.22 in a container. Inherits from `vettadock/mysql-old:4.1` with FWO-specific config (skip-symbolic-links, old-passwords, query log enabled). The original FWO server binaries are linked against `libmysqlclient.so.10` and only speak the pre-MySQL-4.1 password protocol — running on MySQL 5.5+ caused crashes on inventory queries.

- **fwo-server**: Linux container running the four original FWO server daemons under supervisord (authsys port 7778, wctrlr port 8888, zoneserver UDP 9999, logserver port 5961). Auto-runs idempotent event scripts at startup. (`database\auto_heal_clans_v2.sql` is intentionally empty since v19: images built before v19 still call it.)

- **Database state**: Single-file `BACKUP_v19_complete.sql` is a full snapshot of the FWO game databases (fwsubdevdb, fwworlddevdb, fwcharlog, gmadm) with all schema modifications, MERGE tables, MOTD, unlocked items, and per-character XP baseline baked in. It is v17 (the rare loot-pool system, hero/gold kill rewards, the Golden Silk legendary quest fix, all game events active) plus the v18 patches, plus the v19 fixes (stables, auction slots, power fixes and mods, clan fix, QOL settings). It holds only the game databases; `install.bat` creates the `root` database login the servers use.

---

## Credits

- **Original FWO development team**: Choong Li Mei, Yoke Chin Dan, Terence Tan, Hafiz Awang Pon, Michael Ooi, Kenneth Chieng, Tzu Chjeh (TC) Wu, Jarod Lim, and many others.
- **Ma Wing-shing**: creator of the Fung Wan / Storm Riders IP.
- **Vettabase** for hosting `vettadock/mysql-old:4.1`.
- **Leonce Luc-Lyon** — preservation project maintainer.

---

## License & Distribution

This is a non-commercial preservation project. The original Fung Wan Online IP and Storm Riders franchise belong to their respective owners. Server binaries are redistributed under the assumption that the original game is no longer commercially available and no rights holder is enforcing distribution.
