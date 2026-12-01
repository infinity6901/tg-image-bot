#!/usr/bin/env python3
r"""
Danbooru -> Telegram hourly poster (low-resource edition)
=========================================================

Every INTERVAL_MINUTES (default 60) it picks IMAGES_PER_RUN (default 5) DIFFERENT random
Genshin Impact characters, grabs one fresh image of each from Danbooru, posts them to a
Telegram chat/channel through your bot as one album, then deletes the files. A small JSON
file remembers what was already sent so nothing is ever posted twice.

Built for tiny free hosts:
  * Python 3.8+ standard library only (no pip install, no Pillow, no tqdm).
  * Downloads and uploads are streamed in 64 KB chunks, so RAM use stays small.
  * Disk use is a few MB at most: temp files are removed right after sending (and any
    leftovers from a crashed run are wiped at the next start). The only thing kept is
    data/history.json (~15 bytes per image) and a small data/characters.json cache.

Setup
-----
1. Talk to @BotFather, send /newbot, copy the token.
2. For a channel: add the bot as an ADMIN of the channel with "Post messages" permission.
   For a private chat: send the bot any message first, then use your numeric user id.
3. Set environment variables (or put them in a `.env` file next to this script):

     TELEGRAM_BOT_TOKEN=123456:ABC...
     TELEGRAM_CHAT_ID=@mychannel            # or -1001234567890, or your user id

   Optional (defaults in brackets):
     IMAGES_PER_RUN=5             INTERVAL_MINUTES=60
     RATING=g                     # g,s,q,e or comma list like g,s; "any" = no filter. [g = SFW]
     SEND_AS=photo                # photo = compressed preview, fast; document = original file
     MIN_SCORE=5                  MIN_POSTS=500   # skip characters with fewer posts than this
     REQUIRE_TAGS=solo            # every picked post must have all of these tags
     EXCLUDE_TAGS=ai-generated,ai-assisted,comic,4koma,3koma,2koma   # "none" = no excludes
     GENDER=random                # random: every batch is all-female OR all-male, never mixed
                                  # female | male: always that one;  any: no restriction
     FEMALE_CHANCE=65             # % chance of picking female when GENDER=random (or set MALE_CHANCE;
                                  # 65 matches Genshin's ~2:1 roster; 50 = even coin flip)
     GENDER_MAX_STREAK=2          # max identical genders in a row when GENDER=random (0 = no cap)
     EXTRA_HASHTAGS=              # extra hashtags added to EVERY album caption (default: none). The series
                                  # tag (#genshin_impact, #chainsaw_man, ...) is added automatically, only
                                  # when a character from that series is in the album.
     MIN_ASPECT=0.6               MAX_ASPECT=1.2   # width/height range, keeps the album grid tidy
     CHARACTERS=                  # comma list to restrict/override, e.g. "furina,hu tao,xiao"
     CHARACTER_TAGS=              # extra Danbooru tags per character: "name=tag1|tag2; name2=tag3".
                                  # Merged with the built-in ones (e.g. tsaritsa has 2 tags);
                                  # a name not in the roster is added as a new character.
     FAVORITES=                   # boosted characters, e.g. "furina=3, xiao, hu tao=2" (=weight, default 1).
                                  # Each batch gets a random number of them (see below), the rest of the
                                  # album is filled from the normal pool. Unlike CHARACTERS, this does
                                  # NOT restrict the pool.
     FAVORITES_CHANCE=65          # % of batches that include any favorites at all
     FAVORITES_MIN=1              FAVORITES_MAX=      # favorites per batch: random in [MIN, MAX]
                                  # (MAX empty = half the album, at least 1)
     STRICT_CHARACTER=0           # 1 = only accept posts whose character tags are just the picked
                                  # character (rejects group art / background cameos). Default off.
     GENDER_OVERRIDES=            # fix wrong gender guesses: "kachina=female, xiao=male"
     SCORE_WEIGHT=1               # >0: higher-scored posts are picked more often (weight = score^this).
                                  # 0 = every candidate equally likely. Try 0.5 (gentle) .. 2 (strong).
     ARTIST_CREDIT=1              # 1 = add "🎨 artist" links (to the Danbooru post) under the hashtags
     WALLPAPER_PER_DAY=1          # 0 = off. Uncompressed wallpaper document(s) sent this many times a day
     WALLPAPER_HOUR=9             # time of the first drop (see TZ): 9, 06:30, 6:30 am, 18:45 ... later drops
                                  # are spread evenly through the day
     WALLPAPER_SEND=both          # both = a preview PHOTO album, then the original FILES (named to match);
                                  # document = only the original files
     WALLPAPER_TYPE=pc            # pc = wide (16:9-ish) | mobile = tall (9:16-ish)
     WALLPAPER_COUNT=1            # images per drop (1-5)
     WALLPAPER_MAX_MB=8           # skip originals bigger than this
     WALLPAPER_MIN_PX=1920        # long side must be at least this
     BIRTHDAYS=1                  # 1 = on a character's birthday post a solo spotlight album
     BIRTHDAY_HOUR=8              # time it is posted: 8, 08:15, 8:15 am ...
     BIRTHDAY_MESSAGE=            # first line of the album caption; {name} and {date} are filled in
                                  # (default: "🎂 Happy Birthday, {name}! 🎉")
     BIRTHDAY_IMAGES=5            # images in the spotlight album (1-10)
     HOYOLAB_OFFICIAL=1           # 1 = watch Genshin Impact Official on HoYoLAB for official
                                  # birthday art + quote cards and monthly calendar wallpapers
     HOYOLAB_BIRTHDAYS=1          # 1 = post official HoYoLAB birthday art with <blockquote> quote
     HOYOLAB_CALENDARS=1          # 1 = post official HoYoLAB monthly PC + mobile calendar wallpapers
     HOYOLAB_SPECIALS=1           # 1 = post official holiday/festival art (Lantern Rite, New Year, etc.)
     HOYOLAB_WALLPAPERS=1         # 1 = post official HoYoLAB version wallpaper series packs
     HOYOLAB_UID=1015537          # HoYoLAB official Genshin Impact account UID
     HOYOLAB_INTERVAL_MINUTES=60  # how often --loop checks HoYoLAB for new official posts
     INDEX_POSTS=0                # 1 = keep Female / Male / Other #hashtag index posts up to date
     INDEX_MESSAGE_IDS=           # ids of existing index posts to edit (survives redeploys, see README)
     INDEX_PIN=0                  # 1 = pin the first index post when it is created
     TZ=                          # e.g. Asia/Kolkata: timezone for log times, wallpaper and birthdays
     RUN_MODE=                    # "loop" = behave like --loop when started with no arguments (for hosts
                                  # whose start command cannot be edited). Default: one batch, then exit.
     MAX_MB=10                    # skip files bigger than this (Telegram photo hard limit: 10)
     SELF_UPDATE=0                # 1 = on start (and every SELF_UPDATE_HOURS) download the newest script
                                  # from GitHub, replace this file and restart. For hosts without git.
     SELF_UPDATE_HOURS=6          # how often --loop re-checks for a new version (0 = only at start)
     SELF_UPDATE_URL=             # default: the main branch of infinity6901/tg-image-bot (raw file)
     ADMIN_USER_ID=               # your numeric Telegram user id (or comma list) to enable the interactive
                                  # admin DM dashboard (/start, /status, /post, /pause, /set, /fav, /logs, /update)
     BACKUP_GIST_ID=              # optional private GitHub Gist ID for automatic backup + auto-restore on wipe
     GITHUB_TOKEN=                # GitHub token with 'gist' scope (needed when BACKUP_GIST_ID is set)
     BACKUP_GIST_FILE=bot_backup.json  # filename inside the Gist (use bot1.json / bot2.json for two hosts)
     BACKUP_INTERVAL_HOURS=12     # how often --loop auto-pushes a backup to the Gist (0 = manual /backup only)
     BACKUP_CHAT_ID=              # optional Telegram chat/channel ID for /backup .zip files (default: admin DM)
     DANBOORU_LOGIN= / DANBOORU_API_KEY=    # optional, only if Danbooru rate-limits/blocks you
     DATA_DIR=./data              # put this on a persistent volume if your host has one
     PORT=                        # if set, serves a tiny "ok" page (hosts that need an open
                                  # port / uptime pingers). Hosts that inject PORT work as-is.

Run
---
  python danbooru_tg_bot.py --check      # verify token, chat access and Danbooru reachability
  python danbooru_tg_bot.py --dry-run    # pick + download, but do not send or record anything
  python danbooru_tg_bot.py --once       # one batch now, then exit  (use with cron / schedulers)
  python danbooru_tg_bot.py --loop       # run forever, one batch every INTERVAL_MINUTES
  python danbooru_tg_bot.py --wallpaper pc|mobile   # send one wallpaper drop now and exit
  python danbooru_tg_bot.py --post-index     # publish / refresh the character index posts and exit
  python danbooru_tg_bot.py --check-official # check HoYoLAB now for official birthday/calendar posts

INTERVAL_MINUTES only matters for --loop. With --once the *scheduler* (cron, GitHub Actions'
`schedule:` line, ...) decides how often the script runs.
"""

from __future__ import annotations

import argparse
import copy
import html
import json
import math
import os
import queue
import random
from collections import deque
import re
import shutil
import signal
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Deque, Dict, Iterator, List, Optional, Set, Tuple

# --------------------------------------------------------------------------------------
# Character data (resolved to Danbooru tags, then validated against the live API)
# --------------------------------------------------------------------------------------

GENSHIN_NAMES: List[str] = [
    "Aino", "Albedo", "Alhaitham", "Aloy", "Alyosha", "Amber", "Arataki Itto", "Arlecchino",
    "Baizhu", "Barbara", "Beidou", "Bennett", "Candace", "Charlotte", "Chasca", "Chevreuse",
    "Chiori", "Chongyun", "Citlali", "Clorinde", "Collei", "Columbina", "Cyno", "Dahlia",
    "Dehya", "Diluc", "Diona", "Dori", "Durin", "Emilie", "Escoffier", "Eula", "Faruzan",
    "Fischl", "Flins", "Freminet", "Furina", "Gaming", "Ganyu", "Gorou", "Hu Tao", "Iansan",
    "Ifa", "Illuga", "Ineffa", "Jahoda", "Jean", "Kachina", "Kaedehara Kazuha", "Kaeya",
    "Kamisato Ayaka", "Kamisato Ayato", "Kaveh", "Keqing", "Kinich", "Kirara", "Klee",
    "Kujou Sara", "Kuki Shinobu", "Lan Yan", "Lauma", "Layla", "Linnea", "Lisa", "Lohen",
    "Lynette", "Lyney", "Mavuika", "Mika", "Mitya", "Mona", "Mualani", "Nahida", "Navia",
    "Nefer", "Neuvillette", "Nicole", "Nilou", "Ningguang", "Noelle", "Odette", "Ororon",
    "Prune", "Qiqi", "Raiden Shogun", "Razor", "Rosaria", "Sandrone", "Sangonomiya Kokomi",
    "Sayu", "Sethos", "Shenhe", "Shikanoin Heizou", "Sigewinne", "Skirk", "Sucrose",
    "Tartaglia", "Thoma", "Tighnari", "Aether", "Lumine", "Valeriy", "Varesa", "Varka",
    "Venti", "Vesna", "Vodyanitsa", "Wanderer", "Wriothesley", "Xiangling", "Xianyun",
    "Xiao", "Xilonen", "Xingqiu", "Xinyan", "Yae Miko", "Yanfei", "Yaoyao", "Yelan",
    "Yoimiya", "Yumemizuki Mizuki", "Yun Jin", "Zhongli", "Zibai",
    "Dainsleif", "Dottore", "Guizhong", "Katheryne", "Paimon", "Pantalone", "Pierro",
    "Pulcinella", "Signora", "Tsaritsa", "Capitano",
]

# Characters whose Danbooru tag is NOT simply "<name>_(genshin_impact)", or who people tag under
# several different tags. A character with several tags uses all of them (one is picked at random
# each time). Tags that don't exist or have too few posts are dropped automatically.
# Add your own without touching the code via the CHARACTER_TAGS setting.
BUILTIN_ALIASES: Dict[str, List[str]] = {
    "raiden shogun": ["raiden_shogun"], "yae miko": ["yae_miko"],
    "kamisato ayaka": ["kamisato_ayaka"], "kamisato ayato": ["kamisato_ayato"],
    "kaedehara kazuha": ["kaedehara_kazuha"], "sangonomiya kokomi": ["sangonomiya_kokomi"],
    "arataki itto": ["arataki_itto"], "shikanoin heizou": ["shikanoin_heizou"],
    "kujou sara": ["kujou_sara"], "kuki shinobu": ["kuki_shinobu"],
    "yumemizuki mizuki": ["yumemizuki_mizuki"],
    "tsaritsa": ["anastasya_(genshin_impact)", "tsaritsa_(genshin_impact)"],
    "capitano": ["il_capitano_(genshin_impact)", "capitano_(genshin_impact)"],
    "kokomi": ["sangonomiya_kokomi"], "ayaka": ["kamisato_ayaka"], "kazuha": ["kaedehara_kazuha"],
    "raiden": ["raiden_shogun"], "ei": ["raiden_shogun"],
    "childe": ["tartaglia_(genshin_impact)"], "scaramouche": ["wanderer_(genshin_impact)"],
}

# Character birthdays (month-day), from the in-game profiles as listed by lootbar.gg / techwiser.com
# (two sources agreeing; Sandrone from topuplist.com). Bennett's Feb 29 is celebrated on Feb 28 in
# non-leap years, like the game's birthday mail. Characters whose date I could not confirm are left out.
BIRTHDAYS: Dict[str, str] = {
    "wanderer": "01-03", "alyosha": "02-09", "linnea": "05-23", "jahoda": "01-05", "lan yan": "01-06", "thoma": "01-09",
    "chevreuse": "01-10", "sandrone": "01-13", "columbina": "01-14", "diona": "01-18",
    "citlali": "01-20", "kirara": "01-22", "rosaria": "01-24", "lyney": "02-02",
    "lynette": "02-02", "alhaitham": "02-11", "beidou": "02-14", "varka": "02-17",
    "sangonomiya kokomi": "02-22", "bennett": "02-29", "lauma": "03-01", "qiqi": "03-03",
    "yaoyao": "03-06", "shenhe": "03-10", "xilonen": "03-13", "durin": "03-14", "jean": "03-14",
    "yumemizuki mizuki": "03-16", "noelle": "03-21", "ifa": "03-23", "kamisato ayato": "03-26",
    "sigewinne": "03-30", "ineffa": "04-02", "aloy": "04-04", "dehya": "04-07",
    "charlotte": "04-10", "xianyun": "04-11", "xiao": "04-17", "yelan": "04-20",
    "kachina": "04-22", "baizhu": "04-25", "diluc": "04-30", "candace": "05-03",
    "collei": "05-08", "nefer": "05-09", "zibai": "05-15", "gorou": "05-18", "yun jin": "05-21",
    "dahlia": "05-25", "fischl": "05-27", "sethos": "05-31", "arataki itto": "06-01",
    "paimon": "06-01", "escoffier": "06-08", "lisa": "06-09", "venti": "06-16",
    "yoimiya": "06-21", "cyno": "06-23", "raiden shogun": "06-26", "yae miko": "06-27",
    "barbara": "07-05", "kaveh": "07-09", "kujou sara": "07-14", "hu tao": "07-15",
    "tartaglia": "07-20", "shikanoin heizou": "07-24", "klee": "07-27", "kuki shinobu": "07-27",
    "yanfei": "07-28", "mualani": "08-03", "iansan": "08-08", "amber": "08-10", "mika": "08-11",
    "navia": "08-16", "chiori": "08-17", "faruzan": "08-20", "arlecchino": "08-22",
    "ningguang": "08-26", "mavuika": "08-28", "mona": "08-31", "chongyun": "09-07",
    "razor": "09-09", "albedo": "09-13", "clorinde": "09-20", "aino": "09-21", "emilie": "09-22",
    "freminet": "09-24", "kamisato ayaka": "09-28", "xingqiu": "10-09", "furina": "10-13",
    "ororon": "10-14", "xinyan": "10-16", "sayu": "10-19", "eula": "10-25", "nahida": "10-27",
    "kaedehara kazuha": "10-29", "flins": "10-31", "xiangling": "11-02", "skirk": "11-05",
    "kinich": "11-11", "varesa": "11-15", "keqing": "11-20", "wriothesley": "11-23",
    "sucrose": "11-26", "kaeya": "11-30", "ganyu": "12-02", "nilou": "12-03", "chasca": "12-10",
    "neuvillette": "12-18", "layla": "12-19", "dori": "12-21", "gaming": "12-22",
    "illuga": "12-23", "tighnari": "12-29", "zhongli": "12-31",
    "vesna": "02-04", "mitya": "02-08", "odette": "02-20", "valeriy": "03-24",
    "vodyanitsa": "03-29", "lohen": "04-03", "nicole": "09-29", "prune": "11-20",
}

# Used only if the Danbooru tag lookup fails and there is no cache yet.
FALLBACK_TAGS: List[str] = [
    "furina_(genshin_impact)", "raiden_shogun", "hu_tao_(genshin_impact)", "ganyu_(genshin_impact)",
    "nahida_(genshin_impact)", "keqing_(genshin_impact)", "zhongli_(genshin_impact)",
    "xiao_(genshin_impact)", "kamisato_ayaka", "yae_miko", "klee_(genshin_impact)",
    "venti_(genshin_impact)", "nilou_(genshin_impact)", "yelan_(genshin_impact)",
    "sangonomiya_kokomi", "mona_(genshin_impact)", "eula_(genshin_impact)",
    "shenhe_(genshin_impact)", "lumine_(genshin_impact)", "navia_(genshin_impact)",
    "arlecchino_(genshin_impact)", "clorinde_(genshin_impact)", "wanderer_(genshin_impact)",
    "kaedehara_kazuha", "mualani_(genshin_impact)", "xianyun_(genshin_impact)",
]

POST_FIELDS = (
    "id,md5,file_ext,file_size,file_url,large_file_url,image_width,image_height,"
    "rating,score,tag_string,tag_string_character,tag_string_copyright,tag_string_artist,is_deleted,is_banned"
)
GENSHIN_LOWER = {n.lower() for n in GENSHIN_NAMES}
IMAGE_EXTS = {"jpg", "jpeg", "png", "webp"}
UA = "danbooru-tg-bot/1.0 (+personal hobby bot)"
STOP = threading.Event()
WAKE = threading.Event()
ADMIN_ACTIONS: "queue.Queue[Tuple[str, dict]]" = queue.Queue()
LOG_RING: "deque[str]" = deque(maxlen=200)
SESSION_STATS: Dict[str, object] = {
    "started_at": time.time(),
    "sent": 0,
    "batches": 0,
    "errors": 0,
    "next_run": 0.0,
    "busy": "",
    "chat_name": "",
}


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------

def log(msg: str) -> None:
    for env_k in ("TELEGRAM_BOT_TOKEN", "GITHUB_TOKEN"):
        secret = os.environ.get(env_k, "")
        if secret:
            msg = msg.replace(secret, "***")
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    LOG_RING.append(line)
    print(line, flush=True)


def load_env_file(path: Path) -> None:
    """Minimal .env loader (KEY=VALUE, # comments, optional quotes). Real env vars win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip()
        if val[:1] in ("'", '"') and val.find(val[0], 1) > 0:
            val = val[1:val.find(val[0], 1)]            # quoted: take what is inside, ignore a trailing comment
        else:
            val = re.split(r"(?:^|\s)#", val, maxsplit=1)[0].strip()   # "KEY=   # note" -> empty
        # Real env vars win, except TZ: container panels (Pterodactyl and friends) inject TZ=UTC into every
        # server, which would silently shadow the TZ line the user put in .env.
        if key and (key not in os.environ or key == "TZ"):
            os.environ[key] = val


def env_int(name: str, default: int, lo: int = 0, hi: int = 10**9) -> int:
    try:
        return max(lo, min(hi, int(os.environ.get(name, "").strip() or default)))
    except ValueError:
        return default


def env_float(name: str, default: float, lo: Optional[float] = None, hi: Optional[float] = None) -> float:
    try:
        raw = os.environ.get(name, "").strip()
        val = float(raw) if raw else float(default)
        if not math.isfinite(val):
            return float(default)
        if lo is not None and val < lo:
            val = lo
        if hi is not None and val > hi:
            val = hi
        return val
    except ValueError:
        return float(default)


def env_list(name: str, default: str) -> List[str]:
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        raw = default                    # unset or empty (e.g. an empty GitHub variable) -> default
    elif raw.lower() == "none":
        raw = ""                         # explicit "none" -> empty list
    return [t.strip().lower() for t in re.split(r"[,\s]+", raw) if t.strip()]


def parse_clock(name: str, default_min: int) -> int:
    """Time of day from an env var -> minutes after midnight.
    Accepts 9, 09:30, 6:30, 6.30, 6:30 am, 6:30pm, 18:45, 12 am (midnight), 12 pm (noon)."""
    raw = (os.environ.get(name) or "").strip().lower()
    if not raw:
        return default_min
    m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?\s*([ap])?\.?(?:m\.?)?", raw)
    if m:
        hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        if minute < 60:
            if ampm and 1 <= hour <= 12:
                return (hour % 12 + (12 if ampm == "p" else 0)) * 60 + minute
            if not ampm and hour <= 23:
                return hour * 60 + minute
    log(f"[WARN] {name}='{raw}' is not a time (use 9, 06:30, 6:30 am or 18:45); "
        f"using {default_min // 60:02d}:{default_min % 60:02d}")
    return default_min


def _parse_hhmm(raw: str) -> Optional[int]:
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})", raw.strip())
    if not m:
        return None
    hh, mm = int(m.group(1)), int(m.group(2))
    if 0 <= hh <= 23 and 0 <= mm <= 59:
        return hh * 60 + mm
    return None


def parse_schedule_slots(raw: str) -> List[dict]:
    """Parse '08:00=genshin:5, 13:00=characters:3, 21:30=highres' into sorted slot dicts.
    Rejects duplicate HH:MM times with a warning (R3-07)."""
    slots: List[dict] = []
    seen_times: Set[str] = set()
    for entry in re.split(r"[,;\n]+", raw or ""):
        entry = entry.strip()
        if not entry or "=" not in entry:
            continue
        t_part, _, spec = entry.partition("=")
        mins = _parse_hhmm(t_part)
        if mins is None:
            continue
        t_str = f"{mins // 60:02d}:{mins % 60:02d}"
        if t_str in seen_times:
            log(f"[WARN] duplicate SCHEDULE_SLOTS time '{t_str}' ignored")
            continue
        seen_times.add(t_str)
        prof_part, _, cnt_part = spec.strip().partition(":")
        prof = prof_part.strip().lower() or "genshin"
        cnt = int(cnt_part.strip()) if cnt_part.strip().isdigit() else 0
        slots.append({"min": mins, "time": t_str, "profile": prof, "count": cnt})
    slots.sort(key=lambda s: s["min"])
    return slots


def parse_quiet_hours(raw: str) -> Optional[Tuple[int, int]]:
    """Parse '23:30-07:00' -> (1410, 420), or None."""
    txt = (raw or "").strip()
    if not txt or "-" not in txt:
        return None
    a, _, b = txt.partition("-")
    start, end = _parse_hhmm(a), _parse_hhmm(b)
    if start is None or end is None or start == end:
        return None
    return (start, end)


def in_quiet_hours(qh: Optional[Tuple[int, int]], now_min: Optional[int] = None) -> bool:
    if not qh:
        return False
    if now_min is None:
        lt = time.localtime()
        now_min = lt.tm_hour * 60 + lt.tm_min
    start, end = qh
    if start < end:
        return start <= now_min < end
    return now_min >= start or now_min < end


def _daily_posted_count(state: State, today: Optional[str] = None) -> int:
    d = today or local_today()
    rec = state.get("daily_counts")
    if isinstance(rec, dict) and rec.get("date") == d:
        return int(rec.get("count") or 0)
    return 0


def _bump_daily_posted(state: State, n: int, today: Optional[str] = None) -> int:
    if n <= 0:
        return _daily_posted_count(state, today)
    d = today or local_today()

    def _upd(data: Dict[str, object]) -> int:
        rec = data.get("daily_counts")
        cur = int(rec.get("count") or 0) if isinstance(rec, dict) and rec.get("date") == d else 0
        new_c = cur + n
        data["daily_counts"] = {"date": d, "count": new_c}
        return new_c

    return int(state.update(_upd))


def _daily_remaining(cfg: Config, state: Optional[State], today: Optional[str] = None) -> Optional[int]:
    """Return remaining posts allowed today under global DAILY_POST_LIMIT, or None if unlimited (R3-09)."""
    limit = int(getattr(cfg, "daily_limit", 0) or 0)
    if limit <= 0 or state is None:
        return None
    return max(0, limit - _daily_posted_count(state, today))


def _init_scheduler_slots_for_day(cfg: Config, state: State, d: str, now_min: int) -> dict:
    """Initialize daily scheduler_slots applying explicit MISSED_SLOT_POLICY (skip|latest|catchup) (R3-10)."""
    policy = str(getattr(cfg, "missed_slot_policy", "skip") or "skip").strip().lower()
    past = [s["time"] for s in cfg.schedule_slots if s["min"] < now_min]
    if policy == "catchup":
        skipped: List[str] = []
    elif policy == "latest":
        skipped = past[:-1] if len(past) > 1 else []
    else:  # "skip" (default safe policy)
        skipped = list(past)
    sched = {
        "date": d,
        "done": [],
        "skipped": skipped,
        "awaiting_approval": [],
        "progress": {},
        "policy": policy,
    }
    state.set("scheduler_slots", sched)
    return sched


def _due_schedule_slot(cfg: Config, state: State, now_min: Optional[int] = None,
                       today: Optional[str] = None) -> Optional[dict]:
    """Return the earliest uncompleted/unskipped/non-awaiting slot whose time has arrived today (R3-03, R3-04, R3-10)."""
    if not cfg.schedule_slots:
        return None
    d = today or local_today()
    if now_min is None:
        lt = time.localtime()
        now_min = lt.tm_hour * 60 + lt.tm_min
    sched = state.get("scheduler_slots")
    if not isinstance(sched, dict) or sched.get("date") != d:
        sched = _init_scheduler_slots_for_day(cfg, state, d, now_min)
    blocked = (
        set(sched.get("done") or [])
        | set(sched.get("skipped") or [])
        | set(sched.get("awaiting_approval") or [])
    )
    progress = sched.get("progress") if isinstance(sched.get("progress"), dict) else {}
    for slot in cfg.schedule_slots:
        t = slot["time"]
        if t not in blocked and now_min >= slot["min"]:
            out = dict(slot)
            req = int(slot.get("count") or cfg.count)
            prog = progress.get(t) if isinstance(progress.get(t), dict) else {}
            delivered = int(prog.get("delivered") or 0)
            out["requested"] = req
            out["delivered"] = delivered
            out["remaining"] = max(1, req - delivered)
            return out
    return None


def _record_schedule_slot_progress(
    state: State,
    slot_time: str,
    requested: int,
    delivered_delta: int,
    today: Optional[str] = None,
) -> dict:
    """Persist per-slot requested/delivered/remaining counts; mark done ONLY when target reached (R3-03)."""
    d = today or local_today()

    def _upd(data: Dict[str, object]) -> dict:
        sched = data.get("scheduler_slots")
        if not isinstance(sched, dict) or sched.get("date") != d:
            sched = {"date": d, "done": [], "skipped": [], "awaiting_approval": [], "progress": {}}
        prog_map = sched.get("progress")
        if not isinstance(prog_map, dict):
            prog_map = {}
        cur = prog_map.get(slot_time)
        if not isinstance(cur, dict):
            cur = {"requested": max(1, int(requested)), "delivered": 0}
        req = max(1, int(cur.get("requested") or requested))
        deliv = int(cur.get("delivered") or 0) + max(0, int(delivered_delta))
        rem = max(0, req - deliv)
        status = "done" if rem == 0 else "partial"
        rec = {"requested": req, "delivered": deliv, "remaining": rem, "status": status}
        prog_map[slot_time] = rec
        sched["progress"] = prog_map
        if status == "done":
            done = list(sched.get("done") or [])
            if slot_time not in done:
                done.append(slot_time)
            sched["done"] = done
            awaiting = [t for t in (sched.get("awaiting_approval") or []) if t != slot_time]
            sched["awaiting_approval"] = awaiting
        data["scheduler_slots"] = sched
        return rec

    return dict(state.update(_upd))


def _mark_schedule_slot(state: State, slot_time: str, kind: str = "done", today: Optional[str] = None) -> None:
    d = today or local_today()

    def _upd(data: Dict[str, object]) -> None:
        sched = data.get("scheduler_slots")
        if not isinstance(sched, dict) or sched.get("date") != d:
            sched = {"date": d, "done": [], "skipped": [], "awaiting_approval": [], "progress": {}}
        bucket = list(sched.get(kind) or [])
        if slot_time not in bucket:
            bucket.append(slot_time)
        sched[kind] = bucket
        if kind in ("done", "skipped"):
            sched["awaiting_approval"] = [t for t in (sched.get("awaiting_approval") or []) if t != slot_time]
        data["scheduler_slots"] = sched

    state.update(_upd)


def _sync_slot_approval_state(state: State, slot_time: str, today: Optional[str] = None) -> None:
    """When no pending approvals remain for slot_time, move it out of awaiting_approval -> done (R3-04)."""
    if not slot_time:
        return
    d = today or local_today()

    def _upd(data: Dict[str, object]) -> None:
        aps = data.get("approvals")
        still_pending = False
        if isinstance(aps, dict):
            for rec in aps.values():
                if isinstance(rec, dict) and rec.get("slot_time") == slot_time:
                    still_pending = True
                    break
        if still_pending:
            return
        sched = data.get("scheduler_slots")
        if not isinstance(sched, dict) or sched.get("date") != d:
            return
        if slot_time in (sched.get("awaiting_approval") or []):
            sched["awaiting_approval"] = [t for t in (sched.get("awaiting_approval") or []) if t != slot_time]
            done = list(sched.get("done") or [])
            if slot_time not in done:
                done.append(slot_time)
            sched["done"] = done
            data["scheduler_slots"] = sched

    state.update(_upd)


class Config:
    def __init__(self) -> None:
        e = os.environ.get
        self.token = (e("TELEGRAM_BOT_TOKEN") or "").strip()
        self.chat_id = (e("TELEGRAM_CHAT_ID") or "").strip()
        self.count = env_int("IMAGES_PER_RUN", 5, 1, 10)
        self.interval = env_int("INTERVAL_MINUTES", 60, 1, 24 * 60)
        self.schedule_slots = parse_schedule_slots(e("SCHEDULE_SLOTS") or "")
        self.quiet_hours = parse_quiet_hours(e("QUIET_HOURS") or "")
        self.daily_limit = env_int("DAILY_POST_LIMIT", 0, 0, 500)
        msp = (e("MISSED_SLOT_POLICY") or "skip").strip().lower()
        self.missed_slot_policy = msp if msp in ("skip", "latest", "catchup") else "skip"
        self.send_as = (e("SEND_AS") or "photo").strip().lower()
        if self.send_as not in ("photo", "document"):
            self.send_as = "photo"
        rating = (e("RATING") or "g").strip().lower()
        words = {"general": "g", "safe": "g", "sfw": "g", "sensitive": "s", "questionable": "q", "explicit": "e"}
        self.ratings: List[str] = []
        if rating not in ("any", "all"):
            for tok in re.split(r"[,\s]+", rating):
                tok = words.get(tok, tok)
                if tok in ("g", "s", "q", "e") and tok not in self.ratings:
                    self.ratings.append(tok)
            if not self.ratings:                      # a typo must never mean "everything"
                log(f"[WARN] RATING '{rating}' has no valid rating (g, s, q, e, any); using g")
                self.ratings = ["g"]
        self.min_score = env_int("MIN_SCORE", 5, -1000)
        self.min_posts = env_int("MIN_POSTS", 500)
        req = env_list("REQUIRE_TAGS", "solo")
        self.require = {t for t in req if not t.startswith("-") and ":" not in t}
        self.exclude = set(env_list("EXCLUDE_TAGS", "ai-generated,ai-assisted,comic,4koma,3koma,2koma"))
        self.exclude |= {t[1:] for t in req if t.startswith("-") and len(t) > 1}   # "-tag" = exclude
        ignored = [t for t in req if ":" in t]
        if ignored:  # metatags (rating:g, order:...) can't be matched against a post's tag list
            log(f"[WARN] REQUIRE_TAGS ignores metatags: {', '.join(ignored)} (use RATING for ratings)")
        self.gender = (e("GENDER") or "random").strip().lower()
        if self.gender not in ("random", "female", "male", "any"):
            self.gender = "random"
        if (e("FEMALE_CHANCE") or "").strip():
            self.female_chance = env_int("FEMALE_CHANCE", 65, 0, 100)
        elif (e("MALE_CHANCE") or "").strip():
            self.female_chance = 100 - env_int("MALE_CHANCE", 35, 0, 100)
        else:
            self.female_chance = 65
        self.gender_max_streak = env_int("GENDER_MAX_STREAK", 2, 0, 100)
        tags = (e("EXTRA_HASHTAGS") or "").strip()
        self.hashtags = "" if tags.lower() == "none" else tags
        self.min_aspect = env_float("MIN_ASPECT", 0.6, lo=0.05, hi=20.0)
        self.max_aspect = env_float("MAX_ASPECT", 1.2, lo=self.min_aspect, hi=20.0)
        self.base_alias_text = e("CHARACTER_TAGS") or ""
        self.alias_text = self.base_alias_text
        self.only_chars = [c.strip() for c in (e("CHARACTERS") or "").split(",") if c.strip()]
        self.active_profile = (e("ACTIVE_PROFILE") or "genshin").strip().lower() or "genshin"
        self.approval_mode = (e("APPROVAL_MODE") or "auto").strip().lower()
        if self.approval_mode not in ("auto", "manual"):
            self.approval_mode = "auto"
        self.score_power = env_float("SCORE_WEIGHT", 1.0, lo=0.0, hi=10.0)
        self.artist_credit = (e("ARTIST_CREDIT") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.wp_per_day = env_int("WALLPAPER_PER_DAY", 1, 0, 6)
        self.wp_minute = parse_clock("WALLPAPER_HOUR", 9 * 60)          # minutes after midnight
        self.wp_type = (e("WALLPAPER_TYPE") or "pc").strip().lower()
        if self.wp_type not in ("pc", "mobile"):
            self.wp_type = "pc"
        self.wp_count = env_int("WALLPAPER_COUNT", 1, 1, 5)
        self.wp_send = (e("WALLPAPER_SEND") or "both").strip().lower()
        if self.wp_send not in ("both", "document"):
            self.wp_send = "both"
        self.wp_max_bytes = int(env_float("WALLPAPER_MAX_MB", 8, lo=0.5, hi=50.0) * 1024 * 1024)
        self.wp_min_px = env_int("WALLPAPER_MIN_PX", 1920, 0, 20000)
        self.birthdays = (e("BIRTHDAYS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.bday_minute = parse_clock("BIRTHDAY_HOUR", 8 * 60)
        self.bday_message = (e("BIRTHDAY_MESSAGE") or "🎂 Happy Birthday, {name}! 🎉").strip()
        self.bday_count = env_int("BIRTHDAY_IMAGES", 5, 1, 10)
        self.hoyolab_official = (e("HOYOLAB_OFFICIAL") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_birthdays = (e("HOYOLAB_BIRTHDAYS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_calendars = (e("HOYOLAB_CALENDARS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_specials = (e("HOYOLAB_SPECIALS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_wallpapers = (e("HOYOLAB_WALLPAPERS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_uid = (e("HOYOLAB_UID") or "1015537").strip()
        self.hoyolab_interval = env_int("HOYOLAB_INTERVAL_MINUTES", 60, 5, 24 * 60)
        self.index_posts = (e("INDEX_POSTS") or "0").strip().lower() in ("1", "true", "yes", "on")
        self.index_ids = [int(x) for x in re.findall(r"\d+", e("INDEX_MESSAGE_IDS") or "")]
        self.index_pin = (e("INDEX_PIN") or "0").strip().lower() in ("1", "true", "yes", "on")
        self.strict_char = (e("STRICT_CHARACTER") or "").strip().lower() in ("1", "true", "yes", "on")
        self.gender_overrides = parse_gender_overrides(e("GENDER_OVERRIDES") or "")
        self.favorites = parse_favorites(e("FAVORITES") or "")
        self.fav_chance = env_int("FAVORITES_CHANCE", 65, 0, 100)
        self.fav_min = env_int("FAVORITES_MIN", 1, 0, 10)
        self.fav_max = env_int("FAVORITES_MAX", max(1, self.count // 2), 0, 10)
        self.max_history = env_int("MAX_HISTORY", 50000, 1000, 500000)
        self.max_bytes = int(max(0.1, env_float("MAX_MB", 10.0)) * 1024 * 1024)
        if self.send_as == "photo":
            self.max_bytes = min(self.max_bytes, 10 * 1024 * 1024)  # Telegram's photo limit
        self.login = (e("DANBOORU_LOGIN") or "").strip()
        self.api_key = (e("DANBOORU_API_KEY") or "").strip()
        self.data_dir = Path(e("DATA_DIR") or Path(__file__).resolve().parent / "data")
        self.danbooru = (e("DANBOORU_URL") or "https://danbooru.donmai.us").rstrip("/")
        self.tg_api = (e("TELEGRAM_API") or "https://api.telegram.org").rstrip("/")
        self.port = env_int("PORT", 0, 0, 65535)
        self.admin_ids = {int(x) for x in re.findall(r"\d+", e("ADMIN_USER_ID") or "")}
        self.backup_gist_id = (e("BACKUP_GIST_ID") or "").strip().rstrip("/").rsplit("/", 1)[-1]
        self.github_token = (e("GITHUB_TOKEN") or "").strip()
        self.backup_gist_file = (e("BACKUP_GIST_FILE") or "bot_backup.json").strip() or "bot_backup.json"
        self.backup_hours = env_float("BACKUP_INTERVAL_HOURS", 12.0)
        self.backup_chat_id = (e("BACKUP_CHAT_ID") or "").strip()
        self.max_attempts = self.count * 10  # character tries per batch before giving up

    def check_telegram(self) -> None:
        if not self.token or not self.chat_id:
            sys.exit("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (env vars or .env file).")


# --------------------------------------------------------------------------------------
# HTTP (stdlib only, retries, streaming)
# --------------------------------------------------------------------------------------

class TooBig(Exception):
    pass


class TelegramError(Exception):
    def __init__(self, code: int, desc: str, ambiguous: bool = False) -> None:
        super().__init__(f"Telegram error {code}: {desc}")
        self.code = code
        self.desc = desc
        self.ambiguous = ambiguous


_TG_WRITE_METHODS = {"sendPhoto", "sendDocument", "sendMediaGroup", "sendMessage"}
_TG_MEDIA_400_HINTS = (
    "image_process_failed", "photo_invalid_dimensions", "photo_ext_invalid",
    "photo_save_file_invalid", "wrong file identifier", "file is too big",
    "failed to get http url content", "media_invalid", "wrong type of the web page content",
)


def _is_permanent_media_error(exc: TelegramError) -> bool:
    """True only for post-specific invalid media 400s (never 403/permission/chat errors)."""
    if exc.ambiguous or exc.code != 400:
        return False
    low = exc.desc.lower()
    return any(h in low for h in _TG_MEDIA_400_HINTS)


def _danbooru_headers(cfg: Config, accept: str = "application/json") -> Dict[str, str]:
    h = {"User-Agent": UA, "Accept": accept, "Referer": cfg.danbooru + "/"}
    if cfg.login and cfg.api_key:
        h["Authorization"] = "Basic " + base64.b64encode(f"{cfg.login}:{cfg.api_key}".encode()).decode()
    return h


def dan_get_json(cfg: Config, path: str, params: Dict[str, str], retries: int = 3):
    url = f"{cfg.danbooru}/{path}?{urllib.parse.urlencode(params)}"
    last: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=_danbooru_headers(cfg))
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in (429, 500, 502, 503, 504):
                break
            wait = int(exc.headers.get("Retry-After", "0") or 0) or 3 * (attempt + 1)
            time.sleep(min(wait, 30))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Danbooru request failed ({path}): {last}")


def download_file(cfg: Config, url: str, dest: Path, max_bytes: int, retries: int = 2) -> None:
    """Stream `url` to `dest`; verifies size cap, completeness and image magic bytes."""
    last: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=_danbooru_headers(cfg, "image/*,*/*"))
            with urllib.request.urlopen(req, timeout=60) as r:
                declared = r.headers.get("Content-Length")
                if declared and int(declared) > max_bytes:
                    raise TooBig(f"{int(declared) / 1048576:.1f} MB")
                total = 0
                with open(dest, "wb") as f:
                    while True:
                        chunk = r.read(65536)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > max_bytes:
                            raise TooBig(f">{max_bytes / 1048576:.0f} MB")
                        f.write(chunk)
                if declared and total != int(declared):
                    raise IOError(f"truncated download ({total}/{declared} bytes)")
            with open(dest, "rb") as f:
                head = f.read(12)
            ok = head[:3] == b"\xff\xd8\xff" or head[:8] == b"\x89PNG\r\n\x1a\n" or \
                (head[:4] == b"RIFF" and head[8:12] == b"WEBP")
            if not ok:
                raise IOError("response is not a JPEG/PNG/WEBP image")
            return
        except TooBig:
            dest.unlink(missing_ok=True)
            raise
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in (429, 500, 502, 503, 504):
                break
            time.sleep(3 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    dest.unlink(missing_ok=True)
    raise RuntimeError(f"download failed: {last}")


# --------------------------------------------------------------------------------------
# Telegram (multipart streamed from disk)
# --------------------------------------------------------------------------------------

def _multipart(fields: Dict[str, str], files: List[Tuple[str, str, Path]]):
    boundary = "----dtg" + uuid.uuid4().hex
    parts: List[object] = []
    for k, v in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8")
        )
    for field, filename, path in files:
        parts.append(
            (f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
             f"Content-Type: application/octet-stream\r\n\r\n").encode("utf-8")
        )
        parts.append(path)
        parts.append(b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    length = sum(len(p) if isinstance(p, bytes) else p.stat().st_size for p in parts)  # type: ignore[arg-type]

    def gen() -> Iterator[bytes]:
        for p in parts:
            if isinstance(p, bytes):
                yield p
            else:
                with open(p, "rb") as fh:  # type: ignore[arg-type]
                    while True:
                        chunk = fh.read(65536)
                        if not chunk:
                            break
                        yield chunk

    return gen, length, boundary


def tg_call(cfg: Config, method: str, fields: Dict[str, str],
            files: Optional[List[Tuple[str, str, Path]]] = None):
    url = f"{cfg.tg_api}/bot{cfg.token}/{method}"
    is_write = method in _TG_WRITE_METHODS
    last_err: Optional[TelegramError] = None
    for attempt in range(4):
        if files:
            gen, length, boundary = _multipart(fields, files)
            body: object = gen()
            headers = {"Content-Type": f"multipart/form-data; boundary={boundary}",
                       "Content-Length": str(length)}
        else:
            body = urllib.parse.urlencode(fields).encode()
            headers = {"Content-Type": "application/x-www-form-urlencoded"}
        headers["User-Agent"] = UA
        try:
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")  # type: ignore[arg-type]
            with urllib.request.urlopen(req, timeout=180) as r:
                resp = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                resp = json.loads(exc.read().decode("utf-8"))
            except Exception:
                resp = {"ok": False, "error_code": exc.code, "description": f"HTTP {exc.code}"}
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = TelegramError(0, f"network error: {exc}", ambiguous=is_write)
            if is_write:
                raise last_err                        # avoid duplicate sends on timeout/reset
            time.sleep(3 * (attempt + 1))
            continue
        if resp.get("ok"):
            return resp.get("result")
        code = int(resp.get("error_code") or 0)
        desc = str(resp.get("description") or "unknown error")
        last_err = TelegramError(code, desc, ambiguous=(is_write and code >= 500))
        if code == 429:
            time.sleep(min(int((resp.get("parameters") or {}).get("retry_after", 5)) + 1, 60))
            continue
        if code >= 500:
            if is_write:
                raise last_err                        # 5xx on write may have already delivered
            time.sleep(3 * (attempt + 1))
            continue
        raise last_err  # 4xx: retrying will not help
    raise last_err or TelegramError(0, "failed", ambiguous=is_write)


# --------------------------------------------------------------------------------------
# History (what was already sent)
# --------------------------------------------------------------------------------------

def _atomic_write_json(path: Path, obj: object) -> None:
    """Write JSON via a unique sibling temp file + os.replace so concurrent writes never collide."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, separators=(",", ":"))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)


class History:
    def __init__(self, path: Path, max_entries: int = 50000) -> None:
        self.path = path
        self.max_entries = max(100, int(max_entries))
        self._lock = threading.RLock()
        self.ids: Set[int] = set()
        self.md5: Set[str] = set()
        self._id_order: Deque[int] = deque()
        self._md5_order: Deque[str] = deque()
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                raw_ids = [int(i) for i in data.get("ids", [])][-self.max_entries:]
                raw_md5 = [str(m) for m in data.get("md5", []) if m][-self.max_entries:]
                self.ids = set(raw_ids)
                self.md5 = set(raw_md5)
                self._id_order = deque(raw_ids)
                self._md5_order = deque(raw_md5)
            except Exception as exc:
                backup = path.with_suffix(f".corrupt.{int(time.time())}")
                shutil.copy2(path, backup)
                log(f"[WARN] history file unreadable ({exc}); kept a copy at {backup.name}, starting fresh")

    def seen(self, post_id: int, md5: str) -> bool:
        with self._lock:
            return post_id in self.ids or (bool(md5) and md5 in self.md5)

    def _append_pair(self, post_id: int, md5: str) -> None:
        if post_id not in self.ids:
            self.ids.add(post_id)
            self._id_order.append(post_id)
            while len(self._id_order) > self.max_entries:
                evicted = self._id_order.popleft()
                self.ids.discard(evicted)
        if md5 and md5 not in self.md5:
            self.md5.add(md5)
            self._md5_order.append(md5)
            while len(self._md5_order) > self.max_entries:
                evicted_m = self._md5_order.popleft()
                self.md5.discard(evicted_m)

    def add(self, post_id: int, md5: str) -> None:
        with self._lock:
            self._append_pair(post_id, md5)
            self._save()

    def add_many(self, pairs: List[Tuple[int, str]]) -> None:
        with self._lock:
            for post_id, md5 in pairs:
                self._append_pair(post_id, md5)
            self._save()                                  # one disk write for the whole album

    def _save(self) -> None:
        _atomic_write_json(self.path, {"ids": list(self._id_order), "md5": list(self._md5_order)})


class State:
    """Thread-safe key/value store (data/state.json) for schedules, overrides, and index post ids."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.RLock()
        self.fresh = not path.is_file()                  # True after a redeploy wiped data/
        self.data: Dict[str, object] = {}
        if not self.fresh:
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(loaded, dict):
                    raise ValueError("state root is not a JSON object")
                self.data = loaded
            except Exception as exc:
                backup = path.with_suffix(f".corrupt.{int(time.time())}")
                try:
                    shutil.copy2(path, backup)
                except OSError:
                    pass
                log(f"[WARN] state file unreadable ({exc}); kept a copy at {backup.name}, starting fresh")
                self.data = {}

    def get(self, key: str, default=None):
        with self._lock:
            return copy.deepcopy(self.data.get(key, default))

    def set(self, key: str, value) -> None:
        with self._lock:
            self.data[key] = copy.deepcopy(value)
            try:
                _atomic_write_json(self.path, self.data)
            except OSError as exc:
                log(f"[ERROR] failed to save state.json ({key}): {exc}")

    def update(self, fn) -> object:
        """Atomically read-modify-write the entire state dict under lock."""
        with self._lock:
            result = fn(self.data)
            try:
                _atomic_write_json(self.path, self.data)
            except OSError as exc:
                log(f"[ERROR] failed to save state.json (update): {exc}")
            return copy.deepcopy(result)


STATE_SCHEMA_VERSION = 2
JOB_TYPES = ("DISCOVER", "PUBLISH", "RETRY", "BACKUP", "RESTORE", "MAINTENANCE")
MAX_JOB_HISTORY = 50


def _safe_schema_version(val: object) -> Optional[int]:
    """Parse schema_version defensively without raising ValueError/TypeError (R3-02)."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        s = val.strip()
        if s.isdigit():
            return int(s)
    return None


def _default_state_sections(data: Dict[str, object]) -> List[str]:
    """Normalize required vNext schema_version=2 sections and nested containers by type (R3-02, 4.3).
    Returns a list of repaired field paths."""
    repaired: List[str] = []
    if _safe_schema_version(data.get("schema_version")) is None:
        if "schema_version" in data:
            repaired.append("schema_version")
        data["schema_version"] = STATE_SCHEMA_VERSION

    jobs = data.get("jobs")
    if not isinstance(jobs, dict):
        if "jobs" in data:
            repaired.append("jobs")
        jobs = {}
    for sub in ("pending", "completed", "failed"):
        if not isinstance(jobs.get(sub), list):
            if sub in jobs:
                repaired.append(f"jobs.{sub}")
            jobs[sub] = []
    data["jobs"] = jobs

    q = data.get("queue")
    if not isinstance(q, dict):
        if "queue" in data:
            repaired.append("queue")
        q = {}
    for sub in ("pending", "processing", "completed", "failed"):
        if not isinstance(q.get(sub), list):
            if sub in q:
                repaired.append(f"queue.{sub}")
            q[sub] = []
    data["queue"] = q

    mon = data.get("monitoring")
    if not isinstance(mon, dict):
        if "monitoring" in data:
            repaired.append("monitoring")
        mon = {}
    for sub in ("last_success", "last_errors", "alert_ts"):
        if not isinstance(mon.get(sub), dict):
            if sub in mon:
                repaired.append(f"monitoring.{sub}")
            mon[sub] = {}
    cf = mon.get("consecutive_failures")
    if isinstance(cf, bool) or not isinstance(cf, int):
        if "consecutive_failures" in mon:
            repaired.append("monitoring.consecutive_failures")
        mon["consecutive_failures"] = 0
    data["monitoring"] = mon

    for dict_sec in ("approvals", "confirmations"):
        if dict_sec in data and not isinstance(data.get(dict_sec), dict):
            repaired.append(dict_sec)
            data[dict_sec] = {}

    an = data.get("analytics")
    if an is not None:
        if not isinstance(an, dict):
            repaired.append("analytics")
            data["analytics"] = {"daily": {}}
        elif "daily" in an and not isinstance(an.get("daily"), dict):
            repaired.append("analytics.daily")
            an["daily"] = {}

    return repaired


def validate_state_schema(data: object) -> bool:
    """Validate that state is a dict with required vNext.1 top-level & nested containers (R3-02, 4.3)."""
    if not isinstance(data, dict):
        return False
    ver = _safe_schema_version(data.get("schema_version"))
    if ver is None or ver < STATE_SCHEMA_VERSION:
        return False
    for sec in ("jobs", "queue", "monitoring"):
        if not isinstance(data.get(sec), dict):
            return False
    for sub in ("pending", "completed", "failed"):
        if not isinstance(data["jobs"].get(sub), list):
            return False
    for sub in ("pending", "processing", "completed", "failed"):
        if not isinstance(data["queue"].get(sub), list):
            return False
    mon = data["monitoring"]
    for sub in ("last_success", "last_errors", "alert_ts"):
        if not isinstance(mon.get(sub), dict):
            return False
    if isinstance(mon.get("consecutive_failures"), bool) or not isinstance(mon.get("consecutive_failures"), int):
        return False
    for dict_sec in ("approvals", "confirmations"):
        if dict_sec in data and not isinstance(data.get(dict_sec), dict):
            return False
    return True


def migrate_state(state: State) -> bool:
    """Idempotently migrate & repair state.json to STATE_SCHEMA_VERSION with a pre-migration backup (R3-02)."""
    changed = False

    def _do(data: Dict[str, object]) -> bool:
        nonlocal changed
        raw_v = data.get("schema_version")
        cur_v = _safe_schema_version(raw_v)
        if cur_v is not None and cur_v > STATE_SCHEMA_VERSION:
            log(f"[WARN] state.json schema_version={cur_v} is newer than supported {STATE_SCHEMA_VERSION}; preserving version")
            repaired = _default_state_sections(data)
            if repaired:
                log(f"[WARN] repaired malformed state field(s): {', '.join(repaired)}")
                changed = True
                return True
            return False
        if cur_v is not None and cur_v >= STATE_SCHEMA_VERSION and validate_state_schema(data):
            return False
        # Save a pre-migration backup when upgrading or repairing an existing file on disk
        if state.path.is_file():
            bak = state.path.with_name(f"{state.path.stem}.pre_v{STATE_SCHEMA_VERSION}.bak")
            if not bak.exists():
                try:
                    shutil.copy2(state.path, bak)
                    log(f"[INFO] saved pre-migration state backup: {bak.name}")
                except OSError as exc:
                    log(f"[WARN] could not write pre-migration backup: {exc}")
        if cur_v is None and raw_v is not None:
            log(f"[WARN] invalid schema_version {raw_v!r}; repairing to {STATE_SCHEMA_VERSION}")
        repaired = _default_state_sections(data)
        data["schema_version"] = STATE_SCHEMA_VERSION
        if repaired:
            log(f"[WARN] repaired malformed state field(s): {', '.join(repaired)}")
        if not validate_state_schema(data):
            raise RuntimeError("state schema validation failed after migration")
        changed = True
        return True

    state.update(_do)
    return changed


class JobManager:
    """Lightweight persistent job manager stored in state.json['jobs'] (vNext.1)."""

    def __init__(self, state: State, max_history: int = MAX_JOB_HISTORY) -> None:
        self.state = state
        self.max_history = max(10, int(max_history))

    def recover_stale_jobs(self) -> int:
        """Reset any jobs left in 'running' after a crash/restart back to 'pending' or 'failed'."""
        now = time.time()

        def _rec(data: Dict[str, object]) -> int:
            _default_state_sections(data)
            jobs = data["jobs"]
            recovered = 0
            still_pending: List[dict] = []
            for job in jobs["pending"]:
                if not isinstance(job, dict):
                    continue
                if job.get("status") == "running":
                    recovered += 1
                    job["updated_at"] = now
                    if int(job.get("attempts") or 0) >= int(job.get("max_attempts") or 3):
                        job["status"] = "failed"
                        job["last_error"] = job.get("last_error") or "interrupted at max attempts"
                        jobs["failed"].append(job)
                        continue
                    job["status"] = "pending"
                    job["next_attempt"] = now
                still_pending.append(job)
            jobs["pending"] = still_pending
            jobs["completed"] = jobs["completed"][-self.max_history:]
            jobs["failed"] = jobs["failed"][-self.max_history:]
            return recovered

        count = int(self.state.update(_rec))
        if count:
            log(f"[INFO] recovered {count} interrupted job(s) from previous run")
        return count

    def enqueue(self, job_type: str, payload: Optional[dict] = None, max_attempts: int = 3,
                dedupe_key: str = "") -> dict:
        jtype = job_type.upper()
        if jtype not in JOB_TYPES:
            raise ValueError(f"unknown job type: {job_type}")
        now = time.time()
        job = {
            "id": f"{jtype.lower()}_{int(now)}_{uuid.uuid4().hex[:6]}",
            "type": jtype,
            "status": "pending",
            "attempts": 0,
            "max_attempts": max(1, int(max_attempts)),
            "next_attempt": now,
            "created_at": now,
            "updated_at": now,
            "payload": copy.deepcopy(payload or {}),
            "dedupe_key": dedupe_key,
            "last_error": "",
        }

        def _add(data: Dict[str, object]) -> dict:
            _default_state_sections(data)
            if dedupe_key:
                for existing in data["jobs"]["pending"]:
                    if isinstance(existing, dict) and existing.get("dedupe_key") == dedupe_key:
                        return existing
            data["jobs"]["pending"].append(job)
            return job

        return dict(self.state.update(_add))

    @staticmethod
    def _normalize_job(job: object) -> Optional[dict]:
        if not isinstance(job, dict) or not str(job.get("id") or "").strip():
            return None
        try:
            job["attempts"] = int(job.get("attempts") or 0)
            job["max_attempts"] = max(1, int(job.get("max_attempts") or 3))
            job["next_attempt"] = float(job.get("next_attempt") or 0.0)
        except (TypeError, ValueError):
            return None
        if not isinstance(job.get("payload"), dict):
            job["payload"] = {}
        return job

    def claim(self, job_id: str) -> Optional[dict]:
        """Atomically claim a specific pending job by exact ID (R4-03)."""
        now = time.time()

        def _claim_id(data: Dict[str, object]) -> Optional[dict]:
            _default_state_sections(data)
            kept: List[dict] = []
            claimed_job: Optional[dict] = None
            for raw in list(data["jobs"]["pending"]):
                job = self._normalize_job(raw)
                if job is None:
                    log("[WARN] quarantining malformed job record in jobs.pending")
                    data["jobs"]["failed"].append({"raw": repr(raw)[:200], "status": "failed", "last_error": "malformed record quarantined", "updated_at": now})
                    continue
                if (
                    claimed_job is None
                    and job.get("id") == job_id
                    and job.get("status") == "pending"
                    and float(job.get("next_attempt") or 0) <= now
                ):
                    job["status"] = "running"
                    job["attempts"] = int(job.get("attempts") or 0) + 1
                    job["updated_at"] = now
                    claimed_job = copy.deepcopy(job)
                kept.append(job)
            data["jobs"]["pending"] = kept
            data["jobs"]["failed"] = data["jobs"]["failed"][-self.max_history:]
            return claimed_job

        return self.state.update(_claim_id)

    def claim_next(self, job_types: Optional[Tuple[str, ...]] = None) -> Optional[dict]:
        now = time.time()

        def _claim(data: Dict[str, object]) -> Optional[dict]:
            _default_state_sections(data)
            kept: List[dict] = []
            claimed_job: Optional[dict] = None
            for raw in list(data["jobs"]["pending"]):
                job = self._normalize_job(raw)
                if job is None:
                    log("[WARN] quarantining malformed job record in jobs.pending")
                    data["jobs"]["failed"].append({"raw": repr(raw)[:200], "status": "failed", "last_error": "malformed record quarantined", "updated_at": now})
                    continue
                if (
                    claimed_job is None
                    and job.get("status") == "pending"
                    and (not job_types or job.get("type") in job_types)
                    and float(job.get("next_attempt") or 0) <= now
                ):
                    job["status"] = "running"
                    job["attempts"] = int(job.get("attempts") or 0) + 1
                    job["updated_at"] = now
                    claimed_job = copy.deepcopy(job)
                kept.append(job)
            data["jobs"]["pending"] = kept
            data["jobs"]["failed"] = data["jobs"]["failed"][-self.max_history:]
            return claimed_job

        return self.state.update(_claim)

    def complete(self, job_id: str) -> None:
        now = time.time()

        def _done(data: Dict[str, object]) -> None:
            _default_state_sections(data)
            jobs = data["jobs"]
            kept: List[dict] = []
            for job in jobs["pending"]:
                if isinstance(job, dict) and job.get("id") == job_id:
                    job["status"] = "completed"
                    job["updated_at"] = now
                    jobs["completed"].append(job)
                else:
                    kept.append(job)
            jobs["pending"] = kept
            jobs["completed"] = jobs["completed"][-self.max_history:]

        self.state.update(_done)

    def fail(self, job_id: str, error: str, retryable: bool = True, backoff_base: float = 30.0) -> str:
        now = time.time()

        def _fail(data: Dict[str, object]) -> str:
            _default_state_sections(data)
            jobs = data["jobs"]
            kept: List[dict] = []
            final_status = "failed"
            for job in jobs["pending"]:
                if isinstance(job, dict) and job.get("id") == job_id:
                    job["last_error"] = str(error)[:400]
                    job["updated_at"] = now
                    attempts = int(job.get("attempts") or 1)
                    max_att = int(job.get("max_attempts") or 3)
                    if retryable and attempts < max_att:
                        delay = min(3600.0, backoff_base * (2 ** max(0, attempts - 1)))
                        job["status"] = "pending"
                        job["next_attempt"] = now + delay
                        final_status = "pending"
                        kept.append(job)
                    else:
                        job["status"] = "failed"
                        jobs["failed"].append(job)
                else:
                    kept.append(job)
            jobs["pending"] = kept
            jobs["failed"] = jobs["failed"][-self.max_history:]
            return final_status

        return str(self.state.update(_fail))

    def summary(self) -> Dict[str, int]:
        jobs = self.state.get("jobs") or {}
        pending = [j for j in (jobs.get("pending") or []) if isinstance(j, dict)]
        return {
            "pending": sum(1 for j in pending if j.get("status") == "pending"),
            "running": sum(1 for j in pending if j.get("status") == "running"),
            "completed": len(jobs.get("completed") or []),
            "failed": len(jobs.get("failed") or []),
        }


MAX_QUEUE_HISTORY = 100


class ContentQueue:
    """Persistent content queue stored in state.json['queue'] (vNext.2)."""

    def __init__(self, state: State, max_history: int = MAX_QUEUE_HISTORY) -> None:
        self.state = state
        self.max_history = max(20, int(max_history))

    def recover_stale_items(self) -> int:
        """Reset items left in 'processing' after a crash back to 'pending' or 'partially_delivered'."""
        now = time.time()

        def _rec(data: Dict[str, object]) -> int:
            _default_state_sections(data)
            q = data["queue"]
            recovered = 0
            for item in list(q["processing"]):
                if not isinstance(item, dict):
                    continue
                recovered += 1
                item["updated_at"] = now
                deliv = item.get("delivery") or {}
                if deliv.get("preview") or deliv.get("document"):
                    item["status"] = "partially_delivered"
                else:
                    item["status"] = "pending"
                item["next_attempt"] = now
                q["pending"].append(item)
            q["processing"] = []
            q["completed"] = q["completed"][-self.max_history:]
            q["failed"] = q["failed"][-self.max_history:]
            return recovered

        cnt = int(self.state.update(_rec))
        if cnt:
            log(f"[INFO] recovered {cnt} interrupted queue item(s) from previous run")
        return cnt

    def enqueue(
        self,
        source: str,
        post: dict,
        char_tag: str,
        label: str,
        kind: str = "wallpaper",
        wp_kind: str = "",
        mode: str = "photo",
        priority: int = 0,
        max_attempts: int = 3,
        slot_time: str = "",
        slot_date: str = "",
        slot_requested: int = 0,
    ) -> dict:
        pid = int(post.get("id") or 0)
        item_id = f"{source}_{kind}_{pid}"
        now = time.time()
        # Keep only the minimal fields needed to re-download & deliver after a restart
        slim_post = {
            "id": pid,
            "md5": str(post.get("md5") or ""),
            "file_ext": str(post.get("file_ext") or ""),
            "file_size": int(post.get("file_size") or 0),
            "file_url": str(post.get("file_url") or ""),
            "large_file_url": str(post.get("large_file_url") or ""),
            "image_width": int(post.get("image_width") or 0),
            "image_height": int(post.get("image_height") or 0),
            "rating": str(post.get("rating") or ""),
            "score": int(post.get("score") or 0),
            "tag_string_artist": str(post.get("tag_string_artist") or ""),
            "tag_string_copyright": str(post.get("tag_string_copyright") or ""),
        }
        record = {
            "id": item_id,
            "source": source,
            "post_id": pid,
            "md5": slim_post["md5"],
            "char_tag": char_tag,
            "label": label,
            "kind": kind,
            "wp_kind": wp_kind,
            "mode": mode,
            "status": "pending",
            "priority": int(priority),
            "attempts": 0,
            "max_attempts": max(1, int(max_attempts)),
            "next_attempt": now,
            "created_at": now,
            "updated_at": now,
            "last_error": "",
            "post": slim_post,
            "delivery": {"preview": False, "document": False},
            "slot_time": str(slot_time or ""),
            "slot_date": str(slot_date or ""),
            "slot_requested": int(slot_requested or 0),
        }

        def _add(data: Dict[str, object]) -> dict:
            _default_state_sections(data)
            q = data["queue"]
            for bucket in ("pending", "processing"):
                for existing in q[bucket]:
                    if isinstance(existing, dict) and existing.get("id") == item_id:
                        return existing
            q["pending"].append(record)
            return record

        return dict(self.state.update(_add))

    @staticmethod
    def _normalize_item(it: object) -> Optional[dict]:
        """Validate & normalize an individual queue record; return None if malformed (R4-07)."""
        if not isinstance(it, dict):
            return None
        if not str(it.get("id") or "").strip():
            return None
        post = it.get("post")
        if not isinstance(post, dict):
            return None
        try:
            int(post.get("id") or 0)
            it["priority"] = int(it.get("priority") or 0)
            it["attempts"] = int(it.get("attempts") or 0)
            it["max_attempts"] = max(1, int(it.get("max_attempts") or 3))
            it["next_attempt"] = float(it.get("next_attempt") or 0.0)
            it["created_at"] = float(it.get("created_at") or 0.0)
        except (TypeError, ValueError):
            return None
        deliv = it.get("delivery")
        if not isinstance(deliv, dict):
            it["delivery"] = {"preview": False, "document": False}
        else:
            it["delivery"] = {
                "preview": bool(deliv.get("preview")),
                "document": bool(deliv.get("document")),
            }
        return it

    def claim(self, item_id: str) -> Optional[dict]:
        """Atomically claim a specific pending/partially_delivered item by exact ID (R4-02)."""
        now = time.time()

        def _claim_id(data: Dict[str, object]) -> Optional[dict]:
            _default_state_sections(data)
            q = data["queue"]
            kept: List[dict] = []
            claimed_item: Optional[dict] = None
            for raw in list(q["pending"]):
                it = self._normalize_item(raw)
                if it is None:
                    log("[WARN] quarantining malformed queue item in queue.pending")
                    q["failed"].append({"raw": repr(raw)[:200], "status": "failed", "last_error": "malformed record quarantined", "updated_at": now})
                    continue
                if (
                    claimed_item is None
                    and it.get("id") == item_id
                    and it.get("status") in ("pending", "partially_delivered")
                    and float(it.get("next_attempt") or 0) <= now
                ):
                    it["status"] = "processing"
                    it["attempts"] = int(it.get("attempts") or 0) + 1
                    it["updated_at"] = now
                    q["processing"].append(it)
                    claimed_item = copy.deepcopy(it)
                else:
                    kept.append(it)
            q["pending"] = kept
            q["failed"] = q["failed"][-self.max_history:]
            return claimed_item

        return self.state.update(_claim_id)

    def claim_next(self, kind: str = "", wp_kind: str = "") -> Optional[dict]:
        now = time.time()

        def _claim(data: Dict[str, object]) -> Optional[dict]:
            _default_state_sections(data)
            q = data["queue"]
            valid_pending: List[dict] = []
            for raw in list(q["pending"]):
                it = self._normalize_item(raw)
                if it is None:
                    log("[WARN] quarantining malformed queue item in queue.pending")
                    q["failed"].append({"raw": repr(raw)[:200], "status": "failed", "last_error": "malformed record quarantined", "updated_at": now})
                else:
                    valid_pending.append(it)
            q["pending"] = valid_pending
            q["failed"] = q["failed"][-self.max_history:]
            candidates = [
                (idx, it)
                for idx, it in enumerate(q["pending"])
                if it.get("status") in ("pending", "partially_delivered")
                and (not kind or it.get("kind") == kind)
                and (not wp_kind or it.get("wp_kind") == wp_kind)
                and float(it.get("next_attempt") or 0) <= now
            ]
            if not candidates:
                return None
            candidates.sort(
                key=lambda pair: (
                    0 if pair[1].get("status") == "partially_delivered" else 1,
                    -int(pair[1].get("priority") or 0),
                    float(pair[1].get("created_at") or 0),
                )
            )
            idx, item = candidates[0]
            q["pending"].pop(idx)
            item["status"] = "processing"
            item["attempts"] = int(item.get("attempts") or 0) + 1
            item["updated_at"] = now
            q["processing"].append(item)
            return copy.deepcopy(item)

        return self.state.update(_claim)

    def mark_stage(self, item_id: str, stage: str, value: bool = True) -> None:
        """Persist preview or document delivery stage immediately so retries never resend it."""
        now = time.time()

        def _upd(data: Dict[str, object]) -> None:
            _default_state_sections(data)
            q = data["queue"]
            for bucket in ("processing", "pending"):
                for item in q[bucket]:
                    if isinstance(item, dict) and item.get("id") == item_id:
                        deliv = item.setdefault("delivery", {"preview": False, "document": False})
                        deliv[stage] = bool(value)
                        item["updated_at"] = now
                        return

        self.state.update(_upd)

    def complete(self, item_id: str) -> None:
        now = time.time()

        def _done(data: Dict[str, object]) -> None:
            _default_state_sections(data)
            q = data["queue"]
            for bucket in ("processing", "pending"):
                kept: List[dict] = []
                for item in q[bucket]:
                    if isinstance(item, dict) and item.get("id") == item_id:
                        item["status"] = "completed"
                        item["updated_at"] = now
                        q["completed"].append(item)
                    else:
                        kept.append(item)
                q[bucket] = kept
            q["completed"] = q["completed"][-self.max_history:]

        self.state.update(_done)

    def fail(self, item_id: str, error: str, retryable: bool = True,
             backoff_base: float = 60.0, retry_after: Optional[float] = None) -> str:
        now = time.time()

        def _fail(data: Dict[str, object]) -> str:
            _default_state_sections(data)
            q = data["queue"]
            result = "failed"
            to_retry: List[dict] = []
            to_fail: List[dict] = []
            for bucket in ("processing", "pending"):
                kept: List[dict] = []
                for item in list(q[bucket]):
                    if isinstance(item, dict) and item.get("id") == item_id:
                        item["last_error"] = str(error)[:400]
                        item["updated_at"] = now
                        deliv = item.get("delivery") or {}
                        attempts = int(item.get("attempts") or 1)
                        max_att = int(item.get("max_attempts") or 3)
                        if retryable and attempts < max_att:
                            delay = retry_after if retry_after is not None else min(3600.0, backoff_base * (2 ** max(0, attempts - 1)))
                            item["status"] = "partially_delivered" if (deliv.get("preview") or deliv.get("document")) else "pending"
                            item["next_attempt"] = now + max(0.0, delay)
                            to_retry.append(item)
                            result = str(item["status"])
                        else:
                            item["status"] = "failed"
                            to_fail.append(item)
                    else:
                        kept.append(item)
                q[bucket] = kept
            if to_retry:
                q["pending"].extend(to_retry)
            if to_fail:
                q["failed"].extend(to_fail)
            q["failed"] = q["failed"][-self.max_history:]
            return result

        return str(self.state.update(_fail))

    def mark_uncertain(self, item_id: str, error: str) -> None:
        """Quarantine an ambiguously written item as uncertain_delivery so auto-retry never duplicates it (R6-01)."""
        now = time.time()

        def _unc(data: Dict[str, object]) -> None:
            _default_state_sections(data)
            q = data["queue"]
            for bucket in ("processing", "pending"):
                kept: List[dict] = []
                for item in list(q[bucket]):
                    if isinstance(item, dict) and item.get("id") == item_id:
                        item["status"] = "uncertain_delivery"
                        item["last_error"] = f"uncertain_delivery: {str(error)[:360]}"
                        item["updated_at"] = now
                        q["failed"].append(item)
                    else:
                        kept.append(item)
                q[bucket] = kept
            q["failed"] = q["failed"][-self.max_history:]

        self.state.update(_unc)

    def uncertain_post_keys(self) -> Tuple[Set[int], Set[str]]:
        """Return (post_ids, md5s) currently quarantined in uncertain_delivery so discovery skips them."""
        pids: Set[int] = set()
        md5s: Set[str] = set()
        q = self.state.get("queue")
        if isinstance(q, dict):
            for item in (q.get("failed") or []):
                if not isinstance(item, dict) or item.get("status") != "uncertain_delivery":
                    continue
                post_d = item.get("post") if isinstance(item.get("post"), dict) else {}
                raw_pid = item.get("post_id") if item.get("post_id") is not None else post_d.get("id")
                if raw_pid is not None and not isinstance(raw_pid, bool):
                    try:
                        pid = int(raw_pid)
                        if pid:
                            pids.add(pid)
                    except (TypeError, ValueError):
                        pass
                raw_md5 = item.get("md5") if item.get("md5") is not None else post_d.get("md5")
                m = str(raw_md5 or "").strip().lower()
                if m:
                    md5s.add(m)
        aps = self.state.get("approvals")
        if isinstance(aps, dict):
            for rec in aps.values():
                if not isinstance(rec, dict) or rec.get("status") != "uncertain_delivery":
                    continue
                post_d = rec.get("post") if isinstance(rec.get("post"), dict) else {}
                try:
                    pid = int(post_d.get("id") or 0)
                    if pid:
                        pids.add(pid)
                except (TypeError, ValueError):
                    pass
                m = str(post_d.get("md5") or "").strip().lower()
                if m:
                    md5s.add(m)
        return pids, md5s

    def retry_failed(self, include_uncertain: bool = False) -> int:
        """Move failed items back to pending; skips uncertain_delivery by default to avoid duplicates (R6-01)."""
        now = time.time()

        def _ret(data: Dict[str, object]) -> int:
            _default_state_sections(data)
            q = data["queue"]
            count = 0
            still_failed: List[dict] = []
            for item in list(q["failed"]):
                if not isinstance(item, dict):
                    continue
                if item.get("status") == "uncertain_delivery" and not include_uncertain:
                    still_failed.append(item)
                    continue
                if item.get("last_error") == "malformed record quarantined":
                    still_failed.append(item)
                    continue
                item["status"] = "partially_delivered" if (item.get("delivery") or {}).get("preview") or (item.get("delivery") or {}).get("document") else "pending"
                item["attempts"] = 0
                item["next_attempt"] = now
                item["updated_at"] = now
                q["pending"].append(item)
                count += 1
            q["failed"] = still_failed
            return count

        return int(self.state.update(_ret))

    def clear_pending(self) -> int:
        def _clr(data: Dict[str, object]) -> int:
            _default_state_sections(data)
            q = data["queue"]
            cnt = len(q["pending"])
            q["pending"] = []
            return cnt

        return int(self.state.update(_clr))

    def summary(self) -> Dict[str, int]:
        q = self.state.get("queue") or {}
        pending = [it for it in (q.get("pending") or []) if isinstance(it, dict)]
        return {
            "pending": sum(1 for it in pending if it.get("status") == "pending"),
            "partial": sum(1 for it in pending if it.get("status") == "partially_delivered"),
            "processing": len(q.get("processing") or []),
            "completed": len(q.get("completed") or []),
            "failed": len(q.get("failed") or []),
        }


class DeliveryEngine:
    """Shared delivery engine that resumes incomplete preview/document stages without duplicates (vNext.2)."""

    def __init__(self, cfg: Config, hist: History, queue_mgr: ContentQueue) -> None:
        self.cfg = cfg
        self.hist = hist
        self.queue = queue_mgr

    def deliver_wallpaper_item(self, item: dict, tmp_root: Path) -> bool:
        """Deliver missing preview and/or document stages for a queued wallpaper item."""
        post = item["post"]
        wp_kind = str(item.get("wp_kind") or self.cfg.wp_type)
        mode = str(item.get("mode") or self.cfg.wp_send)
        need_preview = (mode == "both") and not bool((item.get("delivery") or {}).get("preview"))
        need_doc = not bool((item.get("delivery") or {}).get("document"))
        if not need_preview and not need_doc:
            self.queue.complete(item["id"])
            return True

        variant = wallpaper_variant(self.cfg, post, wp_kind)
        if not variant:
            self.queue.fail(item["id"], "no suitable wallpaper variant", retryable=False)
            return False
        url, ext = variant
        picked = Picked(post, str(item["label"]), tmp_root / f"{int(post['id'])}.{ext}", ext, str(item["char_tag"]))

        if need_doc:
            try:
                download_file(self.cfg, url, picked.path, self.cfg.wp_max_bytes)
            except TooBig as exc:
                self.queue.fail(item["id"], f"too large ({exc})", retryable=False)
                return False
            except Exception as exc:
                self.queue.fail(item["id"], f"download failed: {exc}", retryable=True)
                return False

        preview_path: Optional[Path] = None
        if need_preview:
            preview_path = _wallpaper_preview(self.cfg, post, url, picked.path, tmp_root)
            if preview_path is None:
                self.queue.fail(item["id"], "no usable preview photo", retryable=False)
                return False

        title = "🖼 " + ("PC" if wp_kind == "pc" else "Mobile") + " wallpaper"
        reply_to: Optional[int] = None
        if need_preview and preview_path is not None:
            p_ext = preview_path.suffix.lstrip(".")
            p_name = wallpaper_filename(picked, wp_kind, 1, 1, p_ext)
            cap = make_caption(self.cfg, [picked], title) + "\n⬇️ original below"
            p_ok, reply_to = _send_files(self.cfg, "photo", [(preview_path, p_name)], cap)
            if not any(p_ok):
                self.queue.fail(item["id"], "preview photo delivery failed", retryable=True)
                return False
            self.queue.mark_stage(item["id"], "preview", True)

        if need_doc:
            d_name = wallpaper_filename(picked, wp_kind, 1, 1, ext)
            d_cap = (
                "📎 " + html.escape(pretty_name(picked.char_tag)) + " · original file"
                if mode == "both"
                else make_caption(self.cfg, [picked], title)
            )
            d_ok, _ = _send_files(self.cfg, "document", [(picked.path, d_name)], d_cap, reply_to)
            if not any(d_ok):
                self.queue.fail(item["id"], "original document delivery failed", retryable=True)
                return False
            self.queue.mark_stage(item["id"], "document", True)

        self.hist.add(picked.pid, picked.md5)
        self.queue.complete(item["id"])
        return True

    def deliver_post_item(self, item: dict, tmp_root: Path, picked: Optional[Picked] = None, headline: str = "") -> dict:
        """Deliver a queued normal or approved post with structured per-item outcome & stage tracking (R5-02, R5-04)."""
        post = item["post"]
        mode = str(item.get("mode") or self.cfg.send_as or "photo")
        kind = "photo" if mode == "photo" else "document"
        if bool((item.get("delivery") or {}).get("document")):
            self.queue.complete(item["id"])
            return {"ok": True, "retryable": False, "stages": ["document"], "error": ""}
        if picked is None:
            variant = choose_variant(self.cfg, post) or (
                str(post.get("large_file_url") or post.get("file_url") or ""),
                str(post.get("file_ext") or "jpg"),
            )
            url, ext = variant
            if not url:
                self.queue.fail(item["id"], "no suitable media url", retryable=False)
                return {"ok": False, "retryable": False, "stages": [], "error": "no suitable media url"}
            dest = tmp_root / f"{int(post.get('id') or 0)}.{ext}"
            try:
                if not dest.exists():
                    download_file(self.cfg, url, dest, self.cfg.max_bytes)
            except TooBig as exc:
                self.queue.fail(item["id"], f"too large ({exc})", retryable=False)
                return {"ok": False, "retryable": False, "stages": [], "error": str(exc)}
            except Exception as exc:
                self.queue.fail(item["id"], f"download failed: {exc}", retryable=True)
                return {"ok": False, "retryable": True, "stages": [], "error": str(exc)}
            picked = Picked(post, str(item["label"]), dest, ext, str(item["char_tag"]))
        try:
            tg_call(self.cfg, "send" + kind.capitalize(), {
                "chat_id": self.cfg.chat_id,
                "caption": make_caption(self.cfg, [picked], headline=headline),
                "parse_mode": "HTML",
            }, [(kind, f"{picked.pid}.{picked.ext}", picked.path)])
            self.hist.add(picked.pid, picked.md5)
            self.queue.mark_stage(item["id"], "document", True)
            self.queue.complete(item["id"])
            return {"ok": True, "retryable": False, "stages": ["document"], "error": ""}
        except TelegramError as exc:
            if exc.ambiguous:
                log(f"[WARN] post {picked.pid} write outcome ambiguous ({exc.desc}); marking uncertain_delivery to prevent duplicate")
                self.queue.mark_uncertain(item["id"], exc.desc)
                return {"ok": False, "retryable": False, "uncertain": True, "stages": [], "error": exc.desc}
            perm = _is_permanent_media_error(exc) or exc.code == 403
            if _is_permanent_media_error(exc):
                self.hist.add(picked.pid, picked.md5)
            self.queue.fail(item["id"], exc.desc, retryable=not perm, retry_after=getattr(exc, "retry_after", None))
            return {"ok": False, "retryable": not perm, "stages": [], "error": exc.desc}
        except Exception as exc:
            self.queue.fail(item["id"], str(exc), retryable=True)
            return {"ok": False, "retryable": True, "stages": [], "error": str(exc)}

    def deliver_post_batch(self, pairs: List[Tuple[Picked, dict]], tmp_root: Path, headline: str = "") -> int:
        """Deliver 1..N claimed post queue items through DeliveryEngine with 10-item album chunking,
        uncertain_delivery quarantine on ambiguous writes, and per-item fallback (R5-02, R6-01, R6-04)."""
        if not pairs:
            return 0
        total_sent = 0
        for start in range(0, len(pairs), 10):
            chunk = pairs[start:start + 10]
            if len(chunk) == 1:
                it, q_item = chunk[0]
                if self.deliver_post_item(q_item, tmp_root, picked=it, headline=headline).get("ok"):
                    total_sent += 1
                continue
            kind = "photo" if self.cfg.send_as == "photo" else "document"
            items = [it for it, _ in chunk]
            media, files = [], []
            for i, it in enumerate(items):
                entry = {"type": kind, "media": f"attach://f{i}"}
                if i == 0:
                    entry["caption"] = make_caption(self.cfg, items, headline=headline)
                    entry["parse_mode"] = "HTML"
                media.append(entry)
                files.append((f"f{i}", f"{it.pid}.{it.ext}", it.path))
            try:
                tg_call(self.cfg, "sendMediaGroup", {"chat_id": self.cfg.chat_id, "media": json.dumps(media)}, files)
                self.hist.add_many([(it.pid, it.md5) for it in items])
                for _, q_item in chunk:
                    self.queue.mark_stage(q_item["id"], "document", True)
                    self.queue.complete(q_item["id"])
                total_sent += len(chunk)
                continue
            except TelegramError as exc:
                if exc.ambiguous:
                    log(f"[WARN] album write outcome ambiguous ({exc.desc}); marking uncertain_delivery to prevent duplicates")
                    for _, q_item in chunk:
                        self.queue.mark_uncertain(q_item["id"], exc.desc)
                    continue
                if exc.code == 403:
                    log(f"[WARN] album send forbidden ({exc.desc}); marking failed without fallback")
                    for _, q_item in chunk:
                        self.queue.fail(q_item["id"], exc.desc, retryable=False)
                    continue
                log(f"[WARN] album rejected ({exc.desc}); delivering individually via DeliveryEngine")
            for it, q_item in chunk:
                if self.deliver_post_item(q_item, tmp_root, picked=it, headline=headline).get("ok"):
                    total_sent += 1
        return total_sent

    def deliver_item(self, item: dict, tmp_root: Path) -> bool:
        """Dispatch a queued item by kind ('wallpaper' vs 'post'/'approved_post') (R3-05)."""
        if str(item.get("kind") or "") == "wallpaper":
            return self.deliver_wallpaper_item(item, tmp_root)
        return bool(self.deliver_post_item(item, tmp_root).get("ok"))


# --------------------------------------------------------------------------------------
# Characters
# --------------------------------------------------------------------------------------

def _norm_tag(t: str) -> str:
    return t.strip().lower().replace(" ", "_")


def default_tag(name: str) -> str:
    low = name.strip().lower()
    if "(" in low or "_" in low:                 # already a Danbooru tag
        return _norm_tag(low)
    return f"{low.replace(' ', '_')}_(genshin_impact)"


def parse_aliases(text: str) -> Dict[str, List[str]]:
    """'name=tag1|tag2; other=tag3' (entries split by ; or new lines) -> {name: [tags]}."""
    out: Dict[str, List[str]] = {}
    for entry in re.split(r"[;\n]+", text or ""):
        entry = entry.strip()
        if not entry or entry.startswith("#"):
            continue
        name, sep, rest = entry.partition("=")
        name = name.strip().lower()
        tags = [_norm_tag(t) for t in re.split(r"[|,]", rest) if t.strip()] if sep else []
        if name:
            bucket = out.setdefault(name, [])
            bucket += [t for t in tags if t not in bucket]
    return out


def build_groups(cfg: Config) -> Dict[str, List[str]]:
    """{character label: [danbooru tags]} from the roster + built-in aliases + CHARACTER_TAGS."""
    known = {n.lower() for n in GENSHIN_NAMES}
    alias = {k: list(v) for k, v in BUILTIN_ALIASES.items()}
    user = parse_aliases(cfg.alias_text)
    for name, extra in user.items():
        base = alias.get(name) or ([default_tag(name)] if (name in known or not extra) else [])
        alias[name] = list(dict.fromkeys(base + extra))
    names = cfg.only_chars or (GENSHIN_NAMES + [k for k in user if k not in known])
    groups: Dict[str, List[str]] = {}
    owner: Dict[str, str] = {}
    for n in names:
        tags = alias.get(n.strip().lower()) or [default_tag(n)]
        label = next((owner[t] for t in tags if t in owner), None) or pretty_name(n)
        bucket = groups.setdefault(label, [])
        for t in tags:                            # same tag under two names -> one character
            if t not in bucket:
                bucket.append(t)
            owner.setdefault(t, label)
    return groups


def _count_posts(cfg: Config, tags: str) -> int:
    data = dan_get_json(cfg, "counts/posts.json", {"tags": tags})
    c = data.get("counts", data) if isinstance(data, dict) else data
    return int(c.get("posts", 0)) if isinstance(c, dict) else int(c or 0)


def _fallback_groups() -> Dict[str, dict]:
    return {pretty_name(t): {"tags": [t], "gender": "unknown"} for t in FALLBACK_TAGS}


def parse_gender_overrides(text: str) -> Dict[str, str]:
    """'kachina=female, xiao=male' -> {'kachina': 'female', 'xiao': 'male'} (other values ignored)."""
    out: Dict[str, str] = {}
    for entry in re.split(r"[,;\n]+", text or ""):
        name, _, val = entry.partition("=")
        name, val = name.strip().lower(), val.strip().lower()
        if name and val in ("male", "female"):
            out[name] = val
    return out


def apply_gender_overrides(cfg: Config, chars: Dict[str, dict]) -> Dict[str, dict]:
    """Copy of chars with GENDER_OVERRIDES applied (the on-disk cache is left untouched)."""
    if not cfg.gender_overrides:
        return chars
    out = {l: dict(v) for l, v in chars.items()}
    for name, gender in cfg.gender_overrides.items():
        want = {default_tag(name), _norm_tag(name)}
        hit = [l for l, v in out.items() if l.lower() == name or want & set(v["tags"])]
        if not hit:
            log(f"[WARN] GENDER_OVERRIDES: no character matches '{name}'")
        for l in hit:
            out[l]["gender"] = gender
    return out


def parse_favorites(text: str) -> Dict[str, float]:
    """'furina=3, xiao, hu tao=2' -> {'furina': 3.0, 'xiao': 1.0, 'hu tao': 2.0} (weight default 1)."""
    out: Dict[str, float] = {}
    for entry in re.split(r"[,;\n]+", text or ""):
        name, sep, w = entry.partition("=")
        name = name.strip().lower()
        if not name:
            continue
        try:
            weight = float(w) if sep and w.strip() else 1.0
        except ValueError:
            weight = 1.0
        out[name] = max(0.0, weight)
    return out


def resolve_favorites(cfg: Config, chars: Dict[str, dict], labels: List[str]) -> Dict[str, float]:
    """Map favorite names to character labels present in this batch's pool -> {label: weight}."""
    out: Dict[str, float] = {}
    pool = set(labels)
    for name, weight in cfg.favorites.items():
        want = {default_tag(name), _norm_tag(name)}
        for label in pool:
            if label.lower() == name or want & set(chars[label]["tags"]):
                out[label] = weight
    return {l: w for l, w in out.items() if w > 0}


def weighted_sample(weights: Dict[str, float], k: int) -> List[str]:
    """k distinct keys, drawn without replacement, probability proportional to weight."""
    pool = dict(weights)
    picked: List[str] = []
    while pool and len(picked) < k:
        r = random.uniform(0, sum(pool.values()))
        acc = 0.0
        for key, w in pool.items():
            acc += w
            if r <= acc:
                picked.append(key)
                del pool[key]
                break
    return picked


def get_characters(cfg: Config) -> Dict[str, dict]:
    """{label: {'tags': [...], 'gender': 'female'|'male'|'unknown'}}, validated live, cached 7 days."""
    groups = build_groups(cfg)
    cache = cfg.data_dir / "characters.json"
    key = {"v": 3, "min_posts": cfg.min_posts, "groups": groups}
    try:
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c.get("key") == key and time.time() - c.get("ts", 0) < c.get("ttl", 7 * 86400) and c.get("chars"):
            return dict(c["chars"])
    except Exception:
        pass

    counts: Dict[str, int] = {}
    all_tags = sorted({t for ts in groups.values() for t in ts})
    try:
        for i in range(0, len(all_tags), 60):
            chunk = all_tags[i:i + 60]
            rows = dan_get_json(cfg, "tags.json", {
                "search[name_comma]": ",".join(chunk), "limit": "100", "only": "name,post_count",
            })
            counts.update({r["name"]: int(r.get("post_count") or 0)
                           for r in rows if isinstance(r, dict) and "name" in r})
            time.sleep(1)
    except Exception as exc:
        log(f"[WARN] could not validate character tags ({exc})")
        if cfg.only_chars:
            return {lbl: {"tags": ts, "gender": "unknown"} for lbl, ts in groups.items()}
        return _fallback_groups()

    chars: Dict[str, dict] = {}
    dropped: List[str] = []
    for label, tags in groups.items():
        ok = [t for t in tags if counts.get(t, 0) >= cfg.min_posts]
        dropped += [t for t in tags if t not in ok]
        if ok:
            chars[label] = {"tags": ok, "gender": "unknown"}
    if dropped:
        log(f"[INFO] skipped {len(dropped)} tag(s) with no/too few posts: {', '.join(dropped[:12])}"
            f"{' ...' if len(dropped) > 12 else ''}")
    if not chars:
        if cfg.only_chars:
            log(f"[WARN] none of CHARACTERS ({', '.join(cfg.only_chars)}) met MIN_POSTS={cfg.min_posts}; skipping fallback")
            return {}
        return _fallback_groups()

    # Gender from how the character's posts are tagged (1girl vs 1boy), using its biggest tag.
    fails = 0
    log(f"[INFO] detecting gender for {len(chars)} characters (one-time, cached for a week)...")
    for label, info in chars.items():
        if fails >= 3:
            break
        top = max(info["tags"], key=lambda t: counts.get(t, 0))
        try:
            girls = _count_posts(cfg, f"{top} 1girl")
            boys = _count_posts(cfg, f"{top} 1boy")
            if girls or boys:
                info["gender"] = "male" if boys > girls else "female"
            fails = 0
        except Exception as exc:
            fails += 1
            log(f"[WARN] gender lookup failed for {top}: {exc}")
        time.sleep(0.25)
    unknown = sum(1 for v in chars.values() if v["gender"] == "unknown")
    try:
        cfg.data_dir.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({
            "ts": time.time(), "key": key, "chars": chars,
            "ttl": 86400 if unknown > len(chars) * 0.1 else 7 * 86400,   # retry sooner if incomplete
        }), encoding="utf-8")
    except OSError:
        pass
    males = sum(1 for v in chars.values() if v["gender"] == "male")
    log(f"[INFO] {len(chars)} characters ({males} male, {len(chars) - males - unknown} female, {unknown} unknown)")
    return chars


def pick_run_gender(cfg: Config, chars: Dict[str, dict], state: Optional[State] = None) -> str:
    """Decide the gender for this whole batch so an album never mixes male and female."""
    if cfg.gender == "any":
        return "any"
    counts = {g: sum(1 for v in chars.values() if v["gender"] == g) for g in ("female", "male")}
    if cfg.gender in ("female", "male"):
        if counts[cfg.gender] < cfg.count:
            log(f"[WARN] GENDER={cfg.gender} only has {counts[cfg.gender]} character(s) (< {cfg.count}); keeping {cfg.gender} only")
        return cfg.gender
    enough = [g for g in ("female", "male") if counts[g] >= cfg.count]
    if not enough:
        return "any"

    if len(enough) == 1:
        only = enough[0]
        other = "male" if only == "female" else "female"
        log(
            f"[WARN] only '{only}' has >= {cfg.count} characters ({other}={counts[other]}); "
            "if characters.json was partially cached, delete it and restart"
        )
        return only

    last_g, streak = "", 0
    if state is not None:
        rec = state.get("gender_streak")
        if isinstance(rec, dict):
            last_g = str(rec.get("gender") or "")
            streak = int(rec.get("count") or 0)

    if cfg.gender_max_streak > 0 and last_g in ("female", "male") and streak >= cfg.gender_max_streak:
        chosen = "male" if last_g == "female" else "female"
    else:
        chosen = "female" if random.uniform(0, 100) < cfg.female_chance else "male"

    if state is not None:
        new_streak = (streak + 1) if chosen == last_g else 1
        state.set("gender_streak", {"gender": chosen, "count": new_streak})
    return chosen


def pretty_name(tag: str) -> str:
    return tag.rsplit("_(", 1)[0].replace("_", " ").title()


# --------------------------------------------------------------------------------------
# Tag Profiles & Smarter Discovery (vNext.3)
# --------------------------------------------------------------------------------------

DEFAULT_PROFILES: Dict[str, dict] = {
    "genshin": {
        "description": "Default Genshin Impact character art (uses .env / live settings)",
        "mode": "characters",
    },
    "characters": {
        "description": "Solo portrait character art (score >= 15, portrait aspect)",
        "mode": "characters",
        "require": ["solo"],
        "min_score": 15,
        "min_aspect": 0.55,
        "max_aspect": 0.95,
    },
    "landscapes": {
        "description": "Scenery & backgrounds (wide aspect, no solo characters)",
        "mode": "tags",
        "search_tags": ["genshin_impact scenery"],
        "require": [],
        "exclude": ["1girl", "1boy", "comic", "4koma", "3koma", "2koma", "ai-generated", "ai-assisted"],
        "min_aspect": 1.30,
        "max_aspect": 2.40,
        "min_w": 1600,
        "min_score": 10,
    },
    "highres": {
        "description": "High-resolution showcase art (>= 1920px, score >= 25)",
        "mode": "characters",
        "require": ["highres"],
        "min_w": 1920,
        "min_score": 25,
    },
}


def get_profiles(state: Optional[State] = None) -> Dict[str, dict]:
    """Merge built-in DEFAULT_PROFILES with any user-defined profiles in state.json."""
    out = {k: copy.deepcopy(v) for k, v in DEFAULT_PROFILES.items()}
    if state is not None:
        custom = state.get("profiles")
        if isinstance(custom, dict):
            for name, pdef in custom.items():
                if isinstance(pdef, dict):
                    out[str(name).strip().lower()] = copy.deepcopy(pdef)
    return out


def get_active_profile(cfg: Config, state: Optional[State] = None) -> Tuple[str, dict]:
    profiles = get_profiles(state)
    name = (cfg.active_profile or "genshin").strip().lower()
    if name in profiles:
        return name, profiles[name]
    return "genshin", profiles["genshin"]


def _validate_str_list(val: object, field: str, default: Iterable[str]) -> List[str]:
    """Validate that a profile collection field is a list/tuple/set of strings (never a bare str) (R3-08)."""
    if val is None:
        return [str(x).strip().lower() for x in default if str(x).strip()]
    if isinstance(val, (str, bytes)) or not isinstance(val, (list, tuple, set)):
        raise ValueError(f"profile field '{field}' must be a list of strings, got {type(val).__name__}")
    out: List[str] = []
    for item in val:
        if not isinstance(item, str):
            raise ValueError(f"profile field '{field}' contains non-string entry {item!r}")
        s = item.strip().lower()
        if s:
            out.append(s)
    return out


def _safe_profile_int(val: object, default: int, lo: int, hi: int, field: str) -> int:
    if val is None:
        return default
    if isinstance(val, bool) or not isinstance(val, (int, float, str)):
        raise ValueError(f"profile field '{field}' must be numeric")
    try:
        n = int(val)
    except ValueError as exc:
        raise ValueError(f"profile field '{field}' must be an integer") from exc
    return max(lo, min(hi, n))


def _safe_profile_float(val: object, default: float, lo: float, hi: float, field: str) -> float:
    if val is None:
        return default
    if isinstance(val, bool) or not isinstance(val, (int, float, str)):
        raise ValueError(f"profile field '{field}' must be numeric")
    try:
        v = float(val)
    except ValueError as exc:
        raise ValueError(f"profile field '{field}' must be a float") from exc
    if not math.isfinite(v):
        raise ValueError(f"profile field '{field}' must be finite")
    return max(lo, min(hi, v))


def profile_filters(cfg: Config, profile: dict) -> dict:
    """Resolve and validate effective filter bounds by layering a profile over Config defaults (R3-08)."""
    if not isinstance(profile, dict):
        raise ValueError("profile definition must be a dict")
    req = _validate_str_list(profile.get("require"), "require", cfg.require) if "require" in profile else list(cfg.require)
    excl = _validate_str_list(profile.get("exclude"), "exclude", cfg.exclude) if "exclude" in profile else list(cfg.exclude)
    ratings = _validate_str_list(profile.get("ratings"), "ratings", cfg.ratings) if "ratings" in profile else list(cfg.ratings)
    excl_art = _validate_str_list(profile.get("excluded_artists"), "excluded_artists", ()) if "excluded_artists" in profile else []
    pref_art = _validate_str_list(profile.get("preferred_artists"), "preferred_artists", ()) if "preferred_artists" in profile else []
    return {
        "require": set(req),
        "exclude": set(excl),
        "ratings": ratings,
        "min_score": _safe_profile_int(profile.get("min_score"), cfg.min_score, -1000, 100000, "min_score"),
        "min_aspect": _safe_profile_float(profile.get("min_aspect"), cfg.min_aspect, 0.0, 20.0, "min_aspect"),
        "max_aspect": _safe_profile_float(profile.get("max_aspect"), cfg.max_aspect, 0.0, 20.0, "max_aspect"),
        "min_w": _safe_profile_int(profile.get("min_w"), 0, 0, 30000, "min_w"),
        "min_h": _safe_profile_int(profile.get("min_h"), 0, 0, 30000, "min_h"),
        "excluded_artists": set(excl_art),
        "preferred_artists": set(pref_art),
    }


def score_post_quality(
    post: dict,
    cfg: Config,
    recent_artists: Optional[Set[str]] = None,
    preferred_artists: Optional[Set[str]] = None,
) -> float:
    """Lightweight quality weight combining community score, resolution, and artist diversity."""
    base = max(int(post.get("score") or 0), 1)
    w = int(post.get("image_width") or 0)
    h = int(post.get("image_height") or 0)
    mp = (w * h) / 1_000_000.0
    res_bonus = 1.0 + min(0.5, mp * 0.1)  # gentle boost up to +50% for high-res
    artists = {a.lower() for a in str(post.get("tag_string_artist") or "").split()}
    artist_mult = 1.0
    if recent_artists and (artists & recent_artists):
        artist_mult *= 0.25  # strongly prefer a different artist in the same batch
    if preferred_artists and (artists & preferred_artists):
        artist_mult *= 1.5
    power = max(0.0, cfg.score_power)
    return max(0.01, (base ** power) * res_bonus * artist_mult)


# --------------------------------------------------------------------------------------
# Picking posts
# --------------------------------------------------------------------------------------

def fetch_random_posts(cfg: Config, char_tag: str, narrow: str = "") -> List[dict]:
    """40 random posts of a tag. `narrow` (e.g. "solo") replaces the rating tag in the query so the
    server does the filtering (free accounts may only search 2 tags); rating is then checked locally."""
    tags = char_tag
    if narrow:
        tags += " " + narrow
    elif cfg.ratings:
        tags += " rating:" + ",".join(cfg.ratings)   # 2 tags total: fine for free accounts
    rows = dan_get_json(cfg, "posts.json", {
        "tags": tags, "limit": "40", "random": "true", "only": POST_FIELDS,
    })
    return [r for r in rows if isinstance(r, dict)]


def choose_variant(cfg: Config, post: dict, pfilters: Optional[dict] = None) -> Optional[Tuple[str, str]]:
    """Return (url, ext) of the file to send, or None if the post is unsuitable."""
    if post.get("is_deleted") or post.get("is_banned"):
        return None
    if str(post.get("file_ext", "")).lower() not in IMAGE_EXTS:
        return None
    orig = post.get("file_url") or ""
    large = post.get("large_file_url") or ""
    w, h = int(post.get("image_width") or 0), int(post.get("image_height") or 0)
    if not (orig or large) or not w or not h:
        return None
    min_a = float(pfilters["min_aspect"]) if pfilters else cfg.min_aspect
    max_a = float(pfilters["max_aspect"]) if pfilters else cfg.max_aspect
    min_w = int(pfilters.get("min_w", 0)) if pfilters else 0
    min_h = int(pfilters.get("min_h", 0)) if pfilters else 0
    if (min_w and w < min_w) or (min_h and h < min_h):
        return None
    if not (min_a <= w / h <= max_a):
        return None                                       # keeps the album grid tidy
    if cfg.send_as == "photo":
        if max(w, h) / max(1, min(w, h)) > 20:
            return None                                   # Telegram rejects extreme aspect ratios
        size = int(post.get("file_size") or 0)
        cands = []
        for u in dict.fromkeys((large, orig)):            # sample first, original as a fallback
            if not u:
                continue
            if u == orig and w + h > 10000:
                continue                                  # Telegram photo dimension limit
            if u == orig and u != large and size > 3 * 1024 * 1024:
                continue                                  # don't burn bandwidth on a big original
            cands.append(u)
        ext_of = lambda u: Path(urllib.parse.urlparse(u).path).suffix.lstrip(".").lower()
        # sendPhoto can choke on .webp, so use a jpg/png variant when there is one
        pool = [u for u in cands if ext_of(u) in ("jpg", "jpeg", "png")] or \
               [u for u in cands if ext_of(u) == "webp"]
        url = pool[0] if pool else ""
        if not url:
            return None
    else:
        size = int(post.get("file_size") or 0)
        url = orig if (orig and (not size or size <= cfg.max_bytes)) else (large or orig)
    ext = Path(urllib.parse.urlparse(url).path).suffix.lstrip(".").lower()
    return (url, ext) if ext in IMAGE_EXTS else None


def post_is_acceptable(cfg: Config, hist: History, claimed: Set[int], post: dict,
                       own_tags: Optional[Set[str]] = None, pfilters: Optional[dict] = None,
                       state: Optional[State] = None) -> bool:
    pid = int(post.get("id") or 0)
    md5 = str(post.get("md5") or "").strip().lower()
    if not pid or pid in claimed or hist.seen(pid, md5):
        return False
    if state is not None:
        unc_pids, unc_md5s = ContentQueue(state).uncertain_post_keys()
        if pid in unc_pids or (md5 and md5 in unc_md5s):
            return False
    ratings = pfilters["ratings"] if pfilters else cfg.ratings
    min_score = int(pfilters["min_score"]) if pfilters else cfg.min_score
    req = pfilters["require"] if pfilters else cfg.require
    excl = pfilters["exclude"] if pfilters else cfg.exclude
    excl_artists = pfilters.get("excluded_artists") if pfilters else None
    if ratings and post.get("rating") not in ratings:
        return False
    if int(post.get("score") or 0) < min_score:
        return False
    if excl_artists:
        artists = {a.lower() for a in str(post.get("tag_string_artist") or "").split()}
        if artists & excl_artists:
            return False
    tags = set(str(post.get("tag_string") or "").lower().split())
    if cfg.strict_char and own_tags:
        chars_in_post = set(str(post.get("tag_string_character") or "").lower().split())
        if not chars_in_post <= own_tags:
            return False                                  # another character is tagged in this post
    return req <= tags and not (excl & tags)


class Picked:
    def __init__(self, post: dict, char_tag: str, path: Path, ext: str, tag: str = "") -> None:
        self.post, self.char_tag, self.path, self.ext = post, char_tag, path, ext
        self.tag = tag or char_tag          # the Danbooru tag it was found under (has the "(series)")
        self.preview_path: Optional[Path] = None    # wallpapers: the photo shown above the original file

    @property
    def pid(self) -> int:
        return int(self.post["id"])

    @property
    def md5(self) -> str:
        return str(self.post.get("md5") or "")


def hashtag(char_tag: str) -> str:
    return "#" + re.sub(r"[\W_]+", "", pretty_name(char_tag))


def series_hashtag(char_tag: str) -> str:
    """'reze_(chainsaw_man)' -> '#chainsaw_man'; tags without a '(series)' suffix give ''."""
    m = re.search(r"_\(([^()]+)\)$", char_tag)
    name = re.sub(r"\W+", "_", m.group(1)).strip("_").lower() if m else ""
    return "#" + name if name else ""


def item_series_hashtag(it: "Picked") -> str:
    """Series hashtag for one picked image: '(series)' suffix of its tag, else #genshin_impact for
    roster characters (raiden_shogun, yae_miko, ...), else the post's own copyright tag."""
    tag = series_hashtag(it.tag)
    if tag:
        return tag
    if it.char_tag.lower() in GENSHIN_LOWER:
        return "#genshin_impact"
    copyrights = str(it.post.get("tag_string_copyright") or "").split()
    return "#" + re.sub(r"\W+", "_", copyrights[0]).strip("_").lower() if copyrights else ""


def _visible_len(markup: str) -> int:
    return len(html.unescape(re.sub(r"<[^>]+>", "", markup)))


def artist_credit(cfg: Config, items: List["Picked"]) -> str:
    """'🎨 <a href=post>artist</a> · ...' (first artist of each image, deduplicated), or ''."""
    seen: Set[str] = set()
    links = []
    for it in items:
        names = str(it.post.get("tag_string_artist") or "").split()
        name = names[0] if names else ""
        if not name or name.lower() in seen or name.lower() in ("unknown_artist", "third-party_edit"):
            continue
        seen.add(name.lower())
        label = html.escape(name.replace("_", " "))
        url = html.escape(f"{cfg.danbooru}/posts/{int(it.post.get('id') or 0)}", quote=True)
        links.append(f'<a href="{url}">{label}</a>')
    return ("🎨 " + " · ".join(links)) if links else ""


def make_caption(cfg: Config, items: List[Picked], prefix: str = "", headline: str = "") -> str:
    """HTML caption: '#Mualani #HuTao #Reze #genshin_impact #chainsaw_man' (+ '🎨 artist links').
    Series tags appear only for series present; `prefix` (e.g. '🎂') goes in front."""
    parts = ([prefix] if prefix else []) + [hashtag(i.char_tag) for i in items]
    parts += [item_series_hashtag(i) for i in items]
    parts += cfg.hashtags.split()
    seen: Set[str] = set()
    out = []
    for t in parts:
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(html.escape(t))
    text = " ".join(out)
    if headline:
        text = html.escape(headline) + "\n" + text          # e.g. "🎂 Happy Birthday, Kaeya! 🎉"
    if cfg.artist_credit:
        credit = artist_credit(cfg, items)
        while credit and _visible_len(text + "\n" + credit) > 980:    # limit is 1024; headroom for the "originals below" note
            credit = credit.rsplit(" · ", 1)[0] if " · " in credit else ""
        if credit:
            text += "\n" + credit
    return text


# --------------------------------------------------------------------------------------
# One batch
# --------------------------------------------------------------------------------------

def send_batch(cfg: Config, hist: History, items: List[Picked], prefix: str = "", headline: str = "",
               as_kind: Optional[str] = None) -> int:
    """Send items to Telegram in <=10-item albums with ONE caption per chunk (falls back to one by one)."""
    kind = as_kind or ("photo" if cfg.send_as == "photo" else "document")
    sent = 0
    for start in range(0, len(items), 10):
        chunk = items[start:start + 10]
        if len(chunk) >= 2:
            media, files = [], []
            for i, it in enumerate(chunk):
                entry = {"type": kind, "media": f"attach://f{i}"}
                if i == 0:                                   # Telegram shows a caption under the whole
                    entry["caption"] = make_caption(cfg, chunk, prefix, headline)   # album only if exactly one item has one
                    entry["parse_mode"] = "HTML"
                media.append(entry)
                files.append((f"f{i}", f"{it.pid}.{it.ext}", it.path))
            try:
                tg_call(cfg, "sendMediaGroup", {"chat_id": cfg.chat_id, "media": json.dumps(media)}, files)
                hist.add_many([(it.pid, it.md5) for it in chunk])
                sent += len(chunk)
                continue
            except TelegramError as exc:
                if exc.ambiguous or exc.code == 403:
                    log(f"[WARN] album send failed ({exc.desc}); skipping one-by-one fallback to avoid duplicates/permission errors")
                    continue
                log(f"[WARN] album rejected ({exc.desc}); sending one by one")
        for it in chunk:
            try:
                tg_call(cfg, "send" + kind.capitalize(), {
                    "chat_id": cfg.chat_id, "caption": make_caption(cfg, [it], prefix, headline), "parse_mode": "HTML",
                }, [(kind, f"{it.pid}.{it.ext}", it.path)])
                hist.add(it.pid, it.md5)
                sent += 1
            except TelegramError as exc:
                if _is_permanent_media_error(exc):
                    log(f"[WARN] post {it.pid} rejected as invalid media ({exc.desc}); won't retry it")
                    hist.add(it.pid, it.md5)
                else:
                    log(f"[WARN] post {it.pid} not sent ({exc.desc}); keeping eligible for retry")
    return sent


def order_posts(
    cfg: Config,
    posts: List[dict],
    recent_artists: Optional[Set[str]] = None,
    preferred_artists: Optional[Set[str]] = None,
) -> List[dict]:
    """Random order biased towards quality score + artist diversity (SCORE_WEIGHT=0 -> uniform)."""
    posts = list(posts)
    if cfg.score_power <= 0 and not recent_artists and not preferred_artists:
        random.shuffle(posts)
        return posts

    def key(p: dict) -> float:
        w = score_post_quality(p, cfg, recent_artists=recent_artists, preferred_artists=preferred_artists)
        return random.random() ** (1.0 / w)

    return sorted(posts, key=key, reverse=True)


def _pick_from(cfg: Config, hist: History, claimed: Set[int], posts: List[dict],
               tmp_root: Path, label: str, tag: str = "",
               own_tags: Optional[Set[str]] = None, pfilters: Optional[dict] = None,
               recent_artists: Optional[Set[str]] = None,
               state: Optional[State] = None) -> Optional[Picked]:
    pref_artists = pfilters.get("preferred_artists") if pfilters else None
    for post in order_posts(cfg, posts, recent_artists=recent_artists, preferred_artists=pref_artists):
        if not post_is_acceptable(cfg, hist, claimed, post, own_tags, pfilters=pfilters, state=state):
            continue
        variant = choose_variant(cfg, post, pfilters=pfilters)
        if not variant:
            continue
        url, ext = variant
        dest = tmp_root / f"{int(post['id'])}.{ext}"
        try:
            download_file(cfg, url, dest, cfg.max_bytes)
        except TooBig as exc:
            log(f"[SKIP] post {post['id']} too large ({exc})")
            continue
        except Exception as exc:
            log(f"[WARN] post {post['id']}: {exc}")
            continue
        claimed.add(int(post["id"]))
        log(f"[PICK] {label} -> post {post['id']} ({dest.stat().st_size // 1024} KB)")
        return Picked(post, label, dest, ext, tag)
    return None


def run_once(cfg: Config, hist: History, dry_run: bool = False, state: Optional[State] = None,
             profile_override: str = "", count_override: int = 0, slot_time: str = "") -> int:
    tmp_root = cfg.data_dir / "tmp"
    shutil.rmtree(tmp_root, ignore_errors=True)      # wipe leftovers of any crashed run
    tmp_root.mkdir(parents=True, exist_ok=True)
    picked: List[Picked] = []
    try:
        orig_prof = cfg.active_profile
        orig_cnt = cfg.count
        if profile_override:
            cfg.active_profile = profile_override
        if count_override > 0:
            cfg.count = count_override
        prof_name, prof = get_active_profile(cfg, state)
        pfilters = profile_filters(cfg, prof)
        claimed: Set[int] = set()
        recent_artists: Set[str] = set()

        if prof.get("mode") == "tags":
            search_tags = list(prof.get("search_tags") or ["genshin_impact"])
            log(f"[INFO] this batch: profile '{prof_name}' ({len(search_tags)} tag query)")
            for _ in range(max(4, cfg.count * 2)):
                if len(picked) >= cfg.count or STOP.is_set():
                    break
                qtag = random.choice(search_tags)
                try:
                    posts = fetch_random_posts(cfg, qtag)
                except Exception as exc:
                    log(f"[WARN] {exc}")
                    time.sleep(2)
                    continue
                while len(picked) < cfg.count:
                    item = _pick_from(
                        cfg, hist, claimed, posts, tmp_root, prof_name.title(),
                        qtag.split()[0], pfilters=pfilters, recent_artists=recent_artists,
                    )
                    if not item:
                        break
                    recent_artists.update(str(item.post.get("tag_string_artist") or "").lower().split())
                    picked.append(item)
                time.sleep(1)
        else:
            all_chars = apply_gender_overrides(cfg, get_characters(cfg))
            if not all_chars:
                log("[ERROR] no characters available")
                return 0
            gender = pick_run_gender(cfg, all_chars, state)
            labels = [l for l, v in all_chars.items() if gender == "any" or v["gender"] == gender]
            random.shuffle(labels)
            prof_note = f" | profile={prof_name}" if prof_name != "genshin" else ""
            log(f"[INFO] this batch: {gender} characters ({len(labels)} to choose from){prof_note}")
            used: Set[str] = set()
            attempts = 0
            queue = list(labels)
            favs = resolve_favorites(cfg, all_chars, labels)
            if favs and random.randint(1, 100) <= cfg.fav_chance:
                hi = min(cfg.fav_max, cfg.count, len(favs))
                k = random.randint(min(cfg.fav_min, hi), hi)
                chosen = weighted_sample(favs, k)
                if chosen:
                    log(f"[INFO] favorites in this batch: {', '.join(chosen)}")
                    rest = [l for l in labels if l not in favs]      # other favorites sit this batch out
                    queue = rest + chosen[::-1]                       # queue.pop() takes from the end
            while len(picked) < cfg.count and attempts < cfg.max_attempts and not STOP.is_set():
                if len(used) >= len(labels):
                    log("[INFO] every available character already used in this batch")
                    break
                if not queue:
                    queue = [l for l in labels if l not in used]
                    random.shuffle(queue)
                label = queue.pop()
                if label in used:
                    continue                              # different character for every image
                tags = list(all_chars[label]["tags"])
                random.shuffle(tags)                      # a character may have several tags
                item: Optional[Picked] = None
                for tag in tags:
                    attempts += 1
                    try:
                        posts = fetch_random_posts(cfg, tag)
                    except Exception as exc:
                        log(f"[WARN] {exc}")
                        time.sleep(2)
                        continue
                    item = _pick_from(
                        cfg, hist, claimed, posts, tmp_root, label, tag,
                        set(all_chars[label]["tags"]), pfilters=pfilters, recent_artists=recent_artists, state=state,
                    )
                    time.sleep(1)                         # be polite to Danbooru
                    if item:
                        break
                if item:
                    recent_artists.update(str(item.post.get("tag_string_artist") or "").lower().split())
                    picked.append(item)
                    used.add(label)

        if not picked:
            log("[WARN] nothing new to send this round")
            return 0
        if dry_run:
            log(f"[DRY-RUN] would send {len(picked)} image(s); nothing sent or recorded")
            return len(picked)
        if cfg.approval_mode == "manual" and cfg.admin_ids and state is not None:
            n = _send_approval_previews(cfg, state, picked, slot_time=slot_time)
            log(f"[APPROVAL] sent {n}/{len(picked)} preview(s) to admin DM for approval")
            if n and slot_time:
                _mark_schedule_slot(state, slot_time, kind="awaiting_approval")
            return 0
        if state is not None:
            # Route ALL normal posts (single & multi) through ContentQueue + DeliveryEngine (R5-02, R5-04)
            qm = ContentQueue(state)
            engine = DeliveryEngine(cfg, hist, qm)
            claimed_pairs: List[Tuple[Picked, dict]] = []
            slot_day = local_today() if slot_time else ""
            slot_req = int(count_override or cfg.count) if slot_time else 0
            for it in picked:
                q_rec = qm.enqueue(
                    "danbooru", it.post, it.tag, it.char_tag,
                    kind="post", mode=cfg.send_as,
                    slot_time=slot_time, slot_date=slot_day, slot_requested=slot_req,
                )
                claimed_q = qm.claim(q_rec["id"])
                if claimed_q is not None:
                    claimed_pairs.append((it, claimed_q))
            n = engine.deliver_post_batch(claimed_pairs, tmp_root)
            log(f"[DONE] sent {n}/{len(claimed_pairs)} image(s) to Telegram via DeliveryEngine")
            return n
        n = send_batch(cfg, hist, picked)
        log(f"[DONE] sent {n}/{len(picked)} image(s) to Telegram")
        return n
    finally:
        if 'orig_prof' in locals():
            cfg.active_profile = orig_prof
            cfg.count = orig_cnt
        shutil.rmtree(tmp_root, ignore_errors=True)   # always free the disk


# --------------------------------------------------------------------------------------
# Extras: wallpaper drops, birthday spotlights, channel index
# --------------------------------------------------------------------------------------

def local_today() -> str:
    return time.strftime("%Y-%m-%d")


def wallpaper_offsets(cfg: Config) -> List[int]:
    """Chronological minute offsets from WALLPAPER_HOUR (0 .. <1440), preserving wrap-around order."""
    n = cfg.wp_per_day
    return [i * 1440 // n for i in range(n)] if n > 0 else []


def _schedule_cycle(anchor_min: int, now_ts: Optional[float] = None) -> Tuple[str, int]:
    """Return (cycle_anchor_date, elapsed_minutes_since_anchor) handling midnight wrap cleanly."""
    ts = time.time() if now_ts is None else now_ts
    lt = time.localtime(ts)
    now_min = lt.tm_hour * 60 + lt.tm_min
    if now_min >= anchor_min:
        return time.strftime("%Y-%m-%d", lt), now_min - anchor_min
    prev_lt = time.localtime(ts - 86400)
    return time.strftime("%Y-%m-%d", prev_lt), (now_min + 1440) - anchor_min


def schedule_due(state: State, key: str, offsets: List[int], anchor_min: int,
                 now_ts: Optional[float] = None) -> bool:
    """True when the next unposted offset in the current anchor-day cycle has arrived."""
    if not offsets:
        return False
    cycle_date, elapsed = _schedule_cycle(anchor_min, now_ts)
    rec = state.get(key)
    if not isinstance(rec, dict) or rec.get("v") != 2:
        # Fresh state or legacy v1 calendar-date record: skip already-passed slots to avoid a burst
        rec = {"v": 2, "date": cycle_date, "done": sum(1 for off in offsets if off <= elapsed)}
        state.set(key, rec)
    elif rec.get("date") != cycle_date:
        rec = {"v": 2, "date": cycle_date, "done": 0}
        state.set(key, rec)
    done = int(rec.get("done", 0))
    return done < len(offsets) and elapsed >= offsets[done]


def mark_slot_done(state: State, key: str, anchor_min: int = 0, now_ts: Optional[float] = None) -> None:
    cycle_date, _ = _schedule_cycle(anchor_min, now_ts)
    rec = state.get(key)
    cur_done = (
        int(rec.get("done", 0))
        if isinstance(rec, dict) and rec.get("v") == 2 and rec.get("date") == cycle_date
        else 0
    )
    state.set(key, {"v": 2, "date": cycle_date, "done": cur_done + 1})


def wallpaper_variant(cfg: Config, post: dict, kind: str) -> Optional[Tuple[str, str]]:
    """(url, ext) of the ORIGINAL file if the post is a big enough wallpaper of the wanted shape."""
    if post.get("is_deleted") or post.get("is_banned"):
        return None
    url = post.get("file_url") or ""
    ext = Path(urllib.parse.urlparse(url).path).suffix.lstrip(".").lower()
    w, h = int(post.get("image_width") or 0), int(post.get("image_height") or 0)
    if not url or ext not in IMAGE_EXTS or not w or not h:
        return None
    size = int(post.get("file_size") or 0)
    if size and size > cfg.wp_max_bytes:
        return None
    ratio = w / h
    if kind == "pc":
        ok = 1.55 <= ratio <= 1.9 and w >= cfg.wp_min_px
    else:
        ok = 0.45 <= ratio <= 0.65 and h >= cfg.wp_min_px
    return (url, ext) if ok else None


def wallpaper_filename(it: Picked, kind: str, idx: int, total: int, ext: str) -> str:
    """'03_HuTao_pc_7109598.png'. The preview photo and its original file share the same stem, and the
    number follows the order of the previews (it is left out for a single wallpaper)."""
    name = re.sub(r"[\W_]+", "", pretty_name(it.char_tag)) or "wallpaper"
    stem = f"{name}_{kind}_{it.pid}"
    return (f"{idx:02d}_{stem}" if total > 1 else stem) + "." + ext


def _wallpaper_preview(cfg: Config, post: dict, orig_url: str, orig_path: Path,
                       tmp_root: Path) -> Optional[Path]:
    """The photo shown above the original: Danbooru's sample version (small, always a valid Telegram photo)."""
    limit = 10 * 1024 * 1024                                   # Telegram photo size limit
    large = post.get("large_file_url") or ""
    lext = Path(urllib.parse.urlparse(large).path).suffix.lstrip(".").lower()
    if large and large != orig_url and lext in ("jpg", "jpeg", "png"):      # sendPhoto can reject .webp
        dest = tmp_root / f"{int(post['id'])}_preview.{lext}"
        try:
            download_file(cfg, large, dest, limit)
            return dest
        except Exception as exc:
            log(f"[SKIP] wallpaper post {post['id']}: preview failed ({exc})")
            return None
    w, h = int(post.get("image_width") or 0), int(post.get("image_height") or 0)
    if orig_path.suffix.lstrip(".").lower() in ("jpg", "jpeg", "png") \
            and orig_path.stat().st_size <= limit and w + h <= 10000:   # a small original is its own preview
        return orig_path
    log(f"[SKIP] wallpaper post {post['id']}: no usable preview")
    return None


def _send_files(cfg: Config, kind: str, files: List[Tuple[Path, str]], caption: str,
                reply_to: Optional[int] = None) -> Tuple[List[bool], Optional[int]]:
    """Send files (path, filename) in <=10-item albums (single message for 1-item chunks); caption on first item.
    Falls back to one message each if an album is refused. Returns (delivered flags, first message id)."""
    base = {"chat_id": cfg.chat_id}
    if reply_to:
        base["reply_parameters"] = json.dumps({"message_id": reply_to, "allow_sending_without_reply": True})
    all_flags: List[bool] = []
    first: Optional[int] = None
    for start in range(0, len(files), 10):
        chunk = files[start:start + 10]
        if len(chunk) >= 2:
            media, up = [], []
            for i, (path, fname) in enumerate(chunk):
                entry = {"type": kind, "media": f"attach://f{i}"}
                if start == 0 and i == 0:
                    entry["caption"] = caption
                    entry["parse_mode"] = "HTML"
                media.append(entry)
                up.append((f"f{i}", fname, path))
            try:
                res = tg_call(cfg, "sendMediaGroup", {**base, "media": json.dumps(media)}, up)
                mid = int(res[0]["message_id"]) if isinstance(res, list) and res else None
                if first is None and mid is not None:
                    first = mid
                all_flags.extend([True] * len(chunk))
                continue
            except TelegramError as exc:
                if exc.ambiguous or exc.code == 403:
                    log(f"[WARN] {kind} album failed ({exc.desc}); skipping one-by-one fallback")
                    all_flags.extend([False] * len(chunk))
                    continue
                log(f"[WARN] {kind} album rejected ({exc.desc}); sending one by one")
        for i, (path, fname) in enumerate(chunk):
            fields = dict(base)
            if start == 0 and i == 0:
                fields["caption"] = caption
                fields["parse_mode"] = "HTML"
            try:
                res = tg_call(cfg, "send" + kind.capitalize(), fields, [(kind, fname, path)])
                all_flags.append(True)
                if first is None and isinstance(res, dict) and res.get("message_id"):
                    first = int(res["message_id"])
            except TelegramError as exc:
                log(f"[WARN] {fname} not sent: {exc}")
                all_flags.append(False)
    return all_flags, first


def send_wallpapers(cfg: Config, hist: History, items: List[Picked], kind: str) -> int:
    """WALLPAPER_SEND=both: preview photo album (hashtags) + the original files as a reply, named to match.
    WALLPAPER_SEND=document: only the original files."""
    total = len(items)
    title = "🖼 " + ("PC" if kind == "pc" else "Mobile") + " wallpaper"
    both = cfg.wp_send == "both"
    photo_ok = [False] * total
    reply_to: Optional[int] = None
    if both:
        files = [(it.preview_path or it.path,
                  wallpaper_filename(it, kind, i + 1, total, (it.preview_path or it.path).suffix.lstrip(".")))
                 for i, it in enumerate(items)]
        note = "⬇️ original below" if total == 1 else f"⬇️ originals below (01–{total:02d})"
        photo_ok, reply_to = _send_files(cfg, "photo", files, make_caption(cfg, items, title) + "\n" + note)
    docs = [(it.path, wallpaper_filename(it, kind, i + 1, total, it.ext)) for i, it in enumerate(items)]
    if both:
        if total == 1:
            dcaption = "📎 " + html.escape(pretty_name(items[0].char_tag)) + " · original file"
        else:
            dcaption = "📎 " + " · ".join(f"{i + 1:02d} {html.escape(pretty_name(it.char_tag))}"
                                         for i, it in enumerate(items))
    else:
        dcaption = make_caption(cfg, items, title)
    doc_ok, _ = _send_files(cfg, "document", docs, dcaption, reply_to)
    delivered = [(a and b) if both else b for a, b in zip(photo_ok, doc_ok)]
    hist.add_many([(it.pid, it.md5) for it, ok in zip(items, delivered) if ok])
    return sum(delivered)


def run_wallpaper(cfg: Config, hist: History, chars: Dict[str, dict], kind: str,
                  dry_run: bool = False, count_override: Optional[int] = None,
                  state: Optional[State] = None) -> int:
    target_count = max(1, int(count_override)) if count_override is not None else cfg.wp_count
    tmp_root = cfg.data_dir / "tmp_wp"
    shutil.rmtree(tmp_root, ignore_errors=True)
    tmp_root.mkdir(parents=True, exist_ok=True)
    picked: List[Picked] = []
    resumed_sent = 0
    try:
        # Resume any partially delivered queued wallpapers first without resending completed halves
        if state is not None and not dry_run:
            qm = ContentQueue(state)
            engine = DeliveryEngine(cfg, hist, qm)
            while resumed_sent < target_count and not STOP.is_set():
                q_item = qm.claim_next(kind="wallpaper", wp_kind=kind)
                if not q_item:
                    break
                if engine.deliver_wallpaper_item(q_item, tmp_root):
                    resumed_sent += 1
                    log(f"[WALLPAPER] resumed queued post {q_item['post_id']} cleanly")
            if resumed_sent >= target_count:
                return resumed_sent
            target_count -= resumed_sent
        labels = list(chars)
        random.shuffle(labels)
        claimed: Set[int] = set()
        used: Set[str] = set()
        tries = 0
        for label in labels:
            if len(picked) >= target_count or tries >= 30 or STOP.is_set():
                break
            tags = list(chars[label]["tags"])
            tag = random.choice(tags)
            tries += 1
            try:
                posts = fetch_random_posts(cfg, tag)
            except Exception as exc:
                log(f"[WARN] {exc}")
                time.sleep(2)
                continue
            time.sleep(1)
            for post in order_posts(cfg, posts):
                if label in used or not post_is_acceptable(cfg, hist, claimed, post, set(tags), state=state):
                    continue
                variant = wallpaper_variant(cfg, post, kind)
                if not variant:
                    continue
                url, ext = variant
                dest = tmp_root / f"{int(post['id'])}.{ext}"
                try:
                    download_file(cfg, url, dest, cfg.wp_max_bytes)
                except Exception as exc:
                    log(f"[SKIP] wallpaper post {post['id']}: {exc}")
                    continue
                preview: Optional[Path] = None
                if cfg.wp_send == "both":
                    preview = _wallpaper_preview(cfg, post, url, dest, tmp_root)
                    if preview is None:
                        dest.unlink(missing_ok=True)
                        continue
                claimed.add(int(post["id"]))
                used.add(label)
                log(f"[WALLPAPER] {label} -> post {post['id']} ({dest.stat().st_size // 1024} KB)")
                item = Picked(post, label, dest, ext, tag)
                item.preview_path = preview
                picked.append(item)
                break
        if not picked:
            if resumed_sent == 0:
                log(f"[WARN] no {kind} wallpaper found this time")
            return resumed_sent
        if dry_run:
            return len(picked)
        if state is not None:
            # Route all wallpaper drops (all modes & counts) through ContentQueue + DeliveryEngine (R3-05)
            qm = ContentQueue(state)
            engine = DeliveryEngine(cfg, hist, qm)
            delivered_now = 0
            for it in picked:
                q_rec = qm.enqueue("danbooru", it.post, it.tag, it.char_tag, kind="wallpaper", wp_kind=kind, mode=cfg.wp_send)
                claimed_q = qm.claim(q_rec["id"])
                if claimed_q and engine.deliver_wallpaper_item(claimed_q, tmp_root):
                    delivered_now += 1
            n = delivered_now + resumed_sent
            log(f"[DONE] sent {n}/{len(picked) + resumed_sent} wallpaper(s) to Telegram")
            return n
        n = send_wallpapers(cfg, hist, picked, kind) + resumed_sent
        log(f"[DONE] sent {n}/{len(picked) + resumed_sent} wallpaper(s) to Telegram")
        return n
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def birthday_labels(chars: Dict[str, dict], today_md: str, leap: bool) -> List[str]:
    """Labels of pool characters whose birthday is today (Feb 29 birthdays move to Feb 28 off-years)."""
    wanted = {today_md} | ({"02-29"} if today_md == "02-28" and not leap else set())
    names = {n for n, md in BIRTHDAYS.items() if md in wanted}
    out = []
    for label, info in chars.items():
        tags = set(info["tags"])
        if label.lower() in names or any({default_tag(n), _norm_tag(n)} & tags for n in names):
            out.append(label)
    return out


def run_birthday(cfg: Config, hist: History, label: str, info: dict, state: Optional[State] = None) -> int:
    tmp_root = cfg.data_dir / "tmp_bday"
    shutil.rmtree(tmp_root, ignore_errors=True)
    tmp_root.mkdir(parents=True, exist_ok=True)
    picked: List[Picked] = []
    try:
        claimed: Set[int] = set()
        tags = list(info["tags"])
        narrow = "solo" if "solo" in cfg.require else ""     # only solo art: far more usable posts per sample
        for _ in range(14):                                  # random samples until the album is full
            if len(picked) >= cfg.bday_count or STOP.is_set():
                break
            tag = random.choice(tags)
            try:
                posts = fetch_random_posts(cfg, tag, narrow)
            except Exception as exc:
                log(f"[WARN] {exc}")
                time.sleep(2)
                continue
            time.sleep(1)
            ok = [p for p in posts if post_is_acceptable(cfg, hist, claimed, p, set(tags), state=state)]
            log(f"[INFO] {label} ({tag}): {len(posts)} posts fetched, {len(ok)} pass the filters, "
                f"{sum(1 for p in ok if choose_variant(cfg, p))} sendable")
            while len(picked) < cfg.bday_count:
                item = _pick_from(cfg, hist, claimed, posts, tmp_root, label, tag, set(tags), state=state)
                if not item:
                    break
                picked.append(item)
        if not picked:
            log(f"[WARN] no images for {label}'s birthday")
            return 0
        headline = cfg.bday_message.replace("{name}", label).replace("{date}", time.strftime("%B %d").replace(" 0", " "))
        if state is not None:
            qm = ContentQueue(state)
            engine = DeliveryEngine(cfg, hist, qm)
            claimed_pairs: List[Tuple[Picked, dict]] = []
            for it in picked:
                q_rec = qm.enqueue("danbooru", it.post, it.tag, it.char_tag, kind="post", mode=cfg.send_as)
                claimed_q = qm.claim(q_rec["id"])
                if claimed_q is not None:
                    claimed_pairs.append((it, claimed_q))
            n = engine.deliver_post_batch(claimed_pairs, tmp_root, headline=headline)
        else:
            n = send_batch(cfg, hist, picked, headline=headline)
        log(f"[DONE] birthday spotlight for {label}: sent {n}/{len(picked)} image(s)")
        return n
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def index_texts(cfg: Config, chars: Dict[str, dict]) -> List[str]:
    """Female / Male / Other #hashtag index, split into messages under Telegram's 4096-char limit."""
    groups = {"female": [], "male": [], "other": []}
    for label, info in chars.items():
        groups[info.get("gender") if info.get("gender") in ("female", "male") else "other"].append(label)
    heads = {"female": "👩 Female characters", "male": "👨 Male characters", "other": "✨ Other"}
    msgs: List[str] = []
    for g in ("female", "male", "other"):
        tags = sorted(hashtag(l) for l in groups[g])
        if not tags:
            continue
        head = f"{heads[g]} ({len(tags)})"
        chunk: List[str] = []
        size = 0
        part = 0
        for t in tags + [""]:
            if t == "" or size + len(t) + 1 > 3800:
                if chunk:
                    title = head if part == 0 else head + " (cont.)"
                    msgs.append(title + "\n\n" + " ".join(chunk))
                    part += 1
                    chunk, size = [], 0
            if t:
                chunk.append(t)
                size += len(t) + 1
    return msgs


def update_index(cfg: Config, state: State, chars: Dict[str, dict]) -> None:
    texts = index_texts(cfg, chars)
    if not texts:
        return
    stored = state.get("index")
    if isinstance(stored, list) and stored:
        msgs = [dict(m) for m in stored]
    else:
        msgs = [{"id": i, "text": None} for i in cfg.index_ids]
    if [m.get("text") for m in msgs] == texts:
        return                                               # nothing changed
    new_msgs: List[dict] = []
    for i, text in enumerate(texts):
        cur = msgs[i] if i < len(msgs) else None
        if cur and cur.get("text") == text:
            new_msgs.append(cur)
            continue
        if cur:
            try:
                tg_call(cfg, "editMessageText", {"chat_id": cfg.chat_id, "message_id": str(cur["id"]),
                                                 "text": text})
                new_msgs.append({"id": cur["id"], "text": text})
                continue
            except TelegramError as exc:
                if "not modified" in exc.desc.lower():
                    new_msgs.append({"id": cur["id"], "text": text})
                    continue
                log(f"[WARN] index edit failed ({exc.desc}); posting a new index message")
        res = tg_call(cfg, "sendMessage", {"chat_id": cfg.chat_id, "text": text,
                                           "disable_notification": "true"})
        mid = int((res or {}).get("message_id") or 0)
        new_msgs.append({"id": mid, "text": text})
        if i == 0 and cfg.index_pin and mid:
            try:
                tg_call(cfg, "pinChatMessage", {"chat_id": cfg.chat_id, "message_id": str(mid),
                                                "disable_notification": "true"})
            except TelegramError as exc:
                log(f"[WARN] could not pin index post ({exc.desc})")
    for extra in msgs[len(texts):]:
        try:
            tg_call(cfg, "deleteMessage", {"chat_id": cfg.chat_id, "message_id": str(extra["id"])})
        except TelegramError:
            pass
    state.set("index", new_msgs)
    log("[INDEX] posts up to date; ids: " + ",".join(str(m["id"]) for m in new_msgs)
        + "  (set INDEX_MESSAGE_IDS to this so a redeploy edits them instead of re-posting)")


_EXTRA_TRIED: Dict[str, float] = {}


def _retry_ok(key: str, tick: bool) -> bool:
    """Between batches (tick=True) a failed wallpaper/birthday attempt is retried at most every 10 minutes."""
    if tick and time.time() - _EXTRA_TRIED.get(key, 0.0) < 600:
        return False
    _EXTRA_TRIED[key] = time.time()
    return True


def run_extras(cfg: Config, hist: History, state: State, tick: bool = False) -> None:
    """Wallpaper, birthdays, index. Called after each batch in --loop, and (tick=True) every minute in
    between so scheduled posts go out at their exact minute. Never raises."""
    lt = time.localtime()
    now_min = lt.tm_hour * 60 + lt.tm_min
    try:
        chars = apply_gender_overrides(cfg, get_characters(cfg))
    except Exception as exc:
        log(f"[WARN] extras skipped: {exc}")
        return
    if cfg.wp_per_day > 0 and schedule_due(state, "wp", wallpaper_offsets(cfg), cfg.wp_minute) and _retry_ok("wp", tick):
        rem_day = _daily_remaining(cfg, state)
        if rem_day is not None and rem_day <= 0:
            log("[INFO] wallpaper drop deferred: global DAILY_POST_LIMIT reached")
        else:
            try:
                wp_rec = state.get("wp") or {}
                need = int(wp_rec.get("rem") or cfg.wp_count)
                ask = min(need, rem_day) if rem_day is not None else need
                sent = run_wallpaper(cfg, hist, chars, cfg.wp_type, count_override=ask, state=state)
                if sent:
                    _bump_daily_posted(state, sent)
                    record_analytics(state, "wallpapers", sent)
                if sent >= need:
                    mark_slot_done(state, "wp", cfg.wp_minute)
                elif sent > 0:
                    wp_rec["rem"] = need - sent
                    state.set("wp", wp_rec)
                    log(f"[WARN] wallpaper drop partially delivered ({sent}/{need}); will retry remaining {need - sent}")
            except Exception as exc:
                log(f"[ERROR] wallpaper failed: {exc}")
    if cfg.birthdays:
        try:
            today = local_today()
            rec = state.get("bday")
            todays = sorted(birthday_labels(chars, time.strftime("%m-%d"), _is_leap(lt.tm_year)))
            if not isinstance(rec, dict):
                # no record yet (first run, or a redeploy wiped data/): if the posting hour has already
                # passed today, assume today's birthdays were posted earlier instead of re-posting them
                rec = {"date": today, "done": todays if now_min >= cfg.bday_minute else []}
                state.set("bday", rec)
            elif rec.get("date") != today:
                rec = {"date": today, "done": []}
                state.set("bday", rec)
            if now_min >= cfg.bday_minute and any(
                    l not in rec["done"] for l in birthday_labels(chars, time.strftime("%m-%d"), _is_leap(lt.tm_year))
            ) and _retry_ok("bday", tick):
                for label in birthday_labels(chars, time.strftime("%m-%d"), _is_leap(lt.tm_year)):
                    if label in rec["done"] or STOP.is_set():
                        continue
                    rem_day = _daily_remaining(cfg, state)
                    if rem_day is not None and rem_day <= 0:
                        log(f"[INFO] birthday spotlight for {label} deferred: global DAILY_POST_LIMIT reached")
                        break
                    log(f"[INFO] it's {label}'s birthday!")
                    b_sent = run_birthday(cfg, hist, label, chars[label], state=state)
                    if b_sent:
                        _bump_daily_posted(state, b_sent)
                        record_analytics(state, "published", b_sent, profile="birthday")
                        rec["done"].append(label)
                        state.set("bday", rec)
        except Exception as exc:
            log(f"[ERROR] birthday post failed: {exc}")
    if cfg.index_posts and not tick:
        try:
            update_index(cfg, state, chars)
        except Exception as exc:
            log(f"[ERROR] index update failed: {exc}")
    if cfg.hoyolab_official and time.time() - _EXTRA_TRIED.get("hoyolab", 0.0) >= cfg.hoyolab_interval * 60:
        _EXTRA_TRIED["hoyolab"] = time.time()
        rem_day = _daily_remaining(cfg, state)
        if rem_day is not None and rem_day <= 0:
            log("[INFO] HoYoLAB official check deferred: global DAILY_POST_LIMIT reached")
        else:
            try:
                o_sent = run_hoyolab_official(cfg, state)
                if o_sent:
                    _bump_daily_posted(state, o_sent)
                    record_analytics(state, "official", o_sent)
            except Exception as exc:
                log(f"[WARN] HoYoLAB official check failed: {exc}")
    if (
        cfg.backup_gist_id
        and cfg.github_token
        and cfg.backup_hours > 0
        and time.time() - _EXTRA_TRIED.get("gist_backup", 0.0) >= cfg.backup_hours * 3600
    ):
        _EXTRA_TRIED["gist_backup"] = time.time()
        try:
            backup_to_gist(cfg)
            record_analytics(state, "backup", 1)
        except Exception as exc:
            log(f"[WARN] scheduled Gist backup failed: {exc}")
            notify_admin_alert(cfg, state, "gist_backup", f"Scheduled Gist backup failed: <code>{html.escape(str(exc)[:200])}</code>")


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


# --------------------------------------------------------------------------------------
# HoYoLAB official watcher (birthday art + <blockquote> quote, monthly calendar wallpapers)
# --------------------------------------------------------------------------------------

HOYOLAB_API = "https://bbs-api-os.hoyolab.com/community/post/wapi/userPost"
HOYOLAB_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
_MONTH_RE = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|october|november|december)\b",
    re.I,
)
_BDAY_TITLE_RE = re.compile(r"^happy\s+birthday,?\s+(.+?)\s*[!！.]*$", re.I)
_SPECIAL_TITLE_RE = re.compile(
    r"\b(lantern\s+rite|new\s+year|lunar\s+new\s+year|christmas|halloween|"
    r"valentine(?:'s)?|white\s+day|anniversary|mid-autumn|dragon\s+boat|"
    r"children'?s\s+day|solstice|commemorative\s+illustration|illustration\s+of)\b",
    re.I,
)
_HOYOLAB_PROMO_RE = re.compile(
    r"\b(event\s+wish|web\s+event|giveaway|prize|merch|amazon|survey|concert|"
    r"contest|tiktok|twitch|update\s+details|preview\s+page|special\s+program|"
    r"maintenance|redeem|quiz|guide|ost\s+album|emoji|sticker|paimon'?s\s+paintings)\b",
    re.I,
)


def _hoyolab_headers() -> Dict[str, str]:
    return {
        "User-Agent": HOYOLAB_UA,
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.hoyolab.com/",
        "Origin": "https://www.hoyolab.com",
        "x-rpc-language": "en-us",
        "x-rpc-client_type": "4",
    }


def hoyolab_fetch_posts(cfg: Config, size: int = 20) -> List[dict]:
    """Fetch recent posts from Genshin Impact Official on HoYoLAB (public JSON API)."""
    url = f"{HOYOLAB_API}?{urllib.parse.urlencode({'uid': cfg.hoyolab_uid, 'size': str(size)})}"
    req = urllib.request.Request(url, headers=_hoyolab_headers())
    with urllib.request.urlopen(req, timeout=25) as r:
        payload = json.loads(r.read().decode("utf-8"))
    if int(payload.get("retcode") or 0) != 0:
        raise RuntimeError(f"HoYoLAB API retcode {payload.get('retcode')}: {payload.get('message')}")
    items = (payload.get("data") or {}).get("list") or []
    return [it for it in items if isinstance(it, dict)]


def extract_hoyolab_quote(post: dict) -> str:
    """Extract clean character dialogue from a HoYoLAB post's structured_content or content."""
    chunks: List[str] = []
    sc = post.get("structured_content")
    if isinstance(sc, str) and sc.strip():
        try:
            ops = json.loads(sc)
            if isinstance(ops, list):
                for op in ops:
                    ins = op.get("insert") if isinstance(op, dict) else None
                    if isinstance(ins, str):
                        chunks.append(ins)
        except ValueError:
            pass
    text = "".join(chunks)
    if not text.strip():
        raw = str(post.get("content") or "")
        text = html.unescape(re.sub(r"<[^>]+>", "\n", raw))

    lines: List[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        low = line.lower()
        # Skip boilerplate footer lines, hashtags, and promo links
        if (
            low.startswith("#")
            or "http://" in low
            or "https://" in low
            or low.startswith(("tap ", "click ", "visit ", "download ", "thank you to ", "illustrator:"))
            or "hoyolab" in low
            or "genshin impact" in low and len(line) < 45
        ):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def classify_hoyolab_post(item: dict) -> Optional[Tuple[str, str]]:
    """Return ('birthday'|'calendar'|'wallpaper'|'special', label) for matching official posts, else None."""
    post = item.get("post") or {}
    subject = str(post.get("subject") or "").strip()
    if not subject:
        return None
    m = _BDAY_TITLE_RE.match(subject)
    if m:
        char_name = m.group(1).strip()
        if char_name and len(char_name) <= 40:
            return ("birthday", char_name)
    low = subject.lower()
    if "calendar" in low and ("wallpaper" in low or _MONTH_RE.search(low)):
        return ("calendar", subject)
    if _HOYOLAB_PROMO_RE.search(low):
        return None
    if "wallpaper" in low:
        return ("wallpaper", subject)
    if _SPECIAL_TITLE_RE.search(low):
        return ("special", subject)
    return None


def format_official_special_caption(cfg: Config, title: str, quote: str = "", icon: str = "✨") -> str:
    """Format an official holiday/festival or wallpaper pack caption with optional <blockquote>."""
    tag_parts = ["#GenshinImpact", "#genshin_impact"] + cfg.hashtags.split()
    seen: Set[str] = set()
    uniq_tags: List[str] = []
    for t in tag_parts:
        if t and t.lower() not in seen:
            seen.add(t.lower())
            uniq_tags.append(html.escape(t))
    header = f"{icon} {html.escape(title)}\n{' '.join(uniq_tags)}"
    if not quote:
        return header
    budget = max(80, 1000 - _visible_len(header) - 4)
    q = quote.strip()
    if len(q) > budget:
        q = q[: budget - 1].rsplit(" ", 1)[0].rstrip(".,;:") + "…"
    return f"{header}\n\n<blockquote>{html.escape(q)}</blockquote>"


def format_official_birthday_caption(cfg: Config, char_name: str, quote: str) -> str:
    """Format the official birthday card caption with Telegram's native HTML <blockquote>."""
    tag = hashtag(char_name)
    tag_parts = ["#GenshinImpact", tag] + cfg.hashtags.split()
    seen: Set[str] = set()
    uniq_tags: List[str] = []
    for t in tag_parts:
        if t and t.lower() not in seen:
            seen.add(t.lower())
            uniq_tags.append(html.escape(t))
    header = f"Happy Birthday, {html.escape(char_name)}!\n{' '.join(uniq_tags)}"
    if not quote:
        return header
    # Keep total visible length safely under Telegram's 1,024-character photo caption cap
    budget = max(80, 1000 - _visible_len(header) - 4)
    q = quote.strip()
    if len(q) > budget:
        q = q[: budget - 1].rsplit(" ", 1)[0].rstrip(".,;:") + "…"
    return f"{header}\n\n<blockquote>{html.escape(q)}</blockquote>"


def _download_hoyolab_image(url: str, dest: Path, max_bytes: int = 10 * 1024 * 1024) -> None:
    """Download an official HoYoLAB CDN image (strips resize/webp query params for full quality)."""
    clean_url = url.split("?", 1)[0] if "x-oss-process=" in url else url
    req = urllib.request.Request(clean_url, headers={"User-Agent": HOYOLAB_UA, "Referer": "https://www.hoyolab.com/"})
    with urllib.request.urlopen(req, timeout=60) as r:
        total = 0
        with open(dest, "wb") as f:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise TooBig(f">{max_bytes / 1048576:.0f} MB")
                f.write(chunk)
    with open(dest, "rb") as f:
        head = f.read(12)
    ok = head[:3] == b"\xff\xd8\xff" or head[:8] == b"\x89PNG\r\n\x1a\n" or \
        (head[:4] == b"RIFF" and head[8:12] == b"WEBP")
    if not ok:
        dest.unlink(missing_ok=True)
        raise IOError("HoYoLAB image response is not JPEG/PNG/WEBP")


def run_hoyolab_official(cfg: Config, state: State, dry_run: bool = False) -> int:
    """Check Genshin Impact Official on HoYoLAB and post any new birthday art or calendar wallpapers."""
    if not (cfg.hoyolab_birthdays or cfg.hoyolab_calendars or cfg.hoyolab_specials or cfg.hoyolab_wallpapers):
        return 0
    items = hoyolab_fetch_posts(cfg, size=20)
    seen_ids: List[str] = [str(x) for x in (state.get("hoyolab_seen") or [])]
    seen_set = set(seen_ids)
    bday_done: Dict[str, List[str]] = dict(state.get("hoyolab_bday_done") or {})
    now = time.time()
    posted = 0

    tmp_root = cfg.data_dir / "tmp_hoyo"
    shutil.rmtree(tmp_root, ignore_errors=True)
    tmp_root.mkdir(parents=True, exist_ok=True)
    try:
        # Process oldest-first so chronological order is preserved
        for item in reversed(items):
            post = item.get("post") or {}
            pid = str(post.get("post_id") or "").strip()
            if not pid or pid in seen_set:
                continue
            created = int(post.get("created_at") or 0)
            # Only post recent items (last 48h for birthdays, 72h for calendars) so a fresh start never spams
            match = classify_hoyolab_post(item)
            if not match:
                continue
            kind, title_val = match
            max_age = 48 * 3600 if kind == "birthday" else 72 * 3600
            if created and (now - created) > max_age:
                seen_ids.append(pid)
                seen_set.add(pid)
                continue

            img_urls = [
                str(im.get("url") or "").strip()
                for im in (item.get("image_list") or [])
                if isinstance(im, dict) and im.get("url")
            ]
            if not img_urls:
                continue

            try:
                if kind == "birthday":
                    if not cfg.hoyolab_birthdays:
                        continue
                    today = local_today()
                    done_today = list(bday_done.get(today, []))
                    if title_val.lower() in done_today:
                        seen_ids.append(pid)
                        seen_set.add(pid)
                        if not dry_run:
                            state.set("hoyolab_seen", seen_ids[-200:])
                        continue
                    quote = extract_hoyolab_quote(post)
                    if not quote:
                        continue
                    caption = format_official_birthday_caption(cfg, title_val, quote)
                    img_url = img_urls[0]
                    ext = Path(urllib.parse.urlparse(img_url.split("?", 1)[0]).path).suffix.lstrip(".").lower()
                    if ext not in ("jpg", "jpeg", "png"):
                        ext = "jpg"
                    dest = tmp_root / f"hoyo_{pid}.{ext}"
                    _download_hoyolab_image(img_url, dest)
                    if dry_run:
                        log(f"[DRY-RUN] HoYoLAB birthday: {title_val} (post {pid}, {len(quote)} chars quote)")
                        posted += 1
                        continue
                    safe_name = re.sub(r"[\W_]+", "", title_val) or "birthday"
                    flags, _ = _send_files(cfg, "photo", [(dest, f"{safe_name}_birthday.{ext}")], caption)
                    if flags and all(flags):
                        posted += 1
                        done_today.append(title_val.lower())
                        bday_done = {today: done_today}
                        seen_ids.append(pid)
                        seen_set.add(pid)
                        state.set("hoyolab_seen", seen_ids[-200:])
                        state.set("hoyolab_bday_done", bday_done)
                        log(f"[HOYOLAB] posted official birthday card for {title_val} (post {pid})")

                elif kind in ("calendar", "wallpaper", "special"):
                    if kind == "calendar" and not cfg.hoyolab_calendars:
                        continue
                    if kind == "wallpaper" and not cfg.hoyolab_wallpapers:
                        continue
                    if kind == "special" and not cfg.hoyolab_specials:
                        continue
                    files_to_send: List[Tuple[Path, str]] = []
                    target_urls = img_urls[:10]
                    for idx, u in enumerate(target_urls, start=1):
                        ext = Path(urllib.parse.urlparse(u.split("?", 1)[0]).path).suffix.lstrip(".").lower()
                        if ext not in ("jpg", "jpeg", "png"):
                            ext = "jpg"
                        dest = tmp_root / f"hoyo_{pid}_{idx}.{ext}"
                        try:
                            _download_hoyolab_image(u, dest)
                            files_to_send.append((dest, f"{kind}_{pid}_{idx:02d}.{ext}"))
                        except Exception as exc:
                            log(f"[WARN] HoYoLAB {kind} image {idx} skipped: {exc}")
                    if not files_to_send:
                        continue
                    icon = {"calendar": "🗓", "wallpaper": "🖼", "special": "✨"}[kind]
                    quote = extract_hoyolab_quote(post) if kind == "special" else ""
                    caption = format_official_special_caption(cfg, title_val, quote=quote, icon=icon)
                    if dry_run:
                        log(f"[DRY-RUN] HoYoLAB {kind}: {title_val} ({len(files_to_send)} image(s))")
                        posted += 1
                        continue
                    flags, _ = _send_files(cfg, "photo", files_to_send, caption)
                    if flags and all(flags) and len(files_to_send) == len(target_urls):
                        posted += 1
                        seen_ids.append(pid)
                        seen_set.add(pid)
                        state.set("hoyolab_seen", seen_ids[-200:])
                        log(f"[HOYOLAB] posted official {kind}: {title_val} ({sum(flags)} img)")
                    elif any(flags):
                        log(f"[WARN] HoYoLAB {kind} '{title_val}' only partially delivered ({sum(flags)}/{len(target_urls)}); will not mark fully seen")
            except Exception as exc:
                log(f"[WARN] HoYoLAB post {pid} failed (continuing): {exc}")

        if not dry_run:
            state.set("hoyolab_seen", seen_ids[-200:])
            state.set("hoyolab_bday_done", bday_done)
        return posted
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


# --------------------------------------------------------------------------------------
# Checks, health endpoint, scheduler
# --------------------------------------------------------------------------------------

def run_check(cfg: Config) -> int:
    cfg.check_telegram()
    ok = True
    try:
        me = tg_call(cfg, "getMe", {})
        log(f"[OK] bot @{me.get('username')} authenticated")
        chat = tg_call(cfg, "getChat", {"chat_id": cfg.chat_id})
        log(f"[OK] chat found: {chat.get('title') or chat.get('username') or chat.get('first_name')} ({chat.get('type')})")
        if chat.get("type") in ("channel", "supergroup", "group"):
            m = tg_call(cfg, "getChatMember", {"chat_id": cfg.chat_id, "user_id": str(me["id"])})
            if m.get("status") not in ("administrator", "creator"):
                log("[FAIL] the bot is not an admin of that chat (channels need admin + 'Post messages')")
                ok = False
            elif chat.get("type") == "channel" and m.get("status") == "administrator" and not m.get("can_post_messages"):
                log("[FAIL] bot is admin in the channel but lacks 'Post messages' permission")
                ok = False
            else:
                log(f"[OK] bot is {m.get('status')} in the chat (posting allowed)")
    except Exception as exc:
        log(f"[FAIL] Telegram: {exc}")
        ok = False
    try:
        rows = dan_get_json(cfg, "posts.json", {"tags": "genshin_impact", "limit": "1", "only": "id"})
        log(f"[OK] Danbooru reachable ({len(rows)} test post)")
    except Exception as exc:
        log(f"[FAIL] Danbooru: {exc}")
        ok = False
    if cfg.hoyolab_official:
        try:
            hposts = hoyolab_fetch_posts(cfg, size=5)
            log(f"[OK] HoYoLAB official feed reachable ({len(hposts)} recent post(s))")
        except Exception as exc:
            log(f"[WARN] HoYoLAB official feed unreachable (non-fatal): {exc}")
    return 0 if ok else 1


class _Health(BaseHTTPRequestHandler):
    status_text = "ok"

    def do_GET(self) -> None:  # noqa: N802
        body = f"ok\n{_Health.status_text}\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_HEAD = do_GET  # noqa: N815

    def log_message(self, *_args) -> None:
        pass


SELF_UPDATE_URL_DEFAULT = "https://raw.githubusercontent.com/infinity6901/tg-image-bot/main/danbooru_tg_bot.py"


def _env_on(name: str) -> bool:
    return (os.environ.get(name) or "").strip().lower() in ("1", "true", "yes", "on")


def self_update() -> str:
    """Download the newest script and replace this file. Returns 'updated', 'current' or 'failed'.

    Safe by design: the download must look like this script and must compile, the old file is
    kept as <name>.py.bak, and any problem simply leaves the current version in place.
    """
    url = (os.environ.get("SELF_UPDATE_URL") or SELF_UPDATE_URL_DEFAULT).strip()
    me = Path(__file__).resolve()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read(5 * 1024 * 1024 + 1)
        if len(raw) > 5 * 1024 * 1024:
            raise ValueError("download is unexpectedly large")
        text = raw.decode("utf-8").replace("\r\n", "\n")
        if "def main(" not in text or "danbooru-tg-bot" not in text:
            raise ValueError("download does not look like this script")
        compile(text, str(me), "exec")                       # refuse files with syntax errors
        if text == me.read_text(encoding="utf-8").replace("\r\n", "\n"):
            return "current"
        tmp = me.with_name(me.name + ".new")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        shutil.copy2(me, me.with_name(me.name + ".bak"))     # one-step rollback if ever needed
        os.replace(tmp, me)
        return "updated"
    except Exception as exc:
        log(f"[WARN] self-update skipped: {exc}")
        return "failed"


def restart_self() -> None:
    """Re-run this (just updated) script with the same arguments."""
    log("[INFO] new version installed, restarting...")
    os.environ["_DTG_RESTARTED"] = "1"                       # no second update check at startup
    try:
        os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve())] + sys.argv[1:])
    except OSError as exc:
        log(f"[WARN] could not restart ({exc}); the new version will be used at the next start")


# --------------------------------------------------------------------------------------
# Backup & Restore (Private GitHub Gist auto-sync + Telegram .zip /backup & /restore)
# --------------------------------------------------------------------------------------

BACKUP_DATA_FILES = ("history.json", "state.json", "characters.json")


def _gist_headers(cfg: Config) -> Dict[str, str]:
    return {
        "User-Agent": UA,
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {cfg.github_token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
    }


def build_backup_payload(cfg: Config) -> dict:
    """Bundle history.json, state.json, and characters.json into one JSON snapshot."""
    files_obj: Dict[str, object] = {}
    for fname in BACKUP_DATA_FILES:
        fpath = cfg.data_dir / fname
        if fpath.is_file():
            try:
                files_obj[fname] = json.loads(fpath.read_text(encoding="utf-8"))
            except Exception as exc:
                log(f"[WARN] backup skipped unreadable {fname}: {exc}")
    return {
        "v": 1,
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "chat_id": cfg.chat_id,
        "files": files_obj,
    }


def apply_backup_payload(cfg: Config, payload: dict) -> List[str]:
    """Write validated JSON files from a backup payload atomically into cfg.data_dir."""
    files_obj = payload.get("files") if isinstance(payload, dict) else None
    if not isinstance(files_obj, dict):
        raise ValueError("backup JSON is missing 'files' object")
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    restored: List[str] = []
    for fname in BACKUP_DATA_FILES:
        if fname not in files_obj or not isinstance(files_obj[fname], dict):
            continue
        dest = cfg.data_dir / fname
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(files_obj[fname], separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, dest)
        restored.append(fname)
    return restored


def backup_to_gist(cfg: Config) -> str:
    """Push current data/ snapshot to the configured private GitHub Gist."""
    if not (cfg.backup_gist_id and cfg.github_token):
        raise RuntimeError("BACKUP_GIST_ID and GITHUB_TOKEN are not set")
    payload = build_backup_payload(cfg)
    content = json.dumps(payload, separators=(",", ":"))
    body = json.dumps({"files": {cfg.backup_gist_file: {"content": content}}}).encode("utf-8")
    url = f"https://api.github.com/gists/{urllib.parse.quote(cfg.backup_gist_id)}"
    req = urllib.request.Request(url, data=body, headers=_gist_headers(cfg), method="PATCH")
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()
    kb = len(content.encode("utf-8")) / 1024.0
    log(f"[BACKUP] saved {cfg.backup_gist_file} to Gist ({kb:.1f} KB)")
    return f"{cfg.backup_gist_file} ({kb:.1f} KB)"


def restore_from_gist(cfg: Config) -> List[str]:
    """Fetch snapshot from the configured private GitHub Gist and write into data/."""
    if not (cfg.backup_gist_id and cfg.github_token):
        raise RuntimeError("BACKUP_GIST_ID and GITHUB_TOKEN are not set")
    url = f"https://api.github.com/gists/{urllib.parse.quote(cfg.backup_gist_id)}"
    req = urllib.request.Request(url, headers=_gist_headers(cfg), method="GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        gist = json.loads(r.read().decode("utf-8"))
    finfo = (gist.get("files") or {}).get(cfg.backup_gist_file)
    if not isinstance(finfo, dict):
        raise FileNotFoundError(f"'{cfg.backup_gist_file}' not found in Gist")
    if finfo.get("truncated") and finfo.get("raw_url"):
        rreq = urllib.request.Request(str(finfo["raw_url"]), headers=_gist_headers(cfg))
        with urllib.request.urlopen(rreq, timeout=30) as rr:
            raw_text = rr.read().decode("utf-8")
    else:
        raw_text = str(finfo.get("content") or "")
    payload = json.loads(raw_text)
    restored = apply_backup_payload(cfg, payload)
    log(f"[BACKUP] restored {', '.join(restored)} from Gist ({cfg.backup_gist_file})")
    return restored


def maybe_auto_restore_gist(cfg: Config) -> None:
    """On a fresh/wiped container (no history.json yet), auto-restore from Gist before loading state."""
    if not (cfg.backup_gist_id and cfg.github_token):
        return
    if (cfg.data_dir / "history.json").is_file():
        return
    try:
        restored = restore_from_gist(cfg)
        if restored:
            log(f"[INFO] fresh container auto-restored from Gist: {', '.join(restored)}")
    except FileNotFoundError:
        log(f"[INFO] Gist has no '{cfg.backup_gist_file}' yet; starting fresh")
    except Exception as exc:
        log(f"[WARN] Gist auto-restore skipped: {exc}")


def create_backup_zip(cfg: Config, dest_zip: Path) -> List[str]:
    """Create a portable .zip archive of data/ JSON files."""
    added: List[str] = []
    with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in BACKUP_DATA_FILES:
            fpath = cfg.data_dir / fname
            if fpath.is_file():
                zf.write(fpath, arcname=fname)
                added.append(fname)
    return added


def restore_from_zip(cfg: Config, zip_path: Path) -> List[str]:
    """Validate and extract backup JSON files from a .zip archive into cfg.data_dir."""
    max_entry = 25 * 1024 * 1024
    max_total = 50 * 1024 * 1024
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    parsed_files: Dict[str, dict] = {}
    total_uncompressed = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for fname in BACKUP_DATA_FILES:
            try:
                zinfo = zf.getinfo(fname)
            except KeyError:
                continue
            if zinfo.file_size > max_entry or total_uncompressed + zinfo.file_size > max_total:
                raise ValueError(f"backup entry '{fname}' exceeds safe decompressed size limit")
            buf = bytearray()
            with zf.open(zinfo, "r") as ef:
                while True:
                    chunk = ef.read(65536)
                    if not chunk:
                        break
                    buf.extend(chunk)
                    if len(buf) > max_entry or total_uncompressed + len(buf) > max_total:
                        raise ValueError(f"backup entry '{fname}' exceeds safe decompressed size limit")
            total_uncompressed += len(buf)
            parsed = json.loads(buf.decode("utf-8"))
            if isinstance(parsed, dict):
                parsed_files[fname] = parsed
    restored: List[str] = []
    for fname, parsed in parsed_files.items():
        _atomic_write_json(cfg.data_dir / fname, parsed)
        restored.append(fname)
    if not restored:
        raise ValueError("zip contained no valid history.json / state.json / characters.json")
    return restored


def _download_tg_file(cfg: Config, file_id: str, dest: Path, max_bytes: int = 20 * 1024 * 1024) -> None:
    info = tg_call(cfg, "getFile", {"file_id": file_id})
    fpath = str((info or {}).get("file_path") or "")
    if not fpath:
        raise RuntimeError("Telegram getFile returned no file_path")
    url = f"{cfg.tg_api}/file/bot{cfg.token}/{fpath}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        total = 0
        with open(dest, "wb") as fh:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise TooBig("backup file too large")
                fh.write(chunk)


# --------------------------------------------------------------------------------------
# Interactive Admin DM Dashboard & Command Suite (stdlib only, persisted in state.json)
# --------------------------------------------------------------------------------------

ADMIN_MENU_COMMANDS = [
    {"command": "start", "description": "Open interactive control dashboard"},
    {"command": "status", "description": "Show live bot status & controls"},
    {"command": "stats", "description": "Show daily/weekly analytics & health"},
    {"command": "post", "description": "Post now: /post [character] [count]"},
    {"command": "wallpaper", "description": "Send wallpaper: /wallpaper [pc|mobile]"},
    {"command": "official", "description": "Check HoYoLAB official posts now"},
    {"command": "index", "description": "Publish/refresh channel #tag index"},
    {"command": "pause", "description": "Pause scheduled posting"},
    {"command": "resume", "description": "Resume scheduled posting"},
    {"command": "set", "description": "Live override: /set <key> <value>"},
    {"command": "config", "description": "Show active config & live overrides"},
    {"command": "resetconfig", "description": "Clear live overrides back to .env"},
    {"command": "fav", "description": "Favorites: /fav [add|del] <name> [w]"},
    {"command": "schedule", "description": "View daily schedule, quiet hours & limits"},
    {"command": "queue", "description": "View pending & failed content queue"},
    {"command": "retry", "description": "Retry all failed queue items"},
    {"command": "clearqueue", "description": "Clear pending content queue (with confirm)"},
    {"command": "skip", "description": "Skip the next scheduled slot"},
    {"command": "profiles", "description": "List content tag profiles"},
    {"command": "setprofile", "description": "Switch active profile: /setprofile <name>"},
    {"command": "char", "description": "Custom chars: /char [add|del|find] ..."},
    {"command": "logs", "description": "Show recent logs: /logs [count]"},
    {"command": "refreshchars", "description": "Rebuild character/gender cache"},
    {"command": "ban", "description": "Block Danbooru post: /ban <post_id>"},
    {"command": "backup", "description": "Backup data/ to Gist + Telegram .zip"},
    {"command": "restore", "description": "Restore from Gist or backup .zip"},
    {"command": "update", "description": "Pull latest script & restart now"},
    {"command": "restart", "description": "Restart bot process"},
    {"command": "help", "description": "Show all admin commands"},
]

_RATING_WORDS = {
    "general": "g", "safe": "g", "sfw": "g",
    "sensitive": "s", "questionable": "q", "explicit": "e",
}


def apply_state_overrides(cfg: Config, state: State) -> None:
    """Apply persisted live /set overrides and /fav changes from state.json onto cfg."""
    ov = state.get("overrides")
    if isinstance(ov, dict):
        if "interval" in ov:
            try:
                cfg.interval = max(1, min(24 * 60, int(ov["interval"])))
            except (TypeError, ValueError):
                pass
        if "count" in ov:
            try:
                cfg.count = max(1, min(10, int(ov["count"])))
                cfg.max_attempts = cfg.count * 10
            except (TypeError, ValueError):
                pass
        if "min_score" in ov:
            try:
                cfg.min_score = max(-1000, int(ov["min_score"]))
            except (TypeError, ValueError):
                pass
        if "gender" in ov and str(ov["gender"]).lower() in ("random", "female", "male", "any"):
            cfg.gender = str(ov["gender"]).lower()
        if "female_chance" in ov:
            try:
                cfg.female_chance = max(0, min(100, int(ov["female_chance"])))
            except (TypeError, ValueError):
                pass
        if "max_streak" in ov:
            try:
                cfg.gender_max_streak = max(0, min(100, int(ov["max_streak"])))
            except (TypeError, ValueError):
                pass
        if "fav_chance" in ov:
            try:
                cfg.fav_chance = max(0, min(100, int(ov["fav_chance"])))
            except (TypeError, ValueError):
                pass
        if "fav_min" in ov:
            try:
                cfg.fav_min = max(0, min(10, int(ov["fav_min"])))
            except (TypeError, ValueError):
                pass
        if "fav_max" in ov:
            try:
                cfg.fav_max = max(0, min(10, int(ov["fav_max"])))
            except (TypeError, ValueError):
                pass
        if "rating" in ov:
            raw_r = str(ov["rating"]).strip().lower()
            if raw_r in ("any", "all"):
                cfg.ratings = []
            else:
                parsed: List[str] = []
                for tok in re.split(r"[,\s]+", raw_r):
                    tok = _RATING_WORDS.get(tok, tok)
                    if tok in ("g", "s", "q", "e") and tok not in parsed:
                        parsed.append(tok)
                if parsed:
                    cfg.ratings = parsed
    fav_ov = state.get("favorites_override")
    if isinstance(fav_ov, dict):
        cfg.favorites = {str(k).lower(): max(0.0, float(v)) for k, v in fav_ov.items()}
    custom_chars = state.get("custom_chars")
    if isinstance(custom_chars, dict) and custom_chars:
        extra_lines = [
            f"{name}={'|'.join(tags)}"
            for name, tags in custom_chars.items()
            if isinstance(tags, list) and tags
        ]
        parts = [p for p in (cfg.base_alias_text.strip(), "; ".join(extra_lines)) if p]
        cfg.alias_text = "; ".join(parts)
    else:
        cfg.alias_text = cfg.base_alias_text
    ap = state.get("active_profile")
    if isinstance(ap, str) and ap.strip():
        cfg.active_profile = ap.strip().lower()
    ov = state.get("overrides")
    if isinstance(ov, dict) and ov.get("approval_mode") in ("auto", "manual"):
        cfg.approval_mode = str(ov["approval_mode"])


def _set_override(cfg: Config, state: State, key: str, value: str) -> Tuple[bool, str]:
    k = key.strip().lower()
    v = value.strip().lower()
    ov = dict(state.get("overrides") or {})
    if k == "interval":
        if not v.isdigit() or not (1 <= int(v) <= 1440):
            return False, "interval must be 1..1440 (minutes)"
        ov["interval"] = int(v)
    elif k == "count":
        if not v.isdigit() or not (1 <= int(v) <= 10):
            return False, "count must be 1..10"
        ov["count"] = int(v)
    elif k == "min_score":
        try:
            n = int(v)
        except ValueError:
            return False, "min_score must be an integer"
        ov["min_score"] = n
    elif k == "gender":
        if v not in ("random", "female", "male", "any"):
            return False, "gender must be: random, female, male, or any"
        ov["gender"] = v
    elif k in ("female_chance", "male_chance"):
        if not v.isdigit() or not (0 <= int(v) <= 100):
            return False, f"{k} must be 0..100"
        ov["female_chance"] = int(v) if k == "female_chance" else (100 - int(v))
    elif k == "max_streak":
        if not v.isdigit() or not (0 <= int(v) <= 100):
            return False, "max_streak must be 0..100 (0 = no cap)"
        ov["max_streak"] = int(v)
    elif k == "fav_chance":
        if not v.isdigit() or not (0 <= int(v) <= 100):
            return False, "fav_chance must be 0..100 (%)"
        ov["fav_chance"] = int(v)
    elif k == "fav_min":
        if not v.isdigit() or not (0 <= int(v) <= 10):
            return False, "fav_min must be 0..10"
        ov["fav_min"] = int(v)
    elif k in ("approval", "approval_mode"):
        if v not in ("auto", "manual"):
            return False, "approval_mode must be 'auto' or 'manual'"
        ov["approval_mode"] = v
    elif k == "fav_max":
        if not v.isdigit() or not (0 <= int(v) <= 10):
            return False, "fav_max must be 0..10"
        ov["fav_max"] = int(v)
    elif k == "rating":
        if v in ("any", "all"):
            ov["rating"] = "any"
        else:
            parsed: List[str] = []
            for tok in re.split(r"[,\s]+", v):
                tok = _RATING_WORDS.get(tok, tok)
                if tok in ("g", "s", "q", "e") and tok not in parsed:
                    parsed.append(tok)
            if not parsed:
                return False, "rating must be g, s, q, e (comma-separated) or any"
            ov["rating"] = ",".join(parsed)
    else:
        return False, "Allowed keys: interval, count, rating, gender, female_chance, male_chance, max_streak, min_score, fav_chance, fav_min, fav_max, approval_mode"
    state.set("overrides", ov)
    apply_state_overrides(cfg, state)
    return True, f"Updated <b>{html.escape(k)}</b> → <code>{html.escape(str(ov.get(k, ov.get('female_chance', v))))}</code>"


def _char_pool_counts(cfg: Config) -> Tuple[int, int, int]:
    """Read cached character pool counts without making network calls."""
    cache = cfg.data_dir / "characters.json"
    try:
        data = json.loads(cache.read_text(encoding="utf-8"))
        chars = apply_gender_overrides(cfg, data.get("chars") or {})
        f = sum(1 for v in chars.values() if v.get("gender") == "female")
        m = sum(1 for v in chars.values() if v.get("gender") == "male")
        u = len(chars) - f - m
        return f, m, u
    except Exception:
        return 0, 0, 0


def _fmt_eta(seconds: float) -> str:
    sec = max(0, int(seconds))
    if sec < 60:
        return f"{sec}s"
    mins, s = divmod(sec, 60)
    hrs, mins = divmod(mins, 60)
    if hrs:
        return f"{hrs}h {mins:02d}m"
    return f"{mins}m {s:02d}s"


def _progress_bar(cfg: Config, paused: bool) -> Tuple[str, str]:
    busy = str(SESSION_STATS.get("busy") or "")
    if busy:
        return "██████████", busy
    if paused:
        return "░░░░░░░░░░", "paused"
    next_run = float(SESSION_STATS.get("next_run") or 0.0)
    interval_s = max(60, cfg.interval * 60)
    rem = max(0.0, next_run - time.time())
    frac = max(0.0, min(1.0, 1.0 - (rem / interval_s))) if next_run > 0 else 0.0
    filled = int(round(frac * 10))
    return ("█" * filled + "░" * (10 - filled)), f"next in {_fmt_eta(rem)}"


def _resolve_chat_name(cfg: Config) -> str:
    """Resolve the channel/chat title once via getChat so numeric -100... IDs aren't shown."""
    cached = str(SESSION_STATS.get("chat_name") or "")
    if cached:
        return cached
    try:
        chat = tg_call(cfg, "getChat", {"chat_id": cfg.chat_id})
        if isinstance(chat, dict):
            name = chat.get("title") or (f"@{chat['username']}" if chat.get("username") else "") or chat.get("first_name") or ""
            if name:
                SESSION_STATS["chat_name"] = str(name)
                return str(name)
    except Exception:
        pass
    return cfg.chat_id


def build_dashboard(cfg: Config, hist: History, state: State, banner: str = "") -> Tuple[str, dict]:
    """Render the interactive Telegram dashboard card + inline keyboard (SDGaming Bot style)."""
    paused = bool(state.get("paused", False))
    status_line = "⏸ <b>PAUSED</b>" if paused else "🟢 <b>Healthy</b>"
    queue_state = "⏸ <b>PAUSED</b>" if paused else ("⚡ <b>BUSY</b>" if SESSION_STATS.get("busy") else "▶️ <b>RUNNING</b>")

    streak_rec = state.get("gender_streak")
    streak_txt = ""
    if isinstance(streak_rec, dict) and streak_rec.get("gender"):
        g_init = "F" if streak_rec["gender"] == "female" else "M"
        cap_txt = f"/{cfg.gender_max_streak}" if cfg.gender_max_streak > 0 else ""
        streak_txt = f" · streak {g_init}×{streak_rec.get('count', 0)}{cap_txt}"

    g_icon = {"random": "🎲", "female": "👩", "male": "👨", "any": "🌐"}.get(cfg.gender, "🎲")
    g_extra = f" ({cfg.female_chance}% F{streak_txt})" if cfg.gender == "random" else ""
    ratings_txt = ",".join(cfg.ratings) if cfg.ratings else "any"
    wp_txt = f"{cfg.wp_per_day}/day ({cfg.wp_type})" if cfg.wp_per_day else "OFF"
    hoyo_txt = "ON" if cfg.hoyolab_official else "OFF"

    bar, bar_label = _progress_bar(cfg, paused)
    f_cnt, m_cnt, u_cnt = _char_pool_counts(cfg)
    pool_txt = f"{f_cnt}F / {m_cnt}M" + (f" / {u_cnt}?" if u_cnt else "") if (f_cnt or m_cnt) else "not cached"

    lines: List[str] = []
    if banner:
        lines.append(banner)
        lines.append("")
    lines.extend([
        f"🤖 <b>Danbooru TG Bot</b> · <b>{html.escape(_resolve_chat_name(cfg))}</b>",
        status_line,
        "",
        f"Gender: {g_icon} <b>{cfg.gender.upper()}</b>{html.escape(g_extra)} · Loop: {queue_state}",
        f"Ratings: <b>{html.escape(ratings_txt)}</b> · Batch: <b>{cfg.count}</b> · Score ≥ <b>{cfg.min_score}</b>",
        "",
        "⏱ <b>Schedule</b>",
        f"<code>{bar}</code>  <code>{html.escape(bar_label)}</code>",
        f"Interval <b>{cfg.interval}m</b> · Wallpaper <b>{wp_txt}</b> · HoYoLAB <b>{hoyo_txt}</b>",
        "",
        "📊 <b>This session</b>",
        f"Sent <b>{SESSION_STATS['sent']}</b> · Batches <b>{SESSION_STATS['batches']}</b> · Errors <b>{SESSION_STATS['errors']}</b>",
        "",
        "📚 <b>Lifetime</b>",
        f"History <b>{len(hist.ids):,}</b> posts · Pool <b>{pool_txt}</b> · Favs <b>{len(cfg.favorites)}</b>",
        "",
        f"<i>Updated {time.strftime('%H:%M:%S %Z')}</i>",
    ])

    def _lbl(mode: str, text: str) -> str:
        return f"{text} ✓" if cfg.gender == mode else text

    keyboard = {
        "inline_keyboard": [
            [
                {"text": _lbl("random", "🎲 Random"), "callback_data": "g:random"},
                {"text": _lbl("female", "👩 Female"), "callback_data": "g:female"},
                {"text": _lbl("male", "👨 Male"), "callback_data": "g:male"},
            ],
            [
                {"text": "▶️ Resume" if paused else "⏸ Pause", "callback_data": "act:toggle_pause"},
                {"text": "📤 Post Now", "callback_data": "act:post"},
            ],
            [
                {"text": "🖼 Wallpaper", "callback_data": "act:wallpaper"},
                {"text": "✨ Official", "callback_data": "act:official"},
            ],
            [
                {"text": "⚙️ Config", "callback_data": "view:config"},
                {"text": "⭐ Favorites", "callback_data": "view:favs"},
                {"text": "📜 Logs", "callback_data": "view:logs"},
            ],
            [
                {"text": "💾 Backup", "callback_data": "act:backup"},
                {"text": "🔄 Update", "callback_data": "act:update"},
            ],
            [
                {"text": "🧹 Chars", "callback_data": "act:refreshchars"},
                {"text": "🔁 Refresh", "callback_data": "view:dash"},
            ],
        ]
    }
    return "\n".join(lines), keyboard


def _build_config_view(cfg: Config, state: State) -> str:
    ov = state.get("overrides") or {}
    ov_keys = set(ov.keys()) if isinstance(ov, dict) else set()

    def _mark(k: str) -> str:
        return " <i>(live)</i>" if k in ov_keys else ""

    ratings_txt = ",".join(cfg.ratings) if cfg.ratings else "any"
    return "\n".join([
        "⚙️ <b>Active Configuration</b>",
        "",
        f"• <code>interval</code>: <b>{cfg.interval}</b> min{_mark('interval')}",
        f"• <code>count</code>: <b>{cfg.count}</b> images/batch{_mark('count')}",
        f"• <code>rating</code>: <b>{html.escape(ratings_txt)}</b>{_mark('rating')}",
        f"• <code>gender</code>: <b>{cfg.gender}</b>{_mark('gender')}",
        f"• <code>female_chance</code>: <b>{cfg.female_chance}%</b>{_mark('female_chance')}",
        f"• <code>max_streak</code>: <b>{cfg.gender_max_streak}</b>{_mark('max_streak')}",
        f"• <code>min_score</code>: <b>{cfg.min_score}</b>{_mark('min_score')}",
        f"• <code>fav_chance</code>: <b>{cfg.fav_chance}%</b>{_mark('fav_chance')} · <code>fav_min</code>/<code>fav_max</code>: <b>{cfg.fav_min}–{cfg.fav_max}</b>{_mark('fav_min')}{_mark('fav_max')}",
        f"• <code>self_update</code>: <b>{'ON' if _env_on('SELF_UPDATE') else 'OFF'}</b> ({env_float('SELF_UPDATE_HOURS', 6):g}h)",
        "",
        "Change live: <code>/set interval 240</code>",
        "Revert all: <code>/resetconfig</code>",
    ])


def _build_favs_view(cfg: Config) -> str:
    if not cfg.favorites:
        body = "<i>No favorites configured.</i>"
    else:
        rows = [f"• <b>{html.escape(k.title())}</b> (weight {w:g})" for k, w in sorted(cfg.favorites.items())]
        body = "\n".join(rows[:40])
    return (
        f"⭐ <b>Favorites</b> (chance {cfg.fav_chance}%, {cfg.fav_min}–{cfg.fav_max}/batch)\n\n"
        f"{body}\n\n"
        "Manage: <code>/fav add furina 3</code> · <code>/fav del furina</code>"
    )


def _build_chars_view(state: State) -> str:
    custom = state.get("custom_chars")
    if not isinstance(custom, dict) or not custom:
        body = "<i>No custom characters added via bot yet.</i>"
    else:
        rows = [
            f"• <b>{html.escape(k.title())}</b> → <code>{html.escape('|'.join(v))}</code>"
            for k, v in sorted(custom.items())
            if isinstance(v, list) and v
        ]
        body = "\n".join(rows[:40])
    return (
        f"🧩 <b>Custom Characters</b>\n\n{body}\n\n"
        "Find tag: <code>/char find hinata</code>\n"
        "Add: <code>/char add reze reze_(chainsaw_man)</code>\n"
        "Remove: <code>/char del reze</code>"
    )


def _search_danbooru_char_tags(cfg: Config, query: str, limit: int = 10) -> List[Tuple[str, int]]:
    cleaned = _norm_tag(query)
    if not cleaned:
        return []
    rows = dan_get_json(cfg, "tags.json", {
        "search[name_matches]": f"*{cleaned}*",
        "search[category]": "4",
        "search[order]": "count",
        "limit": str(limit),
        "only": "name,post_count",
    })
    return [
        (str(r["name"]), int(r.get("post_count") or 0))
        for r in (rows if isinstance(rows, list) else [])
        if isinstance(r, dict) and r.get("name") and int(r.get("post_count") or 0) > 0
    ]


def _update_char_cache_incremental(cfg: Config, label: str, tags: List[str], remove: bool = False) -> Optional[str]:
    """Patch data/characters.json in place for a single character so we don't re-scan all 130+ chars."""
    cache = cfg.data_dir / "characters.json"
    try:
        c = json.loads(cache.read_text(encoding="utf-8"))
        chars = dict(c.get("chars") or {})
    except Exception:
        return None
    if remove:
        target = next((k for k in chars if k.lower() == label.lower()), None)
        if target:
            del chars[target]
        gender = "removed"
    else:
        top = tags[0]
        gender = "unknown"
        try:
            girls = _count_posts(cfg, f"{top} 1girl")
            boys = _count_posts(cfg, f"{top} 1boy")
            if girls or boys:
                gender = "male" if boys > girls else "female"
        except Exception:
            pass
        chars[label] = {"tags": tags, "gender": gender}
    key = {"v": 3, "min_posts": cfg.min_posts, "groups": build_groups(cfg)}
    try:
        cache.write_text(json.dumps({
            "ts": c.get("ts", time.time()), "key": key, "chars": chars,
            "ttl": c.get("ttl", 7 * 86400),
        }), encoding="utf-8")
    except OSError:
        pass
    return gender


MAX_ANALYTICS_DAYS = 30
ALERT_COOLDOWN_SECONDS = 1800


def record_analytics(state: State, event: str, count: int = 1, profile: str = "") -> None:
    """Record bounded daily analytics (last 30 days) and monitoring timestamps."""
    if count <= 0 and event != "failed":
        return
    today = local_today()
    now = time.time()

    def _upd(data: Dict[str, object]) -> None:
        _default_state_sections(data)
        an = data.get("analytics")
        if not isinstance(an, dict):
            an = {}
        daily = an.get("daily")
        if not isinstance(daily, dict):
            daily = {}
        day_rec = daily.get(today)
        if not isinstance(day_rec, dict):
            day_rec = {"published": 0, "wallpapers": 0, "official": 0, "failed": 0, "profiles": {}}
        if event in ("published", "wallpapers", "official", "failed"):
            day_rec[event] = int(day_rec.get(event) or 0) + max(1, count)
        if profile:
            profs = dict(day_rec.get("profiles") or {})
            profs[profile] = int(profs.get(profile) or 0) + max(1, count)
            day_rec["profiles"] = profs
        daily[today] = day_rec
        # Keep only the most recent MAX_ANALYTICS_DAYS days
        if len(daily) > MAX_ANALYTICS_DAYS:
            keep = sorted(daily)[-MAX_ANALYTICS_DAYS:]
            daily = {k: daily[k] for k in keep}
        an["daily"] = daily
        data["analytics"] = an

        mon = data["monitoring"]
        if event in ("published", "wallpapers", "official", "backup"):
            mon["last_success"][event] = now
            if event != "backup":
                mon["consecutive_failures"] = 0
        elif event == "failed":
            mon["consecutive_failures"] = int(mon.get("consecutive_failures") or 0) + 1
            mon["last_errors"]["last_failure_at"] = now

    state.update(_upd)


def notify_admin_alert(cfg: Config, state: State, key: str, message: str,
                       cooldown_s: int = ALERT_COOLDOWN_SECONDS) -> bool:
    """Send an admin alert with per-key cooldown so repeated errors never flood DM."""
    if not cfg.admin_ids:
        return False
    now = time.time()

    def _should_send(data: Dict[str, object]) -> bool:
        _default_state_sections(data)
        alerts = data["monitoring"].setdefault("alert_ts", {})
        last_ts = float(alerts.get(key) or 0.0)
        if now - last_ts < cooldown_s:
            return False
        alerts[key] = now
        return True

    if not state.update(_should_send):
        return False
    for uid in sorted(cfg.admin_ids):
        _send_admin_msg(cfg, str(uid), f"🚨 <b>Bot Alert</b>\n{message}")
    return True


def _build_stats_view(cfg: Config, hist: History, state: State) -> str:
    today = local_today()
    an = state.get("analytics") or {}
    daily = an.get("daily") or {}
    t_rec = daily.get(today) or {}
    recent_days = sorted(daily)[-7:]
    w_pub = sum(int((daily[d] or {}).get("published") or 0) for d in recent_days)
    w_wp = sum(int((daily[d] or {}).get("wallpapers") or 0) for d in recent_days)
    w_off = sum(int((daily[d] or {}).get("official") or 0) for d in recent_days)
    w_fail = sum(int((daily[d] or {}).get("failed") or 0) for d in recent_days)

    mon = state.get("monitoring") or {}
    last_ok = mon.get("last_success") or {}
    pub_ts = float(last_ok.get("published") or 0)
    bkp_ts = float(last_ok.get("backup") or 0)
    pub_ago = f"{_fmt_eta(time.time() - pub_ts)} ago" if pub_ts else "never"
    bkp_ago = f"{_fmt_eta(time.time() - bkp_ts)} ago" if bkp_ts else "never"
    consec = int(mon.get("consecutive_failures") or 0)
    qs = ContentQueue(state).summary()
    js = JobManager(state).summary()

    return "\n".join([
        f"📊 <b>Analytics &amp; Health</b> · <b>{html.escape(_resolve_chat_name(cfg))}</b>",
        "",
        f"<b>Today ({today}):</b>",
        f"• Published: <b>{t_rec.get('published', 0)}</b> · Wallpapers: <b>{t_rec.get('wallpapers', 0)}</b> · Official: <b>{t_rec.get('official', 0)}</b> · Errors: <b>{t_rec.get('failed', 0)}</b>",
        "",
        f"<b>Last {len(recent_days)} day(s):</b>",
        f"• Published: <b>{w_pub}</b> · Wallpapers: <b>{w_wp}</b> · Official: <b>{w_off}</b> · Errors: <b>{w_fail}</b>",
        "",
        "<b>Health &amp; Queues:</b>",
        f"• Last publish: <b>{pub_ago}</b> · Last backup: <b>{bkp_ago}</b>",
        f"• Consecutive failures: <b>{consec}</b> · History: <b>{len(hist.ids):,}</b>",
        f"• Content queue: <b>{qs['pending']}</b> pending / <b>{qs['partial']}</b> partial / <b>{qs['failed']}</b> failed",
        f"• Jobs: <b>{js['pending']}</b> pending / <b>{js['completed']}</b> completed / <b>{js['failed']}</b> failed",
    ])


def _build_queue_view(state: State) -> str:
    qm = ContentQueue(state)
    s = qm.summary()
    q = state.get("queue") or {}
    failed_items = [it for it in (q.get("failed") or []) if isinstance(it, dict)][-5:]
    pending_items = [it for it in (q.get("pending") or []) if isinstance(it, dict)][:5]
    lines = [
        "📦 <b>Content Queue</b>",
        "",
        f"Pending: <b>{s['pending']}</b> · Partial: <b>{s['partial']}</b> · Processing: <b>{s['processing']}</b>",
        f"Completed: <b>{s['completed']}</b> · Failed: <b>{s['failed']}</b>",
    ]
    if pending_items:
        lines.append("")
        lines.append("<b>Next in queue:</b>")
        for it in pending_items:
            lines.append(f"• <code>{html.escape(str(it.get('id')))}</code> ({it.get('status')}) — {html.escape(str(it.get('label')))}")
    if failed_items:
        lines.append("")
        lines.append("<b>Recent failures:</b>")
        for it in failed_items:
            lines.append(f"• <code>{html.escape(str(it.get('id')))}</code>: <i>{html.escape(str(it.get('last_error') or 'error')[:80])}</i>")
    lines.append("")
    lines.append("Commands: <code>/retry</code> · <code>/clearqueue</code>")
    return "\n".join(lines)


def _create_confirm(state: State, action: str, payload: Optional[dict] = None) -> Tuple[str, dict]:
    """Create a 5-minute expiring confirmation token for destructive admin actions."""
    token = uuid.uuid4().hex[:8]
    now = time.time()

    def _save(data: Dict[str, object]) -> None:
        confs = dict(data.get("confirmations") or {})
        confs = {k: v for k, v in confs.items() if isinstance(v, dict) and now - float(v.get("ts") or 0) < 300}
        confs[token] = {"action": action, "payload": payload or {}, "ts": now}
        data["confirmations"] = confs

    state.update(_save)
    kb = {
        "inline_keyboard": [[
            {"text": "✅ Confirm", "callback_data": f"cf:{token}:yes"},
            {"text": "❌ Cancel", "callback_data": f"cf:{token}:no"},
        ]]
    }
    return token, kb


def _pop_confirm(state: State, token: str) -> Optional[dict]:
    now = time.time()

    def _pop(data: Dict[str, object]) -> Optional[dict]:
        confs = dict(data.get("confirmations") or {})
        rec = confs.pop(token, None)
        data["confirmations"] = confs
        if isinstance(rec, dict) and (now - float(rec.get("ts") or 0)) <= 300:
            return rec
        return None

    return state.update(_pop)


MAX_PENDING_APPROVALS = 30


def _send_approval_previews(cfg: Config, state: State, picked: List[Picked], slot_time: str = "") -> int:
    """Persist approval records BEFORE sending previews; retain uncertain_delivery on ambiguous errors
    and never silently evict unresolved approvals past MAX_PENDING_APPROVALS (4.1, R3-04, R4-04, R4-06)."""
    if not cfg.admin_ids:
        return 0
    sent = 0
    for it in picked:
        cur_aps = state.get("approvals") or {}
        if isinstance(cur_aps, dict) and len(cur_aps) >= MAX_PENDING_APPROVALS:
            log(f"[WARN] approval queue at capacity ({len(cur_aps)}/{MAX_PENDING_APPROVALS}); refusing to add more without silent eviction")
            notify_admin_alert(
                cfg, state, "approval_cap",
                f"Approval queue is full ({len(cur_aps)}/{MAX_PENDING_APPROVALS} pending). Please approve or reject older previews before new ones are queued.",
            )
            break

        aid = uuid.uuid4().hex[:8]
        rec = {
            "post": {
                "id": it.pid,
                "md5": it.md5,
                "file_ext": it.ext,
                "file_size": int(it.post.get("file_size") or 0),
                "file_url": str(it.post.get("file_url") or ""),
                "large_file_url": str(it.post.get("large_file_url") or ""),
                "image_width": int(it.post.get("image_width") or 0),
                "image_height": int(it.post.get("image_height") or 0),
                "rating": str(it.post.get("rating") or ""),
                "score": int(it.post.get("score") or 0),
                "tag_string_artist": str(it.post.get("tag_string_artist") or ""),
                "tag_string_copyright": str(it.post.get("tag_string_copyright") or ""),
            },
            "char_tag": it.tag,
            "label": it.char_tag,
            "slot_time": slot_time,
            "status": "pending",
            "ts": time.time(),
            "message_id": 0,
        }
        def _save_ap(d: Dict[str, object], _aid: str = aid, _rec: dict = rec) -> None:
            aps = dict(d.get("approvals") or {})
            aps[_aid] = _rec
            d["approvals"] = aps
        state.update(_save_ap)

        artists = str(it.post.get("tag_string_artist") or "").split()
        art_txt = artists[0].replace("_", " ") if artists else "unknown"
        w = int(it.post.get("image_width") or 0)
        h = int(it.post.get("image_height") or 0)
        cap = (
            f"🧐 <b>Pending Approval</b> · <b>{html.escape(it.char_tag)}</b>\n"
            f"Post <code>{it.pid}</code> · Score <b>{it.post.get('score', 0)}</b> · {w}×{h}\n"
            f"Artist: <code>{html.escape(art_txt)}</code>"
        )
        kb = {
            "inline_keyboard": [[
                {"text": "✅ Approve & Post", "callback_data": f"ap:{aid}:yes"},
                {"text": "❌ Reject", "callback_data": f"ap:{aid}:no"},
            ]]
        }
        delivered_mid = 0
        ambiguous_err = False
        for uid in sorted(cfg.admin_ids):
            try:
                res = tg_call(cfg, "sendPhoto", {
                    "chat_id": str(uid), "caption": cap, "parse_mode": "HTML",
                    "reply_markup": json.dumps(kb),
                }, [("photo", f"{it.pid}.{it.ext}", it.path)])
                delivered_mid = int((res or {}).get("message_id") or 0) if isinstance(res, dict) else 1
                sent += 1
                break
            except TelegramError as exc:
                log(f"[WARN] approval preview failed for {it.pid}: {exc}")
                if exc.ambiguous:
                    ambiguous_err = True
                    break
            except Exception as exc:
                log(f"[WARN] approval preview failed for {it.pid}: {exc}")
        if delivered_mid:
            def _set_mid(d: Dict[str, object], _aid: str = aid, _mid: int = delivered_mid) -> None:
                aps = dict(d.get("approvals") or {})
                if isinstance(aps.get(_aid), dict):
                    aps[_aid]["message_id"] = _mid
                    aps[_aid]["status"] = "delivered"
                    d["approvals"] = aps
            state.update(_set_mid)
        elif ambiguous_err:
            def _mark_unc(d: Dict[str, object], _aid: str = aid) -> None:
                aps = dict(d.get("approvals") or {})
                if isinstance(aps.get(_aid), dict):
                    aps[_aid]["status"] = "uncertain_delivery"
                    d["approvals"] = aps
            state.update(_mark_unc)
        else:
            def _drop_ap(d: Dict[str, object], _aid: str = aid) -> None:
                aps = dict(d.get("approvals") or {})
                aps.pop(_aid, None)
                d["approvals"] = aps
            state.update(_drop_ap)
    return sent


def _build_logs_view(n: int = 25) -> str:
    n = max(1, min(60, n))
    lines = list(LOG_RING)[-n:]
    raw = "\n".join(lines) if lines else "(no logs yet)"
    if len(raw) > 3600:
        raw = raw[-3600:]
    return f"📜 <b>Recent Logs</b> (last {len(lines)})\n\n<pre>{html.escape(raw)}</pre>"


def _build_help_view() -> str:
    return "\n".join([
        "📖 <b>Admin Commands</b>",
        "",
        "<b>Dashboard &amp; Info</b>",
        "• <code>/start</code>, <code>/status</code> — Interactive control panel",
        "• <code>/stats</code> — Daily &amp; weekly analytics and health",
        "• <code>/logs [n]</code> — Last n console log lines (default 25)",
        "• <code>/config</code> — Active settings &amp; live overrides",
        "",
        "<b>On-Demand Posting</b>",
        "• <code>/post</code> — Post a normal batch right now",
        "• <code>/post furina 3</code> — Solo spotlight for a character",
        "• <code>/wallpaper [pc|mobile]</code> — Trigger wallpaper drop",
        "• <code>/official</code> — Check HoYoLAB official posts now",
        "• <code>/index</code> — Publish/refresh channel #tag index",
        "",
        "<b>Live Controls (persisted)</b>",
        "• <code>/pause</code> / <code>/resume</code> — Pause or resume schedule",
        "• <code>/schedule</code> / <code>/skip</code> — View slots, quiet hours, or skip next slot",
        "• <code>/queue</code> / <code>/retry</code> / <code>/clearqueue</code> — Manage content queue",
        "• <code>/set &lt;key&gt; &lt;val&gt;</code> — Live override (interval, count, rating, gender, female_chance, max_streak, min_score)",
        "• <code>/resetconfig</code> — Revert live overrides to .env",
        "• <code>/fav [add|del] &lt;name&gt; [weight]</code> — Manage favorites",
        "• <code>/char [add|del|find] ...</code> — Add, remove, or search custom characters",
        "• <code>/profiles</code> / <code>/setprofile &lt;name&gt;</code> — View or switch tag profiles",
        "",
        "<b>Maintenance</b>",
        "• <code>/ban &lt;post_id&gt;</code> — Permanently block a Danbooru post",
        "• <code>/refreshchars</code> — Rebuild character/gender cache",
        "• <code>/backup</code> — Backup data/ to GitHub Gist + send .zip",
        "• <code>/restore</code> — Restore from Gist (<code>/restore gist</code>) or reply/send backup .zip",
        "• <code>/update</code> / <code>/restart</code> — Pull from GitHub or restart",
    ])


def _send_admin_msg(cfg: Config, chat_id: str, text: str, reply_markup: Optional[dict] = None) -> None:
    fields: Dict[str, str] = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup is not None:
        fields["reply_markup"] = json.dumps(reply_markup)
    try:
        tg_call(cfg, "sendMessage", fields)
    except Exception as exc:
        log(f"[WARN] admin reply failed: {exc}")


def _edit_admin_msg(cfg: Config, chat_id: str, msg_id: int, text: str, reply_markup: Optional[dict] = None) -> None:
    fields: Dict[str, str] = {
        "chat_id": chat_id, "message_id": str(msg_id), "text": text, "parse_mode": "HTML",
    }
    if reply_markup is not None:
        fields["reply_markup"] = json.dumps(reply_markup)
    try:
        tg_call(cfg, "editMessageText", fields)
    except TelegramError as exc:
        if "not modified" not in exc.desc.lower():
            log(f"[WARN] admin edit failed: {exc.desc}")
    except Exception as exc:
        log(f"[WARN] admin edit failed: {exc}")


def _notify_admins_started(cfg: Config, hist: History, state: State) -> None:
    paused_tag = " · PAUSED" if state.get("paused") else ""
    text = (
        f"🟢 <b>Danbooru Bot started</b>{paused_tag}\n"
        f"Channel: <b>{html.escape(_resolve_chat_name(cfg))}</b> · Interval: <b>{cfg.interval}m</b> · "
        f"History: <b>{len(hist.ids):,}</b>"
    )
    for uid in sorted(cfg.admin_ids):
        _send_admin_msg(cfg, str(uid), text)


def _register_admin_menu(cfg: Config) -> None:
    """Register / command autocomplete menu scoped strictly to each admin's private DM."""
    cmds_json = json.dumps(ADMIN_MENU_COMMANDS)
    for uid in sorted(cfg.admin_ids):
        try:
            tg_call(cfg, "setMyCommands", {
                "commands": cmds_json,
                "scope": json.dumps({"type": "chat", "chat_id": uid}),
            })
        except Exception:
            pass


def _queue_action(action: str, chat_id: str, extra: Optional[dict] = None) -> None:
    payload = {"chat_id": chat_id}
    if extra:
        payload.update(extra)
    ADMIN_ACTIONS.put((action, payload))
    WAKE.set()


def _admin_command_loop(cfg: Config, hist: History, state: State) -> None:
    """Background long-poller for admin DM commands and inline dashboard buttons."""
    offset = 0
    try:
        tg_call(cfg, "deleteWebhook", {"drop_pending_updates": "true"})
    except Exception as exc:
        log(f"[WARN] deleteWebhook failed: {exc}")
    _register_admin_menu(cfg)
    _notify_admins_started(cfg, hist, state)
    log(f"[INFO] admin DM dashboard enabled for {len(cfg.admin_ids)} admin(s)")

    back_kb = {"inline_keyboard": [[{"text": "⬅️ Back to Dashboard", "callback_data": "view:dash"}]]}

    while not STOP.is_set():
        try:
            updates = tg_call(
                cfg,
                "getUpdates",
                {
                    "offset": str(offset),
                    "timeout": "25",
                    "allowed_updates": '["message","callback_query"]',
                },
            )
            if not isinstance(updates, list):
                continue
            for upd in updates:
                offset = max(offset, int(upd.get("update_id") or 0) + 1)

                # --- Inline button clicks ---
                cb = upd.get("callback_query")
                if isinstance(cb, dict):
                    sender = (cb.get("from") or {}).get("id")
                    cb_id = str(cb.get("id") or "")
                    data = str(cb.get("data") or "")
                    msg = cb.get("message") or {}
                    chat_id = str((msg.get("chat") or {}).get("id") or "")
                    msg_id = int(msg.get("message_id") or 0)
                    chat_type = str((msg.get("chat") or {}).get("type") or "")
                    if not sender or int(sender) not in cfg.admin_ids or chat_type != "private":
                        continue
                    toast = ""
                    if data.startswith("cf:"):
                        _, tok, ans = (data.split(":", 2) + ["", ""])[:3]
                        rec = _pop_confirm(state, tok)
                        if not rec:
                            toast = "Expired or already used"
                            if msg_id:
                                _edit_admin_msg(cfg, chat_id, msg_id, "⌛ Confirmation expired or already processed.")
                        elif ans != "yes":
                            toast = "Cancelled"
                            if msg_id:
                                _edit_admin_msg(cfg, chat_id, msg_id, "❌ Action cancelled.")
                        else:
                            act = str(rec.get("action") or "")
                            pl = rec.get("payload") or {}
                            toast = "Confirmed"
                            if act == "resetconfig":
                                state.set("overrides", {})
                                state.set("favorites_override", None)
                                if msg_id:
                                    _edit_admin_msg(cfg, chat_id, msg_id, "♻️ Live overrides cleared. Restarting...")
                                _queue_action("restart", chat_id)
                            elif act == "clearqueue":
                                cnt = ContentQueue(state).clear_pending()
                                if msg_id:
                                    _edit_admin_msg(cfg, chat_id, msg_id, f"🗑 Cleared <b>{cnt}</b> pending queue item(s) (in-progress items left untouched).")
                            elif act == "clearuncertain":
                                def _drop_unc(d: Dict[str, object]) -> int:
                                    aps = dict(d.get("approvals") or {})
                                    drop_keys = [k for k, v in aps.items() if isinstance(v, dict) and v.get("status") == "uncertain_delivery"]
                                    for k in drop_keys:
                                        aps.pop(k, None)
                                    d["approvals"] = aps
                                    return len(drop_keys)
                                dropped = int(state.update(_drop_unc))
                                if msg_id:
                                    _edit_admin_msg(cfg, chat_id, msg_id, f"🧹 Discarded <b>{dropped}</b> uncertain-delivery approval record(s).")
                            elif act == "restore_gist":
                                if msg_id:
                                    _edit_admin_msg(cfg, chat_id, msg_id, "📥 Restoring from GitHub Gist...")
                                _queue_action("restore_gist", chat_id)
                            elif act == "restore_zip":
                                if msg_id:
                                    _edit_admin_msg(cfg, chat_id, msg_id, "📥 Restoring from backup .zip...")
                                _queue_action("restore_zip", chat_id, pl)
                    elif data.startswith("ap:"):
                        _, aid, ans = (data.split(":", 2) + ["", ""])[:3]
                        def _handle_ap(d: Dict[str, object]) -> Optional[dict]:
                            _default_state_sections(d)
                            aps = dict(d.get("approvals") or {})
                            r = aps.pop(aid, None)
                            if not isinstance(r, dict):
                                return None
                            if ans != "no":
                                # Persist durable queue item atomically BEFORE consuming approval (R3-06)
                                p_obj = r.get("post") or {}
                                pid = int(p_obj.get("id") or 0)
                                q_item = {
                                    "id": f"danbooru_approved_post_{pid}",
                                    "source": "danbooru",
                                    "kind": "approved_post",
                                    "wp_kind": "",
                                    "mode": cfg.send_as,
                                    "post_id": pid,
                                    "post": copy.deepcopy(p_obj),
                                    "char_tag": str(r.get("char_tag") or ""),
                                    "label": str(r.get("label") or ""),
                                    "notify_chat_id": chat_id,
                                    "priority": 10,
                                    "status": "pending",
                                    "attempts": 0,
                                    "max_attempts": 3,
                                    "next_attempt": time.time(),
                                    "created_at": time.time(),
                                    "updated_at": time.time(),
                                    "delivery": {"preview": False, "document": False},
                                    "last_error": "",
                                }
                                q_pend = d["queue"]["pending"]
                                if not any(isinstance(x, dict) and x.get("id") == q_item["id"] for x in q_pend):
                                    q_pend.append(q_item)
                            d["approvals"] = aps
                            return r
                        ap_rec = state.update(_handle_ap)
                        if not isinstance(ap_rec, dict):
                            toast = "Already handled or expired"
                        elif ans == "no":
                            p_obj = ap_rec.get("post") or {}
                            hist.add(int(p_obj.get("id") or 0), str(p_obj.get("md5") or ""))
                            _sync_slot_approval_state(state, str(ap_rec.get("slot_time") or ""))
                            toast = "❌ Rejected"
                            if msg_id:
                                try:
                                    tg_call(cfg, "editMessageCaption", {"chat_id": chat_id, "message_id": str(msg_id), "caption": f"❌ Rejected post <code>{p_obj.get('id')}</code>.", "parse_mode": "HTML"})
                                except Exception:
                                    pass
                        else:
                            _sync_slot_approval_state(state, str(ap_rec.get("slot_time") or ""))
                            toast = "✅ Queued to publish"
                            WAKE.set()
                            if msg_id:
                                p_obj = ap_rec.get("post") or {}
                                try:
                                    tg_call(cfg, "editMessageCaption", {"chat_id": chat_id, "message_id": str(msg_id), "caption": f"✅ Approved post <code>{p_obj.get('id')}</code> — queued for delivery...", "parse_mode": "HTML"})
                                except Exception:
                                    pass
                    elif data.startswith("g:"):
                        mode = data.split(":", 1)[1]
                        ok, _ = _set_override(cfg, state, "gender", mode)
                        toast = f"Gender → {mode.upper()}" if ok else "Invalid gender"
                        txt, kb = build_dashboard(cfg, hist, state)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                    elif data == "act:toggle_pause":
                        new_p = not bool(state.get("paused", False))
                        state.set("paused", new_p)
                        toast = "⏸ Paused" if new_p else "▶️ Resumed"
                        txt, kb = build_dashboard(cfg, hist, state)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                    elif data == "view:dash":
                        toast = "Refreshed"
                        txt, kb = build_dashboard(cfg, hist, state)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                    elif data == "view:config":
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, _build_config_view(cfg, state), back_kb)
                    elif data == "view:favs":
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, _build_favs_view(cfg), back_kb)
                    elif data == "view:logs":
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, _build_logs_view(25), back_kb)
                    elif data == "act:post":
                        toast = "📤 Queued batch now"
                        _queue_action("post", chat_id)
                    elif data == "act:wallpaper":
                        toast = f"🖼 Queued {cfg.wp_type} wallpaper"
                        _queue_action("wallpaper", chat_id, {"kind": cfg.wp_type})
                    elif data == "act:official":
                        toast = "✨ Checking HoYoLAB..."
                        _queue_action("official", chat_id)
                    elif data == "act:update":
                        toast = "🔄 Checking GitHub for updates..."
                        _queue_action("update", chat_id)
                    elif data == "act:refreshchars":
                        toast = "🧹 Rebuilding character cache..."
                        _queue_action("refreshchars", chat_id)
                    elif data == "act:backup":
                        toast = "💾 Backing up data..."
                        _queue_action("backup", chat_id)
                    try:
                        tg_call(cfg, "answerCallbackQuery", {"callback_query_id": cb_id, "text": toast})
                    except Exception:
                        pass
                    continue

                # --- Slash commands ---
                msg = upd.get("message") or {}
                sender = (msg.get("from") or {}).get("id")
                chat_id = str((msg.get("chat") or {}).get("id") or "")
                text = str(msg.get("text") or msg.get("caption") or "").strip()
                doc = msg.get("document") or (msg.get("reply_to_message") or {}).get("document")
                chat_type = str((msg.get("chat") or {}).get("type") or "")
                if not sender or int(sender) not in cfg.admin_ids or chat_type != "private" or not text.startswith("/"):
                    continue
                parts = text.split()
                cmd = parts[0].split("@")[0].lower()
                args = parts[1:]

                if cmd in ("/start", "/status"):
                    banner = "🎨 <b>Danbooru Bot is online!</b>" if cmd == "/start" else ""
                    txt, kb = build_dashboard(cfg, hist, state, banner=banner)
                    _send_admin_msg(cfg, chat_id, txt, kb)
                elif cmd == "/help":
                    _send_admin_msg(cfg, chat_id, _build_help_view())
                elif cmd == "/stats":
                    _send_admin_msg(cfg, chat_id, _build_stats_view(cfg, hist, state))
                elif cmd == "/logs":
                    n = int(args[0]) if args and args[0].isdigit() else 25
                    _send_admin_msg(cfg, chat_id, _build_logs_view(n))
                elif cmd == "/profiles":
                    profs = get_profiles(state)
                    active_name, _ = get_active_profile(cfg, state)
                    rows = [
                        f"• <b>{html.escape(pname)}</b>{' ✓' if pname == active_name else ''} — {html.escape(str(pdef.get('description') or pdef.get('mode') or ''))}"
                        for pname, pdef in sorted(profs.items())
                    ]
                    _send_admin_msg(
                        cfg, chat_id,
                        "🏷 <b>Content Profiles</b>\n\n" + "\n".join(rows) + "\n\nSwitch: <code>/setprofile characters</code>"
                    )
                elif cmd == "/setprofile":
                    profs = get_profiles(state)
                    if not args:
                        _send_admin_msg(cfg, chat_id, f"Usage: <code>/setprofile &lt;name&gt;</code>\nAvailable: <code>{html.escape(', '.join(sorted(profs)))}</code>")
                    else:
                        target = args[0].strip().lower()
                        if target not in profs:
                            _send_admin_msg(cfg, chat_id, f"❌ Unknown profile <code>{html.escape(target)}</code>. Available: <code>{html.escape(', '.join(sorted(profs)))}</code>")
                        else:
                            state.set("active_profile", target)
                            apply_state_overrides(cfg, state)
                            _send_admin_msg(cfg, chat_id, f"✅ Active profile switched to <b>{html.escape(target)}</b>.")
                elif cmd == "/config":
                    _send_admin_msg(cfg, chat_id, _build_config_view(cfg, state))
                elif cmd == "/resetconfig":
                    _, kb = _create_confirm(state, "resetconfig")
                    _send_admin_msg(cfg, chat_id, "⚠️ Clear all live overrides and restart?", kb)
                elif cmd == "/queue":
                    _send_admin_msg(cfg, chat_id, _build_queue_view(state))
                elif cmd == "/retry":
                    inc_unc = bool(args and args[0].lower() == "uncertain")
                    cnt = ContentQueue(state).retry_failed(include_uncertain=inc_unc)
                    WAKE.set()
                    note = " (including uncertain_delivery — check channel for duplicates)" if inc_unc else ""
                    _send_admin_msg(cfg, chat_id, f"🔁 Re-queued <b>{cnt}</b> failed item(s){note}." if cnt else "No retryable failed items in queue (use <code>/retry uncertain</code> to force-retry ambiguous writes).")
                elif cmd == "/clearqueue":
                    _, kb = _create_confirm(state, "clearqueue")
                    _send_admin_msg(cfg, chat_id, "⚠️ Clear all pending items from the content queue?", kb)
                elif cmd == "/approvals":
                    aps = state.get("approvals") or {}
                    valid_aps = [
                        (aid, rec) for aid, rec in (aps.items() if isinstance(aps, dict) else [])
                        if isinstance(rec, dict)
                    ]
                    if not valid_aps:
                        _send_admin_msg(cfg, chat_id, "🧐 <b>Pending Approvals</b>\n\nNo pending approval records.")
                    else:
                        rows = []
                        unc_cnt = 0
                        def _safe_ts(val: object) -> float:
                            if val is None or isinstance(val, bool):
                                return 0.0
                            try:
                                v = float(val)
                                return v if math.isfinite(v) else 0.0
                            except (TypeError, ValueError):
                                return 0.0
                        for aid, rec in sorted(valid_aps, key=lambda kv: _safe_ts(kv[1].get("ts"))):
                            st_lbl = str(rec.get("status") or "delivered")
                            if st_lbl == "uncertain_delivery":
                                unc_cnt += 1
                            post_d = rec.get("post") if isinstance(rec.get("post"), dict) else {}
                            raw_pid = post_d.get("id")
                            try:
                                pid_txt = str(int(raw_pid)) if raw_pid is not None and not isinstance(raw_pid, bool) else "?"
                            except (TypeError, ValueError):
                                pid_txt = "?"
                            lbl = str(rec.get("label") or "")
                            rows.append(f"• <code>{html.escape(str(aid))}</code> · post <code>{pid_txt}</code> ({html.escape(lbl)}) — <b>{html.escape(st_lbl)}</b>")
                        extra = (
                            "\n\nReconcile: <code>/reconcile &lt;id&gt; delivered|retry|discard</code> or <code>/clearuncertain</code>"
                            if unc_cnt else ""
                        )
                        _send_admin_msg(cfg, chat_id, f"🧐 <b>Pending Approvals</b> ({len(rows)}/{MAX_PENDING_APPROVALS})\n\n" + "\n".join(rows[:25]) + extra)
                elif cmd == "/reconcile":
                    if len(args) < 2 or args[1].lower() not in ("delivered", "retry", "discard"):
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/reconcile &lt;approval_id&gt; delivered|retry|discard</code>")
                    else:
                        aid, mode = args[0].strip(), args[1].strip().lower()
                        def _pop_rec(d: Dict[str, object]) -> Optional[dict]:
                            aps = dict(d.get("approvals") or {})
                            r = aps.pop(aid, None)
                            if not isinstance(r, dict):
                                return None
                            if mode == "retry":
                                # Deliberate admin-authorized publish into durable queue (warns of duplicate risk)
                                p_obj = r.get("post") if isinstance(r.get("post"), dict) else {}
                                pid = int(p_obj.get("id") or 0)
                                _default_state_sections(d)
                                q_item = {
                                    "id": f"danbooru_approved_post_{pid}",
                                    "source": "danbooru",
                                    "kind": "approved_post",
                                    "wp_kind": "",
                                    "mode": cfg.send_as,
                                    "post_id": pid,
                                    "post": copy.deepcopy(p_obj),
                                    "char_tag": str(r.get("char_tag") or ""),
                                    "label": str(r.get("label") or ""),
                                    "notify_chat_id": chat_id,
                                    "priority": 10,
                                    "status": "pending",
                                    "attempts": 0,
                                    "max_attempts": 3,
                                    "next_attempt": time.time(),
                                    "created_at": time.time(),
                                    "updated_at": time.time(),
                                    "delivery": {"preview": False, "document": False},
                                    "last_error": "",
                                }
                                if not any(isinstance(x, dict) and x.get("id") == q_item["id"] for x in d["queue"]["pending"]):
                                    d["queue"]["pending"].append(q_item)
                            d["approvals"] = aps
                            return r
                        rec = state.update(_pop_rec)
                        if not isinstance(rec, dict):
                            _send_admin_msg(cfg, chat_id, f"Approval <code>{html.escape(aid)}</code> not found.")
                        else:
                            p_obj = rec.get("post") if isinstance(rec.get("post"), dict) else {}
                            pid = int(p_obj.get("id") or 0)
                            if mode == "delivered":
                                hist.add(pid, str(p_obj.get("md5") or ""))
                                _sync_slot_approval_state(state, str(rec.get("slot_time") or ""))
                                _send_admin_msg(cfg, chat_id, f"✅ Marked approval <code>{html.escape(aid)}</code> (post <code>{pid}</code>) as delivered and recorded in history.")
                            elif mode == "retry":
                                _sync_slot_approval_state(state, str(rec.get("slot_time") or ""))
                                WAKE.set()
                                _send_admin_msg(cfg, chat_id, f"🔁 Queued approval <code>{html.escape(aid)}</code> (post <code>{pid}</code>) for deliberate retry (note: may duplicate if Telegram already delivered it).")
                            else:
                                _sync_slot_approval_state(state, str(rec.get("slot_time") or ""))
                                _send_admin_msg(cfg, chat_id, f"🗑 Discarded approval <code>{html.escape(aid)}</code> (post <code>{pid}</code>).")
                elif cmd == "/clearuncertain":
                    aps = state.get("approvals") or {}
                    unc = sum(1 for v in aps.values() if isinstance(v, dict) and v.get("status") == "uncertain_delivery") if isinstance(aps, dict) else 0
                    if not unc:
                        _send_admin_msg(cfg, chat_id, "No uncertain-delivery approval records to clear.")
                    else:
                        _, kb = _create_confirm(state, "clearuncertain")
                        _send_admin_msg(cfg, chat_id, f"⚠️ Discard <b>{unc}</b> uncertain-delivery approval record(s) without resending?", kb)
                elif cmd == "/schedule":
                    today = local_today()
                    sent_today = _daily_posted_count(state, today)
                    lim_txt = f"{sent_today}/{cfg.daily_limit}" if cfg.daily_limit > 0 else f"{sent_today} (unlimited)"
                    qh_txt = f"{cfg.quiet_hours[0]//60:02d}:{cfg.quiet_hours[0]%60:02d}–{cfg.quiet_hours[1]//60:02d}:{cfg.quiet_hours[1]%60:02d}" if cfg.quiet_hours else "OFF"
                    if cfg.schedule_slots:
                        sched = state.get("scheduler_slots") or {}
                        done_s = set(sched.get("done") or []) if sched.get("date") == today else set()
                        skip_s = set(sched.get("skipped") or []) if sched.get("date") == today else set()
                        rows = []
                        for sl in cfg.schedule_slots:
                            mark = "✅" if sl["time"] in done_s else ("⏭" if sl["time"] in skip_s else "⏳")
                            cnt_s = sl["count"] or cfg.count
                            rows.append(f"{mark} <code>{sl['time']}</code> — <b>{html.escape(sl['profile'])}</b> ({cnt_s} img)")
                        body = "\n".join(rows)
                    else:
                        body = f"Interval mode: every <b>{cfg.interval}m</b> (next in <code>{_fmt_eta(max(0.0, float(SESSION_STATS.get('next_run') or 0.0) - time.time()))}</code>)"
                    _send_admin_msg(
                        cfg, chat_id,
                        f"📅 <b>Schedule</b>\n\n{body}\n\nToday: <b>{lim_txt}</b> · Quiet hours: <b>{qh_txt}</b>"
                    )
                elif cmd == "/skip":
                    if cfg.schedule_slots:
                        today = local_today()
                        sched = state.get("scheduler_slots") or {}
                        done_s = set(sched.get("done") or []) | set(sched.get("skipped") or []) if sched.get("date") == today else set()
                        nxt = next((sl for sl in cfg.schedule_slots if sl["time"] not in done_s), None)
                        if nxt:
                            _mark_schedule_slot(state, nxt["time"], kind="skipped", today=today)
                            _send_admin_msg(cfg, chat_id, f"⏭ Skipped slot <code>{nxt['time']}</code> ({html.escape(nxt['profile'])}).")
                        else:
                            _send_admin_msg(cfg, chat_id, "No remaining scheduled slots to skip today.")
                    else:
                        state.set("skip_next_interval", True)
                        _send_admin_msg(cfg, chat_id, "⏭ Will skip the next scheduled interval batch.")
                elif cmd == "/pause":
                    state.set("paused", True)
                    _send_admin_msg(cfg, chat_id, "⏸ Scheduled posting <b>paused</b>. Send /resume to continue.")
                elif cmd == "/resume":
                    state.set("paused", False)
                    WAKE.set()
                    _send_admin_msg(cfg, chat_id, "▶️ Scheduled posting <b>resumed</b>.")
                elif cmd == "/set":
                    if len(args) < 2:
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/set &lt;key&gt; &lt;value&gt;</code>\nKeys: interval, count, rating, gender, female_chance, max_streak, min_score")
                    else:
                        ok, reply = _set_override(cfg, state, args[0], " ".join(args[1:]))
                        _send_admin_msg(cfg, chat_id, ("✅ " if ok else "❌ ") + reply)
                elif cmd == "/fav":
                    if not args:
                        _send_admin_msg(cfg, chat_id, _build_favs_view(cfg))
                    elif args[0].lower() == "add" and len(args) >= 2:
                        raw_add = " ".join(args[1:]).strip()
                        favs = dict(cfg.favorites)
                        added_msgs: List[str] = []
                        if "=" in raw_add or "," in raw_add:
                            for entry in re.split(r"[,;]+", raw_add):
                                entry = entry.strip()
                                if not entry:
                                    continue
                                if "=" in entry:
                                    cname, _, w_str = entry.partition("=")
                                    cname = cname.strip().lower()
                                    try:
                                        w = float(w_str.strip()) if w_str.strip() else 1.0
                                    except ValueError:
                                        w = 1.0
                                else:
                                    toks = entry.split()
                                    w = 1.0
                                    if len(toks) >= 2:
                                        try:
                                            w = float(toks[-1])
                                            toks = toks[:-1]
                                        except ValueError:
                                            pass
                                    cname = " ".join(toks).strip().lower()
                                if cname:
                                    favs[cname] = max(0.1, w)
                                    added_msgs.append(f"<b>{html.escape(cname.title())}</b> ({favs[cname]:g})")
                        else:
                            weight = 1.0
                            name_tokens = args[1:]
                            if len(name_tokens) >= 2:
                                try:
                                    weight = float(name_tokens[-1])
                                    name_tokens = name_tokens[:-1]
                                except ValueError:
                                    pass
                            cname = " ".join(name_tokens).strip().lower()
                            if cname:
                                favs[cname] = max(0.1, weight)
                                added_msgs.append(f"<b>{html.escape(cname.title())}</b> ({favs[cname]:g})")
                        if added_msgs:
                            state.set("favorites_override", favs)
                            apply_state_overrides(cfg, state)
                            _send_admin_msg(cfg, chat_id, "⭐ Updated favorites: " + ", ".join(added_msgs))
                        else:
                            _send_admin_msg(cfg, chat_id, "Usage: <code>/fav add furina=3</code> or <code>/fav add furina 3</code>")
                    elif args[0].lower() in ("del", "rm", "remove") and len(args) >= 2:
                        cname = " ".join(args[1:]).strip().lower()
                        favs = dict(cfg.favorites)
                        if cname in favs:
                            del favs[cname]
                            state.set("favorites_override", favs)
                            apply_state_overrides(cfg, state)
                            _send_admin_msg(cfg, chat_id, f"🗑 Removed favorite <b>{html.escape(cname.title())}</b>.")
                        else:
                            _send_admin_msg(cfg, chat_id, f"Favorite <code>{html.escape(cname)}</code> not found.")
                    else:
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/fav</code> · <code>/fav add furina 3</code> · <code>/fav del furina</code>")
                elif cmd == "/char":
                    if not args:
                        _send_admin_msg(cfg, chat_id, _build_chars_view(state))
                    elif args[0].lower() == "find" and len(args) >= 2:
                        q = " ".join(args[1:]).strip()
                        try:
                            hits = _search_danbooru_char_tags(cfg, q, limit=10)
                            if not hits:
                                _send_admin_msg(cfg, chat_id, f"No Danbooru character tags matched <code>{html.escape(q)}</code>.")
                            else:
                                rows = [f"• <code>{html.escape(t)}</code> ({cnt:,} posts)" for t, cnt in hits]
                                first_t = hits[0][0]
                                hint_name = pretty_name(first_t).lower()
                                _send_admin_msg(
                                    cfg, chat_id,
                                    f"🔍 <b>Danbooru tags for '{html.escape(q)}'</b>\n\n"
                                    + "\n".join(rows)
                                    + f"\n\nAdd with: <code>/char add {html.escape(hint_name)}={html.escape(first_t)}</code>"
                                )
                        except Exception as exc:
                            _send_admin_msg(cfg, chat_id, f"❌ Tag search failed: <code>{html.escape(str(exc)[:200])}</code>")
                    elif args[0].lower() == "add" and len(args) >= 2:
                        rest = " ".join(args[1:]).strip()
                        if "=" in rest:
                            cname, _, tag_str = rest.partition("=")
                            cname = cname.strip().lower()
                            tags = [_norm_tag(t) for t in re.split(r"[|,\s]+", tag_str) if t.strip()]
                        elif len(args) >= 3:
                            cname = " ".join(args[1:-1]).strip().lower()
                            tags = [_norm_tag(t) for t in re.split(r"[|,]+", args[-1]) if t.strip()]
                        else:
                            tag = _norm_tag(rest)
                            cname = pretty_name(tag).lower()
                            tags = [tag]
                        if not cname or not tags:
                            _send_admin_msg(cfg, chat_id, "Usage: <code>/char add reze=reze_(chainsaw_man)</code> or <code>/char add reze reze_(chainsaw_man)</code>")
                        else:
                            try:
                                rows = dan_get_json(cfg, "tags.json", {
                                    "search[name_comma]": ",".join(tags),
                                    "limit": "20",
                                    "only": "name,post_count",
                                })
                                counts = {r["name"]: int(r.get("post_count") or 0) for r in rows if isinstance(r, dict) and "name" in r}
                                valid = [t for t in tags if counts.get(t, 0) > 0]
                                if not valid:
                                    _send_admin_msg(
                                        cfg, chat_id,
                                        f"❌ Tag(s) <code>{html.escape(', '.join(tags))}</code> have 0 posts on Danbooru.\n"
                                        f"Try <code>/char find {html.escape(cname)}</code> first."
                                    )
                                else:
                                    custom = dict(state.get("custom_chars") or {})
                                    existing = list(custom.get(cname) or [])
                                    merged = list(dict.fromkeys(existing + valid))
                                    custom[cname] = merged
                                    state.set("custom_chars", custom)
                                    apply_state_overrides(cfg, state)
                                    label = pretty_name(cname)
                                    gender = _update_char_cache_incremental(cfg, label, merged, remove=False) or "pending"
                                    cnt_str = ", ".join(f"{t} ({counts.get(t, 0):,})" for t in valid)
                                    warn = (
                                        f"\n⚠️ Below MIN_POSTS ({cfg.min_posts}) — may be skipped on full cache rebuild."
                                        if all(counts.get(t, 0) < cfg.min_posts for t in valid) else ""
                                    )
                                    _send_admin_msg(
                                        cfg, chat_id,
                                        f"✅ Added <b>{html.escape(label)}</b> ({gender})\n"
                                        f"Tags: <code>{html.escape(cnt_str)}</code>{warn}"
                                    )
                            except Exception as exc:
                                _send_admin_msg(cfg, chat_id, f"❌ Could not validate tag on Danbooru: <code>{html.escape(str(exc)[:200])}</code>")
                    elif args[0].lower() in ("del", "rm", "remove") and len(args) >= 2:
                        cname = " ".join(args[1:]).strip().lower()
                        custom = dict(state.get("custom_chars") or {})
                        if cname in custom:
                            del custom[cname]
                            state.set("custom_chars", custom)
                            apply_state_overrides(cfg, state)
                            _update_char_cache_incremental(cfg, pretty_name(cname), [], remove=True)
                            _send_admin_msg(cfg, chat_id, f"🗑 Removed custom character <b>{html.escape(pretty_name(cname))}</b>.")
                        else:
                            _send_admin_msg(cfg, chat_id, f"Custom character <code>{html.escape(cname)}</code> not found.")
                    else:
                        _send_admin_msg(cfg, chat_id, _build_chars_view(state))
                elif cmd == "/ban":
                    if not args or not args[0].isdigit():
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/ban &lt;danbooru_post_id&gt;</code>")
                    else:
                        pid = int(args[0])
                        hist.add(pid, "")
                        _send_admin_msg(cfg, chat_id, f"🚫 Post <code>{pid}</code> added to history blocklist.")
                elif cmd == "/post":
                    char_arg = ""
                    cnt_arg = 0
                    if args:
                        if args[-1].isdigit() and len(args) >= 2:
                            cnt_arg = max(1, min(10, int(args[-1])))
                            char_arg = " ".join(args[:-1])
                        elif not args[0].isdigit():
                            char_arg = " ".join(args)
                    label_txt = f"spotlight for <b>{html.escape(char_arg)}</b>" if char_arg else "normal batch"
                    _send_admin_msg(cfg, chat_id, f"📤 Queued {label_txt}...")
                    _queue_action("post", chat_id, {"char": char_arg, "count": cnt_arg})
                elif cmd == "/wallpaper":
                    kind = args[0].lower() if args and args[0].lower() in ("pc", "mobile") else cfg.wp_type
                    _send_admin_msg(cfg, chat_id, f"🖼 Queued <b>{kind}</b> wallpaper drop...")
                    _queue_action("wallpaper", chat_id, {"kind": kind})
                elif cmd == "/official":
                    _send_admin_msg(cfg, chat_id, "✨ Checking HoYoLAB official feed...")
                    _queue_action("official", chat_id)
                elif cmd == "/index":
                    _send_admin_msg(cfg, chat_id, "📑 Refreshing channel #tag index...")
                    _queue_action("index", chat_id)
                elif cmd == "/refreshchars":
                    _send_admin_msg(cfg, chat_id, "🧹 Clearing characters.json and rebuilding cache...")
                    _queue_action("refreshchars", chat_id)
                elif cmd == "/update":
                    _send_admin_msg(cfg, chat_id, "🔄 Checking GitHub for updates...")
                    _queue_action("update", chat_id)
                elif cmd == "/restart":
                    _send_admin_msg(cfg, chat_id, "🔁 Restarting bot process...")
                    _queue_action("restart", chat_id)
                elif cmd == "/backup":
                    _send_admin_msg(cfg, chat_id, "💾 Creating backup...")
                    _queue_action("backup", chat_id)
                elif cmd == "/restore":
                    if args and args[0].lower() == "gist":
                        _, kb = _create_confirm(state, "restore_gist")
                        _send_admin_msg(cfg, chat_id, "⚠️ Replace current local data/ with your GitHub Gist backup and restart?", kb)
                    elif isinstance(doc, dict) and doc.get("file_id"):
                        _, kb = _create_confirm(state, "restore_zip", {"file_id": str(doc["file_id"])})
                        _send_admin_msg(cfg, chat_id, "⚠️ Replace current local data/ with this backup .zip and restart?", kb)
                    else:
                        _send_admin_msg(
                            cfg, chat_id,
                            "Usage:\n• <code>/restore gist</code> — restore from private GitHub Gist\n"
                            "• Send a <code>.zip</code> backup with caption <code>/restore</code> (or reply <code>/restore</code> to one)"
                        )
        except TelegramError as exc:
            if not STOP.is_set():
                log(f"[WARN] admin command poll error: {exc}")
                if exc.code == 409 and "webhook" in exc.desc.lower():
                    try:
                        tg_call(cfg, "deleteWebhook", {"drop_pending_updates": "true"})
                    except Exception:
                        pass
                STOP.wait(60 if exc.code == 409 else 10)
        except Exception as exc:
            if not STOP.is_set():
                log(f"[WARN] admin command poll error: {exc}")
                STOP.wait(10)


def _run_spotlight(cfg: Config, hist: History, char_query: str, count: int = 0, state: Optional[State] = None) -> Tuple[int, str]:
    """Post a solo spotlight album for a requested character name or tag."""
    chars = apply_gender_overrides(cfg, get_characters(cfg))
    want = char_query.strip().lower()
    label = next((l for l, v in chars.items()
                  if l.lower() == want or {default_tag(want), _norm_tag(want)} & set(v["tags"])), None)
    if label:
        info = chars[label]
    else:
        label = pretty_name(want)
        info = {"tags": [default_tag(want)], "gender": "unknown"}

    orig_bday_count = cfg.bday_count
    orig_bday_msg = cfg.bday_message
    try:
        cfg.bday_count = count or cfg.count
        cfg.bday_message = f"✨ {label} Spotlight"
        n = run_birthday(cfg, hist, label, info, state=state)
        if n:
            SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
            SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
            return n, f"✅ Sent <b>{n}</b> image(s) for <b>{html.escape(label)}</b>."
        return 0, f"⚠️ No new matching images found for <b>{html.escape(label)}</b>."
    finally:
        cfg.bday_count = orig_bday_count
        cfg.bday_message = orig_bday_msg


def _drain_admin_actions(cfg: Config, hist: History, state: State, last_update_check: float) -> float:
    """Execute queued admin actions safely on the main thread between batches."""
    while not STOP.is_set():
        try:
            action, payload = ADMIN_ACTIONS.get_nowait()
        except queue.Empty:
            break
        chat_id = str(payload.get("chat_id") or "")
        try:
            if action == "post":
                rem_day = _daily_remaining(cfg, state)
                if rem_day is not None and rem_day <= 0:
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"⛔ Daily post limit ({cfg.daily_limit}) reached for today.")
                    continue
                char_q = str(payload.get("char") or "").strip()
                cnt = int(payload.get("count") or 0)
                want = cnt or cfg.count
                if rem_day is not None:
                    want = min(want, rem_day)
                SESSION_STATS["busy"] = f"posting {char_q or 'batch'}..."
                if char_q:
                    n_sp, msg = _run_spotlight(cfg, hist, char_q, want, state=state)
                    if n_sp:
                        _bump_daily_posted(state, n_sp)
                        record_analytics(state, "published", n_sp, profile="spotlight")
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, msg)
                else:
                    n = run_once(cfg, hist, state=state, count_override=want)
                    if n:
                        SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                        SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                        _bump_daily_posted(state, n)
                        pname, _ = get_active_profile(cfg, state)
                        record_analytics(state, "published", n, profile=pname)
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"✅ Posted <b>{n}</b> image(s)." if n else "⚠️ Nothing new to post.")
            elif action == "wallpaper":
                rem_day = _daily_remaining(cfg, state)
                if rem_day is not None and rem_day <= 0:
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"⛔ Daily post limit ({cfg.daily_limit}) reached for today.")
                    continue
                kind = str(payload.get("kind") or cfg.wp_type)
                ask = min(cfg.wp_count, rem_day) if rem_day is not None else cfg.wp_count
                SESSION_STATS["busy"] = f"{kind} wallpaper..."
                chars = apply_gender_overrides(cfg, get_characters(cfg))
                n = run_wallpaper(cfg, hist, chars, kind, count_override=ask, state=state)
                if n:
                    SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                    _bump_daily_posted(state, n)
                    record_analytics(state, "wallpapers", n)
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"🖼 Sent <b>{n}</b> {kind} wallpaper(s)." if n else f"⚠️ No {kind} wallpaper found.")
            elif action == "official":
                rem_day = _daily_remaining(cfg, state)
                if rem_day is not None and rem_day <= 0:
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"⛔ Daily post limit ({cfg.daily_limit}) reached for today.")
                    continue
                SESSION_STATS["busy"] = "checking HoYoLAB..."
                n = run_hoyolab_official(cfg, state)
                if n:
                    _bump_daily_posted(state, n)
                    record_analytics(state, "official", n)
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"✨ Posted <b>{n}</b> official HoYoLAB item(s)." if n else "✨ HoYoLAB checked — no new birthday/calendar/special posts.")
            elif action == "index":
                SESSION_STATS["busy"] = "updating index..."
                chars = apply_gender_overrides(cfg, get_characters(cfg))
                update_index(cfg, state, chars)
                if chat_id:
                    _send_admin_msg(cfg, chat_id, "📑 Channel #tag index is up to date.")
            elif action == "refreshchars":
                SESSION_STATS["busy"] = "rebuilding chars..."
                (cfg.data_dir / "characters.json").unlink(missing_ok=True)
                chars = apply_gender_overrides(cfg, get_characters(cfg))
                f_c = sum(1 for v in chars.values() if v.get("gender") == "female")
                m_c = sum(1 for v in chars.values() if v.get("gender") == "male")
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"🧹 Character cache rebuilt: <b>{len(chars)}</b> total (<b>{f_c}F / {m_c}M</b>).")
            elif action == "update":
                SESSION_STATS["busy"] = "updating..."
                last_update_check = _handle_self_update(cfg, last_update_check, force=True, reply_chat=chat_id)
            elif action == "restart":
                restart_self()
            elif action == "approve_post":
                p_obj = payload.get("post") or {}
                ctag = str(payload.get("char_tag") or "")
                lbl = str(payload.get("label") or pretty_name(ctag))
                SESSION_STATS["busy"] = f"publishing {lbl}..."
                tmp_ap = cfg.data_dir / "tmp_ap"
                shutil.rmtree(tmp_ap, ignore_errors=True)
                tmp_ap.mkdir(parents=True, exist_ok=True)
                try:
                    var = choose_variant(cfg, p_obj) or (str(p_obj.get("large_file_url") or p_obj.get("file_url") or ""), str(p_obj.get("file_ext") or "jpg"))
                    url, ext = var
                    dest = tmp_ap / f"{int(p_obj.get('id') or 0)}.{ext}"
                    download_file(cfg, url, dest, cfg.max_bytes)
                    item = Picked(p_obj, lbl, dest, ext, ctag)
                    n = send_batch(cfg, hist, [item])
                    if n:
                        SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                        SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"✅ Published approved post <code>{item.pid}</code>." if n else f"⚠️ Failed to publish post <code>{item.pid}</code>.")
                finally:
                    shutil.rmtree(tmp_ap, ignore_errors=True)
            elif action == "backup":
                SESSION_STATS["busy"] = "backing up..."
                notes: List[str] = []
                if cfg.backup_gist_id and cfg.github_token:
                    try:
                        g_info = backup_to_gist(cfg)
                        notes.append(f"☁️ Gist updated: <code>{html.escape(g_info)}</code>")
                    except Exception as exc:
                        notes.append(f"⚠️ Gist failed: <code>{html.escape(str(exc)[:180])}</code>")
                zname = f"danbooru_backup_{time.strftime('%Y%m%d_%H%M')}.zip"
                zpath = cfg.data_dir / zname
                try:
                    added = create_backup_zip(cfg, zpath)
                    target_chat = cfg.backup_chat_id or chat_id
                    if added and target_chat:
                        cap = f"💾 <b>Backup</b> · <b>{html.escape(_resolve_chat_name(cfg))}</b>\nFiles: <code>{html.escape(', '.join(added))}</code>"
                        tg_call(cfg, "sendDocument", {"chat_id": target_chat, "caption": cap, "parse_mode": "HTML"}, [("document", zname, zpath)])
                        notes.append("📦 Telegram <code>.zip</code> sent.")
                finally:
                    zpath.unlink(missing_ok=True)
                if chat_id and notes:
                    _send_admin_msg(cfg, chat_id, "\n".join(notes))
            elif action == "restore_gist":
                SESSION_STATS["busy"] = "restoring..."
                restored = restore_from_gist(cfg)
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"✅ Restored <code>{html.escape(', '.join(restored))}</code> from Gist. Restarting...")
                restart_self()
            elif action == "restore_zip":
                SESSION_STATS["busy"] = "restoring..."
                fid = str(payload.get("file_id") or "")
                zpath = cfg.data_dir / "restore_tmp.zip"
                try:
                    _download_tg_file(cfg, fid, zpath)
                    restored = restore_from_zip(cfg, zpath)
                finally:
                    zpath.unlink(missing_ok=True)
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"✅ Restored <code>{html.escape(', '.join(restored))}</code> from .zip. Restarting...")
                restart_self()
        except Exception as exc:
            SESSION_STATS["errors"] = int(SESSION_STATS["errors"]) + 1
            log(f"[ERROR] admin action '{action}' failed: {exc}")
            if chat_id:
                _send_admin_msg(cfg, chat_id, f"❌ Action <code>{html.escape(action)}</code> failed: <code>{html.escape(str(exc)[:300])}</code>")
        finally:
            SESSION_STATS["busy"] = ""
    return last_update_check


def _handle_self_update(cfg: Config, last_check: float, force: bool = False, reply_chat: str = "") -> float:
    """Run self_update() when forced (/update) or when SELF_UPDATE_HOURS has elapsed."""
    hours = env_float("SELF_UPDATE_HOURS", 6)
    due = force or (_env_on("SELF_UPDATE") and hours > 0 and time.time() - last_check >= hours * 3600)
    if not due:
        return last_check
    result = self_update()
    if reply_chat:
        msg = {
            "updated": "✅ Updated! Restarting now...",
            "current": "✅ Already on the latest version.",
            "failed": "❌ Update check failed (see /logs).",
        }.get(result, result)
        _send_admin_msg(cfg, reply_chat, msg)
    if result == "updated":
        restart_self()
    return time.time()


def start_health_server(port: int) -> None:
    server = HTTPServer(("0.0.0.0", port), _Health)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log(f"[INFO] health endpoint listening on port {port}")


def run_loop(cfg: Config, hist: History, state: Optional[State] = None) -> None:
    if cfg.port:
        start_health_server(cfg.port)
    if state is not None:
        apply_state_overrides(cfg, state)
    if cfg.admin_ids and state is not None:
        threading.Thread(target=_admin_command_loop, args=(cfg, hist, state), daemon=True).start()
    next_run = time.time()
    SESSION_STATS["next_run"] = next_run
    log(f"[INFO] loop started: {cfg.count} image(s) every {cfg.interval} min")
    last_update_check = time.time()
    def _drain_approved_queue() -> int:
        """Drain durable approved_post AND retryable ordinary post items via DeliveryEngine (R4-01, R3-06)."""
        if state is None:
            return 0
        qm = ContentQueue(state)
        engine = DeliveryEngine(cfg, hist, qm)
        sent_q = 0
        tmp_ap = cfg.data_dir / "tmp_ap"
        for q_kind in ("approved_post", "post"):
            while not STOP.is_set():
                rem_day = _daily_remaining(cfg, state)
                if rem_day is not None and rem_day <= 0:
                    break
                q_item = qm.claim_next(kind=q_kind)
                if not q_item:
                    break
                shutil.rmtree(tmp_ap, ignore_errors=True)
                tmp_ap.mkdir(parents=True, exist_ok=True)
                try:
                    ok = bool(engine.deliver_post_item(q_item, tmp_ap).get("ok"))
                    if ok:
                        sent_q += 1
                        SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + 1
                        SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                        _bump_daily_posted(state, 1)
                        record_analytics(state, "published", 1, profile="approved" if q_kind == "approved_post" else "retry")
                        # Reconcile retried scheduled post with its originating slot progress (R6-02)
                        s_time = str(q_item.get("slot_time") or "")
                        s_date = str(q_item.get("slot_date") or "")
                        if q_kind == "post" and s_time and s_date == local_today():
                            _record_schedule_slot_progress(
                                state, s_time, int(q_item.get("slot_requested") or cfg.count), 1, today=s_date
                            )
                    n_chat = str(q_item.get("notify_chat_id") or "")
                    if n_chat:
                        _send_admin_msg(cfg, n_chat, f"✅ Published approved post <code>{q_item.get('post_id')}</code>." if ok else f"⚠️ Failed to publish post <code>{q_item.get('post_id')}</code> (queued for retry).")
                finally:
                    shutil.rmtree(tmp_ap, ignore_errors=True)
        return sent_q

    while not STOP.is_set():
        if state is not None and not STOP.is_set():
            _drain_approved_queue()
        paused = bool(state.get("paused", False)) if state is not None else False
        quiet = in_quiet_hours(cfg.quiet_hours)
        rem_today = _daily_remaining(cfg, state)
        at_limit = (rem_today is not None and rem_today <= 0)
        if not paused and not quiet and not at_limit:
            jm = JobManager(state) if state is not None else None
            if cfg.schedule_slots and state is not None:
                due_slot = _due_schedule_slot(cfg, state)
                if due_slot:
                    req_cnt = int(due_slot.get("requested") or due_slot.get("count") or cfg.count)
                    want_cnt = int(due_slot.get("remaining") or req_cnt)
                    if rem_today is not None:
                        want_cnt = min(want_cnt, rem_today)
                    SESSION_STATS["busy"] = f"slot {due_slot['time']} ({due_slot['profile']})..."
                    job_rec = jm.enqueue("PUBLISH", {"slot": due_slot["time"], "profile": due_slot["profile"], "count": want_cnt}, dedupe_key=f"slot:{local_today()}:{due_slot['time']}") if jm else None
                    claimed_job = jm.claim(job_rec["id"]) if (jm and job_rec) else None
                    if jm and job_rec and claimed_job is None:
                        log(f"[INFO] skipping slot {due_slot['time']} job {job_rec['id']} (not claimable / in backoff)")
                        SESSION_STATS["busy"] = ""
                    else:
                        try:
                            n = run_once(
                                cfg, hist, state=state,
                                profile_override=due_slot["profile"],
                                count_override=want_cnt,
                                slot_time=due_slot["time"],
                            )
                            if n:
                                SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                                SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                                _bump_daily_posted(state, n)
                                prog = _record_schedule_slot_progress(state, due_slot["time"], req_cnt, n)
                                record_analytics(state, "published", n, profile=due_slot["profile"])
                                if prog.get("status") != "done":
                                    log(f"[WARN] slot {due_slot['time']} partially delivered ({prog['delivered']}/{prog['requested']}); {prog['remaining']} remaining")
                            if jm and claimed_job:
                                jm.complete(claimed_job["id"])
                            _Health.status_text = f"last slot {due_slot['time']}: {n} sent"
                        except Exception as exc:
                            SESSION_STATS["errors"] = int(SESSION_STATS["errors"]) + 1
                            log(f"[ERROR] slot {due_slot['time']} failed: {exc}")
                            if jm and claimed_job:
                                jm.fail(claimed_job["id"], str(exc))
                        finally:
                            SESSION_STATS["busy"] = ""
            elif state is not None and state.get("skip_next_interval"):
                state.set("skip_next_interval", False)
                log("[INFO] skipped scheduled interval batch (/skip)")
            else:
                SESSION_STATS["busy"] = "posting batch..."
                want_cnt = min(cfg.count, rem_today) if rem_today is not None else cfg.count
                job_rec = jm.enqueue("PUBLISH", {"mode": "interval", "count": want_cnt}) if jm else None
                claimed_job = jm.claim(job_rec["id"]) if (jm and job_rec) else None
                if jm and job_rec and claimed_job is None:
                    log(f"[INFO] skipping interval job {job_rec['id']} (not claimable / in backoff)")
                    SESSION_STATS["busy"] = ""
                else:
                    try:
                        n = run_once(cfg, hist, state=state, count_override=want_cnt)
                        if n:
                            SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                            SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                            if state is not None:
                                _bump_daily_posted(state, n)
                                pname, _ = get_active_profile(cfg, state)
                                record_analytics(state, "published", n, profile=pname)
                        if jm and claimed_job:
                            jm.complete(claimed_job["id"])
                        _Health.status_text = f"last run {time.strftime('%Y-%m-%d %H:%M:%S')}: {n} sent"
                    except Exception as exc:                       # never let the loop die
                        SESSION_STATS["errors"] = int(SESSION_STATS["errors"]) + 1
                        log(f"[ERROR] batch failed: {exc}")
                        if jm and claimed_job:
                            jm.fail(claimed_job["id"], str(exc))
                        if state is not None:
                            record_analytics(state, "failed", 1)
                            consec = int((state.get("monitoring") or {}).get("consecutive_failures") or 0)
                            if consec >= 3:
                                notify_admin_alert(cfg, state, "batch_fail", f"{consec} consecutive batch failures. Last error: <code>{html.escape(str(exc)[:200])}</code>")
                    finally:
                        SESSION_STATS["busy"] = ""
            if state is not None and not STOP.is_set():
                run_extras(cfg, hist, state)
        if state is not None and not STOP.is_set():
            _drain_approved_queue()
            last_update_check = _drain_admin_actions(cfg, hist, state, last_update_check)
        if not STOP.is_set():
            last_update_check = _handle_self_update(cfg, last_update_check, force=False)
        interval = cfg.interval * 60                   # re-read each cycle so /set interval applies live
        next_run += interval
        now = time.time()
        if next_run <= now:                            # fell behind (e.g. host slept): don't burst
            next_run = now + interval
        SESSION_STATS["next_run"] = next_run
        while not STOP.is_set():                       # sleep in 1-minute steps so scheduled posts
            remaining = next_run - time.time()         # (wallpapers, birthdays) & admin actions fire on time
            if remaining <= 0:
                break
            WAKE.clear()
            WAKE.wait(min(remaining, 60.5 - time.time() % 60))     # wake on clock minute or admin action
            if STOP.is_set():
                break
            if state is not None:
                _drain_approved_queue()
                last_update_check = _drain_admin_actions(cfg, hist, state, last_update_check)
            last_update_check = _handle_self_update(cfg, last_update_check, force=False)
            paused = bool(state.get("paused", False)) if state is not None else False
            if state is not None and not paused and not STOP.is_set() and time.time() < next_run - 1:
                if cfg.schedule_slots and not in_quiet_hours(cfg.quiet_hours):
                    if not (cfg.daily_limit > 0 and _daily_posted_count(state) >= cfg.daily_limit):
                        if _due_schedule_slot(cfg, state) is not None:
                            break  # wake outer loop immediately to run the due slot
                run_extras(cfg, hist, state, tick=True)


def main() -> int:
    load_env_file(Path(__file__).resolve().parent / ".env")
    if hasattr(time, "tzset"):
        time.tzset()                                  # pick up TZ=... that came from the .env file
    if _env_on("SELF_UPDATE") and not os.environ.get("_DTG_RESTARTED"):
        if self_update() == "updated":
            restart_self()
    ap = argparse.ArgumentParser(description="Hourly random Genshin image poster for Telegram")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--once", action="store_true", help="post one batch now and exit (default)")
    mode.add_argument("--loop", action="store_true", help="run forever, one batch every INTERVAL_MINUTES")
    mode.add_argument("--check", action="store_true", help="verify Telegram + Danbooru access and exit")
    mode.add_argument("--dry-run", action="store_true", help="pick and download but do not send/record")
    mode.add_argument("--wallpaper", choices=("pc", "mobile"), help="send one wallpaper drop now and exit")
    mode.add_argument("--birthday", metavar="NAME", help="post that character's birthday spotlight now and exit")
    mode.add_argument("--post-index", action="store_true", help="publish/refresh the character index posts and exit")
    mode.add_argument("--check-official", action="store_true", help="check HoYoLAB for official birthday/calendar posts, publish any new items, and exit")
    args = ap.parse_args()
    if not any((args.once, args.loop, args.check, args.dry_run, args.wallpaper, args.post_index, args.birthday, args.check_official)) \
            and (os.environ.get("RUN_MODE") or "").strip().lower() == "loop":
        args.loop = True                              # hosts that cannot pass --loop: RUN_MODE=loop

    cfg = Config()
    tzname = os.environ.get("TZ", "")
    log(f"[INFO] timezone: {time.strftime('%Z (UTC%z)')}" + (f"  [TZ={tzname}]" if tzname else ""))
    if tzname and time.timezone == 0 and not time.daylight and \
            tzname.upper() not in ("UTC", "GMT", "UCT", "ETC/UTC", "ETC/GMT", "Z"):
        log(f"[WARN] TZ={tzname} had no effect (no timezone database on this server?). "
            "Use a fixed-offset form instead, e.g. TZ=IST-5:30 for India (the sign is reversed: UTC+5:30 = -5:30).")
    def _stop(*_args) -> None:
        STOP.set()
        WAKE.set()

    signal.signal(signal.SIGINT, _stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _stop)

    if args.check:
        return run_check(cfg)
    if not args.dry_run:
        cfg.check_telegram()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    maybe_auto_restore_gist(cfg)
    hist = History(cfg.data_dir / "history.json", max_entries=cfg.max_history)
    state = State(cfg.data_dir / "state.json")
    migrate_state(state)
    JobManager(state).recover_stale_jobs()
    ContentQueue(state).recover_stale_items()
    if args.wallpaper:
        n = run_wallpaper(cfg, hist, apply_gender_overrides(cfg, get_characters(cfg)), args.wallpaper)
        return 0 if n else 1
    if args.birthday:
        chars = apply_gender_overrides(cfg, get_characters(cfg))
        want = args.birthday.strip().lower()
        label = next((l for l, v in chars.items()
                      if l.lower() == want or {default_tag(want), _norm_tag(want)} & set(v["tags"])), None)
        if not label:
            log(f"[FAIL] no character matches '{args.birthday}'")
            return 1
        return 0 if run_birthday(cfg, hist, label, chars[label], state=state) else 1
    if args.post_index:
        update_index(cfg, state, apply_gender_overrides(cfg, get_characters(cfg)))
        return 0
    if args.check_official:
        n = run_hoyolab_official(cfg, state)
        log(f"[DONE] HoYoLAB official check complete ({n} item(s) posted)")
        return 0
    if args.loop:
        run_loop(cfg, hist, state)
        return 0
    n = run_once(cfg, hist, dry_run=args.dry_run, state=state if not args.dry_run else None)
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())
