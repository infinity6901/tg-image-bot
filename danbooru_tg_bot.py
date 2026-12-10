#!/usr/bin/env python3
r"""
danbooru_tg_bot.py — Universal Danbooru -> Telegram poster (low-resource edition)
========================================================================================

Configure any anime, game, series, character list, or tag theme via .env:
  BOT_PRESET=auto|series|tags|all|genshin   (default: auto)
  SERIES_TAGS=honkai:_star_rail             (copyright tag(s); auto-discovers top characters)
  SEARCH_TAGS=scenery, sky, architecture    (pure tag/theme channel without a character roster)
  DEFAULT_HASHTAGS=#HonkaiStarRail          (channel hashtags; auto-derived from SERIES_TAGS if unset)
  CUSTOM_BIRTHDAYS=firefly=07-02; ...       (optional custom character birthdays)
  DISCOVER_MAX_CHARS=80                     (max auto-discovered characters per series)

Built on the audited Revision 7 architecture (Python 3.8+ standard library, no pip dependencies).

Built for tiny free hosts:
  * Python 3.8+ standard library only (no pip install, no Pillow, no tqdm).
  * Downloads and uploads are streamed in 64 KB chunks, so RAM use stays small.
  * Media temp files are removed after sending. Runtime state is kept under DATA_DIR;
    optional reverse-image lookup uses a local SQLite cache.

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
     VARIANT_PER_DAY=1            # 0 = off. Independent paired parent/child variant albums per day
     VARIANT_HOUR=12              # time of the first variant drop (see TZ): 12, 12:30, 6:30 pm ...
     VARIANT_MAX=4                # max images in a single paired variant album (2-10)
     VARIANT_SEND=auto            # auto (follow SEND_AS) | photo | document
     VARIANT_SOURCES=             # optional comma list of sources for variants (default: follow SOURCES)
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
     SELF_UPDATE_URL=             # default: raw script on infinity6901/tg-image-bot main
     SELF_UPDATE_SHA256=          # optional SHA-256 pin; blank disables digest verification
     ADMIN_USER_ID=               # your numeric Telegram user id (or comma list) to enable the interactive
                                  # admin DM dashboard (/start, /status, /post, /pause, /set, /fav, /logs, /update)
     BACKUP_GIST_ID=              # optional private GitHub Gist ID for automatic backup + auto-restore on wipe
     GITHUB_TOKEN=                # GitHub token with 'gist' scope (needed when BACKUP_GIST_ID is set)
     BACKUP_GIST_FILE=bot_backup.json  # filename inside the Gist (use bot1.json / bot2.json for two hosts)
     BACKUP_INTERVAL_HOURS=12     # how often --loop auto-pushes a backup to the Gist (0 = manual /backup only)
     BACKUP_CHAT_ID=              # optional Telegram chat/channel ID for /backup .zip files (default: admin DM)
     DANBOORU_LOGIN= / DANBOORU_API_KEY=    # optional, only if Danbooru rate-limits/blocks you
     KONACHAN_LOGIN= / KONACHAN_API_KEY=    # optional Konachan profile key; preferred authentication
     KONACHAN_PASSWORD_HASH=                # legacy Moebooru fallback (never plaintext password)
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
  python danbooru_tg_bot.py --variant               # send one paired variant album now and exit
  python danbooru_tg_bot.py --post-index     # publish / refresh the character index posts and exit
  python danbooru_tg_bot.py --check-official # check HoYoLAB now for official birthday/calendar posts

INTERVAL_MINUTES only matters for --loop. With --once the *scheduler* (cron, GitHub Actions'
`schedule:` line, ...) decides how often the script runs.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import hmac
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
import zlib
import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Deque, Dict, Iterable, Iterator, List, Optional, Set, Tuple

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
    "tsaritsa": ["anastasya_feodorovna_snezhnaya", "tsaritsa_(genshin_impact)"],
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
    "rating,score,tag_string,tag_string_character,tag_string_copyright,tag_string_artist,is_deleted,is_banned,"
    "parent_id,has_children,fav_count,up_score,down_score"
)
GENSHIN_LOWER = {n.lower() for n in GENSHIN_NAMES}
IMAGE_EXTS = {"jpg", "jpeg", "png", "webp"}
# Shared literals (one definition each)
_ACCEPT_IMAGE = "image/*,*/*"
_ACCEPT_JSON = "application/json"
_EP_POSTS = "posts.json"
_EP_TAGS = "tags.json"
_Q_NAME_COMMA = "search[name_comma]"
_F_NAME_COUNT = "name,post_count"
_TRY_ANOTHER = "; trying another source"
_HISTORY_FILE = "history.json"
_LIST_SEP_RE = r"[,;\n]+"
_NONWORD_RE = r"[\W_]+"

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


def _parse_clock_str(raw: str) -> Optional[int]:
    """Parse clock string -> minutes after midnight (0..1439), or None if invalid.
    Accepts 9, 09:30, 6:30, 6.30, 6:30 am, 6:30pm, 18:45, 12 am (midnight), 12 pm (noon)."""
    s = (raw or "").strip().lower()
    if not s:
        return None
    m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?\s*([ap])?\.?(?:m\.?)?", s)
    if m:
        hour, minute, ampm = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        if minute < 60:
            if ampm and 1 <= hour <= 12:
                return (hour % 12 + (12 if ampm == "p" else 0)) * 60 + minute
            if not ampm and hour <= 23:
                return hour * 60 + minute
    return None


def _fmt_clock(mins: int) -> str:
    m = max(0, min(1439, int(mins)))
    return f"{m // 60:02d}:{m % 60:02d}"


def _parse_bool_str(raw: str) -> Optional[bool]:
    s = (raw or "").strip().lower()
    if s in ("1", "true", "yes", "on", "enable", "enabled"):
        return True
    if s in ("0", "false", "no", "off", "disable", "disabled"):
        return False
    return None


def parse_clock(name: str, default_min: int) -> int:
    """Time of day from an env var -> minutes after midnight."""
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default_min
    parsed = _parse_clock_str(raw)
    if parsed is not None:
        return parsed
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
    for entry in re.split(_LIST_SEP_RE, raw or ""):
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


def parse_custom_birthdays(text: str) -> Dict[str, str]:
    """Parse 'firefly=07-02; march 7th=03-07' into {'firefly': '07-02', 'march 7th': '03-07'}."""
    out: Dict[str, str] = {}
    for entry in re.split(_LIST_SEP_RE, text or ""):
        entry = entry.strip()
        if not entry or "=" not in entry:
            continue
        name, _, md = entry.partition("=")
        name = name.strip().lower()
        md = md.strip()
        if name and re.fullmatch(r"\d{2}-\d{2}", md):
            out[name] = md
    return out


def _tag_to_hashtag(tag: str) -> str:
    clean = re.sub(_NONWORD_RE, "_", tag.strip().lower()).strip("_")
    return f"#{clean}" if clean else ""


VALID_SOURCES = ("danbooru", "yandere", "konachan", "gelbooru", "wallhaven", "pixiv")
_SOURCE_ALIASES = {
    "dan": "danbooru", "danbooru": "danbooru",
    "yan": "yandere", "yandere": "yandere", "yande.re": "yandere",
    "kona": "konachan", "konachan": "konachan",
    "gel": "gelbooru", "gelbooru": "gelbooru",
    "wh": "wallhaven", "wallhaven": "wallhaven", "wallheaven": "wallhaven",
    "pix": "pixiv", "pixiv": "pixiv",
}


def _norm_source(name: str) -> str:
    return _SOURCE_ALIASES.get((name or "").strip().lower(), "")


def _source_fallback_order(sources: List[str]) -> List[str]:
    """Keep Danbooru primary; fallback order is Danbooru, Gelbooru, Pixiv, Konachan, Yande.re (Wallhaven last)."""
    priority = {"danbooru": 0, "gelbooru": 1, "pixiv": 2, "konachan": 3, "yandere": 4, "wallhaven": 5}
    normalized = list(dict.fromkeys(_norm_source(source) for source in sources if _norm_source(source)))
    return sorted(normalized, key=lambda source: priority.get(source, len(priority)))


_CHAIN_SOURCES = ("danbooru", "gelbooru", "pixiv", "konachan", "yandere")


def _source_chain(cfg: "Config", first: List[str]) -> List[str]:
    """The sources to try for one search: the requested/configured ones first, then (SOURCE_FALLBACK=1) the rest of the
    chain Danbooru > Gelbooru > Pixiv > Konachan > Yande.re. Pixiv joins only when a refresh token is set."""
    order = _source_fallback_order(first) or ["danbooru"]
    if not getattr(cfg, "source_fallback", True):
        return order
    for src in _CHAIN_SOURCES:
        if src in order or (src == "pixiv" and not cfg.pixiv_refresh_token):
            continue
        order.append(src)
    return order


def parse_sources_list(raw: str) -> List[str]:
    out: List[str] = []
    for tok in re.split(r"[,;\s]+", raw or ""):
        s = _norm_source(tok)
        if s and s not in out:
            out.append(s)
    return out


_ADMIN_CREDENTIAL_ATTRIBUTES = {
    "danbooru_login": "login",
    "danbooru_api_key": "api_key",
    "danbooru_url": "danbooru",
    "gelbooru_user_id": "gelbooru_user_id",
    "gelbooru_api_key": "gelbooru_api_key",
    "gelbooru_url": "gelbooru_url",
    "konachan_login": "konachan_login",
    "konachan_api_key": "konachan_api_key",
    "konachan_password_hash": "konachan_password_hash",
    "konachan_url": "konachan_url",
    "wallhaven_api_key": "wallhaven_api_key",
    "wallhaven_url": "wallhaven_url",
    "pixiv_refresh_token": "pixiv_refresh_token",
}
_ADMIN_CREDENTIAL_ENV = {
    "danbooru_login": "DANBOORU_LOGIN",
    "danbooru_api_key": "DANBOORU_API_KEY",
    "danbooru_url": "DANBOORU_URL",
    "gelbooru_user_id": "GELBOORU_USER_ID",
    "gelbooru_api_key": "GELBOORU_API_KEY",
    "gelbooru_url": "GELBOORU_URL",
    "konachan_login": "KONACHAN_LOGIN",
    "konachan_api_key": "KONACHAN_API_KEY",
    "konachan_password_hash": "KONACHAN_PASSWORD_HASH",
    "konachan_url": "KONACHAN_URL",
    "wallhaven_api_key": "WALLHAVEN_API_KEY",
    "wallhaven_url": "WALLHAVEN_URL",
    "pixiv_refresh_token": "PIXIV_REFRESH_TOKEN",
}


def _save_admin_credential(cfg: "Config", key: str, value: Optional[str]) -> str:
    """Persist an admin-managed API setting locally; this file is intentionally not backed up."""
    if key not in _ADMIN_CREDENTIAL_ATTRIBUTES:
        raise ValueError("unknown credential key")
    creds = dict(cfg.admin_credentials)
    if value is None:
        creds.pop(key, None)
        env_name = _ADMIN_CREDENTIAL_ENV[key]
        default = {
            "danbooru_url": "https://danbooru.donmai.us",
            "gelbooru_url": "https://gelbooru.com",
            "konachan_url": "https://konachan.com",
            "wallhaven_url": "https://wallhaven.cc",
        }.get(key, "")
        setattr(cfg, _ADMIN_CREDENTIAL_ATTRIBUTES[key], (os.environ.get(env_name) or default).strip())
    else:
        value = value.strip()
        if not value:
            raise ValueError("value cannot be empty; use /credentials clear <key>")
        if key.endswith("_url"):
            parsed = urllib.parse.urlsplit(value)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("source URL must be HTTPS and must not contain credentials")
            value = value.rstrip("/")
        if key == "gelbooru_user_id" and not value.isdigit():
            raise ValueError("Gelbooru user ID must be numeric")
        creds[key] = value
        setattr(cfg, _ADMIN_CREDENTIAL_ATTRIBUTES[key], value)
    cfg.credentials_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cfg.credentials_path.with_name(cfg.credentials_path.name + ".new")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(creds, f, ensure_ascii=False, indent=2)
            f.write("\n")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, cfg.credentials_path)
    finally:
        tmp.unlink(missing_ok=True)
    cfg.admin_credentials = creds
    return "cleared" if value is None else "saved"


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
        self.series_tags = [_norm_tag(t) for t in re.split(_LIST_SEP_RE, e("SERIES_TAGS") or "") if t.strip()]
        self.search_tags = [t.strip() for t in re.split(_LIST_SEP_RE, e("SEARCH_TAGS") or "") if t.strip()]
        raw_preset = (e("BOT_PRESET") or "auto").strip().lower()
        if raw_preset not in ("auto", "genshin", "series", "tags", "all", "characters"):
            raw_preset = "auto"
        if raw_preset == "auto":
            if self.search_tags:
                self.bot_preset = "tags"
            elif self.series_tags:
                self.bot_preset = "series"
            elif self.only_chars or self.base_alias_text.strip():
                self.bot_preset = "characters"
            else:
                self.bot_preset = "all"
        else:
            self.bot_preset = raw_preset
        if self.bot_preset == "genshin" and not self.series_tags:
            self.series_tags = ["genshin_impact"]
        self.discover_max_chars = env_int("DISCOVER_MAX_CHARS", 80, 5, 300)
        self.custom_birthdays = parse_custom_birthdays(e("CUSTOM_BIRTHDAYS") or "")
        def_tags = (e("DEFAULT_HASHTAGS") or "").strip()
        if def_tags.lower() == "none":                    # explicit "none" = no default hashtags (no auto-derive)
            self.default_hashtags = ""
        elif def_tags:
            self.default_hashtags = " ".join(t if t.startswith("#") else "#" + t for t in def_tags.split())
        elif self.series_tags:
            self.default_hashtags = " ".join(h for h in (_tag_to_hashtag(s) for s in self.series_tags) if h)
        else:
            self.default_hashtags = ""
        self.focus_items: List[dict] = []
        self._base_focus = {
            "bot_preset": self.bot_preset,
            "series_tags": list(self.series_tags),
            "search_tags": list(self.search_tags),
            "default_hashtags": self.default_hashtags,
            "items": [],
        }
        self.active_profile = (e("ACTIVE_PROFILE") or "default").strip().lower() or "default"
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
        self.variant_per_day = env_int("VARIANT_PER_DAY", 1, 0, 12)
        self.variant_minute = parse_clock("VARIANT_HOUR", 12 * 60)
        self.variant_max = env_int("VARIANT_MAX", 4, 2, 10)
        self.variant_send = (e("VARIANT_SEND") or "auto").strip().lower()
        if self.variant_send not in ("auto", "photo", "document"):
            self.variant_send = "auto"
        self.variant_sources = parse_sources_list(e("VARIANT_SOURCES") or "")
        bday_default = "1" if (self.bot_preset == "genshin" or self.custom_birthdays) else "0"
        self.birthdays = (e("BIRTHDAYS") or bday_default).strip().lower() not in ("0", "false", "no", "off")
        self.bday_minute = parse_clock("BIRTHDAY_HOUR", 8 * 60)
        self.bday_message = (e("BIRTHDAY_MESSAGE") or "🎂 Happy Birthday, {name}! 🎉").strip()
        self.bday_count = env_int("BIRTHDAY_IMAGES", 5, 1, 10)
        hoyo_default = "1" if self.bot_preset == "genshin" else "0"
        self.hoyolab_official = (e("HOYOLAB_OFFICIAL") or hoyo_default).strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_birthdays = (e("HOYOLAB_BIRTHDAYS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_calendars = (e("HOYOLAB_CALENDARS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_specials = (e("HOYOLAB_SPECIALS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_wallpapers = (e("HOYOLAB_WALLPAPERS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.hoyolab_uid = (e("HOYOLAB_UID") or "1015537").strip()
        self.hoyolab_interval = env_int("HOYOLAB_INTERVAL_MINUTES", 60, 5, 24 * 60)
        self.index_posts = (e("INDEX_POSTS") or "0").strip().lower() in ("1", "true", "yes", "on")
        self.index_ids = [int(x) for x in re.findall(r"\d+", e("INDEX_MESSAGE_IDS") or "")]
        self.index_pin = (e("INDEX_PIN") or "0").strip().lower() in ("1", "true", "yes", "on")
        self.mascots = [_norm_tag(t.strip().lstrip("#")) for t in re.split(_LIST_SEP_RE, e("MASCOT_TAGS") or "")
                        if t.strip().lstrip("#")]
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
        self.data_dir = Path(e("DATA_DIR") or Path(__file__).resolve().parent / "data")
        self.login = (e("DANBOORU_LOGIN") or "").strip()
        self.api_key = (e("DANBOORU_API_KEY") or "").strip()
        self.danbooru = (e("DANBOORU_URL") or "https://danbooru.donmai.us").rstrip("/")
        self.yandere_url = (e("YANDERE_URL") or "https://yande.re").rstrip("/")
        self.konachan_url = (e("KONACHAN_URL") or "https://konachan.com").rstrip("/")
        self.konachan_login = (e("KONACHAN_LOGIN") or "").strip()
        self.konachan_api_key = (e("KONACHAN_API_KEY") or "").strip()
        self.konachan_password_hash = (e("KONACHAN_PASSWORD_HASH") or "").strip()
        self.gelbooru_url = (e("GELBOORU_URL") or "https://gelbooru.com").rstrip("/")
        self.wallhaven_url = (e("WALLHAVEN_URL") or "https://wallhaven.cc").rstrip("/")
        self.gelbooru_user_id = (e("GELBOORU_USER_ID") or "").strip()
        self.gelbooru_api_key = (e("GELBOORU_API_KEY") or "").strip()
        self.wallhaven_api_key = (e("WALLHAVEN_API_KEY") or "").strip()
        self.pixiv_refresh_token = (e("PIXIV_REFRESH_TOKEN") or "").strip()
        self.pixiv_min_bookmarks = env_int("PIXIV_MIN_BOOKMARKS", 200, 0, 10 ** 7)
        self.pixiv_allow_ai = (e("PIXIV_ALLOW_AI") or "0").strip().lower() in ("1", "true", "yes", "on")
        self.source_fallback = (e("SOURCE_FALLBACK") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.pixiv_albums = (e("PIXIV_ALBUMS") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.smart_learning = (e("SMART_LEARNING") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.smart_quality = (e("SMART_QUALITY") or "1").strip().lower() not in ("0", "false", "no", "off")
        self.smart_timing = (e("SMART_TIMING") or "0").strip().lower() in ("1", "true", "yes", "on")
        self.auto_approve_joins = (e("AUTO_APPROVE_JOINS") or "0").strip().lower() in ("1", "true", "yes", "on")
        self.pixiv_album_max = env_int("PIXIV_ALBUM_MAX", 4, 2, 10)
        self.pixiv_tag_map = parse_pixiv_tag_map(e("PIXIV_TAG_MAP") or "")
        self.sources = parse_sources_list(e("SOURCES") or "danbooru") or ["danbooru"]
        self.wp_sources = parse_sources_list(e("WALLPAPER_SOURCES") or "")
        self.credentials_path = self.data_dir / "admin_credentials.json"
        self.admin_credentials = {}
        try:
            loaded_credentials = json.loads(self.credentials_path.read_text(encoding="utf-8"))
            if isinstance(loaded_credentials, dict):
                self.admin_credentials = {str(k): str(v) for k, v in loaded_credentials.items() if isinstance(v, str)}
        except (OSError, ValueError):
            pass
        for credential_key, attribute in _ADMIN_CREDENTIAL_ATTRIBUTES.items():
            if credential_key in self.admin_credentials:
                setattr(self, attribute, self.admin_credentials[credential_key])
        self.tg_api = (e("TELEGRAM_API") or "https://api.telegram.org").rstrip("/")
        self.port = env_int("PORT", 0, 0, 65535)
        self.admin_ids = {int(x) for x in re.findall(r"\d+", e("ADMIN_USER_ID") or "")}
        self.backup_gist_id = (e("BACKUP_GIST_ID") or "").strip().rstrip("/").rsplit("/", 1)[-1]
        self.github_token = (e("GITHUB_TOKEN") or "").strip()
        self.backup_gist_file = (e("BACKUP_GIST_FILE") or "bot_backup.json").strip() or "bot_backup.json"
        self.backup_hours = env_float("BACKUP_INTERVAL_HOURS", 12.0)
        self.backup_chat_id = (e("BACKUP_CHAT_ID") or "").strip()
        self.sauce_lookup_enabled = _env_on("SAUCE_LOOKUP_ENABLED")
        self.max_attempts = self.count * 10  # character tries per batch before giving up
        self._base_env = {
            "chat_id": self.chat_id,
            "count": self.count,
            "interval": self.interval,
            "schedule_slots": copy.deepcopy(self.schedule_slots),
            "quiet_hours": self.quiet_hours,
            "daily_limit": self.daily_limit,
            "missed_slot_policy": self.missed_slot_policy,
            "send_as": self.send_as,
            "ratings": list(self.ratings),
            "min_score": self.min_score,
            "min_posts": self.min_posts,
            "require": set(self.require),
            "exclude": set(self.exclude),
            "gender": self.gender,
            "female_chance": self.female_chance,
            "gender_max_streak": self.gender_max_streak,
            "hashtags": self.hashtags,
            "min_aspect": self.min_aspect,
            "max_aspect": self.max_aspect,
            "base_alias_text": self.base_alias_text,
            "only_chars": list(self.only_chars),
            "bot_preset": self.bot_preset,
            "series_tags": list(self.series_tags),
            "search_tags": list(self.search_tags),
            "focus_items": [],
            "discover_max_chars": self.discover_max_chars,
            "custom_birthdays": copy.deepcopy(self.custom_birthdays),
            "default_hashtags": self.default_hashtags,
            "active_profile": self.active_profile,
            "approval_mode": self.approval_mode,
            "score_power": self.score_power,
            "artist_credit": self.artist_credit,
            "wp_per_day": self.wp_per_day,
            "wp_minute": self.wp_minute,
            "wp_type": self.wp_type,
            "wp_count": self.wp_count,
            "wp_send": self.wp_send,
            "wp_max_bytes": self.wp_max_bytes,
            "wp_min_px": self.wp_min_px,
            "variant_per_day": self.variant_per_day,
            "variant_minute": self.variant_minute,
            "variant_max": self.variant_max,
            "variant_send": self.variant_send,
            "variant_sources": list(self.variant_sources),
            "birthdays": self.birthdays,
            "bday_minute": self.bday_minute,
            "bday_message": self.bday_message,
            "bday_count": self.bday_count,
            "hoyolab_official": self.hoyolab_official,
            "hoyolab_birthdays": self.hoyolab_birthdays,
            "hoyolab_calendars": self.hoyolab_calendars,
            "hoyolab_specials": self.hoyolab_specials,
            "hoyolab_wallpapers": self.hoyolab_wallpapers,
            "source_fallback": self.source_fallback,
            "pixiv_min_bookmarks": self.pixiv_min_bookmarks,
            "pixiv_allow_ai": self.pixiv_allow_ai,
            "pixiv_albums": self.pixiv_albums,
            "smart_learning": self.smart_learning,
            "smart_quality": self.smart_quality,
            "smart_timing": self.smart_timing,
            "auto_approve_joins": self.auto_approve_joins,
            "pixiv_album_max": self.pixiv_album_max,
            "pixiv_tag_map": copy.deepcopy(self.pixiv_tag_map),
            "hoyolab_uid": self.hoyolab_uid,
            "hoyolab_interval": self.hoyolab_interval,
            "index_posts": self.index_posts,
            "index_ids": list(self.index_ids),
            "index_pin": self.index_pin,
            "strict_char": self.strict_char,
            "mascots": list(self.mascots),
            "gender_overrides": dict(self.gender_overrides),
            "favorites": dict(self.favorites),
            "fav_chance": self.fav_chance,
            "fav_min": self.fav_min,
            "fav_max": self.fav_max,
            "max_history": self.max_history,
            "max_bytes": self.max_bytes,
            "backup_gist_id": self.backup_gist_id,
            "backup_gist_file": self.backup_gist_file,
            "backup_hours": self.backup_hours,
            "backup_chat_id": self.backup_chat_id,
            "sources": list(self.sources),
            "wp_sources": list(self.wp_sources),
        }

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


def _source_download_headers(cfg: Config, url: str) -> Dict[str, str]:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if "yande.re" in host:
        return {"User-Agent": UA, "Accept": _ACCEPT_IMAGE, "Referer": cfg.yandere_url + "/"}
    if "konachan" in host:
        return {"User-Agent": UA, "Accept": _ACCEPT_IMAGE, "Referer": cfg.konachan_url + "/"}
    if "gelbooru" in host:
        return {"User-Agent": UA, "Accept": _ACCEPT_IMAGE, "Referer": cfg.gelbooru_url + "/"}
    if "wallhaven" in host:
        return {"User-Agent": UA, "Accept": _ACCEPT_IMAGE, "Referer": cfg.wallhaven_url + "/"}
    if "pximg.net" in host:
        return {"User-Agent": UA, "Accept": _ACCEPT_IMAGE, "Referer": "https://www.pixiv.net/"}
    return _danbooru_headers(cfg, _ACCEPT_IMAGE)


def _danbooru_headers(cfg: Config, accept: str = _ACCEPT_JSON) -> Dict[str, str]:
    h = {"User-Agent": UA, "Accept": accept, "Referer": cfg.danbooru + "/"}
    if cfg.login and cfg.api_key:
        h["Authorization"] = "Basic " + base64.b64encode(f"{cfg.login}:{cfg.api_key}".encode()).decode()
    return h


class DanbooruHTTPError(RuntimeError):
    def __init__(self, path: str, code: int, reason: str, body_msg: str = "") -> None:
        detail = f"HTTP Error {code}: {reason}" + (f" ({body_msg})" if body_msg else "")
        super().__init__(f"Danbooru request failed ({path}): {detail}")
        self.path = path
        self.code = code
        self.body_msg = body_msg


def dan_get_json(cfg: Config, path: str, params: Dict[str, str], retries: int = 3):
    url = f"{cfg.danbooru}/{path}?{urllib.parse.urlencode(params)}"
    last: Optional[Exception] = None
    http_err: Optional[Tuple[int, str, str]] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=_danbooru_headers(cfg))
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last = exc
            body_msg = ""
            try:
                raw_err = exc.read(1024).decode("utf-8", errors="replace").strip()
                if raw_err.startswith("{"):
                    j = json.loads(raw_err)
                    body_msg = str(j.get("message") or j.get("error") or "").strip()[:200]
                elif raw_err:
                    body_msg = raw_err[:200]
            except Exception:
                pass
            http_err = (exc.code, str(exc.reason or ""), body_msg)
            if exc.code not in (429, 500, 502, 503, 504):
                break
            wait = int(exc.headers.get("Retry-After", "0") or 0) or 3 * (attempt + 1)
            time.sleep(min(wait, 30))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last = exc
            http_err = None
            time.sleep(2 * (attempt + 1))
    if http_err is not None:
        raise DanbooruHTTPError(path, http_err[0], http_err[1], http_err[2])
    raise RuntimeError(f"Danbooru request failed ({path}): {last}")


def download_file(cfg: Config, url: str, dest: Path, max_bytes: int, retries: int = 2) -> None:
    """Stream `url` to `dest`; verifies size cap, completeness and image magic bytes."""
    last: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            dl_headers = _source_download_headers(cfg, url)
            req = urllib.request.Request(url, headers=dl_headers)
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
            if method in ("sendPhoto", "sendDocument", "sendMediaGroup", "sendVideo"):
                try:
                    _smart_after_send(cfg, fields, resp.get("result"))
                except Exception as exc:                                 # learning must never break posting
                    log(f"[WARN] smart tracking skipped: {exc}")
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

    def remove(self, post_id: int) -> bool:
        with self._lock:
            if post_id not in self.ids:
                return False
            self.ids.discard(post_id)
            self._id_order = deque(i for i in self._id_order if i != post_id)
            self._save()
            return True

    def _save(self) -> None:
        _atomic_write_json(self.path, {"ids": list(self._id_order), "md5": list(self._md5_order)})


# --------------------------------------------------------------------------------------
# Smart layer: quality scoring, learning from channel reactions, best-hour timing
# --------------------------------------------------------------------------------------
# Telegram bots cannot read view counts, but a bot that is an admin of the channel receives
# `message_reaction_count` updates. Each post is stored with its features (artist, characters, series, tags, hour);
# reactions are turned into points, and features whose posts beat the channel average get a higher pick weight.

_REACTION_POINTS = {
    "❤": 2.0, "🔥": 2.0, "😍": 2.0, "🤩": 2.0, "💯": 2.0, "🥰": 1.5, "😘": 1.5, "💋": 1.5, "❤‍🔥": 2.5,
    "👍": 1.0, "😁": 1.0, "🎉": 1.0, "👏": 1.0, "😎": 1.0, "🤯": 1.0,
    "👎": -2.0, "💩": -2.0, "🤮": -2.0, "🤡": -1.0, "🥱": -0.5,
}
_SMART_MIN_POSTS = 12          # posts with reaction data needed before anything is learned
_SMART_SETTLE_SECS = 2 * 3600  # a post's reactions are only counted once it is this old
_SMART_MIN_FEEDBACK = 8        # approve/reject choices needed before they teach anything
_SMART_SHRINK = 4.0            # pulls small samples toward "average"
_SMART_REJECT_TAGS = {"watermark", "web_address", "jpeg_artifacts", "lowres"}
_SMART_SOFT_BAD_TAGS = {"comic", "4koma", "sketch", "monochrome", "greyscale", "speech_bubble", "text_focus",
                        "translation_request", "partially_colored"}


def reaction_points(reactions: Any) -> float:
    pts = 0.0
    for r in reactions if isinstance(reactions, list) else []:
        if not isinstance(r, dict):
            continue
        n = int(r.get("total_count") or r.get("count") or 0)
        t = r.get("type") or {}
        emoji = str(t.get("emoji") or "").replace("️", "") if t.get("type") == "emoji" else ""
        pts += n * _REACTION_POINTS.get(emoji, 1.0)         # unknown / custom emoji: still engagement
    return pts


def smart_quality_multiplier(post: dict) -> float:
    """Pick-weight multiplier from metadata alone (no image decoding needed)."""
    tags = set(str(post.get("tag_string") or "").lower().split())
    m = 1.0
    if tags & _SMART_SOFT_BAD_TAGS:
        m *= 0.35                                            # comics, sketches, text-heavy: rarely wallpaper-grade
    if "absurdres" in tags:
        m *= 1.2
    if "official_art" in tags:
        m *= 1.15
    favs = int(post.get("fav_count") or 0)
    if favs > 0:
        m *= 1.0 + min(0.6, favs / 150.0)
    up, down = int(post.get("up_score") or 0), int(post.get("down_score") or 0)
    if down <= -3 and -down > up * 0.35:
        m *= 0.5                                             # controversial: many downvotes next to the upvotes
    return m


def smart_features(items: List[Any]) -> dict:
    return smart_post_features([it.post for it in items])


def smart_post_features(posts: List[dict]) -> dict:
    artists: List[str] = []
    chars: List[str] = []
    series: List[str] = []
    tags: List[str] = []
    for p in posts:
        a = [x.lower() for x in str(p.get("tag_string_artist") or "").split()]
        c = [x.lower() for x in str(p.get("tag_string_character") or "").split()]
        sr = [x.lower() for x in str(p.get("tag_string_copyright") or "").split() if x.lower() != "original"]
        known = set(a) | set(c) | set(sr)
        artists += a[:3]
        chars += c[:4]
        series += sr[:3]
        tags += [t for t in str(p.get("tag_string") or "").lower().split() if t not in known][:40]
    uniq = lambda xs, n: list(dict.fromkeys(xs))[:n]           # noqa: E731
    return {
        "artists": uniq(artists, 6), "chars": uniq(chars, 8), "series": uniq(series, 6), "tags": uniq(tags, 40),
        "hour": time.localtime().tm_hour,
        "source": str(posts[0].get("_source") or "danbooru") if posts else "",
    }


class SmartStore:
    """data/smart.json: the last posts with their features and reaction points, plus the model learned from them."""
    MAX_POSTS = 400
    MAX_FB = 600

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.RLock()
        self.posts: List[dict] = []
        self.fb: List[dict] = []                              # admin approve/reject choices (approval mode)
        self._model: Optional[dict] = None
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self.posts = [p for p in data.get("posts", []) if isinstance(p, dict)][-self.MAX_POSTS:]
                self.fb = [p for p in data.get("fb", []) if isinstance(p, dict)][-self.MAX_FB:]
            except Exception as exc:
                log(f"[WARN] smart.json unreadable ({exc}); starting with no learned data")

    def _save(self) -> None:
        try:
            _atomic_write_json(self.path, {"version": 2, "posts": self.posts, "fb": self.fb})
        except Exception as exc:
            log(f"[WARN] could not save smart.json: {exc}")

    def record(self, mids: List[int], feats: dict) -> None:
        if not mids:
            return
        with self._lock:
            self.posts.append({"mids": [int(m) for m in mids], "ts": time.time(), "m": {}, **feats})
            del self.posts[:-self.MAX_POSTS]
            self._model = None
            self._save()

    def record_feedback(self, post: dict, approved: bool) -> None:
        """Your approve / reject choice in approval mode: a direct signal, counted at once."""
        with self._lock:
            f = smart_post_features([post])
            self.fb.append({"ts": time.time(), "ok": bool(approved), "artists": f["artists"], "chars": f["chars"],
                            "series": f["series"], "tags": f["tags"]})
            del self.fb[:-self.MAX_FB]
            self._model = None
            self._save()

    def update_reactions(self, mid: int, pts: float) -> bool:
        with self._lock:
            for p in reversed(self.posts):
                if mid in p["mids"]:
                    p["m"][str(mid)] = pts
                    self._model = None
                    self._save()
                    return True
        return False

    def reset(self) -> None:
        with self._lock:
            self.posts = []
            self.fb = []
            self._model = None
            self._save()

    @staticmethod
    def _post_points(p: dict) -> float:
        return max([float(v) for v in (p.get("m") or {}).values()] or [0.0])

    def model(self) -> dict:
        """{'active', 'r_active', 'fb_active', 'base', 'n', 'stats': {(kind, value): [sum_ratio, n]}}."""
        with self._lock:
            if self._model is not None:
                return self._model
            now = time.time()
            with_data = sum(1 for p in self.posts if p.get("m"))
            elig = [p for p in self.posts if now - float(p.get("ts") or 0) >= _SMART_SETTLE_SECS]
            pts = [self._post_points(p) for p in elig]
            base = (sum(pts) / len(pts)) if pts else 0.0
            r_active = with_data >= 5 and len(elig) >= _SMART_MIN_POSTS and base > 0
            fb_active = len(self.fb) >= _SMART_MIN_FEEDBACK
            stats: Dict[Tuple[str, str], List[float]] = {}

            def add(keys: List[Tuple[str, str]], ratio: float) -> None:
                for k in keys:
                    st = stats.setdefault(k, [0.0, 0])
                    st[0] += ratio
                    st[1] += 1
            if r_active:
                for p, v in zip(elig, pts):
                    ratio = max(0.0, min(4.0, (v + 0.5) / (base + 0.5)))
                    add([("artist", a) for a in p.get("artists", [])] + [("char", c) for c in p.get("chars", [])]
                        + [("series", x) for x in p.get("series", [])] + [("tag", t) for t in p.get("tags", [])]
                        + [("hour", str(p.get("hour")))], ratio)
            if fb_active:
                for f in self.fb:                              # approvals count 1.8x average, rejections 0.25x (no hour: not audience timing)
                    add([("artist", a) for a in f.get("artists", [])] + [("char", c) for c in f.get("chars", [])]
                        + [("series", x) for x in f.get("series", [])] + [("tag", t) for t in f.get("tags", [])],
                        1.8 if f.get("ok") else 0.25)
            self._model = {"active": r_active or fb_active, "r_active": r_active, "fb_active": fb_active, "base": base,
                           "n": len(elig), "with_data": with_data, "fb_n": len(self.fb), "stats": stats}
            return self._model

    def mult(self, kind: str, value: str) -> float:
        m = self.model()
        st = m["stats"].get((kind, str(value).lower()))
        if not m["active"] or not st:
            return 1.0
        need = {"tag": 4, "hour": 3}.get(kind, 2)
        if st[1] < need:
            return 1.0
        k = 2.0 if kind == "hour" else _SMART_SHRINK
        return max(0.5, min(2.0, (st[0] + k) / (st[1] + k)))

    def boost_for_post(self, post: dict) -> float:
        m = self.model()
        if not m["active"]:
            return 1.0
        def avg(kind: str, values: List[str]) -> float:
            xs = [self.mult(kind, v) for v in values]
            return sum(xs) / len(xs) if xs else 1.0
        artists = [x.lower() for x in str(post.get("tag_string_artist") or "").split()]
        chars = [x.lower() for x in str(post.get("tag_string_character") or "").split()]
        series = [x.lower() for x in str(post.get("tag_string_copyright") or "").split() if x.lower() != "original"]
        b = avg("artist", artists) * avg("char", chars) * (avg("series", series) ** 0.5)
        # tags that nearly every post has say nothing; skip them
        common = 0.6 * max(1, m["n"])
        tag_ms = [self.mult("tag", t) for t in str(post.get("tag_string") or "").lower().split()
                  if (m["stats"].get(("tag", t)) or [0, 0])[1] <= common]
        tag_ms = [x for x in tag_ms if x != 1.0]
        if tag_ms:
            b *= math.exp(sum(math.log(x) for x in tag_ms) / len(tag_ms))
        return max(0.4, min(2.5, b))

    def item_boost(self, kind: str, value: str) -> float:
        """Weight multiplier for a focus-mix entry (series or character)."""
        if kind == "series":
            return self.mult("series", _norm_tag(value))
        if kind in ("character", "char"):
            return self.mult("char", _norm_tag(value))
        return 1.0

    def hour_mult(self, hour: int) -> float:
        return self.mult("hour", str(hour))

    def hours_ranked(self) -> List[Tuple[int, float, int]]:
        m = self.model()
        out = []
        for h in range(24):
            st = m["stats"].get(("hour", str(h)))
            if st and st[1] >= 3:
                out.append((h, self.mult("hour", str(h)), int(st[1])))
        return sorted(out, key=lambda x: -x[1])

    def summary_lines(self) -> List[str]:
        m = self.model()
        lines = [f"Reactions: <b>{len(self.posts)}</b> recent posts tracked · <b>{m['with_data']}</b> have reaction data · "
                 f"<b>{m['n']}</b> old enough to learn from",
                 f"Approvals: <b>{m['fb_n']}</b> approve/reject choices recorded"]
        if not m["r_active"]:
            if m["with_data"] < 5:
                lines.append("⏳ <i>No reaction data yet: the bot must be an <b>admin of the channel</b> and ADMIN_USER_ID must be set "
                             "(reactions arrive as message_reaction_count updates).</i>")
            else:
                lines.append(f"⏳ <i>Reaction learning starts at {_SMART_MIN_POSTS} settled posts with reactions.</i>")
        else:
            lines.append(f"Average: <b>{m['base']:.1f}</b> reaction points per post")
        if not m["fb_active"]:
            lines.append(f"⏳ <i>Approval learning starts after {_SMART_MIN_FEEDBACK} choices (turn on approval_mode and approve/reject previews).</i>")
        if not m["active"]:
            return lines

        def top(kind: str, label: str) -> None:
            rows = [(v, self.mult(kind, v), st[1]) for (k, v), st in m["stats"].items() if k == kind and st[1] >= 3]
            rows = [r for r in rows if r[1] != 1.0]
            rows.sort(key=lambda r: -r[1])
            if rows:
                best = ", ".join(f"{html.escape(pretty_name(v))} ×{mu:.2f}" for v, mu, _n in rows[:4] if mu > 1.0)
                worst = ", ".join(f"{html.escape(pretty_name(v))} ×{mu:.2f}" for v, mu, _n in rows[::-1][:3] if mu < 1.0)
                if best:
                    lines.append(f"👍 {label}: {best}")
                if worst:
                    lines.append(f"👎 {label}: {worst}")
        top("artist", "Artists"); top("char", "Characters"); top("series", "Series"); top("tag", "Tags")
        hrs = self.hours_ranked()
        if hrs:
            lines.append("🕒 Best hours: " + ", ".join(f"{h:02d}:00 ×{mu:.2f}" for h, mu, _n in hrs[:3]))
            if len(hrs) > 3:
                lines.append("🕒 Weakest hours: " + ", ".join(f"{h:02d}:00 ×{mu:.2f}" for h, mu, _n in hrs[::-1][:3]))
        return lines


SMART: Optional[SmartStore] = None
_SMART_CTX = threading.local()


def _smart_after_send(cfg: "Config", fields: Dict[str, str], result: Any) -> None:
    """Called after every successful media send: remember which post the new message(s) belong to."""
    ctx = getattr(_SMART_CTX, "items", None)
    _SMART_CTX.items = None
    if not ctx or SMART is None or not cfg.smart_learning or time.time() - ctx[0] > 300:
        return
    if str(fields.get("chat_id")) != str(cfg.chat_id):
        return
    msgs = result if isinstance(result, list) else [result]
    mids = [int(m["message_id"]) for m in msgs if isinstance(m, dict) and m.get("message_id")]
    if mids:
        SMART.record(mids, smart_features(ctx[1]))


def _smart_on_reaction_count(cfg: "Config", rc: dict) -> None:
    chat = rc.get("chat") or {}
    target = str(cfg.chat_id).lower()
    if str(chat.get("id")) != str(cfg.chat_id) and ("@" + str(chat.get("username") or "")).lower() != target:
        return
    if SMART is not None:
        SMART.update_reactions(int(rc.get("message_id") or 0), reaction_points(rc.get("reactions")))


# --------------------------------------------------------------------------------------
# Join requests (channels that approve new members)
# --------------------------------------------------------------------------------------
# The Bot API only delivers NEW requests, and only to a bot that is an admin with the "invite users" right.
# It cannot list requests that were already waiting; the channel forwarder's user session can (/fwd joins).

JOIN_STATS: Dict[str, float] = {"approved": 0, "declined": 0, "seen": 0, "errors": 0, "last": 0.0}


def _handle_join_request(cfg: "Config", jr: dict) -> None:
    chat = jr.get("chat") or {}
    target = str(cfg.chat_id).lower()
    if str(chat.get("id")) != str(cfg.chat_id) and ("@" + str(chat.get("username") or "")).lower() != target:
        return
    JOIN_STATS["seen"] += 1
    if not cfg.auto_approve_joins:
        return                                               # leave it pending for you to decide
    user = jr.get("from") or {}
    uid = user.get("id")
    if not uid:
        return
    method = "declineChatJoinRequest" if user.get("is_bot") else "approveChatJoinRequest"
    try:
        tg_call(cfg, method, {"chat_id": str(chat.get("id") or cfg.chat_id), "user_id": str(uid)})
        JOIN_STATS["declined" if user.get("is_bot") else "approved"] += 1
        JOIN_STATS["last"] = time.time()
        time.sleep(0.5)                                      # stay far below Telegram's flood limits
    except TelegramError as exc:
        JOIN_STATS["errors"] += 1
        log(f"[WARN] join request from {uid}: {exc.desc}")


def smart_post_multiplier(cfg: "Config", post: dict) -> float:
    m = 1.0
    if cfg.smart_quality:
        m *= smart_quality_multiplier(post)
    if cfg.smart_learning and SMART is not None:
        m *= SMART.boost_for_post(post)
    return m


def smart_item_boost(cfg: "Config", item: dict) -> float:
    if cfg.smart_learning and SMART is not None:
        return SMART.item_boost(str(item.get("kind") or ""), str(item.get("value") or "").split()[0] if item.get("value") else "")
    return 1.0


def _smart_skip_now(cfg: "Config", state: "State") -> bool:
    """smart_timing: skip an interval batch in an hour that has performed clearly worse (never 3 in a row)."""
    if not (cfg.smart_timing and cfg.smart_learning and SMART is not None):
        return False
    skips = int(state.get("smart_skips", 0) or 0)
    mult = SMART.hour_mult(time.localtime().tm_hour)
    if mult < 0.6 and skips < 2:
        state.set("smart_skips", skips + 1)
        log(f"[INFO] smart timing: this hour performs poorly (×{mult:.2f}); skipping this batch")
        return True
    state.set("smart_skips", 0)
    return False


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
        slim_post = slim_post_dict(post, source)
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
        post.setdefault("_source", str(item.get("source") or "danbooru"))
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
        post.setdefault("_source", str(item.get("source") or "danbooru"))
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
            }, [(kind, f"{post_file_stem(picked.post)}.{picked.ext}", picked.path)])
            self.hist.add(picked.pid, picked.md5)
            self.queue.mark_stage(item["id"], "document", True)
            self.queue.complete(item["id"])
            return {"ok": True, "retryable": False, "stages": ["document"], "error": ""}
        except TelegramError as exc:
            if exc.ambiguous:
                log(f"[WARN] post {shown_post_id(picked.post)} write outcome ambiguous ({exc.desc}); marking uncertain_delivery to prevent duplicate")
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
                files.append((f"f{i}", f"{post_file_stem(it.post)}.{it.ext}", it.path))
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


_QUERY_META_RE = re.compile(
    r"^[-~]?(rating|order|score|id|user|date|age|filetype|ratio|width|height|md5|pool|fav|status|limit|source|parent|child):", re.I)


def normalize_tag_group(raw: str) -> str:
    """'#tan #Swimsuit' / 'tan+#swimsuit' -> 'tan swimsuit': one group whose tags must ALL be on a post.
    ('+' only separates before a '#', because 6+girls is a real tag.)"""
    toks: List[str] = []
    for t in re.split(r"\s+|\+(?=#)", raw or ""):
        t = t.strip().lstrip("#")
        if t:
            toks.append(_norm_tag(t))
    return " ".join(toks)


def tag_group_key(raw: str) -> Tuple[str, ...]:
    return tuple(sorted(normalize_tag_group(raw).split()))


def split_group_query(query: str) -> Tuple[str, List[str]]:
    """Danbooru (free accounts) accepts two tags per search. For a bigger group search the first two and
    return the rest to be checked locally, so put the rarest tags first."""
    toks = (query or "").split()
    if "," in (query or "") or len(toks) <= 2:
        return query, []
    return " ".join(toks[:2]), toks[2:]


def filter_extra_tags(posts: List[dict], extra: List[str]) -> List[dict]:
    need = {t.lower() for t in extra if not t.startswith(("-", "~")) and not _QUERY_META_RE.match(t)}
    ban = {t[1:].lower() for t in extra if t.startswith("-") and not _QUERY_META_RE.match(t)}
    if not need and not ban:
        return posts
    out = []
    for p in posts:
        have = set(str(p.get("tag_string") or "").lower().split())
        if need <= have and not (ban & have):
            out.append(p)
    return out


def default_tag(name: str, series_tags: Optional[List[str]] = None) -> str:
    low = name.strip().lower()
    if "(" in low or "_" in low:                 # already a Danbooru tag
        return _norm_tag(low)
    if series_tags and len(series_tags) == 1:
        return f"{low.replace(' ', '_')}_({series_tags[0]})"
    return low.replace(" ", "_")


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


def discover_series_characters(cfg: Config) -> Dict[str, List[str]]:
    """Auto-discover popular character tags for cfg.series_tags via Danbooru posts sampling."""
    if not cfg.series_tags:
        return {}
    counts: Dict[str, int] = {}
    allowed = set(cfg.series_tags) | {"original"}
    skipped_cross = 0
    for series in cfg.series_tags:
        try:
            for page in (1, 2, 3):
                rows = dan_get_json(cfg, _EP_POSTS, {
                    "tags": f"{series} order:favcount",
                    "limit": "100",
                    "page": str(page),
                    "only": "tag_string_character,tag_string_copyright",
                })
                for r in rows if isinstance(rows, list) else []:
                    if not isinstance(r, dict):
                        continue
                    copyrights = {c.lower() for c in str(r.get("tag_string_copyright") or "").split()}
                    if not copyrights & set(cfg.series_tags) or not copyrights <= allowed:
                        skipped_cross += 1             # crossover / collage: its characters are not this series'
                        continue
                    for ct in str(r.get("tag_string_character") or "").split():
                        ct = ct.strip().lower()
                        if ct:
                            counts[ct] = counts.get(ct, 0) + 1
                time.sleep(0.6)
        except Exception as exc:
            log(f"[WARN] series character discovery failed for '{series}': {exc}")
    if skipped_cross:
        log(f"[INFO] series discovery ignored {skipped_cross} crossover post(s) with other franchises")
    filtered = {t: n for t, n in counts.items() if n >= 2}        # one-off appearances are usually noise
    if filtered:
        counts = filtered
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:cfg.discover_max_chars]
    groups: Dict[str, List[str]] = {}
    for tag, _ in ranked:
        lbl = pretty_name(tag)
        bucket = groups.setdefault(lbl, [])
        if tag not in bucket:
            bucket.append(tag)
    return groups


def build_groups(cfg: Config) -> Dict[str, List[str]]:
    """{character label: [danbooru tags]} adapted to BOT_PRESET (genshin | series | characters | tags | all)."""
    user = parse_aliases(cfg.alias_text)
    if cfg.bot_preset == "genshin":
        known = {n.lower() for n in GENSHIN_NAMES}
        alias = {k: list(v) for k, v in BUILTIN_ALIASES.items()}
        for name, extra in user.items():
            base = alias.get(name) or ([default_tag(name, ["genshin_impact"])] if (name in known or not extra) else [])
            alias[name] = list(dict.fromkeys(base + extra))
        names = cfg.only_chars or (GENSHIN_NAMES + [k for k in user if k not in known])
        groups: Dict[str, List[str]] = {}
        owner: Dict[str, str] = {}
        for n in names:
            tags = alias.get(n.strip().lower()) or [default_tag(n, ["genshin_impact"])]
            label = next((owner[t] for t in tags if t in owner), None) or pretty_name(n)
            bucket = groups.setdefault(label, [])
            for t in tags:
                if t not in bucket:
                    bucket.append(t)
                owner.setdefault(t, label)
        return groups

    groups = {}
    owner = {}
    if cfg.only_chars or user:
        names = cfg.only_chars or list(user.keys())
        for n in names:
            key = n.strip().lower()
            tags = user.get(key) or [default_tag(n, cfg.series_tags)]
            label = next((owner[t] for t in tags if t in owner), None) or pretty_name(n)
            bucket = groups.setdefault(label, [])
            for t in tags:
                if t not in bucket:
                    bucket.append(t)
                owner.setdefault(t, label)
        return groups
    # Mixed focus can contain series, free tags, and explicitly selected
    # characters. Include the series roster and preserve the explicit chars.
    if cfg.bot_preset in ("series", "mixed"):
        if cfg.series_tags:
            groups = discover_series_characters(cfg)
        for item in cfg.focus_items:
            if item.get("kind") == "char":
                char_tag = _norm_tag(str(item.get("value") or ""))
                if char_tag:
                    label = pretty_name(char_tag)
                    bucket = groups.setdefault(label, [])
                    if char_tag not in bucket:
                        bucket.append(char_tag)
        return groups
    return {}


def _count_posts(cfg: Config, tags: str) -> int:
    data = dan_get_json(cfg, "counts/posts.json", {"tags": tags})
    c = data.get("counts", data) if isinstance(data, dict) else data
    return int(c.get("posts", 0)) if isinstance(c, dict) else int(c or 0)


def _probe_other_sources(cfg: Config, tag: str) -> Optional[Tuple[int, int, int]]:
    """(posts, girls, boys) from a sample of 40 posts on the first non-Danbooru source that has the tag.
    Used when Danbooru can't count or search a tag (paywalled/restricted). None if no other source answers."""
    for src in _source_fallback_order(list(cfg.sources)):
        if src in _NO_TAG_COUNT_SOURCES:
            continue
        try:
            rows = fetch_source_posts(cfg, src, tag)
        except Exception as exc:
            log(f"[WARN] probe of '{tag}' on {src} failed: {exc}")
            continue
        if not rows:
            continue
        girls = sum(1 for r in rows if "1girl" in str(r.get("tag_string") or "").split())
        boys = sum(1 for r in rows if "1boy" in str(r.get("tag_string") or "").split())
        return len(rows), girls, boys
    return None


def _fallback_groups() -> Dict[str, dict]:
    return {pretty_name(t): {"tags": [t], "gender": "unknown"} for t in FALLBACK_TAGS}


def parse_gender_overrides(text: str) -> Dict[str, str]:
    """'kachina=female, xiao=male' -> {'kachina': 'female', 'xiao': 'male'} (other values ignored)."""
    out: Dict[str, str] = {}
    for entry in re.split(_LIST_SEP_RE, text or ""):
        name, _, val = entry.partition("=")
        name, val = name.strip().lower(), val.strip().lower()
        if name and val in ("male", "female"):
            out[name] = val
    return out


_GENDER_OVR_WARNED: Set[Tuple[str, int]] = set()


def apply_gender_overrides(cfg: Config, chars: Dict[str, dict]) -> Dict[str, dict]:
    """Copy of chars with GENDER_OVERRIDES and MASCOT_TAGS applied (on-disk cache untouched)."""
    if not chars:
        return chars
    if not cfg.gender_overrides and not cfg.mascots:
        return chars
    out = {l: dict(v) for l, v in chars.items()}
    for name, gender in cfg.gender_overrides.items():
        want = {default_tag(name), _norm_tag(name)}
        hit = [l for l, v in out.items() if l.lower() == name or want & set(v["tags"])]
        if not hit:
            wkey = (name, len(out))
            if wkey not in _GENDER_OVR_WARNED:
                _GENDER_OVR_WARNED.add(wkey)
                log(f"[WARN] GENDER_OVERRIDES: no character matches '{name}'")
        for l in hit:
            out[l]["gender"] = gender
    if cfg.mascots:
        for l, v in out.items():
            ts = v.get("tags") or []
            if ts and all(is_mascot_tag(cfg, t) for t in ts):
                v["gender"] = "mascot"
    return out


def parse_favorites(text: str) -> Dict[str, float]:
    """'furina=3, xiao, hu tao=2' -> {'furina': 3.0, 'xiao': 1.0, 'hu tao': 2.0} (weight default 1)."""
    out: Dict[str, float] = {}
    for entry in re.split(_LIST_SEP_RE, text or ""):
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


def _characters_cache_key(cfg: Config) -> dict:
    """Zero-network fingerprint for characters.json so cache hits never trigger live discovery."""
    return {
        "v": 5,
        "bot_preset": cfg.bot_preset,
        "min_posts": cfg.min_posts,
        "discover_max_chars": cfg.discover_max_chars,
        "series_tags": list(cfg.series_tags),
        "only_chars": list(cfg.only_chars),
        "alias_text": cfg.alias_text,
        # These code-defined inputs affect Genshin groups but are not runtime config.
        "builtin_names": list(GENSHIN_NAMES) if cfg.bot_preset == "genshin" else [],
        "builtin_aliases": (
            {name: list(tags) for name, tags in BUILTIN_ALIASES.items()}
            if cfg.bot_preset == "genshin" else {}
        ),
        "focus_chars": sorted(
            _norm_tag(str(it.get("value") or ""))
            for it in cfg.focus_items
            if it.get("kind") == "char" and str(it.get("value") or "").strip()
        ),
    }


_LAST_CHAR_BUILD: Dict[str, int] = {}


def get_characters(cfg: Config) -> Dict[str, dict]:
    """{label: {'tags': [...], 'gender': 'female'|'male'|'unknown'}}, validated live, cached 7 days."""
    cache = cfg.data_dir / "characters.json"
    key = _characters_cache_key(cfg)
    try:
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c.get("key") == key and time.time() - c.get("ts", 0) < c.get("ttl", 7 * 86400) and c.get("chars"):
            return dict(c["chars"])
    except Exception:
        pass
    groups = build_groups(cfg)

    counts: Dict[str, int] = {}
    all_tags = sorted({t for ts in groups.values() for t in ts})
    try:
        for i in range(0, len(all_tags), 60):
            chunk = all_tags[i:i + 60]
            rows = dan_get_json(cfg, _EP_TAGS, {
                _Q_NAME_COMMA: ",".join(chunk), "limit": "100", "only": _F_NAME_COUNT,
            })
            counts.update({r["name"]: int(r.get("post_count") or 0)
                           for r in rows if isinstance(r, dict) and "name" in r})
            time.sleep(1)
    except Exception as exc:
        log(f"[WARN] could not validate character tags ({exc})")
        if cfg.only_chars or cfg.bot_preset != "genshin":
            return {lbl: {"tags": ts, "gender": "unknown"} for lbl, ts in groups.items()}
        return _fallback_groups()

    probed: Dict[str, Tuple[int, int, int]] = {}
    if any(s_ not in _NO_TAG_COUNT_SOURCES for s_ in cfg.sources):
        missing = [t for t in all_tags if counts.get(t, 0) < cfg.min_posts][:30]
        for t in missing:                                 # Danbooru has no usable count: ask another source
            res = _probe_other_sources(cfg, t)
            if res and res[0] >= 20:
                probed[t] = res
                counts[t] = max(counts.get(t, 0), cfg.min_posts)
            time.sleep(0.5)
        if probed:
            log(f"[INFO] {len(probed)} tag(s) Danbooru could not count were validated on other sources")

    chars: Dict[str, dict] = {}
    dropped: List[str] = []
    _LAST_CHAR_BUILD.update({"wanted": len(groups), "validated": len(counts), "only_chars": len(cfg.only_chars)})
    for label, tags in groups.items():
        ok = [t for t in tags if counts.get(t, 0) >= cfg.min_posts]
        dropped += [t for t in tags if t not in ok]
        if ok:
            chars[label] = {"tags": ok, "gender": "unknown"}
    _LAST_CHAR_BUILD["dropped"] = len(dropped)
    if dropped:
        log(f"[INFO] skipped {len(dropped)} tag(s) with no/too few posts: {', '.join(dropped[:12])}"
            f"{' ...' if len(dropped) > 12 else ''}")
    if not chars:
        if cfg.only_chars or cfg.bot_preset != "genshin":
            return {}
        return _fallback_groups()

    # Gender from how the character's posts are tagged (1girl vs 1boy), using its biggest tag.
    fails = 0
    log(f"[INFO] detecting gender for {len(chars)} characters (one-time, cached for a week)...")
    for label, info in chars.items():
        if fails >= 3:
            break
        top = max(info["tags"], key=lambda t: counts.get(t, 0))
        girls = boys = 0
        try:
            if top not in probed:
                girls = _count_posts(cfg, f"{top} 1girl")
                boys = _count_posts(cfg, f"{top} 1boy")
            fails = 0
        except Exception as exc:
            fails += 1
            log(f"[WARN] gender lookup failed for {top}: {exc}")
        if not (girls or boys) and any(x not in _NO_TAG_COUNT_SOURCES for x in cfg.sources):
            res = probed.get(top) or _probe_other_sources(cfg, top)     # Danbooru can't tell: sample another source
            if res:
                _, girls, boys = res
                fails = 0
        if girls or boys:
            info["gender"] = "male" if boys > girls else "female"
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
    def _is_pure_mascot(v: dict) -> bool:
        ts = v.get("tags") or []
        return bool(cfg.mascots and ts and all(is_mascot_tag(cfg, t) for t in ts))

    counts = {
        g: sum(1 for v in chars.values() if v["gender"] == g and not _is_pure_mascot(v))
        for g in ("female", "male")
    }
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
    "default": {
        "description": "Default focus from .env (BOT_PRESET / SERIES_TAGS / SEARCH_TAGS)",
        "mode": "auto",
    },
    "genshin": {
        "description": "Genshin Impact character art",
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
        "search_tags": ["scenery"],
        "require": [],
        "exclude": ["1girl", "1boy", "comic", "4koma", "3koma", "2koma", "ai-generated", "ai-assisted"],
        "min_aspect": 1.30,
        "max_aspect": 2.40,
        "min_w": 1600,
        "min_score": 10,
    },
    "highres": {
        "description": "High-resolution showcase art (>= 1920px, score >= 25)",
        "mode": "auto",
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
    name = (cfg.active_profile or "default").strip().lower()
    if name in profiles:
        return name, profiles[name]
    return "default", profiles["default"]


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
    return max(0.01, (base ** power) * res_bonus * artist_mult * smart_post_multiplier(cfg, post))


# --------------------------------------------------------------------------------------
# Picking posts
# --------------------------------------------------------------------------------------

def _http_get_json(url: str, headers: Dict[str, str], retries: int = 2):
    last: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in (429, 500, 502, 503, 504):
                break
            time.sleep(min(int(exc.headers.get("Retry-After", "0") or 0) or 3 * (attempt + 1), 30))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"HTTP JSON request failed ({url.split('?', 1)[0]}): {last}")


# Post IDs are only unique per booru. Non-Danbooru posts get a source-scoped numeric ID so that history,
# `claimed` sets, temp file names and queue IDs never collide; the real ID stays in "_raw_id".
_SOURCE_ID_OFFSET = {"yandere": 2 * 10 ** 12, "konachan": 3 * 10 ** 12, "gelbooru": 4 * 10 ** 12, "pixiv": 5 * 10 ** 12}
_NO_TAG_COUNT_SOURCES = ("danbooru", "wallhaven", "pixiv")   # cannot sample booru tags / counts from these


def _scoped_post_id(source: str, raw_id: int) -> int:
    return _SOURCE_ID_OFFSET.get(source, 0) + int(raw_id)


def shown_post_id(post: dict) -> str:
    """The ID people know from the booru's own site (for logs and admin messages)."""
    return str(post.get("_raw_id") or post.get("id") or "")


def post_file_stem(post: dict) -> str:
    """File-name friendly ID: the booru's own ID, prefixed with the source for non-Danbooru posts."""
    src = str(post.get("_source") or "danbooru")
    raw = shown_post_id(post)
    return raw if src == "danbooru" else f"{src}_{raw}"


def _alnum(tag: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", tag.lower())


def copyright_matches(copyrights: Iterable[str], series: Iterable[str]) -> bool:
    """True if any copyright tag equals a series tag, ignoring punctuation (honkai:_star_rail ~ honkai_star_rail)."""
    have = {_alnum(c) for c in copyrights if c}
    return any(_alnum(sr) in have for sr in series if sr)


def _real_copyrights(cfg: Config, tag_string: str) -> str:
    """Moebooru/Gelbooru have no tag categories: report only the configured series tags the post really carries."""
    tokens = {_alnum(t): t for t in str(tag_string or "").lower().split()}
    return " ".join(t for t in (_norm_tag(x) for x in cfg.series_tags) if _alnum(t) in tokens)


def post_url_for(cfg: Config, post: dict) -> str:
    """Link to the post on the site it came from (queued/approved records may lack _post_url)."""
    url = str(post.get("_post_url") or "")
    if url:
        return url
    raw = shown_post_id(post)
    src = str(post.get("_source") or "danbooru")
    if src == "yandere":
        return f"{cfg.yandere_url}/post/show/{raw}"
    if src == "konachan":
        return f"{cfg.konachan_url}/post/show/{raw}"
    if src == "gelbooru":
        return f"{cfg.gelbooru_url}/index.php?page=post&s=view&id={raw}"
    if src == "wallhaven":
        return f"{cfg.wallhaven_url}/w/{raw}"
    if src == "pixiv":
        return f"https://www.pixiv.net/artworks/{raw}"
    return f"{cfg.danbooru}/posts/{raw}"


def slim_post_dict(post: dict, source: str = "") -> dict:
    """The minimal post fields needed to re-download, deliver and credit a post after a restart."""
    out = {
        "id": int(post.get("id") or 0),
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
    src = str(post.get("_source") or source or "")
    if src:
        out["_source"] = src
    for k in ("_post_url", "_raw_id"):
        if post.get(k):
            out[k] = str(post[k])
    return out


def _fetch_moebooru_posts(cfg: Config, source: str, char_tag: str, narrow: str = "") -> List[dict]:
    """Fetch random posts from Yande.re or Konachan (/post.json) and normalize to Danbooru shape."""
    base = cfg.yandere_url if source == "yandere" else cfg.konachan_url
    tags_parts = [char_tag.strip()] if char_tag.strip() else []
    if narrow and not narrow.startswith("rating:"):
        tags_parts.append(narrow)
    if cfg.ratings:
        r_map = {"g": "s", "q": "q", "e": "e"}  # source has safe/questionable/explicit; no Danbooru sensitive tier
        mapped = list(dict.fromkeys(r_map[r] for r in cfg.ratings if r in r_map))
        if not mapped:
            return []  # RATING=s alone has no equivalent; don't broaden it to questionable
        if len(mapped) == 1:
            tags_parts.append(f"rating:{mapped[0]}")
    tags_parts.append("order:random")
    q = " ".join(p for p in tags_parts if p)
    params = {"tags": q, "limit": "40"}
    if source == "konachan" and cfg.konachan_login:
        params["login"] = cfg.konachan_login
        if cfg.konachan_api_key:
            params["api_key"] = cfg.konachan_api_key
        elif cfg.konachan_password_hash:
            params["password_hash"] = cfg.konachan_password_hash
    url = f"{base}/post.json?{urllib.parse.urlencode(params)}"
    rows = _http_get_json(url, {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": base + "/"})
    if not isinstance(rows, list):
        return []
    r_norm = {"s": "g", "q": "q", "e": "e"}
    out: List[dict] = []
    for r in rows:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        furl = str(r.get("file_url") or "")
        ext = Path(urllib.parse.urlparse(furl).path).suffix.lstrip(".").lower() or str(r.get("file_ext") or "jpg")
        out.append({
            "id": _scoped_post_id(source, int(r["id"])),
            "_raw_id": str(int(r["id"])),
            "md5": str(r.get("md5") or ""),
            "file_ext": ext,
            "file_size": int(r.get("file_size") or 0),
            "file_url": furl,
            "large_file_url": str(r.get("sample_url") or r.get("jpeg_url") or furl),
            "image_width": int(r.get("width") or 0),
            "image_height": int(r.get("height") or 0),
            "rating": r_norm.get(str(r.get("rating") or "s").lower(), "g"),
            "score": int(r.get("score") or 0),
            "tag_string": str(r.get("tags") or ""),
            "tag_string_character": "",                       # no tag categories here; never guess from the query
            "tag_string_copyright": _real_copyrights(cfg, r.get("tags")),
            "tag_string_artist": str(r.get("author") or ""),
            "is_deleted": str(r.get("status") or "") == "deleted",
            "is_banned": False,
            "parent_id": int(r.get("parent_id") or 0) or None,
            "has_children": bool(r.get("has_children")),
            "_source": source,
            "_post_url": f"{base}/post/show/{int(r['id'])}",
        })
    return out


_GEL_MAX_TAGS = 12                      # keep URLs short and queries simple
_GEL_TAG_OK = re.compile(r"^[\w()'.!:+-]{1,60}$")
_FEMALE_GENDER = ("1girl", "2girls", "3girls", "4girls", "5girls", "6+girls", "multiple_girls")
_MALE_GENDER = ("1boy", "2boys", "3boys", "4boys", "5boys", "6+boys", "multiple_boys")


def _gelbooru_server_filters(pfilters: Optional[dict], batch_gender: str, have: List[str]) -> List[str]:
    """Extra Gelbooru query tags (unlike Danbooru free accounts it accepts many): required tags, wrong-gender
    and excluded tags as -tag, and a minimum score. Local filtering still runs as a safety net."""
    if not pfilters:
        return []
    out: List[str] = []
    seen = {t.lower().lstrip("-") for t in have}

    def add(tok: str) -> None:
        bare = tok.lstrip("-").lower()
        if bare in seen or len(have) + len(out) >= _GEL_MAX_TAGS - 1:   # -1 leaves room for sort:random
            return
        seen.add(bare)
        out.append(tok)

    for t in sorted(pfilters.get("require") or ()):
        if _GEL_TAG_OK.match(t):
            add(t)
    if batch_gender in ("female", "male"):
        for t in (_MALE_GENDER if batch_gender == "female" else _FEMALE_GENDER)[:1] + \
                 (("multiple_boys",) if batch_gender == "female" else ("multiple_girls",)):
            add("-" + t)
    min_score = int(pfilters.get("min_score") or 0)
    if min_score > 0:
        add(f"score:>={min_score}")
    for t in sorted(pfilters.get("exclude") or ())[:8]:
        if _GEL_TAG_OK.match(t):
            add("-" + t)
    return out


def _fetch_gelbooru_posts(cfg: Config, char_tag: str, narrow: str = "",
                          pfilters: Optional[dict] = None, batch_gender: str = "") -> List[dict]:
    """Fetch random posts from Gelbooru DAPI JSON and normalize to Danbooru shape."""
    base = cfg.gelbooru_url
    tags_parts = [char_tag.strip()] if char_tag.strip() else []
    if narrow and not narrow.startswith("rating:"):
        tags_parts.append(narrow)
    if cfg.ratings and len(cfg.ratings) == 1:
        r_map = {"g": "general", "s": "sensitive", "q": "questionable", "e": "explicit"}
        tags_parts.append(f"rating:{r_map.get(cfg.ratings[0], 'general')}")
    tags_parts.extend(_gelbooru_server_filters(pfilters, batch_gender, " ".join(tags_parts).split()))
    tags_parts.append("sort:random")
    params: Dict[str, str] = {
        "page": "dapi", "s": "post", "q": "index", "json": "1",
        "limit": "40", "tags": " ".join(p for p in tags_parts if p),
    }
    if cfg.gelbooru_user_id and cfg.gelbooru_api_key:
        params["user_id"] = cfg.gelbooru_user_id
        params["api_key"] = cfg.gelbooru_api_key
    url = f"{base}/index.php?{urllib.parse.urlencode(params)}"
    data = _http_get_json(url, {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": base + "/"})
    rows = data.get("post", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    if not isinstance(rows, list):
        return []
    r_norm = {"general": "g", "safe": "g", "sensitive": "s", "questionable": "q", "explicit": "e", "g": "g", "s": "s", "q": "q", "e": "e"}
    out: List[dict] = []
    for r in rows:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        furl = str(r.get("file_url") or "")
        ext = Path(urllib.parse.urlparse(furl).path).suffix.lstrip(".").lower() or "jpg"
        out.append({
            "id": _scoped_post_id("gelbooru", int(r["id"])),
            "_raw_id": str(int(r["id"])),
            "md5": str(r.get("md5") or ""),
            "file_ext": ext,
            "file_size": 0,
            "file_url": furl,
            "large_file_url": str(r.get("sample_url") or furl),
            "image_width": int(r.get("width") or 0),
            "image_height": int(r.get("height") or 0),
            "rating": r_norm.get(str(r.get("rating") or "general").lower(), "g"),
            "score": int(r.get("score") or 0),
            "tag_string": str(r.get("tags") or ""),
            "tag_string_character": "",
            "tag_string_copyright": _real_copyrights(cfg, r.get("tags")),
            "tag_string_artist": "",
            "is_deleted": False,
            "is_banned": False,
            "parent_id": int(r.get("parent_id") or 0) or None,
            "has_children": str(r.get("has_children") or "").strip().lower() in ("true", "1", "yes"),
            "_source": "gelbooru",
            "_post_url": f"{base}/index.php?page=post&s=view&id={int(r['id'])}",
        })
    return out


def _fetch_wallhaven_posts(cfg: Config, query_tag: str, wp_kind: str = "") -> List[dict]:
    """Fetch random wallpapers/art from Wallhaven API v1 and normalize to Danbooru shape."""
    base = cfg.wallhaven_url
    if "," in query_tag or "+" in query_tag:
        terms = [re.sub(r"[()]+", " ", t.replace("_", " ")).strip() for t in re.split(r"[,+]", query_tag) if t.strip()]
        clean_q = " ".join("+" + t for t in terms)
    else:
        clean_q = re.sub(r"[()]+", " ", query_tag.replace("_", " ")).strip()
    if clean_q.lower() in ("1girl", "1boy", "solo"):
        clean_q = "anime"
    r_set = set(cfg.ratings) if cfg.ratings else {"g", "s", "q", "e"}
    p_sfw = "1" if "g" in r_set else "0"
    p_sketchy = "1" if ("s" in r_set or "q" in r_set) else "0"
    p_nsfw = "1" if ("e" in r_set and cfg.wallhaven_api_key) else "0"
    if p_sfw == "0" and p_sketchy == "0" and p_nsfw == "0":
        return []                 # e.g. RATING=e without a Wallhaven API key: nothing we could accept
    params: Dict[str, str] = {
        "q": clean_q,
        "categories": "111",
        "purity": f"{p_sfw}{p_sketchy}{p_nsfw}",
        "sorting": "random",
    }
    if wp_kind == "pc":
        params["ratios"] = "16x9,16x10,21x9"
    elif wp_kind == "mobile":
        params["ratios"] = "9x16,9x18,10x16"
    headers = {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": base + "/"}
    if cfg.wallhaven_api_key:
        headers["X-API-Key"] = cfg.wallhaven_api_key
    url = f"{base}/api/v1/search?{urllib.parse.urlencode(params)}"
    data = _http_get_json(url, headers)
    rows = data.get("data", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return []
    pur_map = {"sfw": "g", "sketchy": "s", "nsfw": "e"}
    out: List[dict] = []
    for r in rows:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        wh_id = str(r["id"])
        num_id = int(zlib.crc32(f"wh:{wh_id}".encode("utf-8")) | 0x80000000)
        furl = str(r.get("path") or "")
        thumbs = r.get("thumbs") if isinstance(r.get("thumbs"), dict) else {}
        lurl = str(thumbs.get("large") or thumbs.get("original") or furl)
        ext = Path(urllib.parse.urlparse(furl).path).suffix.lstrip(".").lower() or "jpg"
        out.append({
            "id": num_id,
            "md5": f"wh:{wh_id}",
            "file_ext": ext,
            "file_size": int(r.get("file_size") or 0),
            "file_url": furl,
            "large_file_url": lurl,
            "image_width": int(r.get("dimension_x") or 0),
            "image_height": int(r.get("dimension_y") or 0),
            "rating": pur_map.get(str(r.get("purity") or "sfw").lower(), "g"),
            "score": int(r.get("favorites") or 0),
            "tag_string": "",
            "tag_string_character": "",
            "tag_string_copyright": "",
            "tag_string_artist": "",
            "is_deleted": False,
            "is_banned": False,
            "_source": "wallhaven",
            "_raw_id": wh_id,
            "_post_url": str(r.get("url") or f"{base}/w/{wh_id}"),
        })
    return out


# ---- Pixiv (mobile app API; needs a refresh token) ----------------------------------------
_PIXIV_AUTH_URL = "https://oauth.secure.pixiv.net/auth/token"
_PIXIV_API = "https://app-api.pixiv.net"
_PIXIV_CLIENT_ID = "MOBrBDS8blbauoSck0ZfDbtuzpyT"
_PIXIV_CLIENT_SECRET = "lsACyCD94FhDUtGTXi3QzcFE2uU1hqtDaKeqrdwj"
_PIXIV_HASH_SECRET = "28c1fdd170a5204386cb1313c7077b34f83e4aaf4aa829ce78c231e05b0bae2c"
_PIXIV_UA = "PixivAndroidApp/5.0.234 (Android 11; Pixel 5)"
_PIXIV_TOKEN: Dict[str, object] = {"access": "", "expires": 0.0, "for": ""}
_PIXIV_SERIES = {
    "genshin_impact": "原神", "honkai:_star_rail": "崩壊:スターレイル", "honkai_impact_3rd": "崩壊3rd",
    "zenless_zone_zero": "ゼンレスゾーンゼロ", "wuthering_waves": "鳴潮", "blue_archive": "ブルーアーカイブ",
    "chainsaw_man": "チェンソーマン", "arknights": "アークナイツ", "azur_lane": "アズールレーン",
    "kimetsu_no_yaiba": "鬼滅の刃", "jujutsu_kaisen": "呪術廻戦", "spy_x_family": "SPY×FAMILY",
    "touhou": "東方Project", "hololive": "ホロライブ", "vocaloid": "VOCALOID",
}
_PIXIV_GENERIC = {"1girl": "女の子", "1boy": "男の子", "solo": "ソロ"}
_PIXIV_NAMES = {
    "albedo": "アルベド", "alhaitham": "アルハイゼン", "amber": "アンバー", "arataki itto": "荒瀧一斗",
    "arlecchino": "アルレッキーノ", "baizhu": "白朮", "barbara": "バーバラ", "beidou": "北斗", "bennett": "ベネット",
    "candace": "カンディス", "charlotte": "シャルロット", "chevreuse": "シュヴルーズ", "chiori": "千織",
    "chongyun": "重雲", "citlali": "シトラリ", "clorinde": "クロリンデ", "collei": "コレイ", "cyno": "セノ",
    "dehya": "ディシア", "diluc": "ディルック", "diona": "ディオナ", "dori": "ドリー", "eula": "エウルア",
    "faruzan": "ファルザン", "fischl": "フィッシュル", "freminet": "フレミネ", "furina": "フリーナ",
    "gaming": "嘉明", "ganyu": "甘雨", "gorou": "ゴロー", "hu tao": "胡桃", "jean": "ジン",
    "kaedehara kazuha": "楓原万葉", "kaeya": "ガイア", "kamisato ayaka": "神里綾華", "kamisato ayato": "神里綾人",
    "kaveh": "カーヴェ", "keqing": "刻晴", "kinich": "キィニチ", "kirara": "綺良々", "klee": "クレー",
    "kujou sara": "九条裟羅", "kuki shinobu": "久岐忍", "layla": "レイラ", "lisa": "リサ", "lynette": "リネット",
    "lyney": "リネ", "mavuika": "マヴイカ", "mika": "ミカ", "mona": "モナ", "mualani": "ムアラニ",
    "nahida": "ナヒーダ", "navia": "ナヴィア", "neuvillette": "ヌヴィレット", "nilou": "ニィロウ",
    "ningguang": "凝光", "noelle": "ノエル", "qiqi": "七七", "raiden shogun": "雷電将軍", "razor": "レザー",
    "rosaria": "ロサリア", "sangonomiya kokomi": "珊瑚宮心海", "sayu": "早柚", "shenhe": "申鶴",
    "shikanoin heizou": "鹿野院平蔵", "sigewinne": "シグウィン", "skirk": "スカーク", "sucrose": "スクロース",
    "tartaglia": "タルタリヤ", "thoma": "トーマ", "tighnari": "ティナリ", "venti": "ウェンティ",
    "wanderer": "放浪者", "wriothesley": "リオセスリ", "xiangling": "香菱", "xianyun": "閑雲", "xiao": "魈",
    "xilonen": "シロネン", "xingqiu": "行秋", "xinyan": "辛炎", "yae miko": "八重神子", "yanfei": "烟緋",
    "yelan": "夜蘭", "yoimiya": "宵宮", "yun jin": "雲菫", "zhongli": "鍾離", "dainsleif": "ダインスレイヴ",
    "dottore": "ドットーレ", "katheryne": "キャサリン", "paimon": "パイモン", "pantalone": "パンタローネ",
    "escoffier": "エスコフィエ", "emilie": "エミリエ", "ororon": "オロルン", "sethos": "セトス",
    "sandrone": "サンドローネ", "chasca": "チャスカ", "iansan": "イアンサン", "ineffa": "イネファ",
    "varesa": "ヴァレサ", "kachina": "カチーナ", "lauma": "ラウマ", "aino": "アイノ",
}


def parse_pixiv_tag_map(raw: str) -> Dict[str, str]:
    """PIXIV_TAG_MAP='furina=フリーナ;hu tao=胡桃' -> {'furina': 'フリーナ', 'hu tao': '胡桃'}."""
    out: Dict[str, str] = {}
    for part in re.split(r"[;\n]+", raw or ""):
        if "=" in part:
            k, v = part.split("=", 1)
            if k.strip() and v.strip():
                out[k.strip().lower().replace("_", " ")] = v.strip()
    return out


_CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
_PIXIV_AUTO: Dict[str, str] = {}               # booru tag -> Japanese name learned from Danbooru's tag wiki ("" = none)
_PIXIV_AUTO_LOADED: List[bool] = [False]
# Booru tags that Pixiv writes differently: excluded tags are matched against these too
_PIXIV_EXCLUDE_SYNONYMS = {
    "comic": ("漫画", "マンガ"), "4koma": ("4コマ", "4コマ漫画", "四コマ"), "3koma": ("3コマ",), "2koma": ("2コマ",),
    "ai-generated": ("aiイラスト", "ai生成", "aigenerated", "ai-generated"), "ai-assisted": ("aiイラスト", "ai生成"),
    "monochrome": ("モノクロ",), "greyscale": ("グレースケール",), "chibi": ("ちびキャラ", "ちび"),
}


def _pixiv_auto_load(cfg: Config) -> None:
    if _PIXIV_AUTO_LOADED[0]:
        return
    _PIXIV_AUTO_LOADED[0] = True
    try:
        raw = json.loads((cfg.data_dir / "pixiv_names.json").read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            _PIXIV_AUTO.update({str(k): str(v) for k, v in raw.items()})
    except (OSError, ValueError):
        pass


def _pixiv_pick_jp(other_names: object) -> str:
    """The best Japanese alias in a Danbooru wiki's other_names: CJK only, shortest first."""
    names = [str(n).strip() for n in other_names if str(n).strip()] if isinstance(other_names, list) else []
    cjk = [n for n in names if _CJK_RE.search(n) and not re.search(r"[A-Za-z]", n)]
    return sorted(cjk, key=len)[0] if cjk else ""


def _pixiv_cached_name(cfg: Config, tag: str) -> str:
    """A Japanese name for a booru tag without any network call: custom map, built-in map, wiki cache."""
    _pixiv_auto_load(cfg)
    base = tag.partition("_(")[0].replace("_", " ").strip().lower()
    return cfg.pixiv_tag_map.get(base) or _PIXIV_NAMES.get(base) or _PIXIV_AUTO.get(tag.lower(), "")


def _pixiv_wiki_name(cfg: Config, tag: str) -> str:
    """Ask Danbooru's tag wiki for the character's Japanese name (other_names) once and remember it."""
    _pixiv_auto_load(cfg)
    key = tag.lower()
    if key in _PIXIV_AUTO:
        return _PIXIV_AUTO[key]
    try:
        rows = dan_get_json(cfg, "wiki_pages.json", {"search[title]": key, "only": "title,other_names", "limit": "1"})
    except Exception as exc:                                       # offline/blocked: try again next time, remember nothing
        log(f"[INFO] Pixiv name lookup for '{key}' failed: {exc}")
        return ""
    jp = ""
    if isinstance(rows, list) and rows and isinstance(rows[0], dict):
        jp = _pixiv_pick_jp(rows[0].get("other_names"))
    _PIXIV_AUTO[key] = jp
    try:
        _atomic_write_json(cfg.data_dir / "pixiv_names.json", dict(_PIXIV_AUTO))
    except OSError:
        pass
    if jp:
        log(f"[INFO] Pixiv name for {key}: {jp} (from Danbooru wiki)")
    return jp


def _pixiv_word(cfg: Config, query_tag: str, narrow: str = "") -> str:
    """Turn a booru-style tag into a Pixiv search word (AND-joined with spaces)."""
    parts: List[str] = []
    for tok in (query_tag or "").split():
        base, _, series = tok.partition("_(")
        series = series.rstrip(")")
        key = base.replace("_", " ").strip().lower()
        if not key:
            continue
        if tok in _PIXIV_SERIES:
            parts.append(_PIXIV_SERIES[tok])
        elif key in _PIXIV_GENERIC and not series:
            parts.append(_PIXIV_GENERIC[key])
        else:
            jp = _pixiv_cached_name(cfg, tok) or _pixiv_wiki_name(cfg, tok)
            if jp:
                parts.append(jp)                                      # a Japanese name is specific enough
            else:
                parts.append(base.replace("_", " ").strip() + (" " + _PIXIV_SERIES[series] if series in _PIXIV_SERIES else ""))
    if narrow in _PIXIV_GENERIC and _PIXIV_GENERIC[narrow] not in parts:
        parts.append(_PIXIV_GENERIC[narrow])
    return " ".join(p for p in parts if p).strip()


def _pixiv_access_token(cfg: Config, force: bool = False) -> str:
    if not cfg.pixiv_refresh_token:
        raise RuntimeError("Pixiv needs PIXIV_REFRESH_TOKEN (or /credentials set pixiv_refresh_token ...)")
    now = time.time()
    if (not force and _PIXIV_TOKEN["access"] and float(_PIXIV_TOKEN["expires"]) > now + 60
            and _PIXIV_TOKEN["for"] == cfg.pixiv_refresh_token):
        return str(_PIXIV_TOKEN["access"])
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
    body = urllib.parse.urlencode({
        "client_id": _PIXIV_CLIENT_ID, "client_secret": _PIXIV_CLIENT_SECRET,
        "grant_type": "refresh_token", "refresh_token": cfg.pixiv_refresh_token,
        "get_secure_url": "1", "include_policy": "true",
    }).encode()
    req = urllib.request.Request(_PIXIV_AUTH_URL, data=body, headers={
        "User-Agent": _PIXIV_UA, "App-OS": "android", "App-OS-Version": "11", "App-Version": "5.0.234",
        "X-Client-Time": stamp,
        "X-Client-Hash": hashlib.md5((stamp + _PIXIV_HASH_SECRET).encode()).hexdigest(),
        "Content-Type": "application/x-www-form-urlencoded",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = str(json.loads(exc.read().decode("utf-8")).get("error") or "")
        except Exception:
            pass
        raise RuntimeError(f"Pixiv login failed (HTTP {exc.code}{' ' + detail if detail else ''}); the refresh token may be invalid or revoked") from None
    resp = data.get("response") if isinstance(data, dict) else None
    tok = str((resp or {}).get("access_token") or "")
    if not tok:
        raise RuntimeError("Pixiv login returned no access token")
    _PIXIV_TOKEN.update({"access": tok, "expires": now + int((resp or {}).get("expires_in") or 3600),
                         "for": cfg.pixiv_refresh_token})
    new_rt = str((resp or {}).get("refresh_token") or "")
    if new_rt and new_rt != cfg.pixiv_refresh_token:                  # Pixiv rotated the token: keep the new one
        try:
            _save_admin_credential(cfg, "pixiv_refresh_token", new_rt)
            _PIXIV_TOKEN["for"] = new_rt
        except Exception as exc:
            log(f"[WARN] could not store the rotated Pixiv refresh token: {exc}")
    return tok


def _pixiv_synth_tags(illust: dict) -> Tuple[str, str]:
    """(tag_string, copyright_string) built from Pixiv's Japanese + translated tags."""
    names: List[str] = []
    for t in illust.get("tags") or []:
        if not isinstance(t, dict):
            continue
        for key in ("name", "translated_name"):
            v = str(t.get(key) or "").strip()
            if v:
                names.append(v)
    low = {n.lower() for n in names}
    out = [n.lower().replace(" ", "_") for n in names]
    if low & {"solo", "ソロ", "1人", "一人"}:
        out.append("solo")
    if low & {"女の子", "1girl", "girl", "少女", "美少女", "女の子"}:
        out.append("1girl")
    if low & {"男の子", "1boy", "boy", "少年"}:
        out.append("1boy")
    return " ".join(dict.fromkeys(out)), ""


def _fetch_pixiv_posts(cfg: Config, query_tag: str, narrow: str = "") -> List[dict]:
    """Search Pixiv illustrations (app API) and normalize to Danbooru shape. Needs a refresh token."""
    word = _pixiv_word(cfg, query_tag, narrow)
    if not word:
        return []
    r_set = set(cfg.ratings) if cfg.ratings else {"g", "s", "q", "e"}
    for attempt in (0, 1):
        token = _pixiv_access_token(cfg, force=bool(attempt))
        offset = random.randrange(0, 40) * 30 if attempt == 0 else 0
        params = {
            "word": word, "search_target": "partial_match_for_tags", "sort": "date_desc",
            "include_translated_tag_results": "true", "search_ai_type": "1" if cfg.pixiv_allow_ai else "0",
            "offset": str(offset), "filter": "for_ios",
        }
        headers = {"User-Agent": _PIXIV_UA, "App-OS": "android", "App-OS-Version": "11", "App-Version": "5.0.234",
                   "Accept-Language": "en-US", "Authorization": f"Bearer {token}"}
        try:
            data = _http_get_json(f"{_PIXIV_API}/v1/search/illust?{urllib.parse.urlencode(params)}", headers)
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 401) and attempt == 0:
                _PIXIV_TOKEN["expires"] = 0.0                       # token expired early: log in again once
                continue
            raise
        rows = data.get("illusts", []) if isinstance(data, dict) else []
        if rows or offset == 0:
            break                                                    # random page was past the end: retry from page 1
    out: List[dict] = []
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict) or not r.get("id") or str(r.get("type") or "illust") != "illust":
            continue
        if not cfg.pixiv_allow_ai and int(r.get("illust_ai_type") or 0) == 2:
            continue
        marks = int(r.get("total_bookmarks") or 0)
        if marks < cfg.pixiv_min_bookmarks:
            continue
        x_restrict = int(r.get("x_restrict") or 0)
        sanity = int(r.get("sanity_level") or 2)
        rating = "e" if x_restrict else ("g" if sanity <= 2 else ("s" if sanity <= 4 else "q"))
        if rating not in r_set:
            continue
        iu = r.get("image_urls") if isinstance(r.get("image_urls"), dict) else {}
        single = r.get("meta_single_page") if isinstance(r.get("meta_single_page"), dict) else {}
        pages = r.get("meta_pages") if isinstance(r.get("meta_pages"), list) else []
        orig = str(single.get("original_image_url") or "")
        if not orig and pages and isinstance(pages[0], dict):
            orig = str((pages[0].get("image_urls") or {}).get("original") or "")
        large = str(iu.get("large") or iu.get("medium") or orig)
        furl = orig or large
        page_rows: List[dict] = []
        for pg in pages:
            piu = pg.get("image_urls") if isinstance(pg, dict) and isinstance(pg.get("image_urls"), dict) else {}
            if piu.get("original") or piu.get("large"):
                page_rows.append({"url": str(piu.get("original") or piu.get("large")),
                                  "large": str(piu.get("large") or piu.get("medium") or piu.get("original"))})
        ext = Path(urllib.parse.urlparse(furl).path).suffix.lstrip(".").lower() or "jpg"
        user = r.get("user") if isinstance(r.get("user"), dict) else {}
        tag_string, _ = _pixiv_synth_tags(r)
        pid = int(r["id"])
        out.append({
            "id": _scoped_post_id("pixiv", pid),
            "_raw_id": str(pid),
            "md5": f"px:{pid}",
            "file_ext": ext,
            "file_size": 0,
            "file_url": furl,
            "large_file_url": large,
            "image_width": int(r.get("width") or 0),
            "image_height": int(r.get("height") or 0),
            "rating": rating,
            "score": marks,
            "tag_string": tag_string,
            "tag_string_character": "",
            "tag_string_copyright": "",
            "tag_string_artist": str(user.get("account") or user.get("name") or "").lower().replace(" ", "_"),
            "is_deleted": False,
            "is_banned": False,
            "_source": "pixiv",
            "_post_url": f"https://www.pixiv.net/artworks/{pid}",
            "_pixiv_pages": page_rows if len(page_rows) >= 2 else [],
            "_page": 0,
        })
    return out


def _pixiv_page_posts(post: dict) -> List[dict]:
    """The other pages of a multi-page Pixiv work as post dicts (page 0 is the post itself)."""
    pages = post.get("_pixiv_pages") or []
    pid = int(post.get("_raw_id") or 0)
    out: List[dict] = []
    for n, pg in enumerate(pages):
        if n == 0 or not pid:
            continue
        url = str(pg.get("url") or "")
        ext = Path(urllib.parse.urlparse(url).path).suffix.lstrip(".").lower() or "jpg"
        page = dict(post)
        page.update({
            "id": 6 * 10 ** 12 + pid * 100 + n,
            "_raw_id": f"{pid}_p{n}",
            "md5": f"px:{pid}_p{n}",
            "file_ext": ext,
            "file_url": url,
            "large_file_url": str(pg.get("large") or url),
            "_pixiv_pages": [],
            "_page": n,
        })
        out.append(page)
    return out


_DAN_REFUSED: Dict[str, float] = {}       # tag -> time until which Danbooru is skipped (it refused the search)
_DAN_REFUSED_TTL = 6 * 3600


def fetch_source_posts(cfg: Config, source: str, query_tag: str, narrow: str = "", wp_kind: str = "",
                       pfilters: Optional[dict] = None, batch_gender: str = "") -> List[dict]:
    src_name = _norm_source(source) or "danbooru"
    if src_name != "wallhaven" and ("," in query_tag or "+" in query_tag):
        query_tag = " ".join(_norm_tag(t) for t in re.split(r"[,+]", query_tag) if t.strip())
    if src_name == "danbooru":
        if _DAN_REFUSED.get(query_tag, 0) > time.time():
            return []                                      # refused earlier: go straight to the next source
        try:
            rows = fetch_random_posts(cfg, query_tag, narrow)
        except DanbooruHTTPError as exc:
            if exc.code in (401, 403, 422):                # paywalled / restricted search for this account
                _DAN_REFUSED[query_tag] = time.time() + _DAN_REFUSED_TTL
                log(f"[INFO] Danbooru refuses '{query_tag}' (HTTP {exc.code}); using other sources for it for a while")
            raise
        for r in rows:
            r.setdefault("_source", "danbooru")
            r.setdefault("_post_url", f"{cfg.danbooru}/posts/{int(r.get('id') or 0)}")
        return rows
    if src_name in ("yandere", "konachan"):
        return _fetch_moebooru_posts(cfg, src_name, query_tag, narrow)
    if src_name == "gelbooru":
        return _fetch_gelbooru_posts(cfg, query_tag, narrow, pfilters, batch_gender)
    if src_name == "wallhaven":
        return _fetch_wallhaven_posts(cfg, query_tag, wp_kind=wp_kind)
    if src_name == "pixiv":
        return _fetch_pixiv_posts(cfg, query_tag, narrow)
    return []


def fetch_random_posts(cfg: Config, char_tag: str, narrow: str = "") -> List[dict]:
    """40 random posts of a tag. Automatically falls back on HTTP 422 (free/member 2-tag search limit,
    including random=true counting toward the tag limit) since rating and require_tags are also enforced locally."""
    base_tag = (char_tag or "").strip()
    base_tokens = base_tag.split()
    tags = base_tag
    if len(base_tokens) < 2:
        if narrow:
            tags = f"{base_tag} {narrow}".strip()
        elif cfg.ratings:
            tags = f"{base_tag} rating:{','.join(cfg.ratings)}".strip()

    def _query(q_tags: str, use_random: bool = True) -> List[dict]:
        params = {"tags": q_tags, "limit": "40", "only": POST_FIELDS}
        if use_random:
            params["random"] = "true"
        else:
            params["page"] = str(random.randint(1, 5))
        rows = dan_get_json(cfg, _EP_POSTS, params)
        out = [r for r in rows if isinstance(r, dict)]
        if not use_random and len(out) > 1:
            random.shuffle(out)
        return out

    try:
        return _query(tags, use_random=True)
    except DanbooruHTTPError as exc:
        if exc.code != 422:
            raise
        # Fallback 1: drop narrow/rating modifier so only base_tag + random=true is sent
        if tags != base_tag and base_tag:
            try:
                return _query(base_tag, use_random=True)
            except DanbooruHTTPError as exc2:
                if exc2.code != 422:
                    raise
        # Fallback 2: drop random=true (order:random counts as a tag on Danbooru) and shuffle a random page locally
        fallback_tags = base_tag or tags
        return _query(fallback_tags, use_random=False)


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


def is_mascot_tag(cfg: Config, tag: str) -> bool:
    """True if a character tag is a MASCOT_TAGS entry: 'pochita' matches pochita_(chainsaw_man) too."""
    tag = tag.lower()
    return any(tag == m or tag.startswith(m + "_(") for m in cfg.mascots)


def series_enforced(cfg: Config) -> bool:
    """True when the roster was auto-discovered from SERIES_TAGS, so posts must belong to that series.

    Not enforced for hand-picked rosters (CHARACTERS / CHARACTER_TAGS), which may span franchises.
    """
    return bool(cfg.bot_preset == "series" and cfg.series_tags
                and not cfg.only_chars and not parse_aliases(cfg.alias_text))


# Always rejected: crops of a larger image and duplicate copies (these show up as chopped or repeated pictures)
_CHOPPED_TAGS = {"cropped", "duplicate", "resized", "md5_mismatch", "pixel_perfect_duplicate"}


def _pixiv_other_character(cfg: Config, tags: Set[str], own_tags: Set[str]) -> bool:
    """True when a Pixiv work's tags name a different known character (from the built-in/custom/learned name maps)."""
    _pixiv_auto_load(cfg)
    own = {n for n in (_pixiv_cached_name(cfg, t) for t in own_tags) if n}
    known = set(_PIXIV_NAMES.values()) | set(cfg.pixiv_tag_map.values()) | {v for v in _PIXIV_AUTO.values() if v}
    for name in known - own:
        if any(name in own_name for own_name in own):
            continue                                              # e.g. 神里綾華 vs 神里綾人 share a prefix: skip ambiguous
        for tok in tags:
            if tok == name or (len(name) >= 3 and name in tok and not any(o in tok for o in own)):
                return True
    return False


def _squash_tag(tag: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(tag).lower())


def excluded_loose(excl: Set[str], tags: Set[str]) -> bool:
    """Forgiving ban match: ignores case, underscores and punctuation, and a character's '_(series)' suffix, so
    excluding 'FelixArgyle' (as in the hashtag), 'felix_argyle' or 'rem' hits 'felix_argyle' / 'rem_(re:zero)'."""
    keys = {_squash_tag(e) for e in excl}
    keys.discard("")
    if not keys:
        return False
    for t in tags:
        if _squash_tag(t) in keys or _squash_tag(re.sub(r"_\(.*\)$", "", t)) in keys:
            return True
    return False


def post_is_acceptable(cfg: Config, hist: History, claimed: Set[int], post: dict,
                       own_tags: Optional[Set[str]] = None, pfilters: Optional[dict] = None,
                       state: Optional[State] = None, series_check: bool = False,
                       batch_gender: str = "", used_tags: Optional[Set[str]] = None,
                       required_series: Optional[List[str]] = None,
                       rej: Optional[Dict[str, int]] = None) -> bool:
    def no(reason: str) -> bool:
        if rej is not None:
            rej[reason] = rej.get(reason, 0) + 1
        return False

    pid = int(post.get("id") or 0)
    md5 = str(post.get("md5") or "").strip().lower()
    if not pid or pid in claimed or hist.seen(pid, md5):
        return no("already_seen")
    if state is not None:
        unc_pids, unc_md5s = ContentQueue(state).uncertain_post_keys()
        if pid in unc_pids or (md5 and md5 in unc_md5s):
            return no("uncertain_delivery")
    ratings = pfilters["ratings"] if pfilters else cfg.ratings
    min_score = int(pfilters["min_score"]) if pfilters else cfg.min_score
    req = pfilters["require"] if pfilters else cfg.require
    excl = pfilters["exclude"] if pfilters else cfg.exclude
    excl_artists = pfilters.get("excluded_artists") if pfilters else None
    if ratings and post.get("rating") not in ratings:
        return no("rating")
    if int(post.get("score") or 0) < min_score:
        return no("score")
    if excl_artists:
        artists = {a.lower() for a in str(post.get("tag_string_artist") or "").split()}
        if artists & excl_artists:
            return no("excluded_artist")
    tags = set(str(post.get("tag_string") or "").lower().split())
    if str(post.get("_source") or "danbooru") not in ("wallhaven", "pixiv"):
        need_series = list(required_series or []) or (list(cfg.series_tags) if series_check and series_enforced(cfg) else [])
        post_cps = str(post.get("tag_string_copyright") or "").lower().split()
        if need_series and not copyright_matches(post_cps, need_series):
            return no("other_franchise")                                  # a character from another franchise
        if required_series and any(
            not copyright_matches([c], list(required_series) + ["original"]) for c in post_cps
        ):
            return no("crossover")                                  # crossover / collage with other franchises
    is_wallhaven = str(post.get("_source") or "") == "wallhaven"
    if batch_gender in ("female", "male") and not is_wallhaven:
        female_tags = {"1girl", "2girls", "3girls", "4girls", "5girls", "6+girls", "multiple_girls"}
        male_tags = {"1boy", "2boys", "3boys", "4boys", "5boys", "6+boys", "multiple_boys"}
        if batch_gender == "female":
            if tags & male_tags:
                return no("female_batch_has_male")    # never mix male characters into a female album
            if own_tags is None and not (tags & female_tags):
                return no("female_batch_not_female")    # tag/mixed mode must be explicitly female
        elif batch_gender == "male":
            if tags & female_tags:
                return no("male_batch_has_female")    # never mix female characters into a male album
            if own_tags is None and not (tags & male_tags):
                return no("male_batch_not_male")    # tag/mixed mode must be explicitly male
    if cfg.mascots and own_tags and all(is_mascot_tag(cfg, t) for t in own_tags):
        post_chars = set(str(post.get("tag_string_character") or "").lower().split())
        non_mascots = {c for c in post_chars if not is_mascot_tag(cfg, c)}
        if len(non_mascots) > 1:
            return no("mascot_multi_chars")        # found via a mascot, but several real characters share it: can't tell who it is of
        if used_tags and (non_mascots & used_tags):
            return no("mascot_char_used")        # real character already used in this batch
        if batch_gender == "female" and ("1girl" not in tags or "1boy" in tags):
            return no("mascot_not_female")        # keep male/non-female mascot posts out of female batches
        if batch_gender == "male" and ("1boy" not in tags or "1girl" in tags):
            return no("mascot_not_male")        # keep female/non-male mascot posts out of male batches
    if cfg.strict_char and own_tags:
        chars_in_post = set(str(post.get("tag_string_character") or "").lower().split())
        extra = {c for c in chars_in_post - own_tags if not is_mascot_tag(cfg, c)}
        if cfg.mascots and all(is_mascot_tag(cfg, t) for t in own_tags):
            if len(extra) > 1:
                return no("strict_other_char")                              # mascot search: at most one real character (it gets the credit)
        elif extra:
            return no("strict_other_char")                                  # another character is tagged in this post
    if excl and (excl & tags or excluded_loose(excl, tags)):
        return no("excluded_tag")
    if tags & _CHOPPED_TAGS:
        return no("cropped_or_duplicate")
    if cfg.smart_quality and tags & _SMART_REJECT_TAGS:
        return no("low_quality_tag")                                  # watermark / web address / jpeg artifacts / lowres
    if str(post.get("_source") or "") == "pixiv":
        for ex in excl:
            if any(syn in tag_tok for syn in _PIXIV_EXCLUDE_SYNONYMS.get(ex, ()) for tag_tok in tags):
                return no("excluded_tag")                           # e.g. exclude 'comic' also hits Pixiv's 漫画
        if cfg.strict_char and own_tags and _pixiv_other_character(cfg, tags, own_tags):
            return no("strict_other_char")                          # the work is tagged with another roster character
        return True               # Pixiv has no reliable booru tags like 'solo', so require_tags is not enforced
    if str(post.get("_source") or "") == "wallhaven":
        return True
    if not req <= tags:
        return no("missing_required_tag")
    return True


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


_GENDER_TAGS = {"1girl", "2girls", "3girls", "4girls", "5girls", "6+girls", "multiple_girls",
                "1boy", "2boys", "3boys", "4boys", "5boys", "6+boys", "multiple_boys"}


def _pick_tag_batch_gender(cfg: Config, pfilters: dict, state: Optional[State] = None) -> str:
    """Pick a consistent female/male gender for a whole tag or mixed batch (respecting GENDER & streak cap)."""
    excl = pfilters.get("exclude") or set()
    required = pfilters.get("require") or set()
    female_tags = {"1girl", "2girls", "3girls", "4girls", "5girls", "6+girls", "multiple_girls"}
    male_tags = {"1boy", "2boys", "3boys", "4boys", "5boys", "6+boys", "multiple_boys"}
    wants_female = bool(required & female_tags)
    wants_male = bool(required & male_tags)
    if cfg.gender in ("female", "male"):
        return cfg.gender
    if cfg.gender == "any":
        return "any"
    # Explicit profile requirements must not conflict with a random batch choice.
    if wants_female and not wants_male:
        return "female"
    if wants_male and not wants_female:
        return "male"
    if (wants_female and wants_male) or {"1girl", "1boy"} <= excl:
        return "any"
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


_TAG_CAT_CACHE: Dict[str, int] = {}       # tag name -> category (0=gen, 1=artist, 3=copyright, 4=character, 5=meta)
_TAG_CAT_CACHE_MAX = 5000


def _enrich_post_tag_categories(cfg: Config, post: dict) -> None:
    """Classify flat tag_string from Gelbooru/Konachan/Yande.re into character/copyright/artist tags."""
    if str(post.get("tag_string_character") or "").strip() and str(post.get("tag_string_copyright") or "").strip():
        return
    raw_tags = [t.strip().lower() for t in str(post.get("tag_string") or "").split() if t.strip()]
    if not raw_tags:
        return
    uniq_tags = list(dict.fromkeys(raw_tags))
    unknown = [t for t in uniq_tags if t not in _TAG_CAT_CACHE]
    if unknown:
        if len(_TAG_CAT_CACHE) > _TAG_CAT_CACHE_MAX:
            _TAG_CAT_CACHE.clear()
        found_on_dan: Set[str] = set()
        for i in range(0, len(unknown), 60):
            chunk = unknown[i:i + 60]
            try:
                rows = dan_get_json(cfg, _EP_TAGS, {
                    _Q_NAME_COMMA: ",".join(chunk), "limit": "100", "only": "name,category",
                })
                for r in rows if isinstance(rows, list) else []:
                    if isinstance(r, dict) and r.get("name"):
                        nm = str(r["name"]).strip().lower()
                        _TAG_CAT_CACHE[nm] = int(r.get("category") or 0)
                        found_on_dan.add(nm)
            except Exception as exc:
                log(f"[WARN] tag category lookup failed: {exc}")
                break
        still_unknown = [t for t in unknown if t not in found_on_dan]
        if still_unknown and str(post.get("_source") or "") == "gelbooru":
            for i in range(0, len(still_unknown), 40):
                chunk = still_unknown[i:i + 40]
                params: Dict[str, str] = {
                    "page": "dapi", "s": "tag", "q": "index", "json": "1",
                    "names": " ".join(chunk),
                }
                if cfg.gelbooru_user_id and cfg.gelbooru_api_key:
                    params["user_id"] = cfg.gelbooru_user_id
                    params["api_key"] = cfg.gelbooru_api_key
                try:
                    data = _http_get_json(
                        f"{cfg.gelbooru_url}/index.php?{urllib.parse.urlencode(params)}",
                        {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": cfg.gelbooru_url + "/"},
                    )
                    rows = data.get("tag", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    if isinstance(rows, dict):
                        rows = [rows]
                    for r in rows if isinstance(rows, list) else []:
                        if isinstance(r, dict) and r.get("name"):
                            nm = str(r["name"]).strip().lower()
                            _TAG_CAT_CACHE[nm] = int(r.get("type") if r.get("type") is not None else (r.get("category") or 0))
                except Exception:
                    break
        for t in unknown:
            _TAG_CAT_CACHE.setdefault(t, 0)

    chars = [t for t in uniq_tags if _TAG_CAT_CACHE.get(t) == 4]
    cps = [t for t in uniq_tags if _TAG_CAT_CACHE.get(t) == 3]
    arts = [t for t in uniq_tags if _TAG_CAT_CACHE.get(t) == 1]
    if chars and not str(post.get("tag_string_character") or "").strip():
        post["tag_string_character"] = " ".join(chars)
    if cps:
        existing_cps = str(post.get("tag_string_copyright") or "").split()
        merged_cps = list(dict.fromkeys(existing_cps + cps))
        post["tag_string_copyright"] = " ".join(merged_cps)
    if arts and not str(post.get("tag_string_artist") or "").strip():
        post["tag_string_artist"] = " ".join(arts)


def _apply_post_character_label(cfg: Config, item: "Picked", fallback_tag: str = "") -> None:
    """Label a tag/series-picked post with its actual character(s) and series—never the focus search tag."""
    _enrich_post_tag_categories(cfg, item.post)
    post_chars = str(item.post.get("tag_string_character") or "").split()
    if post_chars:
        non_mascots = [c for c in post_chars if not is_mascot_tag(cfg, c)]
        chosen_list = non_mascots if non_mascots else post_chars
        item.tag = chosen_list[0]
        item.char_tag = " + ".join(pretty_name(c) for c in chosen_list[:3])
    else:
        item.tag = ""
        item.char_tag = ""


def reattribute_mascot(cfg: Config, item: "Picked") -> None:
    """A post found under a mascot (e.g. Pochita) that also tags exactly one real character (Power wearing a
    Pochita shirt) is credited to that character: hashtag and series hashtag follow her, not the mascot."""
    if not cfg.mascots or not is_mascot_tag(cfg, item.tag):
        return
    chars = str(item.post.get("tag_string_character") or "").lower().split()
    real = [c for c in chars if not is_mascot_tag(cfg, c)]
    if len(real) == 1:
        log(f"[INFO] post {shown_post_id(item.post)} found under {item.tag} also shows {real[0]}; credited to {real[0]}")
        item.tag = real[0]
        item.char_tag = pretty_name(real[0])


def hashtag(char_tag: str) -> str:
    return "#" + re.sub(_NONWORD_RE, "", pretty_name(char_tag))


def _char_hashtags(char_tag: str) -> List[str]:
    if " + " in char_tag:
        return [h for part in char_tag.split(" + ") for h in ([hashtag(part)] if part.strip() else []) if h != "#"]
    h = hashtag(char_tag)
    return [h] if h != "#" else []


def series_hashtag(char_tag: str) -> str:
    """'reze_(chainsaw_man)' -> '#chainsaw_man'; tags without a '(series)' suffix give ''."""
    m = re.search(r"_\(([^()]+)\)$", char_tag)
    name = re.sub(_NONWORD_RE, "_", m.group(1)).strip("_").lower() if m else ""
    return "#" + name if name else ""


def item_series_hashtag(it: "Picked", cfg: Optional[Config] = None) -> str:
    """Series hashtag for one picked image: '(series)' suffix, copyright tag, or Genshin fallback if preset=genshin."""
    tag = series_hashtag(it.tag)
    if tag:
        return tag
    copyrights = str(it.post.get("tag_string_copyright") or "").split()
    if copyrights:
        real_cps = [c for c in copyrights if c.lower() != "original"]
        chosen_cp = real_cps[0] if real_cps else copyrights[0]
        return "#" + re.sub(_NONWORD_RE, "_", chosen_cp).strip("_").lower()
    if cfg is not None and cfg.bot_preset == "genshin" and it.char_tag.lower() in GENSHIN_LOWER:
        return "#genshin_impact"
    return ""


def _hashtag_key(tag: str) -> str:
    return re.sub(_NONWORD_RE, "", tag.lower()) or tag.lower()      # #ChainsawMan == #chainsaw_man


def item_series_hashtags(it: "Picked", cfg: Optional[Config] = None) -> List[str]:
    """Every series hashtag this one image really belongs to (never the whole focus list).

    Sources, in order: the '(series)' suffix of its tag, then its own copyright tags that are in the focus'
    series list, and only when neither exists the old single-series fallback (first copyright / Genshin)."""
    out: List[str] = []
    suffix = series_hashtag(it.tag)
    if suffix:
        out.append(suffix)
    copyrights = str(it.post.get("tag_string_copyright") or "").split()
    real = [c for c in copyrights if c.lower() != "original"]
    if cfg is not None and cfg.series_tags:
        out += ["#" + re.sub(_NONWORD_RE, "_", c).strip("_").lower() for c in real if copyright_matches([c], cfg.series_tags)]
    if not out:
        single = item_series_hashtag(it, cfg)
        if single:
            out.append(single)
    return list(dict.fromkeys(out))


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
        raw_url = post_url_for(cfg, it.post)
        url = html.escape(raw_url, quote=True)
        links.append(f'<a href="{url}">{label}</a>')
    return ("🎨 " + " · ".join(links)) if links else ""


def make_caption(cfg: Config, items: List[Picked], prefix: str = "", headline: str = "") -> str:
    """HTML caption: '#Mualani #HuTao #Reze #genshin_impact #chainsaw_man' (+ '🎨 artist links').
    Series tags appear only for series present; `prefix` (e.g. '🎂') goes in front."""
    _SMART_CTX.items = (time.time(), list(items))              # the send that follows is remembered for learning
    parts = ([prefix] if prefix else []) + [h for i in items for h in _char_hashtags(i.char_tag)]
    per_item = [item_series_hashtags(i, cfg) for i in items]
    parts += [t for tags in per_item for t in tags]
    # DEFAULT_HASHTAGS is auto-filled with every series of the focus. Tags that are just those series belong only on
    # posts that really are from them (added above); other default hashtags (e.g. #Official) go on every post.
    focus_keys = {_hashtag_key(_tag_to_hashtag(sr)) for sr in cfg.series_tags}
    parts += [t for t in cfg.default_hashtags.split() if _hashtag_key(t) not in focus_keys]
    if len(cfg.series_tags) == 1 and any(not tags for tags in per_item):
        parts.append(_tag_to_hashtag(cfg.series_tags[0]))              # one-series focus: unambiguous, tag it
    parts += cfg.hashtags.split()
    seen: Set[str] = set()
    out = []
    for t in parts:
        key = re.sub(_NONWORD_RE, "", t.lower()) or t.lower()      # #ChainsawMan == #chainsaw_man
        if t and key not in seen:
            seen.add(key)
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
                files.append((f"f{i}", f"{post_file_stem(it.post)}.{it.ext}", it.path))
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
                }, [(kind, f"{post_file_stem(it.post)}.{it.ext}", it.path)])
                hist.add(it.pid, it.md5)
                sent += 1
            except TelegramError as exc:
                if _is_permanent_media_error(exc):
                    log(f"[WARN] post {shown_post_id(it.post)} rejected as invalid media ({exc.desc}); won't retry it")
                    hist.add(it.pid, it.md5)
                else:
                    log(f"[WARN] post {shown_post_id(it.post)} not sent ({exc.desc}); keeping eligible for retry")
    return sent


def order_posts(
    cfg: Config,
    posts: List[dict],
    recent_artists: Optional[Set[str]] = None,
    preferred_artists: Optional[Set[str]] = None,
) -> List[dict]:
    """Random order biased towards quality score + artist diversity (SCORE_WEIGHT=0 -> uniform)."""
    posts = list(posts)
    if cfg.score_power <= 0 and not recent_artists and not preferred_artists and not (cfg.smart_quality or cfg.smart_learning):
        random.shuffle(posts)
        return posts

    def key(p: dict) -> float:
        w = score_post_quality(p, cfg, recent_artists=recent_artists, preferred_artists=preferred_artists)
        return random.random() ** (1.0 / w)

    return sorted(posts, key=key, reverse=True)


# A source that keeps coming up empty for a tag is skipped for a while (saves traffic on capped hosts).
_SRC_MISSES: Dict[Tuple[str, str], List[float]] = {}      # (source, tag) -> [consecutive misses, skip until]
_SRC_MISS_LIMIT = 3
_SRC_SKIP_SECS = 3 * 3600


def _order_for_tag(tag: str, order: List[str]) -> List[str]:
    now = time.time()
    keep = [s_ for s_ in order if _SRC_MISSES.get((s_, tag), [0, 0.0])[1] <= now]
    return keep or order                                  # never skip every source


def _note_source_result(tag: str, source: str, hit: bool) -> None:
    key = (source, tag)
    if hit:
        _SRC_MISSES.pop(key, None)
        return
    fetched = int(_LAST_REJECT_STATS.get("_fetched", 0))
    wrong_gender = sum(int(_LAST_REJECT_STATS.get(k, 0)) for k in (
        "male_batch_has_female", "male_batch_not_male", "female_batch_has_male", "female_batch_not_female"))
    if fetched and wrong_gender * 2 >= fetched:
        return                                            # a gender mismatch is batch-specific, not the source's fault
    rec = _SRC_MISSES.setdefault(key, [0, 0.0])
    rec[0] += 1
    if rec[0] >= _SRC_MISS_LIMIT:
        rec[0], rec[1] = 0, time.time() + _SRC_SKIP_SECS
        log(f"[INFO] {source} gave nothing usable for '{tag}' {_SRC_MISS_LIMIT} times in a row; "
            f"skipping it for that tag for {_SRC_SKIP_SECS // 3600}h")


_LAST_REJECT_STATS: Dict[str, int] = {}          # reason -> count (plus "_fetched") of the most recent empty _pick_from
_LAST_REJECTS: Dict[str, str] = {"text": ""}     # why the most recent _pick_from found nothing (for log lines)


def _no_pick_note() -> str:
    return f" ({_LAST_REJECTS['text']})" if _LAST_REJECTS.get("text") else ""


def _pick_from(cfg: Config, hist: History, claimed: Set[int], posts: List[dict],
               tmp_root: Path, label: str, tag: str = "",
               own_tags: Optional[Set[str]] = None, pfilters: Optional[dict] = None,
               recent_artists: Optional[Set[str]] = None,
               state: Optional[State] = None, series_check: bool = False,
               batch_gender: str = "", used_tags: Optional[Set[str]] = None,
               required_series: Optional[List[str]] = None,
               require_variants: bool = False) -> Optional[Picked]:
    pref_artists = pfilters.get("preferred_artists") if pfilters else None
    rej: Dict[str, int] = {}
    _LAST_REJECTS["text"] = f"fetched {len(posts)}" if posts else "source returned 0 posts"
    for post in order_posts(cfg, posts, recent_artists=recent_artists, preferred_artists=pref_artists):
        if require_variants and not _has_variants(post):
            rej["no_variants"] = rej.get("no_variants", 0) + 1
            continue
        if not post_is_acceptable(cfg, hist, claimed, post, own_tags, pfilters=pfilters, state=state,
                                  series_check=series_check, batch_gender=batch_gender, used_tags=used_tags,
                                  required_series=required_series, rej=rej):
            continue
        variant = choose_variant(cfg, post, pfilters=pfilters)
        if not variant:
            rej["unusable_file_or_aspect"] = rej.get("unusable_file_or_aspect", 0) + 1
            continue
        url, ext = variant
        dest = tmp_root / f"{int(post['id'])}.{ext}"
        try:
            download_file(cfg, url, dest, cfg.max_bytes)
        except TooBig as exc:
            log(f"[SKIP] post {shown_post_id(post)} too large ({exc})")
            rej["too_large"] = rej.get("too_large", 0) + 1
            continue
        except Exception as exc:
            log(f"[WARN] post {shown_post_id(post)}: {exc}")
            rej["download_failed"] = rej.get("download_failed", 0) + 1
            continue
        claimed.add(int(post["id"]))
        source = str(post.get("_source") or "danbooru")
        log(f"[PICK] {label} -> post {shown_post_id(post)} via {source} ({dest.stat().st_size // 1024} KB)")
        return Picked(post, label, dest, ext, tag)
    _LAST_REJECT_STATS.clear()
    _LAST_REJECT_STATS.update(rej)
    _LAST_REJECT_STATS["_fetched"] = len(posts)
    if rej:
        top = ", ".join(f"{k} {v}" for k, v in sorted(rej.items(), key=lambda kv: -kv[1]))
        _LAST_REJECTS["text"] = f"fetched {len(posts)}; rejected: {top}"
    return None


def _pick_from_active_sources(
    cfg: Config, hist: History, claimed: Set[int], tmp_root: Path,
    label: str, tag: str, query_tag: str, sources: List[str],
    own_tags: Optional[Set[str]] = None, pfilters: Optional[dict] = None,
    recent_artists: Optional[Set[str]] = None, state: Optional[State] = None,
    series_check: bool = False, batch_gender: str = "",
    used_tags: Optional[Set[str]] = None, narrow: str = "",
    required_series: Optional[List[str]] = None,
    require_variants: bool = False,
) -> Optional[Picked]:
    """Try each active source until one yields a downloadable post that passes local filters."""
    order = _order_for_tag(query_tag, _source_chain(cfg, sources))
    for index, source in enumerate(order):
        source_query, extra_tags = split_group_query(query_tag) if _norm_source(source) == "danbooru" else (query_tag, [])
        try:
            posts = fetch_source_posts(cfg, source, source_query, narrow, pfilters=pfilters, batch_gender=batch_gender)
        except Exception as exc:
            log(f"[WARN] source {source} failed for '{source_query}': {exc}")
            if index + 1 < len(order):
                time.sleep(0.5)
            continue
        if extra_tags:
            posts = filter_extra_tags(posts, extra_tags)
        item = _pick_from(
            cfg, hist, claimed, posts, tmp_root, label, tag, own_tags,
            pfilters=pfilters, recent_artists=recent_artists, state=state,
            series_check=series_check, batch_gender=batch_gender, used_tags=used_tags,
            required_series=required_series, require_variants=require_variants,
        )
        if not require_variants:                          # variant-only filtering says nothing about a source's health
            _note_source_result(source_query, source, bool(item))
        if item:
            return item
        suffix = _TRY_ANOTHER if index + 1 < len(order) else ""
        log(f"[INFO] source {source} had no acceptable post for '{source_query}'{_no_pick_note()}{suffix}")
        if index + 1 < len(order):
            time.sleep(0.5)
    return None


def run_once(cfg: Config, hist: History, dry_run: bool = False, state: Optional[State] = None,
             profile_override: str = "", count_override: int = 0, slot_time: str = "",
             source_override: str = "") -> int:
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
        active_sources = [source_override] if source_override else (list(cfg.sources) or ["danbooru"])

        eff_mode = str(prof.get("mode") or "auto")
        if eff_mode == "auto":
            if cfg.focus_items:
                eff_mode = "mixed"
            else:
                eff_mode = "tags" if cfg.bot_preset in ("tags", "all") else "characters"
        if eff_mode == "mixed" and cfg.focus_items and not prof.get("search_tags"):
            items_mix = list(cfg.focus_items)
            weights_mix = [max(0.01, float(it.get("weight", 1.0))) * smart_item_boost(cfg, it) for it in items_mix]
            mix_desc = ", ".join(f"{it['kind']}:{it['value']}({it['weight']:g})" for it in items_mix)
            gender = _pick_tag_batch_gender(cfg, pfilters, state)
            g_narrow = "1girl" if gender == "female" else ("1boy" if gender == "male" else "")
            log(f"[INFO] this batch: {gender} weighted focus mix [{mix_desc}] | profile={prof_name}")
            for _ in range(max(6, cfg.count * 3)):
                if len(picked) >= cfg.count or STOP.is_set():
                    break
                chosen_it = random.choices(items_mix, weights=weights_mix, k=1)[0]
                qtag = str(chosen_it["value"])
                ikind = str(chosen_it["kind"])
                ctag = qtag.split()[0]
                lbl = pretty_name(ctag)
                item = _pick_from_active_sources(
                    cfg, hist, claimed, tmp_root, lbl, ctag, qtag, active_sources,
                    pfilters=pfilters, recent_artists=recent_artists, state=state,
                    batch_gender=gender, narrow=g_narrow,
                    required_series=[ctag] if ikind == "series" else None,
                )
                if item:
                    if ikind in ("series", "tags"):
                        _apply_post_character_label(cfg, item, ctag)
                    reattribute_mascot(cfg, item)
                    recent_artists.update(str(item.post.get("tag_string_artist") or "").lower().split())
                    picked.append(item)
                time.sleep(1)
        elif eff_mode == "tags":
            gender = _pick_tag_batch_gender(cfg, pfilters, state)
            g_narrow = "1girl" if gender == "female" else ("1boy" if gender == "male" else "")
            if prof.get("search_tags"):
                base_st = list(prof.get("search_tags"))
                if prof_name == "landscapes" and cfg.series_tags:
                    search_tags = [f"{s} scenery" for s in cfg.series_tags]
                else:
                    search_tags = base_st
            elif cfg.search_tags:
                search_tags = list(cfg.search_tags)
            elif cfg.series_tags:
                search_tags = list(cfg.series_tags)
            else:
                search_tags = ["1girl"] if gender == "female" else (["1boy"] if gender == "male" else ["solo"])
            log(f"[INFO] this batch: {gender} profile '{prof_name}' ({len(search_tags)} tag query)")
            gender_flipped = False
            for _ in range(max(4, cfg.count * 2)):
                if len(picked) >= cfg.count or STOP.is_set():
                    break
                qtag = random.choice(search_tags)
                ctag = qtag.split()[0]
                lbl = pretty_name(ctag)
                source_order = _order_for_tag(qtag, _source_chain(cfg, active_sources))
                seen_posts = opposite = 0                  # across sources: how many posts, how many of the wrong gender
                opp_keys = ("male_batch_has_female", "male_batch_not_male") if gender == "male" \
                    else ("female_batch_has_male", "female_batch_not_female")
                for source_index, source in enumerate(source_order):
                    src_query, extra_tags = split_group_query(qtag) if _norm_source(source) == "danbooru" else (qtag, [])
                    try:
                        posts = fetch_source_posts(cfg, source, src_query, narrow=g_narrow, pfilters=pfilters, batch_gender=gender)
                    except Exception as exc:
                        log(f"[WARN] source {source} failed for '{qtag}': {exc}")
                        if source_index + 1 < len(source_order):
                            time.sleep(0.5)
                        continue
                    if extra_tags:
                        posts = filter_extra_tags(posts, extra_tags)
                    before = len(picked)
                    while len(picked) < cfg.count:
                        item = _pick_from(
                            cfg, hist, claimed, posts, tmp_root, lbl, ctag,
                            pfilters=pfilters, recent_artists=recent_artists, state=state,
                            batch_gender=gender,
                        )
                        if not item:
                            seen_posts += int(_LAST_REJECT_STATS.get("_fetched", 0))
                            opposite += sum(int(_LAST_REJECT_STATS.get(k, 0)) for k in opp_keys)
                            break
                        _apply_post_character_label(cfg, item, ctag)
                        reattribute_mascot(cfg, item)
                        recent_artists.update(str(item.post.get("tag_string_artist") or "").lower().split())
                        picked.append(item)
                    _note_source_result(qtag, source, len(picked) > before)
                    if len(picked) >= cfg.count:
                        break
                    if len(picked) == before:
                        log(f"[INFO] source {source} had no acceptable post for '{qtag}'{_no_pick_note()}"
                            + (_TRY_ANOTHER if source_index + 1 < len(source_order) else ""))
                    if source_index + 1 < len(source_order):
                        time.sleep(0.5)
                # This tag is mostly the other gender (e.g. couples or girls under a "male" batch): with
                # GENDER=random and nothing picked yet, switch the whole batch instead of failing every source.
                if (not picked and not gender_flipped and cfg.gender == "random" and gender in ("female", "male")
                        and seen_posts >= 20 and opposite * 2 >= seen_posts
                        and not (pfilters.get("require") or set()) & _GENDER_TAGS):
                    gender_flipped = True
                    gender = "male" if gender == "female" else "female"
                    g_narrow = "1girl" if gender == "female" else "1boy"
                    log(f"[INFO] '{qtag}' is mostly the other gender ({opposite}/{seen_posts} posts); "
                        f"switching this batch to {gender}")
                    if state is not None:
                        state.set("gender_streak", {"gender": gender, "count": 1})
                time.sleep(1)
        else:
            all_chars = apply_gender_overrides(cfg, get_characters(cfg))
            if not all_chars:
                log("[ERROR] no characters available")
                return 0
            gender = pick_run_gender(cfg, all_chars, state)
            labels = [
                l for l, v in all_chars.items()
                if (gender == "any" or (v["gender"] == gender and not (cfg.mascots and v.get("tags") and all(is_mascot_tag(cfg, t) for t in v["tags"]))))
            ]
            random.shuffle(labels)
            prof_note = f" | profile={prof_name}" if prof_name != "genshin" else ""
            log(f"[INFO] this batch: {gender} characters ({len(labels)} to choose from){prof_note}")
            used: Set[str] = set()
            used_tags: Set[str] = set()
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
                    item = _pick_from_active_sources(
                        cfg, hist, claimed, tmp_root, label, tag, tag, active_sources,
                        own_tags=set(all_chars[label]["tags"]), pfilters=pfilters,
                        recent_artists=recent_artists, state=state,
                        series_check=True, batch_gender=gender, used_tags=used_tags,
                    )
                    time.sleep(1)                         # be polite to Danbooru
                    if item:
                        break
                if item:
                    reattribute_mascot(cfg, item)
                    recent_artists.update(str(item.post.get("tag_string_artist") or "").lower().split())
                    picked.append(item)
                    used.add(label)
                    used.add(item.char_tag)
                    used_tags.update(t.lower() for t in all_chars[label]["tags"])
                    used_tags.add(item.tag.lower())

        if not picked:
            log("[WARN] nothing new to send this round")
            return 0
        if cfg.pixiv_albums and any(it.post.get("_source") == "pixiv" and _has_variants(it.post) for it in picked):
            expanded: List[Picked] = []
            for it in picked:
                if it.post.get("_source") == "pixiv" and _has_variants(it.post):
                    expanded.extend(_expand_variant_album(
                        cfg, hist, claimed, it, tmp_root, pfilters=pfilters, state=state,
                        max_items=cfg.pixiv_album_max))
                else:
                    expanded.append(it)
            picked = expanded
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
                    str(it.post.get("_source") or "danbooru"), it.post, it.tag, it.char_tag,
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


def variant_offsets(cfg: Config) -> List[int]:
    """Chronological minute offsets from VARIANT_HOUR (0 .. <1440), mirroring wallpaper_offsets."""
    n = cfg.variant_per_day
    return [i * 1440 // n for i in range(n)] if n > 0 else []


_RATING_ORDER = {"g": 0, "s": 1, "q": 2, "e": 3}


def _has_variants(post: dict) -> bool:
    src = str(post.get("_source") or "danbooru")
    if src == "pixiv":
        return len(post.get("_pixiv_pages") or []) >= 2         # the pages of one work are its variants
    if src == "wallhaven":
        return False
    return bool(post.get("parent_id") or post.get("has_children"))


def _raw_post_int(post: dict) -> int:
    try:
        return int(post.get("_raw_id") or post.get("id") or 0)
    except (TypeError, ValueError):
        return 0


def _fetch_variant_family(cfg: Config, post: dict) -> List[dict]:
    """Fetch the parent + child variant family for a Danbooru/Gelbooru/Moebooru post."""
    src = str(post.get("_source") or "danbooru")
    if src == "pixiv":
        return [post] + _pixiv_page_posts(post)
    if src == "wallhaven":
        return [post]
    raw_id = _raw_post_int(post)
    raw_parent = int(post.get("parent_id") or 0)
    root_raw = raw_parent if raw_parent > 0 else raw_id
    if not root_raw:
        return [post]
    rows: List[dict] = []
    try:
        if src == "danbooru":
            res = dan_get_json(cfg, _EP_POSTS, {
                "tags": f"parent:{root_raw}", "limit": "20", "only": POST_FIELDS,
            })
            for r in (res if isinstance(res, list) else []):
                if isinstance(r, dict) and r.get("id"):
                    r.setdefault("_source", "danbooru")
                    r.setdefault("_post_url", f"{cfg.danbooru}/posts/{int(r['id'])}")
                    rows.append(r)
        elif src in ("yandere", "konachan"):
            base = cfg.yandere_url if src == "yandere" else cfg.konachan_url
            params = {"tags": f"parent:{root_raw}", "limit": "20"}
            if src == "konachan" and cfg.konachan_login:
                params["login"] = cfg.konachan_login
                if cfg.konachan_api_key:
                    params["api_key"] = cfg.konachan_api_key
                elif cfg.konachan_password_hash:
                    params["password_hash"] = cfg.konachan_password_hash
            res = _http_get_json(
                f"{base}/post.json?{urllib.parse.urlencode(params)}",
                {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": base + "/"},
            )
            r_norm = {"s": "g", "q": "q", "e": "e"}
            for r in (res if isinstance(res, list) else []):
                if not isinstance(r, dict) or not r.get("id"):
                    continue
                furl = str(r.get("file_url") or "")
                ext = Path(urllib.parse.urlparse(furl).path).suffix.lstrip(".").lower() or str(r.get("file_ext") or "jpg")
                rows.append({
                    "id": _scoped_post_id(src, int(r["id"])),
                    "_raw_id": str(int(r["id"])),
                    "md5": str(r.get("md5") or ""),
                    "file_ext": ext,
                    "file_size": int(r.get("file_size") or 0),
                    "file_url": furl,
                    "large_file_url": str(r.get("sample_url") or r.get("jpeg_url") or furl),
                    "image_width": int(r.get("width") or 0),
                    "image_height": int(r.get("height") or 0),
                    "rating": r_norm.get(str(r.get("rating") or "s").lower(), "g"),
                    "score": int(r.get("score") or 0),
                    "tag_string": str(r.get("tags") or ""),
                    "tag_string_character": "",
                    "tag_string_copyright": _real_copyrights(cfg, r.get("tags")),
                    "tag_string_artist": str(r.get("author") or ""),
                    "is_deleted": str(r.get("status") or "") == "deleted",
                    "is_banned": False,
                    "parent_id": int(r.get("parent_id") or 0) or None,
                    "has_children": bool(r.get("has_children")),
                    "_source": src,
                    "_post_url": f"{base}/post/show/{int(r['id'])}",
                })
        elif src == "gelbooru":
            params = {
                "page": "dapi", "s": "post", "q": "index", "json": "1",
                "limit": "20", "tags": f"parent:{root_raw}",
            }
            if cfg.gelbooru_user_id and cfg.gelbooru_api_key:
                params["user_id"] = cfg.gelbooru_user_id
                params["api_key"] = cfg.gelbooru_api_key
            data = _http_get_json(
                f"{cfg.gelbooru_url}/index.php?{urllib.parse.urlencode(params)}",
                {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": cfg.gelbooru_url + "/"},
            )
            g_rows = data.get("post", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
            r_norm = {"general": "g", "safe": "g", "sensitive": "s", "questionable": "q", "explicit": "e", "g": "g", "s": "s", "q": "q", "e": "e"}
            for r in (g_rows if isinstance(g_rows, list) else []):
                if not isinstance(r, dict) or not r.get("id"):
                    continue
                furl = str(r.get("file_url") or "")
                ext = Path(urllib.parse.urlparse(furl).path).suffix.lstrip(".").lower() or "jpg"
                rows.append({
                    "id": _scoped_post_id("gelbooru", int(r["id"])),
                    "_raw_id": str(int(r["id"])),
                    "md5": str(r.get("md5") or ""),
                    "file_ext": ext,
                    "file_size": 0,
                    "file_url": furl,
                    "large_file_url": str(r.get("sample_url") or furl),
                    "image_width": int(r.get("width") or 0),
                    "image_height": int(r.get("height") or 0),
                    "rating": r_norm.get(str(r.get("rating") or "general").lower(), "g"),
                    "score": int(r.get("score") or 0),
                    "tag_string": str(r.get("tags") or ""),
                    "tag_string_character": "",
                    "tag_string_copyright": _real_copyrights(cfg, r.get("tags")),
                    "tag_string_artist": "",
                    "is_deleted": False,
                    "is_banned": False,
                    "parent_id": int(r.get("parent_id") or 0) or None,
                    "has_children": str(r.get("has_children") or "").strip().lower() in ("true", "1", "yes"),
                    "_source": "gelbooru",
                    "_post_url": f"{cfg.gelbooru_url}/index.php?page=post&s=view&id={int(r['id'])}",
                })
    except Exception as exc:
        log(f"[WARN] variant family lookup failed for post {shown_post_id(post)}: {exc}")
        return [post]

    by_id: Dict[int, dict] = {int(post["id"]): post}
    for r in rows:
        by_id.setdefault(int(r["id"]), r)
    family = list(by_id.values())
    family.sort(key=lambda p: (
        _RATING_ORDER.get(str(p.get("rating") or "g"), 9),
        0 if _raw_post_int(p) == root_raw else 1,
        _raw_post_int(p),
    ))
    return family


_VARIANT_JUNK_TAGS = {
    "duplicate", "resized", "cropped", "upscaled", "downscaled", "md5_mismatch", "revision",
    "bad_pixiv_id", "bad_id", "image_sample", "partial_scan", "scan_dust", "pixel_perfect_duplicate",
}
_VARIANT_IGNORE_TAGS = {"highres", "absurdres", "incredibly_absurdres", "lowres", "commentary",
                        "commentary_request", "translated", "english_commentary", "bad_id"}


def _variant_tagset(post: dict) -> Set[str]:
    return {t for t in str(post.get("tag_string") or "").lower().split() if t not in _VARIANT_IGNORE_TAGS}


def _same_file(a: Path, b: Path) -> bool:
    """True when two files have identical bytes."""
    try:
        if a.stat().st_size != b.stat().st_size:
            return False
        ha, hb = hashlib.sha256(), hashlib.sha256()
        for path, h in ((a, ha), (b, hb)):
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
        return ha.digest() == hb.digest()
    except OSError:
        return False


def _variant_is_real(seed_post: dict, kept: List[dict], sib: dict) -> bool:
    """False for copies that would look identical or chopped: duplicate/cropped/resized tags, a different
    canvas shape (a crop), or a sibling with the same rating and almost the same tags as one already kept."""
    st = _variant_tagset(sib)
    if st & _VARIANT_JUNK_TAGS:
        return False
    try:
        sa = float(seed_post.get("image_width") or 0) / max(1.0, float(seed_post.get("image_height") or 0))
        va = float(sib.get("image_width") or 0) / max(1.0, float(sib.get("image_height") or 0))
    except (TypeError, ValueError):
        return False
    if not sa or not va or abs(sa - va) / sa > 0.12:
        return False                                          # different shape = cropped version
    for other in [seed_post] + kept:
        if str(other.get("rating") or "g") != str(sib.get("rating") or "g"):
            continue
        if len(_variant_tagset(other) ^ st) < 3:
            return False                                      # same rating, near-identical tags
    return True


def _expand_variant_album(
    cfg: Config,
    hist: History,
    claimed: Set[int],
    seed: Picked,
    tmp_root: Path,
    pfilters: Optional[dict] = None,
    state: Optional[State] = None,
    batch_gender: str = "",
    tag_mode: bool = False,
    max_items: int = 0,
) -> List[Picked]:
    """Expand a picked post into a sorted 2..VARIANT_MAX paired variant album when valid siblings exist."""
    if not _has_variants(seed.post):
        return [seed]
    family = _fetch_variant_family(cfg, seed.post)
    if len(family) < 2:
        return [seed]
    v_filters = dict(pfilters) if pfilters else None
    if v_filters is not None:
        v_filters["min_score"] = min(int(v_filters.get("min_score") or 0), 0)
    max_v = max(2, min(10, int(max_items or cfg.variant_max or 4)))
    is_pixiv = str(seed.post.get("_source") or "") == "pixiv"
    root_raw = int(seed.post.get("parent_id") or 0) or _raw_post_int(seed.post)
    items: List[Picked] = [seed]
    for sib in family:
        if len(items) >= max_v:
            break
        if int(sib.get("id") or 0) == seed.pid:
            continue
        if not post_is_acceptable(
            cfg, hist, claimed, sib, None, pfilters=v_filters, state=state,
            series_check=False, batch_gender=batch_gender,
        ):
            continue
        if not is_pixiv and not _variant_is_real(seed.post, [it.post for it in items[1:]], sib):
            continue                                              # (pages of one Pixiv work always differ)
        variant = choose_variant(cfg, sib, pfilters=v_filters)
        if not variant:
            continue
        url, ext = variant
        dest = tmp_root / f"{int(sib['id'])}.{ext}"
        try:
            download_file(cfg, url, dest, cfg.max_bytes)
        except Exception as exc:
            log(f"[SKIP] variant post {shown_post_id(sib)}: {exc}")
            continue
        if any(_same_file(dest, it.path) for it in items):       # byte-identical copy under another post ID
            log(f"[SKIP] variant post {shown_post_id(sib)}: identical file to one already in the album")
            dest.unlink(missing_ok=True)
            continue
        claimed.add(int(sib["id"]))
        v_item = Picked(sib, seed.char_tag, dest, ext, seed.tag)
        if tag_mode:
            _apply_post_character_label(cfg, v_item)
        reattribute_mascot(cfg, v_item)
        items.append(v_item)
    if len(items) >= 2:
        items.sort(key=(lambda it: int(it.post.get("_page") or 0)) if is_pixiv else lambda it: (
            _RATING_ORDER.get(str(it.post.get("rating") or "g"), 9),
            0 if _raw_post_int(it.post) == root_raw else 1,
            _raw_post_int(it.post),
        ))
        log(f"[VARIANT] paired {len(items)} variant(s) for {items[0].char_tag or shown_post_id(items[0].post)}: "
            + ", ".join(shown_post_id(it.post) for it in items))
    return items


def run_variant(
    cfg: Config,
    hist: History,
    dry_run: bool = False,
    state: Optional[State] = None,
    query_override: str = "",
    source_override: str = "",
) -> int:
    """Independent paired variant album drop (like run_wallpaper), following universal focus/rating/gender."""
    tmp_root = cfg.data_dir / "tmp_var"
    shutil.rmtree(tmp_root, ignore_errors=True)
    tmp_root.mkdir(parents=True, exist_ok=True)
    orig_send_as = cfg.send_as
    try:
        if cfg.variant_send in ("photo", "document"):
            cfg.send_as = cfg.variant_send
        prof_name, prof = get_active_profile(cfg, state)
        pfilters = profile_filters(cfg, prof)
        claimed: Set[int] = set()
        raw_srcs = [source_override] if source_override else (list(cfg.variant_sources) or list(cfg.sources) or ["danbooru"])
        active_sources = [s for s in raw_srcs if s != "wallhaven"] or ["danbooru"]

        picked: List[Picked] = []
        if query_override.strip():
            qtag = _norm_tag(query_override)
            gender = _pick_tag_batch_gender(cfg, pfilters, state)
            g_narrow = "1girl" if gender == "female" else ("1boy" if gender == "male" else "")
            log(f"[VARIANT] searching '{qtag}' ({gender}) via {', '.join(active_sources)}")
            for _ in range(8):
                if STOP.is_set():
                    break
                item = _pick_from_active_sources(
                    cfg, hist, claimed, tmp_root, pretty_name(qtag), qtag, qtag, active_sources,
                    pfilters=pfilters, state=state, batch_gender=gender, narrow=g_narrow,
                    require_variants=True,
                )
                if item:
                    _apply_post_character_label(cfg, item)
                    reattribute_mascot(cfg, item)
                    v_items = _expand_variant_album(
                        cfg, hist, claimed, item, tmp_root, pfilters=pfilters,
                        state=state, batch_gender=gender, tag_mode=True,
                    )
                    if len(v_items) >= 2:
                        picked = v_items
                        break
                    item.path.unlink(missing_ok=True)
                time.sleep(1)
        else:
            eff_mode = str(prof.get("mode") or "auto")
            if eff_mode == "auto":
                if cfg.focus_items:
                    eff_mode = "mixed"
                else:
                    eff_mode = "tags" if cfg.bot_preset in ("tags", "all") else "characters"
            if eff_mode == "mixed" and cfg.focus_items and not prof.get("search_tags"):
                items_mix = list(cfg.focus_items)
                weights_mix = [max(0.01, float(it.get("weight", 1.0))) * smart_item_boost(cfg, it) for it in items_mix]
                gender = _pick_tag_batch_gender(cfg, pfilters, state)
                g_narrow = "1girl" if gender == "female" else ("1boy" if gender == "male" else "")
                log(f"[VARIANT] searching weighted focus mix ({gender}) | profile={prof_name}")
                for _ in range(12):
                    if STOP.is_set():
                        break
                    chosen_it = random.choices(items_mix, weights=weights_mix, k=1)[0]
                    qtag = str(chosen_it["value"])
                    ikind = str(chosen_it["kind"])
                    ctag = qtag.split()[0]
                    item = _pick_from_active_sources(
                        cfg, hist, claimed, tmp_root, pretty_name(ctag), ctag, qtag, active_sources,
                        pfilters=pfilters, state=state, batch_gender=gender, narrow=g_narrow,
                        required_series=[ctag] if ikind == "series" else None,
                        require_variants=True,
                    )
                    if item:
                        if ikind in ("series", "tags"):
                            _apply_post_character_label(cfg, item)
                        reattribute_mascot(cfg, item)
                        v_items = _expand_variant_album(
                            cfg, hist, claimed, item, tmp_root, pfilters=pfilters,
                            state=state, batch_gender=gender, tag_mode=(ikind in ("series", "tags")),
                        )
                        if len(v_items) >= 2:
                            picked = v_items
                            break
                        item.path.unlink(missing_ok=True)
                    time.sleep(1)
            elif eff_mode == "tags":
                gender = _pick_tag_batch_gender(cfg, pfilters, state)
                g_narrow = "1girl" if gender == "female" else ("1boy" if gender == "male" else "")
                if prof.get("search_tags"):
                    base_st = list(prof.get("search_tags"))
                    search_tags = [f"{s} scenery" for s in cfg.series_tags] if (prof_name == "landscapes" and cfg.series_tags) else base_st
                elif cfg.search_tags:
                    search_tags = list(cfg.search_tags)
                elif cfg.series_tags:
                    search_tags = list(cfg.series_tags)
                else:
                    search_tags = ["1girl"] if gender == "female" else (["1boy"] if gender == "male" else ["solo"])
                log(f"[VARIANT] searching tags ({gender}) | profile={prof_name}")
                for _ in range(10):
                    if STOP.is_set():
                        break
                    qtag = random.choice(search_tags)
                    ctag = qtag.split()[0]
                    item = _pick_from_active_sources(
                        cfg, hist, claimed, tmp_root, pretty_name(ctag), ctag, qtag, active_sources,
                        pfilters=pfilters, state=state, batch_gender=gender, narrow=g_narrow,
                        require_variants=True,
                    )
                    if item:
                        _apply_post_character_label(cfg, item)
                        reattribute_mascot(cfg, item)
                        v_items = _expand_variant_album(
                            cfg, hist, claimed, item, tmp_root, pfilters=pfilters,
                            state=state, batch_gender=gender, tag_mode=True,
                        )
                        if len(v_items) >= 2:
                            picked = v_items
                            break
                        item.path.unlink(missing_ok=True)
                    time.sleep(1)
            else:
                all_chars = apply_gender_overrides(cfg, get_characters(cfg))
                if not all_chars:
                    log("[WARN] variant drop skipped: no characters available")
                    return 0
                gender = pick_run_gender(cfg, all_chars, state)
                labels = [
                    l for l, v in all_chars.items()
                    if (gender == "any" or (v["gender"] == gender and not (cfg.mascots and v.get("tags") and all(is_mascot_tag(cfg, t) for t in v["tags"]))))
                ]
                random.shuffle(labels)
                log(f"[VARIANT] searching {gender} characters ({len(labels)} available) | profile={prof_name}")
                for label in labels[:18]:
                    if STOP.is_set():
                        break
                    tag = random.choice(list(all_chars[label]["tags"]))
                    item = _pick_from_active_sources(
                        cfg, hist, claimed, tmp_root, label, tag, tag, active_sources,
                        own_tags=set(all_chars[label]["tags"]), pfilters=pfilters,
                        state=state, series_check=True, batch_gender=gender,
                        require_variants=True,
                    )
                    if item:
                        reattribute_mascot(cfg, item)
                        v_items = _expand_variant_album(
                            cfg, hist, claimed, item, tmp_root, pfilters=pfilters,
                            state=state, batch_gender=gender, tag_mode=False,
                        )
                        if len(v_items) >= 2:
                            picked = v_items
                            break
                        item.path.unlink(missing_ok=True)
                    time.sleep(1)

        if len(picked) < 2:
            log("[WARN] no paired variant album found this time")
            return 0
        if dry_run:
            log(f"[DRY-RUN] would send {len(picked)} paired variant image(s); nothing sent or recorded")
            return len(picked)
        if cfg.approval_mode == "manual" and cfg.admin_ids and state is not None:
            n = _send_approval_previews(cfg, state, picked)
            log(f"[APPROVAL] sent {n}/{len(picked)} variant preview(s) to admin DM for approval")
            return 0
        if state is not None:
            qm = ContentQueue(state)
            engine = DeliveryEngine(cfg, hist, qm)
            claimed_pairs: List[Tuple[Picked, dict]] = []
            for it in picked:
                q_rec = qm.enqueue(
                    str(it.post.get("_source") or "danbooru"), it.post, it.tag, it.char_tag,
                    kind="post", mode=cfg.send_as,
                )
                claimed_q = qm.claim(q_rec["id"])
                if claimed_q is not None:
                    claimed_pairs.append((it, claimed_q))
            n = engine.deliver_post_batch(claimed_pairs, tmp_root)
            log(f"[DONE] sent {n}/{len(claimed_pairs)} paired variant image(s) to Telegram")
            return n
        n = send_batch(cfg, hist, picked)
        log(f"[DONE] sent {n}/{len(picked)} paired variant image(s) to Telegram")
        return n
    finally:
        cfg.send_as = orig_send_as
        shutil.rmtree(tmp_root, ignore_errors=True)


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
    name = re.sub(_NONWORD_RE, "", pretty_name(it.char_tag)) or "wallpaper"
    stem = f"{name}_{kind}_{post_file_stem(it.post)}"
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
            log(f"[SKIP] wallpaper post {shown_post_id(post)}: preview failed ({exc})")
            return None
    w, h = int(post.get("image_width") or 0), int(post.get("image_height") or 0)
    if orig_path.suffix.lstrip(".").lower() in ("jpg", "jpeg", "png") \
            and orig_path.stat().st_size <= limit and w + h <= 10000:   # a small original is its own preview
        return orig_path
    log(f"[SKIP] wallpaper post {shown_post_id(post)}: no usable preview")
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
                  state: Optional[State] = None, source_override: str = "") -> int:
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
                    log(f"[WALLPAPER] resumed queued post {shown_post_id(q_item.get('post') or {'id': q_item.get('post_id')})} cleanly")
            if resumed_sent >= target_count:
                return resumed_sent
            target_count -= resumed_sent
        labels = list(chars)
        if not labels:
            qtags = list(cfg.search_tags) or list(cfg.series_tags) or ["scenery"]
            chars = {pretty_name(t): {"tags": [t], "gender": "unknown"} for t in qtags}
            labels = list(chars)
        random.shuffle(labels)
        claimed: Set[int] = set()
        used: Set[str] = set()
        tries = 0
        wp_srcs = [source_override] if source_override else (list(cfg.wp_sources) or list(cfg.sources) or ["danbooru"])
        for label in labels:
            if len(picked) >= target_count or tries >= 30 or STOP.is_set():
                break
            tags = list(chars[label]["tags"])
            tag = random.choice(tags)
            tries += 1
            ordered_sources = _source_fallback_order(wp_srcs) or ["danbooru"]
            for source_index, wp_source in enumerate(ordered_sources):
                try:
                    posts = fetch_source_posts(cfg, wp_source, tag, wp_kind=kind)
                except Exception as exc:
                    log(f"[WARN] wallpaper source {wp_source} failed for '{tag}': {exc}")
                    if source_index + 1 < len(ordered_sources):
                        time.sleep(0.5)
                    continue
                found = False
                for post in order_posts(cfg, posts):
                    if label in used or not post_is_acceptable(cfg, hist, claimed, post, set(tags), state=state,
                                                               series_check=True):
                        continue
                    variant = wallpaper_variant(cfg, post, kind)
                    if not variant:
                        continue
                    url, ext = variant
                    dest = tmp_root / f"{int(post['id'])}.{ext}"
                    try:
                        download_file(cfg, url, dest, cfg.wp_max_bytes)
                    except Exception as exc:
                        log(f"[SKIP] wallpaper post {shown_post_id(post)}: {exc}")
                        continue
                    preview: Optional[Path] = None
                    if cfg.wp_send == "both":
                        preview = _wallpaper_preview(cfg, post, url, dest, tmp_root)
                        if preview is None:
                            dest.unlink(missing_ok=True)
                            continue
                    claimed.add(int(post["id"]))
                    used.add(label)
                    log(f"[WALLPAPER] {label} -> post {shown_post_id(post)} via {wp_source} ({dest.stat().st_size // 1024} KB)")
                    item = Picked(post, label, dest, ext, tag)
                    if not chars or cfg.bot_preset in ("tags", "all"):
                        _apply_post_character_label(cfg, item)
                    reattribute_mascot(cfg, item)
                    item.preview_path = preview
                    picked.append(item)
                    found = True
                    break
                if found:
                    break
                log(f"[INFO] wallpaper source {wp_source} had no acceptable post for '{tag}'"
                    + (_TRY_ANOTHER if source_index + 1 < len(ordered_sources) else ""))
                if source_index + 1 < len(ordered_sources):
                    time.sleep(0.5)
            time.sleep(1)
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
                q_rec = qm.enqueue(str(it.post.get("_source") or "danbooru"), it.post, it.tag, it.char_tag, kind="wallpaper", wp_kind=kind, mode=cfg.wp_send)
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


def birthday_labels(chars: Dict[str, dict], today_md: str, leap: bool, cfg: Optional[Config] = None) -> List[str]:
    """Labels of pool characters whose birthday is today (uses CUSTOM_BIRTHDAYS + built-in Genshin table if preset=genshin)."""
    wanted = {today_md} | ({"02-29"} if today_md == "02-28" and not leap else set())
    table: Dict[str, str] = {}
    if cfg is None or cfg.bot_preset == "genshin":
        table.update(BIRTHDAYS)
    if cfg is not None and cfg.custom_birthdays:
        table.update(cfg.custom_birthdays)
    names = {n for n, md in table.items() if md in wanted}
    series = cfg.series_tags if cfg is not None else None
    out = []
    for label, info in chars.items():
        tags = set(info["tags"])
        if label.lower() in names or any({default_tag(n, series), _norm_tag(n)} & tags for n in names):
            out.append(label)
    return out


def run_birthday(cfg: Config, hist: History, label: str, info: dict, state: Optional[State] = None,
                 kind_label: str = "birthday",
                 rating_plan: Optional[List[Tuple[List[str], int]]] = None,
                 source_override: str = "") -> int:
    tmp_root = cfg.data_dir / "tmp_bday"
    shutil.rmtree(tmp_root, ignore_errors=True)
    tmp_root.mkdir(parents=True, exist_ok=True)
    picked: List[Picked] = []
    orig_ratings = list(cfg.ratings)
    try:
        claimed: Set[int] = set()
        recent_artists: Set[str] = set()
        used_tags: Set[str] = set()
        _, prof = get_active_profile(cfg, state)
        pfilters = profile_filters(cfg, prof)
        tags = list(info["tags"])
        query_tags = list(info.get("_query_tags") or [])
        b_srcs = [source_override] if source_override else (list(cfg.sources) or ["danbooru"])
        use_series_check = (kind_label == "birthday") or (not query_tags and bool(info.get("_in_roster")))
        raw_gender = str(info.get("gender") or "").lower()
        batch_gender = raw_gender if (not query_tags and raw_gender in ("female", "male")) else ""
        default_ratings = list(pfilters["ratings"]) if pfilters.get("ratings") else list(cfg.ratings)
        plan = rating_plan if rating_plan else [(default_ratings, cfg.bday_count)]
        for seg_ratings, seg_cnt in plan:
            if STOP.is_set() or seg_cnt <= 0:
                continue
            cfg.ratings = list(seg_ratings)
            seg_pfilters = dict(pfilters)
            seg_pfilters["ratings"] = list(seg_ratings)
            seg_target = len(picked) + seg_cnt
            # If searching for explicit/questionable (or non-default ratings), let Danbooru filter by rating directly
            if seg_ratings and any(r in ("q", "e") for r in seg_ratings):
                narrow = f"rating:{','.join(seg_ratings)}"
            else:
                narrow = "solo" if "solo" in seg_pfilters["require"] else ""
            for _ in range(14):                              # random samples until this segment is full
                if len(picked) >= seg_target or STOP.is_set():
                    break
                own_tags = None if query_tags else set(tags)
                tag = ",".join(query_tags[:2]) if query_tags else random.choice(tags)
                source_order = _source_chain(cfg, b_srcs)
                for source_index, source in enumerate(source_order):
                    source_tag = (
                        ",".join(query_tags if source == "wallhaven" else query_tags[:2])
                        if query_tags else tag
                    )
                    try:
                        posts = fetch_source_posts(cfg, source, source_tag, "" if query_tags else narrow)
                    except Exception as exc:
                        log(f"[WARN] source {source} failed for '{source_tag}': {exc}")
                        if source_index + 1 < len(source_order):
                            time.sleep(0.5)
                        continue
                    if query_tags and source != "wallhaven" and len(query_tags) > 2:
                        extra = set(query_tags[2:])
                        posts = [p for p in posts if extra <= {t.lower() for t in str(p.get("tag_string") or "").split()}]
                    before = len(picked)
                    while len(picked) < seg_target:
                        item = _pick_from(
                            cfg, hist, claimed, posts, tmp_root, label, tag, own_tags,
                            pfilters=seg_pfilters, recent_artists=recent_artists, state=state,
                            series_check=use_series_check, batch_gender=batch_gender, used_tags=used_tags,
                        )
                        if not item:
                            break
                        if not query_tags:
                            prev_tag = item.tag
                            reattribute_mascot(cfg, item)
                            if item.tag != prev_tag:
                                used_tags.add(item.tag.lower())
                        recent_artists.update(str(item.post.get("tag_string_artist") or "").lower().split())
                        picked.append(item)
                    if len(picked) >= seg_target:
                        break
                    if len(picked) == before:
                        log(f"[INFO] source {source} had no acceptable post for '{source_tag}'{_no_pick_note()}"
                            + (_TRY_ANOTHER if source_index + 1 < len(source_order) else ""))
                    if source_index + 1 < len(source_order):
                        time.sleep(0.5)
                time.sleep(1)
        if not picked:
            log(f"[WARN] no images for {label}'s {kind_label}")
            return 0
        headline = cfg.bday_message.replace("{name}", label).replace("{date}", time.strftime("%B %d").replace(" 0", " "))
        if state is not None:
            qm = ContentQueue(state)
            engine = DeliveryEngine(cfg, hist, qm)
            claimed_pairs: List[Tuple[Picked, dict]] = []
            for it in picked:
                q_rec = qm.enqueue(str(it.post.get("_source") or "danbooru"), it.post, it.tag, it.char_tag, kind="post", mode=cfg.send_as)
                claimed_q = qm.claim(q_rec["id"])
                if claimed_q is not None:
                    claimed_pairs.append((it, claimed_q))
            n = engine.deliver_post_batch(claimed_pairs, tmp_root, headline=headline)
        else:
            n = send_batch(cfg, hist, picked, headline=headline)
        log(f"[DONE] {kind_label} for {label}: sent {n}/{len(picked)} image(s)")
        return n
    finally:
        cfg.ratings = orig_ratings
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
    if cfg.variant_per_day > 0 and not in_quiet_hours(cfg.quiet_hours) and schedule_due(state, "var", variant_offsets(cfg), cfg.variant_minute) and _retry_ok("var", tick):
        rem_day = _daily_remaining(cfg, state)
        if rem_day is not None and rem_day <= 0:
            log("[INFO] variant album drop deferred: global DAILY_POST_LIMIT reached")
        else:
            try:
                v_sent = run_variant(cfg, hist, state=state)
                if v_sent:
                    SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + v_sent
                    SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                    _bump_daily_posted(state, v_sent)
                    record_analytics(state, "published", v_sent, profile="variant")
                    mark_slot_done(state, "var", cfg.variant_minute)
            except Exception as exc:
                log(f"[ERROR] variant drop failed: {exc}")
    if cfg.birthdays:
        try:
            today = local_today()
            rec = state.get("bday")
            todays = sorted(birthday_labels(chars, time.strftime("%m-%d"), _is_leap(lt.tm_year), cfg))
            if not isinstance(rec, dict):
                # no record yet (first run, or a redeploy wiped data/): if the posting hour has already
                # passed today, assume today's birthdays were posted earlier instead of re-posting them
                rec = {"date": today, "done": todays if now_min >= cfg.bday_minute else []}
                state.set("bday", rec)
            elif rec.get("date") != today:
                rec = {"date": today, "done": []}
                state.set("bday", rec)
            if now_min >= cfg.bday_minute and any(
                    l not in rec["done"] for l in birthday_labels(chars, time.strftime("%m-%d"), _is_leap(lt.tm_year), cfg)
            ) and _retry_ok("bday", tick):
                for label in birthday_labels(chars, time.strftime("%m-%d"), _is_leap(lt.tm_year), cfg):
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
    tag_parts = (cfg.default_hashtags.split() if cfg.default_hashtags else ["#Official"]) + cfg.hashtags.split()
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


def _image_dimensions(path: Path) -> Tuple[int, int]:
    """Return (width, height) for PNG/JPEG using stdlib only, or (0, 0) if unknown."""
    import struct
    with open(path, "rb") as f:
        head = f.read(24)
        if len(head) >= 24 and head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] == b"\xff\xd8":
            f.seek(2)
            while True:
                b = f.read(1)
                if not b:
                    break
                if b != b"\xff":
                    continue
                while b == b"\xff":
                    b = f.read(1)
                if not b:
                    break
                marker = b[0]
                if marker in (0x00, 0x01, 0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                    continue
                seg_len_b = f.read(2)
                if len(seg_len_b) < 2:
                    break
                seg_len = struct.unpack(">H", seg_len_b)[0]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    sof = f.read(5)
                    if len(sof) == 5:
                        h, w = struct.unpack(">HH", sof[1:5])
                        return w, h
                    break
                if seg_len < 2:
                    break
                f.seek(seg_len - 2, 1)
    return 0, 0


def _download_hoyolab_image(url: str, dest: Path, max_bytes: int = 10 * 1024 * 1024) -> None:
    """Download an official HoYoLAB CDN image; auto-fallback to CDN-resized JPEG if it violates Telegram sendPhoto limits."""
    base_url = url.split("?", 1)[0]
    oss_resized = f"{base_url}?x-oss-process=image/resize,l_2560,m_lfit/format,jpg/quality,q_92"
    candidates = [base_url, oss_resized]
    if url != base_url and url != oss_resized:
        candidates.append(url)

    last_err: Optional[Exception] = None
    for idx, cand_url in enumerate(candidates):
        try:
            req = urllib.request.Request(
                cand_url,
                headers={"User-Agent": HOYOLAB_UA, "Referer": "https://www.hoyolab.com/"},
            )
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
            is_jpeg_or_png = head[:3] == b"\xff\xd8\xff" or head[:8] == b"\x89PNG\r\n\x1a\n"
            if not is_jpeg_or_png:
                raise IOError("not JPEG/PNG (likely WebP)")
            w, h = _image_dimensions(dest)
            if w and h and ((w + h) > 10000 or max(w / h, h / w) > 19.5):
                raise IOError(f"dimensions {w}x{h} exceed Telegram photo limit")
            return
        except Exception as exc:
            last_err = exc
            dest.unlink(missing_ok=True)
            if idx == 0:
                log(f"[INFO] HoYoLAB original rejected ({exc}); retrying CDN-resized JPEG")
    raise IOError(f"HoYoLAB image download failed: {last_err}")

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
                    safe_name = re.sub(_NONWORD_RE, "", title_val) or "birthday"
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
        probe_tag = (cfg.search_tags[0] if cfg.search_tags else (cfg.series_tags[0] if cfg.series_tags else "1girl"))
        rows = dan_get_json(cfg, _EP_POSTS, {"tags": probe_tag, "limit": "1", "only": "id"})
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

    When configured, the download must match the SHA-256 pin. It must also look like this script and compile.
    The old file is kept as <name>.py.bak, and any problem leaves the current version in place.
    """
    url = (os.environ.get("SELF_UPDATE_URL") or SELF_UPDATE_URL_DEFAULT).strip()
    expected_sha256 = (os.environ.get("SELF_UPDATE_SHA256") or "").strip().lower()
    me = Path(__file__).resolve()
    try:
        if expected_sha256 and not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
            raise ValueError("SELF_UPDATE_SHA256 must be a 64-character hexadecimal SHA-256")
        parsed_url = urllib.parse.urlsplit(url)
        if parsed_url.scheme != "https" or not parsed_url.hostname or parsed_url.username or parsed_url.password:
            raise ValueError("self-update URL must be an HTTPS URL without embedded credentials")
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read(5 * 1024 * 1024 + 1)
        if len(raw) > 5 * 1024 * 1024:
            raise ValueError("download is unexpectedly large")
        if expected_sha256 and not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), expected_sha256):
            raise ValueError("download SHA-256 does not match SELF_UPDATE_SHA256")
        text = raw.decode("utf-8").replace("\r\n", "\n")
        if "def main(" not in text or "danbooru-tg-bot" not in text:
            raise ValueError("download does not look like this script")
        compile(text, str(me), "exec")                       # refuse files with syntax errors
        files_to_install = []
        if _env_on("SAUCE_LOOKUP_ENABLED") and "from sauce_lookup import " in text:
            companion_url = urllib.parse.urlunsplit((
                parsed_url.scheme, parsed_url.netloc,
                parsed_url.path.rsplit("/", 1)[0] + "/sauce_lookup.py", "", "",
            ))
            companion_req = urllib.request.Request(
                companion_url, headers={"User-Agent": UA, "Cache-Control": "no-cache"}
            )
            with urllib.request.urlopen(companion_req, timeout=30) as r:
                companion_raw = r.read(2 * 1024 * 1024 + 1)
            if len(companion_raw) > 2 * 1024 * 1024:
                raise ValueError("sauce_lookup.py download is unexpectedly large")
            companion_text = companion_raw.decode("utf-8").replace("\r\n", "\n")
            if "class TelegramBot" not in companion_text or "def handle_inline_query" not in companion_text:
                raise ValueError("downloaded sauce_lookup.py does not look like the reverse-search module")
            companion_path = me.with_name("sauce_lookup.py")
            compile(companion_text, str(companion_path), "exec")
            old_companion = companion_path.read_text(encoding="utf-8").replace("\r\n", "\n") if companion_path.exists() else None
            if companion_text != old_companion:
                files_to_install.append((companion_path, companion_text))
        if text != me.read_text(encoding="utf-8").replace("\r\n", "\n"):
            files_to_install.append((me, text))
        if not files_to_install:
            return "current"
        staged = []
        try:
            for target, content in files_to_install:
                tmp = target.with_name(target.name + ".new")
                with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                    f.write(content)
                staged.append((target, tmp))
            for target, tmp in staged:
                if target.exists():
                    shutil.copy2(target, target.with_name(target.name + ".bak"))
                os.replace(tmp, target)
        finally:
            for _target, tmp in staged:
                tmp.unlink(missing_ok=True)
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

BACKUP_DATA_FILES = (_HISTORY_FILE, "state.json", "characters.json", "smart.json")
MAX_GIST_RESPONSE_BYTES = 25 * 1024 * 1024


def _read_bounded_response(response, max_bytes: int, expected_host: str) -> bytes:
    """Read a bounded HTTPS response and reject redirects outside its expected host."""
    final_url = urllib.parse.urlsplit(response.geturl())
    if final_url.scheme != "https" or (final_url.hostname or "").lower() != expected_host.lower():
        raise ValueError(f"unexpected response host: {final_url.hostname or 'unknown'}")
    declared = response.headers.get("Content-Length")
    if declared:
        try:
            too_large = int(declared) > max_bytes
        except ValueError as exc:
            raise ValueError("invalid Gist response Content-Length") from exc
        if too_large:
            raise ValueError("Gist response exceeds size limit")
    raw = response.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("Gist response exceeds size limit")
    return raw


def _gist_headers(cfg: Config) -> Dict[str, str]:
    return {
        "User-Agent": UA,
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {cfg.github_token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": _ACCEPT_JSON,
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
        gist = json.loads(_read_bounded_response(r, MAX_GIST_RESPONSE_BYTES, "api.github.com").decode("utf-8"))
    finfo = (gist.get("files") or {}).get(cfg.backup_gist_file)
    if not isinstance(finfo, dict):
        raise FileNotFoundError(f"'{cfg.backup_gist_file}' not found in Gist")
    if finfo.get("truncated") and finfo.get("raw_url"):
        raw_url = str(finfo["raw_url"])
        parsed_raw_url = urllib.parse.urlsplit(raw_url)
        if parsed_raw_url.scheme != "https" or (parsed_raw_url.hostname or "").lower() != "gist.githubusercontent.com":
            raise ValueError("Gist raw URL must use HTTPS on gist.githubusercontent.com")
        rreq = urllib.request.Request(raw_url, headers=_gist_headers(cfg))
        with urllib.request.urlopen(rreq, timeout=30) as rr:
            raw_text = _read_bounded_response(rr, MAX_GIST_RESPONSE_BYTES, "gist.githubusercontent.com").decode("utf-8")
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
    if (cfg.data_dir / _HISTORY_FILE).is_file():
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
    {"command": "variant", "description": "Send paired variant album: /variant [character|tag]"},
    {"command": "official", "description": "Check HoYoLAB official posts now"},
    {"command": "index", "description": "Publish/refresh channel #tag index"},
    {"command": "pause", "description": "Pause scheduled posting"},
    {"command": "resume", "description": "Resume scheduled posting"},
    {"command": "set", "description": "Live override any setting: /set <key> <value>"},
    {"command": "credentials", "description": "Manage booru API credentials and source URLs"},
    {"command": "env", "description": "Browse environment settings: /env [search]"},
    {"command": "health", "description": "Test Telegram and every image source"},
    {"command": "unset", "description": "Revert one setting to .env: /unset <key>"},
    {"command": "config", "description": "Interactive config browser & live overrides"},
    {"command": "resetconfig", "description": "Clear live overrides back to .env"},
    {"command": "fav", "description": "Favorites: /fav [add|del] <name> [w]"},
    {"command": "schedule", "description": "View daily schedule, quiet hours & limits"},
    {"command": "smart", "description": "What the bot learned from reactions; quality & timing"},
    {"command": "joins", "description": "Auto-approve channel join requests: /joins on|off"},
    {"command": "queue", "description": "View pending & failed content queue"},
    {"command": "retry", "description": "Retry all failed queue items"},
    {"command": "clearqueue", "description": "Clear pending content queue (with confirm)"},
    {"command": "skip", "description": "Skip the next scheduled slot"},
    {"command": "sources", "description": "Toggle image sources: /sources [use|add|del|wp]"},
    {"command": "focus", "description": "View/switch bot focus: /focus [add|del|weight|series|tags|genshin|all|reset]"},
                    {"command": "tag", "description": "Search tag catalogs: /tag [source] <query>"},
    {"command": "profiles", "description": "List content tag profiles"},
    {"command": "setprofile", "description": "Switch active profile: /setprofile <name>"},
    {"command": "char", "description": "Custom chars: /char [add|del|find] ..."},
    {"command": "logs", "description": "Show recent logs: /logs [count]"},
    {"command": "refreshchars", "description": "Rebuild character/gender cache"},
    {"command": "dryrun", "description": "Preview what /post would pick without sending"},
    {"command": "pool", "description": "Inspect/search cached character pool"},
    {"command": "birthdays", "description": "View or manage custom birthdays"},
    {"command": "genderfix", "description": "Fix character gender: /genderfix <name> <male|female>"},
    {"command": "mascot", "description": "Manage mascots: /mascot [add|del|clear] <tag>"},
    {"command": "filter", "description": "Add/remove require or exclude tags live"},
    {"command": "approvals", "description": "List pending manual approvals & uncertain writes"},
    {"command": "ban", "description": "Block Danbooru post: /ban <post_id>"},
    {"command": "unban", "description": "Unblock Danbooru post: /unban <post_id>"},
    {"command": "backup", "description": "Backup data/ to Gist + Telegram .zip"},
    {"command": "restore", "description": "Restore from Gist or backup .zip"},
    {"command": "update", "description": "Pull latest script & restart now"},
    {"command": "restart", "description": "Restart bot process"},
    {"command": "help", "description": "Interactive detailed command reference"},
]

_RATING_WORDS = {
    "general": "g", "safe": "g", "sfw": "g",
    "sensitive": "s", "questionable": "q", "explicit": "e",
}


# Env-only secrets/bootstrap keys (never stored in state.json or Gist/ZIP backups)
_ENV_ONLY_KEYS = {
    "telegram_bot_token", "token", "admin_user_id", "admin_ids",
    "danbooru_login", "danbooru_api_key", "login", "api_key",
    "gelbooru_user_id", "gelbooru_api_key", "konachan_login", "konachan_api_key",
    "konachan_password_hash", "wallhaven_api_key", "pixiv_refresh_token",
    "github_token", "self_update", "self_update_url", "self_update_sha256",
    "self_update_hours", "data_dir", "port", "run_mode", "publish",
    "telegram_api", "danbooru_url", "tz",
}

# Maps short keys AND exact .env variable names (lowercased) -> canonical override key
_OVERRIDE_ALIASES: Dict[str, str] = {
    # Schedule & delivery
    "interval": "interval", "interval_minutes": "interval",
    "count": "count", "images_per_run": "count",
    "schedule_slots": "schedule_slots", "slots": "schedule_slots",
    "quiet_hours": "quiet_hours",
    "daily_limit": "daily_limit", "daily_post_limit": "daily_limit",
    "missed_slot_policy": "missed_slot_policy",
    "send_as": "send_as",
    "approval_mode": "approval_mode", "approval": "approval_mode",
    "chat_id": "chat_id", "telegram_chat_id": "chat_id",
    "max_mb": "max_mb",
    "max_history": "max_history",
    # Focus & discovery
    "sources": "sources", "source": "sources",
    "wp_sources": "wp_sources", "wallpaper_sources": "wp_sources",
    "bot_preset": "bot_preset", "preset": "bot_preset",
    "series_tags": "series_tags", "series": "series_tags",
    "search_tags": "search_tags",
    "default_hashtags": "default_hashtags",
    "extra_hashtags": "extra_hashtags", "hashtags": "extra_hashtags",
    "active_profile": "active_profile", "profile": "active_profile",
    "discover_max_chars": "discover_max_chars",
    "characters": "characters", "only_chars": "characters",
    "mascots": "mascots", "mascot_tags": "mascots", "mascot": "mascots",
    "character_tags": "character_tags",
    "strict_char": "strict_char", "strict_character": "strict_char",
    # Filters & quality
    "rating": "rating", "ratings": "rating",
    "min_score": "min_score",
    "min_posts": "min_posts",
    "require_tags": "require_tags", "require": "require_tags",
    "exclude_tags": "exclude_tags", "exclude": "exclude_tags",
    "min_aspect": "min_aspect",
    "max_aspect": "max_aspect",
    "score_weight": "score_weight", "score_power": "score_weight",
    "artist_credit": "artist_credit",
    # Gender & favorites
    "gender": "gender",
    "female_chance": "female_chance",
    "male_chance": "male_chance",
    "max_streak": "max_streak", "gender_max_streak": "max_streak",
    "gender_overrides": "gender_overrides",
    "favorites": "favorites",
    "fav_chance": "fav_chance", "favorites_chance": "fav_chance",
    "fav_min": "fav_min", "favorites_min": "fav_min",
    "fav_max": "fav_max", "favorites_max": "fav_max",
    # Wallpapers
    "wp_per_day": "wp_per_day", "wallpaper_per_day": "wp_per_day",
    "wp_hour": "wp_hour", "wallpaper_hour": "wp_hour",
    "wp_type": "wp_type", "wallpaper_type": "wp_type",
    "wp_count": "wp_count", "wallpaper_count": "wp_count",
    "wp_send": "wp_send", "wallpaper_send": "wp_send",
    "wp_max_mb": "wp_max_mb", "wallpaper_max_mb": "wp_max_mb",
    "wp_min_px": "wp_min_px", "wallpaper_min_px": "wp_min_px",
    # Variant albums
    "variant_per_day": "variant_per_day", "variants_per_day": "variant_per_day",
    "variant_hour": "variant_hour", "variants_hour": "variant_hour",
    "variant_max": "variant_max", "variants_max": "variant_max",
    "variant_send": "variant_send",
    "variant_sources": "variant_sources",
    # Pixiv
    "pixiv_min_bookmarks": "pixiv_min_bookmarks", "pixiv_bookmarks": "pixiv_min_bookmarks",
    "pixiv_allow_ai": "pixiv_allow_ai", "pixiv_ai": "pixiv_allow_ai",
    "pixiv_albums": "pixiv_albums", "pixiv_album_max": "pixiv_album_max",
    "smart_learning": "smart_learning", "learning": "smart_learning",
    "smart_quality": "smart_quality", "quality": "smart_quality",
    "smart_timing": "smart_timing", "timing": "smart_timing",
    "auto_approve_joins": "auto_approve_joins", "joins": "auto_approve_joins", "auto_joins": "auto_approve_joins",
    "pixiv_tag_map": "pixiv_tag_map",
    "source_fallback": "source_fallback", "fallback": "source_fallback",
    # Birthdays & HoYoLAB
    "birthdays": "birthdays",
    "bday_hour": "bday_hour", "birthday_hour": "bday_hour",
    "bday_message": "bday_message", "birthday_message": "bday_message",
    "bday_count": "bday_count", "birthday_images": "bday_count",
    "custom_birthdays": "custom_birthdays",
    "hoyolab_official": "hoyolab_official",
    "hoyolab_birthdays": "hoyolab_birthdays",
    "hoyolab_calendars": "hoyolab_calendars",
    "hoyolab_specials": "hoyolab_specials",
    "hoyolab_wallpapers": "hoyolab_wallpapers",
    "hoyolab_uid": "hoyolab_uid",
    "hoyolab_interval": "hoyolab_interval", "hoyolab_interval_minutes": "hoyolab_interval",
    # Index & Backups
    "index_posts": "index_posts",
    "index_ids": "index_ids", "index_message_ids": "index_ids",
    "index_pin": "index_pin",
    "backup_hours": "backup_hours", "backup_interval_hours": "backup_hours",
    "backup_chat_id": "backup_chat_id",
    "backup_gist_id": "backup_gist_id",
    "backup_gist_file": "backup_gist_file",
}

_WAKE_TRIGGER_KEYS = {
    "interval", "schedule_slots", "quiet_hours", "wp_per_day", "wp_hour", "variant_per_day", "variant_hour",
    "birthdays", "bday_hour", "hoyolab_official", "hoyolab_interval", "backup_hours",
}

_BOOL_OVERRIDE_MAP: Dict[str, str] = {
    "smart_learning": "smart_learning",
    "smart_quality": "smart_quality",
    "smart_timing": "smart_timing",
    "auto_approve_joins": "auto_approve_joins",
    "pixiv_allow_ai": "pixiv_allow_ai",
    "pixiv_albums": "pixiv_albums",
    "source_fallback": "source_fallback",
    "strict_char": "strict_char",
    "artist_credit": "artist_credit",
    "birthdays": "birthdays",
    "hoyolab_official": "hoyolab_official",
    "hoyolab_birthdays": "hoyolab_birthdays",
    "hoyolab_calendars": "hoyolab_calendars",
    "hoyolab_specials": "hoyolab_specials",
    "hoyolab_wallpapers": "hoyolab_wallpapers",
    "index_posts": "index_posts",
    "index_pin": "index_pin",
}

_INT_OVERRIDE_SPECS: Dict[str, Tuple[str, int, int]] = {
    "interval": ("interval", 1, 1440),
    "count": ("count", 1, 10),
    "daily_limit": ("daily_limit", 0, 500),
    "max_history": ("max_history", 1000, 500000),
    "discover_max_chars": ("discover_max_chars", 5, 300),
    "min_score": ("min_score", -1000, 100000),
    "min_posts": ("min_posts", 0, 1000000),
    "female_chance": ("female_chance", 0, 100),
    "max_streak": ("gender_max_streak", 0, 100),
    "fav_chance": ("fav_chance", 0, 100),
    "fav_min": ("fav_min", 0, 10),
    "fav_max": ("fav_max", 0, 10),
    "wp_per_day": ("wp_per_day", 0, 6),
    "variant_per_day": ("variant_per_day", 0, 12),
    "variant_max": ("variant_max", 2, 10),
    "pixiv_min_bookmarks": ("pixiv_min_bookmarks", 0, 10 ** 7),
    "pixiv_album_max": ("pixiv_album_max", 2, 10),
    "wp_count": ("wp_count", 1, 5),
    "wp_min_px": ("wp_min_px", 0, 20000),
    "bday_count": ("bday_count", 1, 10),
    "hoyolab_interval": ("hoyolab_interval", 5, 1440),
}

_FLOAT_OVERRIDE_SPECS: Dict[str, Tuple[str, float, float]] = {
    "min_aspect": ("min_aspect", 0.05, 20.0),
    "max_aspect": ("max_aspect", 0.05, 20.0),
    "score_weight": ("score_power", 0.0, 10.0),
    "backup_hours": ("backup_hours", 0.0, 720.0),
}

_CHOICE_OVERRIDE_SPECS: Dict[str, Tuple[str, Tuple[str, ...]]] = {
    "missed_slot_policy": ("missed_slot_policy", ("skip", "latest", "catchup")),
    "send_as": ("send_as", ("photo", "document")),
    "approval_mode": ("approval_mode", ("auto", "manual")),
    "bot_preset": ("bot_preset", ("genshin", "series", "tags", "all", "characters")),
    "gender": ("gender", ("random", "female", "male", "any")),
    "wp_type": ("wp_type", ("pc", "mobile")),
    "wp_send": ("wp_send", ("both", "document")),
    "variant_send": ("variant_send", ("auto", "photo", "document")),
}

_SET_CATEGORY_KEYS: Dict[str, List[str]] = {
    "schedule": ["interval", "count", "schedule_slots", "quiet_hours", "daily_limit", "missed_slot_policy", "send_as", "approval_mode", "chat_id", "max_mb", "max_history"],
    "focus": ["bot_preset", "series_tags", "search_tags", "default_hashtags", "extra_hashtags", "active_profile", "discover_max_chars", "characters", "mascots", "character_tags", "strict_char"],
    "sources": ["sources", "source_fallback", "wp_sources", "variant_sources", "pixiv_min_bookmarks", "pixiv_allow_ai", "pixiv_albums", "pixiv_album_max", "pixiv_tag_map"],
    "filters": ["rating", "min_score", "min_posts", "require_tags", "exclude_tags", "min_aspect", "max_aspect", "score_weight", "artist_credit", "smart_quality", "smart_learning", "smart_timing"],
    "gender": ["gender", "female_chance", "male_chance", "max_streak", "gender_overrides", "favorites", "fav_chance", "fav_min", "fav_max"],
    "wallpaper": ["wp_per_day", "wp_hour", "wp_type", "wp_count", "wp_send", "wp_max_mb", "wp_min_px"],
    "variants": ["variant_per_day", "variant_hour", "variant_max", "variant_send", "variant_sources"],
    "events": ["birthdays", "bday_hour", "bday_message", "bday_count", "custom_birthdays", "hoyolab_official", "hoyolab_birthdays", "hoyolab_calendars", "hoyolab_specials", "hoyolab_wallpapers", "hoyolab_uid", "hoyolab_interval"],
    "system": ["index_posts", "index_ids", "index_pin", "backup_hours", "backup_chat_id", "backup_gist_id", "backup_gist_file"],
}


def apply_state_overrides(cfg: Config, state: State) -> None:
    """Restore base .env values, then apply all persisted live overrides from state.json onto cfg."""
    base = getattr(cfg, "_base_env", None)
    if isinstance(base, dict):
        for attr, val in base.items():
            if isinstance(val, (list, dict, set)):
                setattr(cfg, attr, copy.deepcopy(val))
            else:
                setattr(cfg, attr, val)
        cfg.max_attempts = cfg.count * 10
    else:
        base_f = getattr(cfg, "_base_focus", None)
        if isinstance(base_f, dict):
            cfg.bot_preset = str(base_f["bot_preset"])
            cfg.series_tags = list(base_f["series_tags"])
            cfg.search_tags = list(base_f["search_tags"])
            cfg.default_hashtags = str(base_f["default_hashtags"])

    # 1. Focus block (/focus command)
    foc = state.get("focus")
    if isinstance(foc, dict) and foc:
        if foc.get("bot_preset") in ("genshin", "series", "tags", "all", "characters", "mixed"):
            cfg.bot_preset = str(foc["bot_preset"])
        raw_items = foc.get("items")
        if isinstance(raw_items, list) and raw_items:
            norm_items: List[dict] = []
            for it in raw_items:
                if not isinstance(it, dict):
                    continue
                kind = str(it.get("kind") or "").strip().lower()
                val = str(it.get("value") or "").strip()
                try:
                    w = float(it.get("weight", 1.0))
                except (TypeError, ValueError):
                    w = 1.0
                if kind in ("series", "tags", "char") and val and w > 0:
                    norm_items.append({"kind": kind, "value": val, "weight": w})
            cfg.focus_items = norm_items
            if norm_items:
                cfg.series_tags = [_norm_tag(it["value"]) for it in norm_items if it["kind"] == "series"]
                cfg.search_tags = [it["value"] for it in norm_items if it["kind"] == "tags"]
        else:
            cfg.focus_items = []
        if not cfg.focus_items:
            if isinstance(foc.get("series_tags"), list):
                cfg.series_tags = [_norm_tag(str(t)) for t in foc["series_tags"] if str(t).strip()]
            if isinstance(foc.get("search_tags"), list):
                cfg.search_tags = [str(t).strip() for t in foc["search_tags"] if str(t).strip()]
        if "default_hashtags" in foc and isinstance(foc.get("default_hashtags"), str):
            cfg.default_hashtags = str(foc["default_hashtags"])
        elif cfg.series_tags:
            cfg.default_hashtags = " ".join(h for h in (_tag_to_hashtag(s) for s in cfg.series_tags) if h)

    # 2. General /set overrides
    ov = state.get("overrides")
    if isinstance(ov, dict):
        for k, (attr, lo, hi) in _INT_OVERRIDE_SPECS.items():
            if k in ov:
                try:
                    setattr(cfg, attr, max(lo, min(hi, int(ov[k]))))
                except (TypeError, ValueError):
                    pass
        for k, (attr, lo, hi) in _FLOAT_OVERRIDE_SPECS.items():
            if k in ov:
                try:
                    setattr(cfg, attr, max(lo, min(hi, float(ov[k]))))
                except (TypeError, ValueError):
                    pass
        for k, attr in _BOOL_OVERRIDE_MAP.items():
            if k in ov:
                if isinstance(ov[k], bool):
                    setattr(cfg, attr, ov[k])
                else:
                    pb = _parse_bool_str(str(ov[k]))
                    if pb is not None:
                        setattr(cfg, attr, pb)
        for k, (attr, choices) in _CHOICE_OVERRIDE_SPECS.items():
            if k in ov and str(ov[k]).strip().lower() in choices:
                setattr(cfg, attr, str(ov[k]).strip().lower())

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
        if "schedule_slots" in ov:
            cfg.schedule_slots = parse_schedule_slots(str(ov["schedule_slots"] or ""))
        if "quiet_hours" in ov:
            cfg.quiet_hours = parse_quiet_hours(str(ov["quiet_hours"] or ""))
        if "chat_id" in ov and str(ov["chat_id"]).strip():
            cfg.chat_id = str(ov["chat_id"]).strip()
        if "max_mb" in ov:
            try:
                mb = max(0.1, min(50.0, float(ov["max_mb"])))
                cfg.max_bytes = int(mb * 1024 * 1024)
            except (TypeError, ValueError):
                pass
        if "wp_max_mb" in ov:
            try:
                wmb = max(0.5, min(50.0, float(ov["wp_max_mb"])))
                cfg.wp_max_bytes = int(wmb * 1024 * 1024)
            except (TypeError, ValueError):
                pass
        if "wp_hour" in ov:
            wm = _parse_clock_str(str(ov["wp_hour"]))
            if wm is not None:
                cfg.wp_minute = wm
        if "variant_hour" in ov:
            vm = _parse_clock_str(str(ov["variant_hour"]))
            if vm is not None:
                cfg.variant_minute = vm
        if "bday_hour" in ov:
            bm = _parse_clock_str(str(ov["bday_hour"]))
            if bm is not None:
                cfg.bday_minute = bm
        if "bday_message" in ov and isinstance(ov["bday_message"], str) and ov["bday_message"].strip():
            cfg.bday_message = ov["bday_message"].strip()
        if "custom_birthdays" in ov:
            cfg.custom_birthdays = parse_custom_birthdays(str(ov["custom_birthdays"] or ""))
        if "pixiv_tag_map" in ov:
            cfg.pixiv_tag_map = parse_pixiv_tag_map(str(ov["pixiv_tag_map"] or ""))
        if "series_tags" in ov:
            raw_st = ov["series_tags"]
            if isinstance(raw_st, list):
                cfg.series_tags = [_norm_tag(str(t)) for t in raw_st if str(t).strip()]
            else:
                cfg.series_tags = [_norm_tag(t) for t in re.split(_LIST_SEP_RE, str(raw_st or "")) if t.strip()]
        if "search_tags" in ov:
            raw_qt = ov["search_tags"]
            if isinstance(raw_qt, list):
                cfg.search_tags = [str(t).strip() for t in raw_qt if str(t).strip()]
            else:
                cfg.search_tags = [t.strip() for t in re.split(_LIST_SEP_RE, str(raw_qt or "")) if t.strip()]
        if "default_hashtags" in ov:
            raw_dh = str(ov["default_hashtags"] or "").strip()
            cfg.default_hashtags = "" if raw_dh.lower() == "none" else (
                " ".join(t if t.startswith("#") else "#" + t for t in raw_dh.split()) if raw_dh else ""
            )
        if "extra_hashtags" in ov:
            raw_eh = str(ov["extra_hashtags"] or "").strip()
            cfg.hashtags = "" if raw_eh.lower() == "none" else raw_eh
        if "characters" in ov:
            raw_ch = str(ov["characters"] or "").strip()
            cfg.only_chars = [] if (not raw_ch or raw_ch.lower() == "none") else [c.strip() for c in raw_ch.split(",") if c.strip()]
        if "sources" in ov:
            parsed_srcs = parse_sources_list(",".join(ov["sources"]) if isinstance(ov["sources"], list) else str(ov["sources"] or ""))
            cfg.sources = parsed_srcs or ["danbooru"]
        if "wp_sources" in ov:
            raw_ws = ov["wp_sources"]
            ws_txt = ",".join(raw_ws) if isinstance(raw_ws, list) else str(raw_ws or "")
            cfg.wp_sources = [] if ws_txt.strip().lower() in ("", "none", "auto", "clear") else parse_sources_list(ws_txt)
        if "variant_sources" in ov:
            raw_vs = ov["variant_sources"]
            vs_txt = ",".join(raw_vs) if isinstance(raw_vs, list) else str(raw_vs or "")
            cfg.variant_sources = [] if vs_txt.strip().lower() in ("", "none", "auto", "clear") else parse_sources_list(vs_txt)
        if "mascots" in ov:
            raw_ms = ov["mascots"]
            parts = raw_ms if isinstance(raw_ms, list) else re.split(_LIST_SEP_RE, str(raw_ms or ""))
            cfg.mascots = [_norm_tag(str(t).strip().lstrip("#")) for t in parts
                           if str(t).strip().lstrip("#") and str(t).strip().lower() != "none"]
        if "character_tags" in ov:
            raw_ct = str(ov["character_tags"] or "").strip()
            cfg.base_alias_text = "" if raw_ct.lower() == "none" else raw_ct
        if "require_tags" in ov:
            raw_rq = str(ov["require_tags"] or "").strip()
            if not raw_rq or raw_rq.lower() == "none":
                cfg.require = set()
            else:
                toks = [t.strip().lower().replace(" ", "_") for t in raw_rq.split(",") if t.strip()]
                cfg.require = {t for t in toks if not t.startswith("-") and ":" not in t}
        if "exclude_tags" in ov:
            raw_ex = str(ov["exclude_tags"] or "").strip()
            if not raw_ex or raw_ex.lower() == "none":
                cfg.exclude = set()
            else:
                cfg.exclude = {t.strip().lower().replace(" ", "_") for t in raw_ex.split(",") if t.strip()}
        if "gender_overrides" in ov:
            raw_go = str(ov["gender_overrides"] or "").strip()
            cfg.gender_overrides = {} if (not raw_go or raw_go.lower() == "none") else parse_gender_overrides(raw_go)
        if "hoyolab_uid" in ov and str(ov["hoyolab_uid"]).strip():
            cfg.hoyolab_uid = str(ov["hoyolab_uid"]).strip()
        if "index_ids" in ov:
            raw_ii = str(ov["index_ids"] or "").strip()
            cfg.index_ids = [] if (not raw_ii or raw_ii.lower() == "none") else [int(x) for x in re.findall(r"\d+", raw_ii)]
        if "backup_chat_id" in ov:
            raw_bc = str(ov["backup_chat_id"] or "").strip()
            cfg.backup_chat_id = "" if raw_bc.lower() == "none" else raw_bc
        if "backup_gist_id" in ov:
            raw_bg = str(ov["backup_gist_id"] or "").strip()
            cfg.backup_gist_id = "" if raw_bg.lower() == "none" else raw_bg.rstrip("/").rsplit("/", 1)[-1]
        if "backup_gist_file" in ov and str(ov["backup_gist_file"]).strip():
            cfg.backup_gist_file = str(ov["backup_gist_file"]).strip()

    # Derived invariants
    cfg.max_attempts = cfg.count * 10
    if cfg.send_as == "photo":
        cfg.max_bytes = min(cfg.max_bytes, 10 * 1024 * 1024)
    if cfg.max_aspect < cfg.min_aspect:
        cfg.max_aspect = cfg.min_aspect

    # 3. Dedicated state sections (/fav, /char, /setprofile)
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


def _set_override(cfg: Config, state: State, key: str, value: str) -> Tuple[bool, str]:
    raw_k = key.strip().lower()
    raw_v = value.strip()
    v_low = raw_v.lower()

    if raw_k in _ENV_ONLY_KEYS:
        return False, (
            f"<code>{html.escape(key.strip())}</code> is an env-only secret/bootstrap setting "
            f"(never stored in <code>state.json</code> or backups). Change it in your host environment/<code>.env</code>."
        )

    k = _OVERRIDE_ALIASES.get(raw_k)
    if not k:
        cats = ", ".join(_SET_CATEGORY_KEYS.keys())
        return False, f"Unknown setting <code>{html.escape(key.strip())}</code>. Browse all settings with <code>/config</code> or <code>/set &lt;category&gt;</code> ({cats})."

    # Dedicated state-backed settings kept in sync with /setprofile and /fav
    if k == "active_profile":
        profs = get_profiles(state)
        if v_low not in profs:
            return False, f"Unknown profile <code>{html.escape(v_low)}</code>. Available: {', '.join(sorted(profs.keys()))}"
        state.set("active_profile", v_low)
        apply_state_overrides(cfg, state)
        return True, f"Updated <b>active_profile</b> → <code>{html.escape(v_low)}</code>"

    if k == "favorites":
        if v_low in ("none", "clear", "empty"):
            state.set("favorites_override", {})
            apply_state_overrides(cfg, state)
            return True, "Cleared <b>favorites</b> → <code>(none)</code>"
        parsed_fav = parse_favorites(raw_v)
        if not parsed_fav:
            return False, "favorites format: <code>furina=3, nahida=2</code> (or <code>none</code>)"
        state.set("favorites_override", parsed_fav)
        apply_state_overrides(cfg, state)
        return True, f"Updated <b>favorites</b> → <code>{len(parsed_fav)} character(s)</code>"

    ov = dict(state.get("overrides") or {})
    display_val = raw_v
    extra_note = ""

    if k == "male_chance":
        try:
            n = int(v_low)
        except ValueError:
            return False, "male_chance must be an integer 0..100"
        if not (0 <= n <= 100):
            return False, "male_chance must be 0..100"
        ov["female_chance"] = 100 - n
        k = "female_chance"
        display_val = f"{100 - n}% female ({n}% male)"
    elif k in _INT_OVERRIDE_SPECS:
        _, lo, hi = _INT_OVERRIDE_SPECS[k]
        try:
            n = int(v_low)
        except ValueError:
            return False, f"{k} must be an integer ({lo}..{hi})"
        if not (lo <= n <= hi):
            return False, f"{k} must be between {lo} and {hi}"
        ov[k] = n
        display_val = str(n)
    elif k in _FLOAT_OVERRIDE_SPECS:
        _, lo, hi = _FLOAT_OVERRIDE_SPECS[k]
        try:
            fv = float(v_low)
        except ValueError:
            return False, f"{k} must be a number ({lo:g}..{hi:g})"
        if not (lo <= fv <= hi):
            return False, f"{k} must be between {lo:g} and {hi:g}"
        ov[k] = fv
        display_val = f"{fv:g}"
    elif k in _BOOL_OVERRIDE_MAP:
        pb = _parse_bool_str(v_low)
        if pb is None:
            return False, f"{k} must be on/off (or true/false, 1/0)"
        ov[k] = pb
        display_val = "ON" if pb else "OFF"
    elif k in _CHOICE_OVERRIDE_SPECS:
        _, choices = _CHOICE_OVERRIDE_SPECS[k]
        if v_low not in choices:
            return False, f"{k} must be one of: {', '.join(choices)}"
        ov[k] = v_low
        display_val = v_low
    elif k == "rating":
        if v_low in ("any", "all"):
            ov["rating"] = "any"
            display_val = "any"
        else:
            parsed: List[str] = []
            for tok in re.split(r"[,\s]+", v_low):
                tok = _RATING_WORDS.get(tok, tok)
                if tok in ("g", "s", "q", "e") and tok not in parsed:
                    parsed.append(tok)
            if not parsed:
                return False, "rating must be g, s, q, e (comma-separated) or any"
            ov["rating"] = ",".join(parsed)
            display_val = ov["rating"]
    elif k == "schedule_slots":
        if v_low in ("none", "clear", "off"):
            ov["schedule_slots"] = ""
            display_val = "(disabled — using interval)"
        else:
            parsed_slots = parse_schedule_slots(raw_v)
            if not parsed_slots:
                return False, "schedule_slots format: <code>08:00=default:5, 20:00=highres:3</code> (or <code>none</code>)"
            ov["schedule_slots"] = raw_v
            display_val = ", ".join(f"{s['time']}={s['profile']}" + (f":{s['count']}" if s['count'] else "") for s in parsed_slots)
    elif k == "quiet_hours":
        if v_low in ("none", "clear", "off"):
            ov["quiet_hours"] = ""
            display_val = "(disabled)"
        else:
            qh = parse_quiet_hours(raw_v)
            if not qh:
                return False, "quiet_hours format: <code>23:00-07:00</code> (or <code>none</code>)"
            ov["quiet_hours"] = f"{_fmt_clock(qh[0])}-{_fmt_clock(qh[1])}"
            display_val = ov["quiet_hours"]
    elif k in ("wp_hour", "bday_hour", "variant_hour"):
        mins = _parse_clock_str(raw_v)
        if mins is None:
            return False, f"{k} must be a valid time like <code>09:00</code>, <code>8am</code>, or <code>21:30</code>"
        ov[k] = _fmt_clock(mins)
        display_val = ov[k]
    elif k in ("max_mb", "wp_max_mb"):
        lo = 0.1 if k == "max_mb" else 0.5
        try:
            fv = float(v_low)
        except ValueError:
            return False, f"{k} must be a number ({lo:g}..50)"
        if not (lo <= fv <= 50.0):
            return False, f"{k} must be between {lo:g} and 50 MB"
        ov[k] = fv
        display_val = f"{fv:g} MB"
    elif k == "chat_id":
        if not raw_v or (not raw_v.startswith("@") and not re.fullmatch(r"-?\d+", raw_v)):
            return False, "chat_id must be a @channel username or numeric chat ID (e.g. <code>-1001234567890</code>)"
        ov["chat_id"] = raw_v
        SESSION_STATS["chat_name"] = ""
        display_val = raw_v
    elif k in ("series_tags", "search_tags"):
        if v_low in ("none", "clear", "empty"):
            ov[k] = []
            display_val = "(none)"
        else:
            items = [_norm_tag(t) for t in re.split(_LIST_SEP_RE, raw_v) if t.strip()] if k == "series_tags" else [t.strip() for t in re.split(_LIST_SEP_RE, raw_v) if t.strip()]
            ov[k] = items
            display_val = ", ".join(items)
        if k == "series_tags":
            extra_note = "\nTip: run <code>/refreshchars</code> to rebuild the character pool for the new series."
    elif k in ("default_hashtags", "extra_hashtags"):
        if v_low in ("none", "clear", "empty"):
            ov[k] = ""
            display_val = "(none)"
        else:
            ov[k] = raw_v
            display_val = raw_v
    elif k == "sources":
        parsed_srcs = parse_sources_list(raw_v)
        if not parsed_srcs:
            return False, f"sources must include at least one of: {', '.join(VALID_SOURCES)}"
        ov["sources"] = parsed_srcs
        display_val = ", ".join(parsed_srcs)
    elif k in ("wp_sources", "variant_sources"):
        if v_low in ("none", "auto", "clear", "empty"):
            ov[k] = []
            display_val = "(follow SOURCES)"
        else:
            parsed_ws = parse_sources_list(raw_v)
            if not parsed_ws:
                return False, f"{k} must be from: {', '.join(VALID_SOURCES)} (or <code>auto</code>)"
            ov[k] = parsed_ws
            display_val = ", ".join(parsed_ws)
    elif k in ("characters", "mascots", "character_tags", "require_tags", "exclude_tags", "backup_chat_id", "backup_gist_id"):
        if v_low in ("none", "clear", "empty"):
            ov[k] = ""
            display_val = "(none)"
        else:
            ov[k] = raw_v
            display_val = raw_v
    elif k == "gender_overrides":
        if v_low in ("none", "clear", "empty"):
            ov["gender_overrides"] = ""
            display_val = "(none)"
        else:
            parsed_go = parse_gender_overrides(raw_v)
            if not parsed_go:
                return False, "gender_overrides format: <code>venti=male, klee=female</code> (or <code>none</code>)"
            ov["gender_overrides"] = raw_v
            display_val = ", ".join(f"{ck}={cv}" for ck, cv in sorted(parsed_go.items()))
    elif k == "custom_birthdays":
        if v_low in ("none", "clear", "empty"):
            ov["custom_birthdays"] = ""
            display_val = "(none)"
        else:
            parsed_cb = parse_custom_birthdays(raw_v)
            if not parsed_cb:
                return False, "custom_birthdays format: <code>Rem=02-02, Frieren=05-14</code> (or <code>none</code>)"
            ov["custom_birthdays"] = raw_v
            display_val = f"{len(parsed_cb)} birthday(s)"
    elif k == "pixiv_tag_map":
        if v_low in ("none", "clear", "empty"):
            ov["pixiv_tag_map"] = ""
            display_val = "(none)"
        else:
            parsed_pm = parse_pixiv_tag_map(raw_v)
            if not parsed_pm:
                return False, "pixiv_tag_map format: <code>furina=フリーナ; hu tao=胡桃</code> (or <code>none</code>)"
            ov["pixiv_tag_map"] = raw_v
            display_val = ", ".join(f"{a}={b}" for a, b in sorted(parsed_pm.items())[:6])
    elif k == "bday_message":
        if not raw_v:
            return False, "bday_message cannot be empty"
        ov["bday_message"] = raw_v
        display_val = raw_v
    elif k == "hoyolab_uid":
        if not raw_v.isdigit():
            return False, "hoyolab_uid must be a numeric HoYoLAB UID"
        ov["hoyolab_uid"] = raw_v
        display_val = raw_v
    elif k == "index_ids":
        if v_low in ("none", "clear", "empty"):
            ov["index_ids"] = ""
            display_val = "(none)"
        else:
            nums = re.findall(r"\d+", raw_v)
            if not nums:
                return False, "index_ids must be comma-separated message IDs (or <code>none</code>)"
            ov["index_ids"] = ",".join(nums)
            display_val = ov["index_ids"]
    elif k == "backup_gist_file":
        if not raw_v or "/" in raw_v or "\\" in raw_v:
            return False, "backup_gist_file must be a plain filename like <code>bot_backup.json</code>"
        ov["backup_gist_file"] = raw_v
        display_val = raw_v
    else:
        return False, f"Unsupported setting: <code>{html.escape(k)}</code>"

    state.set("overrides", ov)
    apply_state_overrides(cfg, state)
    if k in _WAKE_TRIGGER_KEYS:
        WAKE.set()
    return True, f"Updated <b>{html.escape(k)}</b> → <code>{html.escape(display_val)}</code>{extra_note}"


def _unset_override(cfg: Config, state: State, key: str) -> Tuple[bool, str]:
    raw_k = key.strip().lower()
    if raw_k in _ENV_ONLY_KEYS:
        return False, f"<code>{html.escape(key.strip())}</code> is env-only and has no live override."
    k = _OVERRIDE_ALIASES.get(raw_k)
    if not k:
        return False, f"Unknown setting <code>{html.escape(key.strip())}</code>."
    if k == "male_chance":
        k = "female_chance"

    changed = False
    if k == "active_profile":
        if state.get("active_profile") is not None:
            state.set("active_profile", None)
            changed = True
    elif k == "favorites":
        if state.get("favorites_override") is not None:
            state.set("favorites_override", None)
            changed = True
    else:
        ov = dict(state.get("overrides") or {})
        if k in ov:
            ov.pop(k, None)
            state.set("overrides", ov)
            changed = True
        if k in ("bot_preset", "series_tags", "search_tags", "default_hashtags"):
            foc = dict(state.get("focus") or {})
            if k in foc:
                foc.pop(k, None)
                state.set("focus", foc)
                changed = True

    if not changed:
        return False, f"<code>{html.escape(k)}</code> has no active live override (already using <code>.env</code>)."

    if k == "chat_id":
        SESSION_STATS["chat_name"] = ""
    apply_state_overrides(cfg, state)
    if k in _WAKE_TRIGGER_KEYS:
        WAKE.set()
    return True, f"Reverted <b>{html.escape(k)}</b> back to <code>.env</code> default."


def _char_pool_counts(cfg: Config) -> Tuple[int, int, int]:
    """Read cached character pool counts without making network calls."""
    cache = cfg.data_dir / "characters.json"
    try:
        data = json.loads(cache.read_text(encoding="utf-8"))
        chars = apply_gender_overrides(cfg, data.get("chars") or {})
        f = sum(1 for v in chars.values() if v.get("gender") == "female")
        m = sum(1 for v in chars.values() if v.get("gender") == "male")
        u = sum(1 for v in chars.values() if v.get("gender") not in ("female", "male", "mascot"))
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
    var_txt = f"{cfg.variant_per_day}/day" if cfg.variant_per_day else "OFF"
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
        f"Interval <b>{cfg.interval}m</b> · Wallpaper <b>{wp_txt}</b> · Variants <b>{var_txt}</b> · HoYoLAB <b>{hoyo_txt}</b>",
        "",
        "📊 <b>This session</b>",
        f"Sent <b>{SESSION_STATS['sent']}</b> · Batches <b>{SESSION_STATS['batches']}</b> · Errors <b>{SESSION_STATS['errors']}</b>",
        "",
        "📚 <b>Lifetime</b>",
        f"History <b>{len(hist.ids):,}</b> posts · Pool <b>{pool_txt}</b> · Favs <b>{len(cfg.favorites)}</b>",
        "",
        f"<i>Updated {time.strftime('%H:%M:%S %Z')}</i>",
    ])

    def _gbtn(mode: str, label: str) -> dict:
        if cfg.gender == mode:
            return {"text": f"{label} ✓", "callback_data": f"g:{mode}", "style": "primary"}
        return {"text": label, "callback_data": f"g:{mode}"}

    keyboard = {
        "inline_keyboard": [
            [
                _gbtn("random", "🎲 Random"),
                _gbtn("female", "👩 Female"),
                _gbtn("male", "👨 Male"),
            ],
            [
                {
                    "text": "▶️ Resume" if paused else "⏸ Pause",
                    "callback_data": "act:toggle_pause",
                    "style": "success" if paused else "danger",
                },
                {"text": "📤 Post Now", "callback_data": "act:post", "style": "primary"},
            ],
            [
                {"text": "🖼 Wallpaper", "callback_data": "act:wallpaper"},
                {"text": "🎭 Variant", "callback_data": "act:variant"},
                {"text": "✨ Official", "callback_data": "act:official"},
            ],
            [
                {"text": "⚙️ Config", "callback_data": "view:config"},
                {"text": "⭐ Favorites", "callback_data": "view:favs"},
                {"text": "📜 Logs", "callback_data": "view:logs"},
            ],
            [
                {"text": "🌐 Sources", "callback_data": "view:sources"},
                {"text": "🧾 Env", "callback_data": "view:env"},
                {"text": "🩺 Health", "callback_data": "act:health"},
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


_CONFIG_TABS = [
    ("schedule", "📅 Schedule"),
    ("focus", "🎯 Focus"),
    ("sources", "🌐 Sources"),
    ("filters", "🔍 Filters"),
    ("gender", "🎲 Gender"),
    ("wallpaper", "🖼 Wallpaper"),
    ("variants", "🎭 Variants"),
    ("events", "🎂 Events"),
    ("system", "🛠 System"),
    ("overrides", "⚡ Live"),
]


def _config_keyboard(cfg: Optional[Config] = None, state: Optional[State] = None, active: str = "") -> dict:
    def _btn(sec: str, label: str) -> dict:
        if active == sec:
            return {"text": f"{label} ✓", "callback_data": f"cfg:{sec}", "style": "primary"}
        return {"text": label, "callback_data": f"cfg:{sec}"}

    def _toggle_btn(text: str, cb: str, enabled: bool) -> dict:
        btn = {"text": text, "callback_data": cb}
        if enabled:
            btn["style"] = "success"
        return btn

    rows: List[List[dict]] = []
    if cfg is not None and state is not None:
        paused = bool(state.get("paused", False))
        if active == "schedule":
            next_send = "document" if cfg.send_as == "photo" else "photo"
            next_app = "manual" if cfg.approval_mode == "auto" else "auto"
            rows.append([
                {"text": f"📦 Send: {cfg.send_as} → {next_send}", "callback_data": f"cset:schedule:send_as:{next_send}"},
                {"text": f"🧐 Approval: {cfg.approval_mode} → {next_app}", "callback_data": f"cset:schedule:approval_mode:{next_app}"},
            ])
            rows.append([
                {
                    "text": "▶️ Resume Loop" if paused else "⏸ Pause Loop",
                    "callback_data": "cset:schedule:_pause:toggle",
                    "style": "success" if paused else "danger",
                },
                {"text": "⏭ Skip Next Slot", "callback_data": "cset:schedule:_skip:1"},
            ])
        elif active == "filters":
            r_cur = ",".join(cfg.ratings) if cfg.ratings else "any"
            def _rbtn(rval: str, lbl: str) -> dict:
                if r_cur == rval:
                    return {"text": f"{lbl} ✓", "callback_data": f"cset:filters:rating:{rval}", "style": "primary"}
                return {"text": lbl, "callback_data": f"cset:filters:rating:{rval}"}
            rows.append([_rbtn("g", "🟢 g"), _rbtn("s", "🟡 s"), _rbtn("q", "🟠 q"), _rbtn("g,s", "g,s"), _rbtn("any", "🌐 any")])
            sc_down = max(-1000, cfg.min_score - 5)
            sc_up = cfg.min_score + 5
            next_ac = "off" if cfg.artist_credit else "on"
            rows.append([
                {"text": f"⭐ Score -5 ({sc_down})", "callback_data": f"cset:filters:min_score:{sc_down}"},
                {"text": f"⭐ Score +5 ({sc_up})", "callback_data": f"cset:filters:min_score:{sc_up}"},
                _toggle_btn(f"🎨 Credit: {'ON' if cfg.artist_credit else 'OFF'}", f"cset:filters:artist_credit:{next_ac}", cfg.artist_credit),
            ])
            rows.append([
                _toggle_btn(f"🧪 Quality: {'ON' if cfg.smart_quality else 'OFF'}", f"cset:filters:smart_quality:{'off' if cfg.smart_quality else 'on'}", cfg.smart_quality),
                _toggle_btn(f"📈 Learning: {'ON' if cfg.smart_learning else 'OFF'}", f"cset:filters:smart_learning:{'off' if cfg.smart_learning else 'on'}", cfg.smart_learning),
                _toggle_btn(f"🕒 Timing: {'ON' if cfg.smart_timing else 'OFF'}", f"cset:filters:smart_timing:{'off' if cfg.smart_timing else 'on'}", cfg.smart_timing),
            ])
        elif active == "gender":
            def _gbtn(gval: str, lbl: str) -> dict:
                if cfg.gender == gval:
                    return {"text": f"{lbl} ✓", "callback_data": f"cset:gender:gender:{gval}", "style": "primary"}
                return {"text": lbl, "callback_data": f"cset:gender:gender:{gval}"}
            rows.append([_gbtn("random", "🎲 Random"), _gbtn("female", "👩 Female"), _gbtn("male", "👨 Male"), _gbtn("any", "🌐 Any")])
        elif active == "sources":
            nb_dn, nb_up = max(0, cfg.pixiv_min_bookmarks - 50), cfg.pixiv_min_bookmarks + 50
            rows.append([
                _toggle_btn(f"🔗 Fallback: {'ON' if cfg.source_fallback else 'OFF'}", f"cset:sources:source_fallback:{'off' if cfg.source_fallback else 'on'}", cfg.source_fallback),
                _toggle_btn(f"📚 Pixiv albums: {'ON' if cfg.pixiv_albums else 'OFF'}", f"cset:sources:pixiv_albums:{'off' if cfg.pixiv_albums else 'on'}", cfg.pixiv_albums),
                _toggle_btn(f"🤖 Pixiv AI: {'ON' if cfg.pixiv_allow_ai else 'OFF'}", f"cset:sources:pixiv_allow_ai:{'off' if cfg.pixiv_allow_ai else 'on'}", cfg.pixiv_allow_ai),
            ])
            rows.append([
                {"text": f"♥ Pixiv min -50 ({nb_dn})", "callback_data": f"cset:sources:pixiv_min_bookmarks:{nb_dn}"},
                {"text": f"♥ Pixiv min +50 ({nb_up})", "callback_data": f"cset:sources:pixiv_min_bookmarks:{nb_up}"},
            ])
            rows.append([{"text": "🌐 Source list…", "callback_data": "view:sources"}, {"text": "🔑 Credentials", "callback_data": "view:creds"}])
        elif active == "wallpaper":
            next_wt = "mobile" if cfg.wp_type == "pc" else "pc"
            next_ws = "document" if cfg.wp_send == "both" else "both"
            rows.append([
                {"text": f"🖥 WP Type: {cfg.wp_type} → {next_wt}", "callback_data": f"cset:wallpaper:wp_type:{next_wt}"},
                {"text": f"📎 WP Send: {cfg.wp_send} → {next_ws}", "callback_data": f"cset:wallpaper:wp_send:{next_ws}"},
            ])
        elif active == "variants":
            next_vd = 1 if cfg.variant_per_day == 0 else (2 if cfg.variant_per_day == 1 else 0)
            next_vs = {"auto": "photo", "photo": "document", "document": "auto"}.get(cfg.variant_send, "auto")
            vm_dn, vm_up = max(2, cfg.variant_max - 1), min(10, cfg.variant_max + 1)
            rows.append([
                {"text": f"🎭 Variants: {cfg.variant_per_day}/day → {next_vd}/day", "callback_data": f"cset:variants:variant_per_day:{next_vd}"},
                {"text": f"📦 Var Send: {cfg.variant_send} → {next_vs}", "callback_data": f"cset:variants:variant_send:{next_vs}"},
            ])
            rows.append([
                {"text": f"➖ Max {vm_dn}", "callback_data": f"cset:variants:variant_max:{vm_dn}"},
                {"text": f"➕ Max {vm_up}", "callback_data": f"cset:variants:variant_max:{vm_up}"},
                {"text": "🎭 Post one now", "callback_data": "act:variant"},
            ])
        elif active == "events":
            next_bd = "off" if cfg.birthdays else "on"
            next_hy = "off" if cfg.hoyolab_official else "on"
            rows.append([
                _toggle_btn(f"🎂 Birthdays: {'ON' if cfg.birthdays else 'OFF'}", f"cset:events:birthdays:{next_bd}", cfg.birthdays),
                _toggle_btn(f"✨ HoYoLAB: {'ON' if cfg.hoyolab_official else 'OFF'}", f"cset:events:hoyolab_official:{next_hy}", cfg.hoyolab_official),
            ])
        elif active == "system":
            next_ix = "off" if cfg.index_posts else "on"
            rows.append([
                _toggle_btn(f"📑 Index: {'ON' if cfg.index_posts else 'OFF'}", f"cset:system:index_posts:{next_ix}", cfg.index_posts),
                {"text": "🧹 Rebuild Chars", "callback_data": "act:refreshchars"},
                {"text": "💾 Backup Now", "callback_data": "act:backup"},
            ])
        elif active == "overrides":
            rows.append([{"text": "♻️ Reset All Live Overrides", "callback_data": "cset:overrides:_reset:ask", "style": "danger"}])

    rows.extend([
        [_btn("schedule", "📅 Schedule"), _btn("focus", "🎯 Focus"), _btn("sources", "🌐 Sources")],
        [_btn("filters", "🔍 Filters"), _btn("gender", "🎲 Gender"), _btn("wallpaper", "🖼 Wallpaper")],
        [_btn("variants", "🎭 Variants"), _btn("events", "🎂 Events"), _btn("system", "🛠 System")],
        [_btn("overrides", "⚡ Live Overrides")],
        [{"text": "⬅️ Back to Dashboard", "callback_data": "view:dash"}],
    ])
    return {"inline_keyboard": rows}


def _active_override_keys(state: State) -> Set[str]:
    ov = state.get("overrides") or {}
    keys = set(ov.keys()) if isinstance(ov, dict) else set()
    foc = state.get("focus") or {}
    if isinstance(foc, dict) and foc:
        for fk in ("bot_preset", "series_tags", "search_tags", "default_hashtags", "items"):
            if fk in foc:
                keys.add(fk)
    if state.get("active_profile"):
        keys.add("active_profile")
    if state.get("favorites_override") is not None:
        keys.add("favorites")
    return keys


def _build_config_view(cfg: Config, state: State, section: str = "overview") -> Tuple[str, dict]:
    sec = (section or "overview").strip().lower()
    if sec in ("sched", "delivery"):
        sec = "schedule"
    elif sec in ("filter", "quality", "tags"):
        sec = "filters"
    elif sec in ("fav", "favs", "favorites"):
        sec = "gender"
    elif sec in ("wp", "wallpapers"):
        sec = "wallpaper"
    elif sec in ("variant", "variants", "var"):
        sec = "variants"
    elif sec in ("source", "src", "pixiv", "fallback", "chain"):
        sec = "sources"
    elif sec in ("event", "bday", "birthdays", "hoyolab"):
        sec = "events"
    elif sec in ("sys", "backup", "backups", "index"):
        sec = "system"
    elif sec in ("live", "ov"):
        sec = "overrides"

    ov_keys = _active_override_keys(state)
    def _m(k: str) -> str:
        return " ⚡<i>(live)</i>" if k in ov_keys else ""
    def _b(v: bool) -> str:
        return "ON" if v else "OFF"
    def _e(v: object) -> str:
        return html.escape(str(v))

    ratings_txt = ",".join(cfg.ratings) if cfg.ratings else "any"
    slots_txt = ", ".join(f"{s['time']}={s['profile']}" + (f":{s['count']}" if s['count'] else "") for s in cfg.schedule_slots) if cfg.schedule_slots else "off (using interval)"
    qh_txt = f"{_fmt_clock(cfg.quiet_hours[0])}-{_fmt_clock(cfg.quiet_hours[1])}" if cfg.quiet_hours else "off"

    if sec == "schedule":
        lines = [
            "📅 <b>Config · Schedule &amp; Delivery</b>",
            "",
            f"• <code>interval</code> (<code>INTERVAL_MINUTES</code>): <b>{cfg.interval}</b> min{_m('interval')} — <i>1..1440</i>",
            f"• <code>count</code> (<code>IMAGES_PER_RUN</code>): <b>{cfg.count}</b> /batch{_m('count')} — <i>1..10</i>",
            f"• <code>schedule_slots</code> (<code>SCHEDULE_SLOTS</code>): <code>{_e(slots_txt)}</code>{_m('schedule_slots')}",
            f"• <code>quiet_hours</code> (<code>QUIET_HOURS</code>): <b>{_e(qh_txt)}</b>{_m('quiet_hours')} — <i>HH:MM-HH:MM or none</i>",
            f"• <code>daily_limit</code> (<code>DAILY_POST_LIMIT</code>): <b>{cfg.daily_limit or 'unlimited'}</b>{_m('daily_limit')} — <i>0..500 (0=off)</i>",
            f"• <code>missed_slot_policy</code>: <b>{_e(cfg.missed_slot_policy)}</b>{_m('missed_slot_policy')} — <i>skip | latest | catchup</i>",
            f"• <code>send_as</code> (<code>SEND_AS</code>): <b>{_e(cfg.send_as)}</b>{_m('send_as')} · <code>max_mb</code> (<code>MAX_MB</code>): <b>{cfg.max_bytes / 1048576:g} MB</b>{_m('max_mb')}",
            f"• <code>approval_mode</code>: <b>{_e(cfg.approval_mode)}</b>{_m('approval_mode')} — <i>auto | manual (DM preview)</i>",
            f"• <code>chat_id</code> (<code>TELEGRAM_CHAT_ID</code>): <code>{_e(cfg.chat_id)}</code>{_m('chat_id')}",
            f"• <code>max_history</code> (<code>MAX_HISTORY</code>): <b>{cfg.max_history:,}</b>{_m('max_history')} — <i>1000..500000</i>",
            "",
            "<b>Commands:</b> <code>/set interval 120</code> · <code>/set schedule_slots 08:00=default:5,20:00=highres:3</code> · <code>/unset quiet_hours</code>",
        ]
    elif sec == "focus":
        st_txt = ", ".join(cfg.series_tags) if cfg.series_tags else "(none)"
        qt_txt = ", ".join(cfg.search_tags) if cfg.search_tags else "(none)"
        ch_txt = ", ".join(cfg.only_chars[:10]) + ("..." if len(cfg.only_chars) > 10 else "") if cfg.only_chars else "(all)"
        mix_txt = ", ".join(f"{it['kind']}:{it['value']}({it['weight']:g})" for it in cfg.focus_items) if cfg.focus_items else "(single focus)"
        lines = [
            "🎯 <b>Config · Focus &amp; Discovery</b>",
            "",
            f"• <code>bot_preset</code> (<code>BOT_PRESET</code>): <b>{_e(cfg.bot_preset)}</b>{_m('bot_preset')} — <i>genshin | series | tags | all | characters</i>",
            f"• <b>Weighted mix</b>: <code>{_e(mix_txt)}</code>",
            f"• <code>series_tags</code> (<code>SERIES_TAGS</code>): <code>{_e(st_txt)}</code>{_m('series_tags')}",
            f"• <code>search_tags</code> (<code>SEARCH_TAGS</code>): <code>{_e(qt_txt)}</code>{_m('search_tags')}",
            f"• <code>default_hashtags</code> (<code>DEFAULT_HASHTAGS</code>): <code>{_e(cfg.default_hashtags or '(none)')}</code>{_m('default_hashtags')}",
            f"• <code>extra_hashtags</code> (<code>EXTRA_HASHTAGS</code>): <code>{_e(cfg.hashtags or '(none)')}</code>{_m('extra_hashtags')}",
            f"• <code>active_profile</code> (<code>ACTIVE_PROFILE</code>): <b>{_e(cfg.active_profile)}</b>{_m('active_profile')}",
            f"• <code>discover_max_chars</code>: <b>{cfg.discover_max_chars}</b>{_m('discover_max_chars')} — <i>5..300</i>",
            f"• <code>characters</code> (<code>CHARACTERS</code>): <code>{_e(ch_txt)}</code>{_m('characters')}",
            f"• <code>strict_char</code> (<code>STRICT_CHARACTER</code>): <b>{_b(cfg.strict_char)}</b>{_m('strict_char')} — <i>solo character only</i>",
            f"• <code>mascots</code> (<code>MASCOT_TAGS</code>): <code>{_e(', '.join(cfg.mascots) if cfg.mascots else '(none)')}</code>{_m('mascots')}",
            f"• <code>character_tags</code> (<code>CHARACTER_TAGS</code>): <b>{'set' if cfg.base_alias_text.strip() else '(none)'}</b>{_m('character_tags')}",
            "",
            "<b>Commands:</b> <code>/focus</code> · <code>/focus add series honkai:_star_rail 2, series chainsaw_man 3</code> · <code>/tag &lt;query&gt;</code>",
        ]
    elif sec == "filters":
        req_txt = ", ".join(sorted(cfg.require)) if cfg.require else "(none)"
        exc_txt = ", ".join(sorted(cfg.exclude)[:12]) + (f"... (+{len(cfg.exclude) - 12})" if len(cfg.exclude) > 12 else "") if cfg.exclude else "(none)"
        lines = [
            "🔍 <b>Config · Filters &amp; Quality</b>",
            "",
            f"• <code>rating</code> (<code>RATING</code>): <b>{_e(ratings_txt)}</b>{_m('rating')} — <i>g, s, q, e (comma list) or any</i>",
            f"• <code>min_score</code> (<code>MIN_SCORE</code>): <b>{cfg.min_score}</b>{_m('min_score')} · <code>min_posts</code> (<code>MIN_POSTS</code>): <b>{cfg.min_posts}</b>{_m('min_posts')}",
            f"• <code>require_tags</code> (<code>REQUIRE_TAGS</code>): <code>{_e(req_txt)}</code>{_m('require_tags')}",
            f"• <code>exclude_tags</code> (<code>EXCLUDE_TAGS</code>): <code>{_e(exc_txt)}</code>{_m('exclude_tags')}",
            f"• <code>min_aspect</code> / <code>max_aspect</code>: <b>{cfg.min_aspect:g}–{cfg.max_aspect:g}</b>{_m('min_aspect')}{_m('max_aspect')} — <i>width/height (0.05..20)</i>",
            f"• <code>score_weight</code> (<code>SCORE_WEIGHT</code>): <b>{cfg.score_power:g}</b>{_m('score_weight')} — <i>0=uniform, 1=linear, 2=strong</i>",
            f"• <code>artist_credit</code> (<code>ARTIST_CREDIT</code>): <b>{_b(cfg.artist_credit)}</b>{_m('artist_credit')} — <i>post links in caption</i>",
            f"• <code>smart_quality</code>: <b>{_b(cfg.smart_quality)}</b>{_m('smart_quality')} · <code>smart_learning</code>: <b>{_b(cfg.smart_learning)}</b>{_m('smart_learning')} · <code>smart_timing</code>: <b>{_b(cfg.smart_timing)}</b>{_m('smart_timing')} — <i>see /smart</i>",
            "",
            "<b>Commands:</b> <code>/filter require+ highres</code> · <code>/filter exclude+ comic</code> · <code>/set min_aspect 0.5</code>",
        ]
    elif sec == "gender":
        go_txt = ", ".join(f"{k}={v}" for k, v in sorted(cfg.gender_overrides.items())[:10]) if cfg.gender_overrides else "(none)"
        lines = [
            "🎲 <b>Config · Gender &amp; Favorites</b>",
            "",
            f"• <code>gender</code> (<code>GENDER</code>): <b>{_e(cfg.gender)}</b>{_m('gender')} — <i>random | female | male | any</i>",
            f"• <code>female_chance</code> / <code>male_chance</code>: <b>{cfg.female_chance}% F</b> / <b>{100 - cfg.female_chance}% M</b>{_m('female_chance')} — <i>0..100</i>",
            f"• <code>max_streak</code> (<code>GENDER_MAX_STREAK</code>): <b>{cfg.gender_max_streak}</b>{_m('max_streak')} — <i>0=no cap</i>",
            f"• <code>gender_overrides</code>: <code>{_e(go_txt)}</code>{_m('gender_overrides')}",
            f"• <code>favorites</code> (<code>FAVORITES</code>): <b>{len(cfg.favorites)}</b> character(s){_m('favorites')}",
            f"• <code>fav_chance</code>: <b>{cfg.fav_chance}%</b>{_m('fav_chance')} · <code>fav_min</code>/<code>fav_max</code>: <b>{cfg.fav_min}–{cfg.fav_max}</b>{_m('fav_min')}{_m('fav_max')}",
            "",
            "<b>Commands:</b> <code>/genderfix venti male</code> · <code>/fav add furina 3</code> · <code>/set female_chance 75</code>",
        ]
    elif sec == "wallpaper":
        lines = [
            "🖼 <b>Config · Wallpapers</b>",
            "",
            f"• <code>wp_per_day</code> (<code>WALLPAPER_PER_DAY</code>): <b>{cfg.wp_per_day}</b>/day{_m('wp_per_day')} — <i>0..6 (0=off)</i>",
            f"• <code>wp_hour</code> (<code>WALLPAPER_HOUR</code>): <b>{_fmt_clock(cfg.wp_minute)}</b>{_m('wp_hour')} — <i>24h or am/pm (e.g. 21:30)</i>",
            f"• <code>wp_type</code> (<code>WALLPAPER_TYPE</code>): <b>{_e(cfg.wp_type)}</b>{_m('wp_type')} — <i>pc (wide) | mobile (tall)</i>",
            f"• <code>wp_count</code> (<code>WALLPAPER_COUNT</code>): <b>{cfg.wp_count}</b>{_m('wp_count')} — <i>1..5 per drop</i>",
            f"• <code>wp_send</code> (<code>WALLPAPER_SEND</code>): <b>{_e(cfg.wp_send)}</b>{_m('wp_send')} — <i>both (preview+file) | document</i>",
            f"• <code>wp_max_mb</code> (<code>WALLPAPER_MAX_MB</code>): <b>{cfg.wp_max_bytes / 1048576:g} MB</b>{_m('wp_max_mb')} — <i>0.5..50</i>",
            f"• <code>wp_min_px</code> (<code>WALLPAPER_MIN_PX</code>): <b>{cfg.wp_min_px} px</b>{_m('wp_min_px')} — <i>min long side</i>",
            "",
            "<b>Commands:</b> <code>/wallpaper pc</code> · <code>/set wp_per_day 2</code> · <code>/set wp_hour 18:00</code>",
        ]
    elif sec == "variants":
        lines = [
            "🎭 <b>Config · Paired Variant Albums</b>",
            "",
            f"• <code>variant_per_day</code> (<code>VARIANT_PER_DAY</code>): <b>{cfg.variant_per_day}</b>/day{_m('variant_per_day')} — <i>0..12 (0=off)</i>",
            f"• <code>variant_hour</code> (<code>VARIANT_HOUR</code>): <b>{_fmt_clock(cfg.variant_minute)}</b>{_m('variant_hour')} — <i>24h or am/pm</i>",
            f"• <code>variant_max</code> (<code>VARIANT_MAX</code>): <b>{cfg.variant_max}</b>{_m('variant_max')} — <i>2..10 images/album</i>",
            f"• <code>variant_send</code> (<code>VARIANT_SEND</code>): <b>{_e(cfg.variant_send)}</b>{_m('variant_send')} — <i>auto | photo | document</i>",
            f"• <code>variant_sources</code> (<code>VARIANT_SOURCES</code>): <code>{_e(', '.join(cfg.variant_sources) if cfg.variant_sources else '(follow SOURCES)')}</code>{_m('variant_sources')}",
            "",
            "• Pixiv works with several pages count as variants too (<code>pixiv_albums</code> under 🌐 Sources).",
            "",
            "<b>Commands:</b> <code>/variant [char|tag] [from source]</code> · <code>/set variant_per_day 2</code> · <code>/set variant_hour 18:00</code> · <code>/set variant_max 4</code>",
        ]
    elif sec == "sources":
        lines = [
            "🌐 <b>Config · Sources, Fallback &amp; Pixiv</b>",
            "",
            f"• <code>sources</code> (<code>SOURCES</code>): <code>{_e(', '.join(cfg.sources))}</code>{_m('sources')} · <code>wp_sources</code>: <code>{_e(', '.join(cfg.wp_sources) if cfg.wp_sources else '(follow SOURCES)')}</code>{_m('wp_sources')}",
            f"• <code>source_fallback</code> (<code>SOURCE_FALLBACK</code>): <b>{_b(cfg.source_fallback)}</b>{_m('source_fallback')} — <i>when a source has nothing, try the next: Danbooru › Gelbooru › Pixiv › Konachan › Yande.re</i>",
            f"• <code>variant_sources</code> (<code>VARIANT_SOURCES</code>): <code>{_e(', '.join(cfg.variant_sources) if cfg.variant_sources else '(follow SOURCES)')}</code>{_m('variant_sources')}",
            f"• Pixiv token: <b>{'set' if cfg.pixiv_refresh_token else 'not set'}</b> <i>(<code>/credentials set pixiv_refresh_token ...</code>)</i>",
            "",
            f"• <code>pixiv_min_bookmarks</code> (<code>PIXIV_MIN_BOOKMARKS</code>): <b>{cfg.pixiv_min_bookmarks}</b>{_m('pixiv_min_bookmarks')} — <i>0 and up</i>",
            f"• <code>pixiv_allow_ai</code> (<code>PIXIV_ALLOW_AI</code>): <b>{_b(cfg.pixiv_allow_ai)}</b>{_m('pixiv_allow_ai')} — <i>include AI-generated works</i>",
            f"• <code>pixiv_albums</code> (<code>PIXIV_ALBUMS</code>): <b>{_b(cfg.pixiv_albums)}</b>{_m('pixiv_albums')} · <code>pixiv_album_max</code>: <b>{cfg.pixiv_album_max}</b>{_m('pixiv_album_max')} — <i>2..10 pages per album</i>",
            f"• <code>pixiv_tag_map</code> (<code>PIXIV_TAG_MAP</code>): <b>{len(cfg.pixiv_tag_map)}</b> custom name(s){_m('pixiv_tag_map')} — <i>e.g. <code>furina=フリーナ; hu tao=胡桃</code></i>",
            "",
            "",
            "<b>Commands:</b> <code>/sources</code> · <code>/sources add pixiv</code> · <code>/post from pixiv</code> · <code>/set source_fallback off</code> · <code>/set pixiv_min_bookmarks 50</code>",
        ]
    elif sec == "events":
        cb_txt = ", ".join(f"{k}={v}" for k, v in sorted(cfg.custom_birthdays.items())[:6]) if cfg.custom_birthdays else "(none)"
        lines = [
            "🎂 <b>Config · Birthdays &amp; HoYoLAB</b>",
            "",
            f"• <code>birthdays</code> (<code>BIRTHDAYS</code>): <b>{_b(cfg.birthdays)}</b>{_m('birthdays')} · <code>bday_hour</code>: <b>{_fmt_clock(cfg.bday_minute)}</b>{_m('bday_hour')} · <code>bday_count</code>: <b>{cfg.bday_count}</b>{_m('bday_count')}",
            f"• <code>bday_message</code>: <code>{_e(cfg.bday_message)}</code>{_m('bday_message')}",
            f"• <code>custom_birthdays</code>: <b>{len(cfg.custom_birthdays)}</b> — <code>{_e(cb_txt)}</code>{_m('custom_birthdays')}",
            f"• <code>hoyolab_official</code>: <b>{_b(cfg.hoyolab_official)}</b>{_m('hoyolab_official')} · <code>hoyolab_interval</code>: <b>{cfg.hoyolab_interval}m</b>{_m('hoyolab_interval')}",
            f"• <code>hoyolab_birthdays</code>: <b>{_b(cfg.hoyolab_birthdays)}</b>{_m('hoyolab_birthdays')} · <code>hoyolab_calendars</code>: <b>{_b(cfg.hoyolab_calendars)}</b>{_m('hoyolab_calendars')}",
            f"• <code>hoyolab_specials</code>: <b>{_b(cfg.hoyolab_specials)}</b>{_m('hoyolab_specials')} · <code>hoyolab_wallpapers</code>: <b>{_b(cfg.hoyolab_wallpapers)}</b>{_m('hoyolab_wallpapers')}",
            f"• <code>hoyolab_uid</code>: <code>{_e(cfg.hoyolab_uid)}</code>{_m('hoyolab_uid')}",
            "",
            "<b>Commands:</b> <code>/birthdays</code> · <code>/birthdays add Rem 02-02</code> · <code>/official</code>",
        ]
    elif sec == "system":
        ids_txt = ",".join(str(x) for x in cfg.index_ids) if cfg.index_ids else "(auto)"
        lines = [
            "🛠 <b>Config · Index, Backups &amp; Env-Only</b>",
            "",
            f"• <code>index_posts</code> (<code>INDEX_POSTS</code>): <b>{_b(cfg.index_posts)}</b>{_m('index_posts')} · <code>index_pin</code>: <b>{_b(cfg.index_pin)}</b>{_m('index_pin')}",
            f"• <code>index_ids</code> (<code>INDEX_MESSAGE_IDS</code>): <code>{_e(ids_txt)}</code>{_m('index_ids')}",
            f"• <code>backup_hours</code> (<code>BACKUP_INTERVAL_HOURS</code>): <b>{cfg.backup_hours:g}h</b>{_m('backup_hours')}",
            f"• <code>backup_chat_id</code>: <code>{_e(cfg.backup_chat_id or '(admin DM)')}</code>{_m('backup_chat_id')}",
            f"• <code>backup_gist_id</code>: <code>{_e(cfg.backup_gist_id or '(none)')}</code>{_m('backup_gist_id')}",
            f"• <code>backup_gist_file</code>: <code>{_e(cfg.backup_gist_file)}</code>{_m('backup_gist_file')}",
            f"• <code>self_update</code> <i>(env-only)</i>: <b>{'ON' if _env_on('SELF_UPDATE') else 'OFF'}</b> ({env_float('SELF_UPDATE_HOURS', 6):g}h)",
            "",
            "<i>Bootstrap secrets (TELEGRAM_BOT_TOKEN, GITHUB_TOKEN, ADMIN_USER_ID, SELF_UPDATE_URL/SHA256) stay env-only. Source credentials can be managed with /credentials.</i>",
        ]
    elif sec == "overrides":
        ov = state.get("overrides") or {}
        rows: List[str] = []
        if isinstance(ov, dict):
            for ok_k, ok_v in sorted(ov.items()):
                rows.append(f"• <code>{_e(ok_k)}</code> = <code>{_e(ok_v)}</code>")
        foc = state.get("focus") or {}
        if isinstance(foc, dict) and foc:
            if foc.get("items"):
                rows.append(f"• <code>focus.items</code> = <code>{len(foc['items'])} weighted entry(s)</code>")
            else:
                rows.append(f"• <code>focus</code> = <code>{_e(foc.get('bot_preset', ''))}</code>")
        if state.get("active_profile"):
            rows.append(f"• <code>active_profile</code> = <code>{_e(state.get('active_profile'))}</code>")
        if state.get("favorites_override") is not None:
            rows.append(f"• <code>favorites</code> = <code>{len(cfg.favorites)} char(s)</code>")
        body = rows if rows else ["<i>No live overrides active — everything is using .env defaults.</i>"]
        lines = [
            f"⚡ <b>Live Overrides ({len(ov_keys)})</b>",
            "",
            *body,
            "",
            "Revert one: <code>/unset &lt;key&gt;</code> · Revert all: <code>/resetconfig</code>",
        ]
    else:
        lines = [
            f"⚙️ <b>Active Configuration</b> · <b>{len(ov_keys)}</b> live override(s)",
            "",
            f"• <b>Focus:</b> <b>{_e(cfg.bot_preset)}</b> ({_e(', '.join(cfg.series_tags) or ', '.join(cfg.search_tags) or 'all')}) · Profile: <b>{_e(cfg.active_profile)}</b>",
            f"• <b>Schedule:</b> <b>{cfg.interval}m</b> · Batch: <b>{cfg.count}</b> · Slots: <b>{len(cfg.schedule_slots) or 'off'}</b> · Quiet: <b>{_e(qh_txt)}</b>",
            f"• <b>Filters:</b> Rating <b>{_e(ratings_txt)}</b> · Score ≥ <b>{cfg.min_score}</b> · MinPosts <b>{cfg.min_posts}</b> · Aspect <b>{cfg.min_aspect:g}–{cfg.max_aspect:g}</b>",
            f"• <b>Sources:</b> <b>{_e(' › '.join(_source_chain(cfg, list(cfg.sources))))}</b> (fallback <b>{_b(cfg.source_fallback)}</b>) · Pixiv ≥ <b>{cfg.pixiv_min_bookmarks}</b> ♥ · Albums <b>{_b(cfg.pixiv_albums)}</b>",
            f"• <b>Gender &amp; Favs:</b> <b>{_e(cfg.gender)}</b> ({cfg.female_chance}% F) · Streak ≤ <b>{cfg.gender_max_streak or '∞'}</b> · Favs <b>{len(cfg.favorites)}</b>",
            f"• <b>Wallpaper &amp; Events:</b> WP <b>{cfg.wp_per_day}/day ({_e(cfg.wp_type)})</b> · Birthdays <b>{_b(cfg.birthdays)}</b> · HoYoLAB <b>{_b(cfg.hoyolab_official)}</b>",
            f"• <b>Variants:</b> <b>{cfg.variant_per_day}/day</b> (max {cfg.variant_max}) · Hashtags <code>{_e(cfg.default_hashtags or cfg.hashtags or '(none)')}</code> · Credit <b>{_b(cfg.artist_credit)}</b>",
            f"• <b>Delivery:</b> <b>{_e(cfg.send_as)}</b> (≤{cfg.max_bytes / 1048576:g} MB) · Approval <b>{_e(cfg.approval_mode)}</b> · Daily limit <b>{cfg.daily_limit or 'off'}</b>",
            "",
            "Tap a category below for every setting, allowed values, and quick toggles.",
            "Set any key (short or exact <code>.env</code> name): <code>/set WALLPAPER_TYPE mobile</code>",
            "Revert one: <code>/unset &lt;key&gt;</code> · Dump all: <code>/config all</code> · Revert all: <code>/resetconfig</code>",
        ]
    return "\n".join(lines), _config_keyboard(cfg, state, sec if sec != "overview" else "")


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


_DANBOORU_CAT_IDS = {
    "general": "0", "gen": "0", "tag": "0",
    "artist": "1", "art": "1",
    "series": "3", "copyright": "3", "anime": "3", "game": "3",
    "char": "4", "character": "4",
}
_DANBOORU_CAT_LABELS = {0: "General", 1: "Artist", 3: "Series", 4: "Character", 5: "Meta"}


def _search_danbooru_tags(cfg: Config, query: str, category: str = "", limit: int = 12) -> List[Tuple[str, int, int]]:
    """Search official Danbooru tags (and active tag aliases) returning [(name, category_id, post_count)]."""
    cleaned = _norm_tag(query)
    if not cleaned:
        return []
    results: Dict[str, Tuple[int, int]] = {}
    cat_id = _DANBOORU_CAT_IDS.get(category.strip().lower(), "")

    try:
        alias_rows = dan_get_json(cfg, "tag_aliases.json", {
            "search[antecedent_name]": cleaned,
            "search[status]": "active",
            "limit": "5",
        })
        consequents = [
            str(r["consequent_name"])
            for r in (alias_rows if isinstance(alias_rows, list) else [])
            if isinstance(r, dict) and r.get("consequent_name")
        ]
        if consequents:
            t_rows = dan_get_json(cfg, _EP_TAGS, {
                _Q_NAME_COMMA: ",".join(consequents),
                "limit": "10",
                "only": "name,category,post_count",
            })
            for r in (t_rows if isinstance(t_rows, list) else []):
                if not isinstance(r, dict) or not r.get("name"):
                    continue
                cid = int(r.get("category") or 0)
                cnt = int(r.get("post_count") or 0)
                if cnt > 0 and (not cat_id or str(cid) == cat_id):
                    results[str(r["name"])] = (cid, cnt)
    except Exception:
        pass

    params = {
        "search[name_matches]": f"*{cleaned}*",
        "search[order]": "count",
        "limit": str(limit),
        "only": "name,category,post_count",
    }
    if cat_id:
        params["search[category]"] = cat_id
    rows = dan_get_json(cfg, _EP_TAGS, params)
    for r in (rows if isinstance(rows, list) else []):
        if not isinstance(r, dict) or not r.get("name"):
            continue
        cnt = int(r.get("post_count") or 0)
        if cnt > 0:
            results[str(r["name"])] = (int(r.get("category") or 0), cnt)

    ranked = sorted(results.items(), key=lambda kv: kv[1][1], reverse=True)[:limit]
    return [(name, cid, cnt) for name, (cid, cnt) in ranked]


def _search_danbooru_char_tags(cfg: Config, query: str, limit: int = 10) -> List[Tuple[str, int]]:
    return [(name, cnt) for name, _cid, cnt in _search_danbooru_tags(cfg, query, category="char", limit=limit)]


def _search_source_tags(cfg: Config, source: str, query: str, category: str = "", limit: int = 10) -> List[Tuple[str, str, int]]:
    """Search one source's tag catalog; results are (name, category, post_count)."""
    source = _norm_source(source)
    query = query.strip()
    if not source or not query:
        return []
    if source == "danbooru":
        return [(name, _DANBOORU_CAT_LABELS.get(cid, "Tag"), count)
                for name, cid, count in _search_danbooru_tags(cfg, query, category, limit)]

    if source in ("yandere", "konachan"):
        base = cfg.yandere_url if source == "yandere" else cfg.konachan_url
        params = {"name_pattern": f"*{_norm_tag(query)}*", "limit": str(limit), "order": "count"}
        if source == "konachan" and cfg.konachan_login:
            params["login"] = cfg.konachan_login
            if cfg.konachan_api_key:
                params["api_key"] = cfg.konachan_api_key
            elif cfg.konachan_password_hash:
                params["password_hash"] = cfg.konachan_password_hash
        rows = _http_get_json(f"{base}/tag.json?{urllib.parse.urlencode(params)}",
                              {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": base + "/"})
        out = []
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or not row.get("name"):
                continue
            typ = int(row.get("type") or row.get("category") or 0)
            label = _DANBOORU_CAT_LABELS.get(typ, "Tag")
            if category and category in _DANBOORU_CAT_IDS and typ != int(_DANBOORU_CAT_IDS[category]):
                continue
            out.append((str(row["name"]), label, int(row.get("count") or row.get("post_count") or 0)))
        return out[:limit]

    if source == "gelbooru":
        query = _norm_tag(query)
        params = {
            "page": "dapi", "s": "tag", "q": "index", "json": "1",
            "name_pattern": f"%{query}%", "orderby": "count", "order": "DESC", "limit": str(limit),
        }
        if cfg.gelbooru_user_id and cfg.gelbooru_api_key:
            params["user_id"] = cfg.gelbooru_user_id
            params["api_key"] = cfg.gelbooru_api_key
        data = _http_get_json(f"{cfg.gelbooru_url}/index.php?{urllib.parse.urlencode(params)}",
                              {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": cfg.gelbooru_url + "/"})
        rows = data.get("tag", []) if isinstance(data, dict) else data
        if isinstance(rows, dict):
            rows = [rows]
        out = []
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or not row.get("name"):
                continue
            typ = int(row.get("type") or row.get("category") or 0)
            label = _DANBOORU_CAT_LABELS.get(typ, "Tag")
            if category and category in _DANBOORU_CAT_IDS and typ != int(_DANBOORU_CAT_IDS[category]):
                continue
            out.append((str(row["name"]), label, int(row.get("count") or row.get("post_count") or 0)))
        return out[:limit]

    # Wallhaven exposes fuzzy tag/keyword search and tag details, but no tag-list endpoint.
    # Inspect only a few matching wallpapers to keep this lookup within its API rate limit.
    params = {"q": query, "sorting": "relevance", "purity": "100", "page": "1"}
    headers = {"User-Agent": UA, "Accept": _ACCEPT_JSON, "Referer": cfg.wallhaven_url + "/"}
    if cfg.wallhaven_api_key:
        headers["X-API-Key"] = cfg.wallhaven_api_key
    data = _http_get_json(f"{cfg.wallhaven_url}/api/v1/search?{urllib.parse.urlencode(params)}", headers)
    rows = data.get("data", []) if isinstance(data, dict) else []
    found: Dict[str, Tuple[str, int]] = {}
    for row in rows[:3] if isinstance(rows, list) else []:
        wid = str(row.get("id") or "") if isinstance(row, dict) else ""
        if not wid:
            continue
        detail = _http_get_json(f"{cfg.wallhaven_url}/api/v1/w/{urllib.parse.quote(wid)}", headers)
        info = detail.get("data", {}) if isinstance(detail, dict) else {}
        for tag in info.get("tags", []) if isinstance(info, dict) else []:
            if isinstance(tag, dict) and query.lower() in str(tag.get("name") or "").lower():
                found[str(tag["name"])] = (str(tag.get("category") or "Tag"), 0)
    return [(name, label, count) for name, (label, count) in list(found.items())[:limit]]


def _parse_focus_add_entries(rest: str) -> Tuple[List[dict], Optional[str]]:
    """Parse '/focus add series honkai:_star_rail 2, series chainsaw_man 3' -> [{'kind','value','weight'}].
    A `tags` entry with several tags (`tags #tan #swimsuit 2`) is one group: posts must have all of them."""
    out: List[dict] = []
    last_kind = "series"
    kind_map = {
        "series": "series", "anime": "series", "game": "series", "copyright": "series",
        "tag": "tags", "tags": "tags",
        "char": "char", "character": "char",
    }
    for raw_entry in re.split(_LIST_SEP_RE, rest or ""):
        entry = raw_entry.strip()
        if not entry:
            continue
        toks = entry.split()
        first_low = toks[0].lower()
        if first_low == "genshin":
            kind = "series"
            val_toks = ["genshin_impact"] + toks[1:]
        elif first_low in kind_map:
            kind = kind_map[first_low]
            val_toks = toks[1:]
            last_kind = kind
        else:
            kind = last_kind
            val_toks = toks

        if not val_toks:
            return [], f"Missing tag name in <code>{html.escape(entry)}</code>"

        weight = 1.0
        weight_given = False
        # Support trailing numeric weight (e.g. 'honkai:_star_rail 2') OR '=weight' (e.g. 'honkai:_star_rail=2')
        if len(val_toks) >= 2:
            try:
                w_cand = float(val_toks[-1])
                if w_cand <= 0:
                    return [], f"Weight must be &gt; 0 in <code>{html.escape(entry)}</code>"
                weight = w_cand
                weight_given = True
                val_toks = val_toks[:-1]
            except ValueError:
                pass
        val_raw = " ".join(val_toks).strip()
        if "=" in val_raw and not weight_given:
            left, _, right = val_raw.rpartition("=")
            try:
                w_cand = float(right.strip())
                if w_cand <= 0:
                    return [], f"Weight must be &gt; 0 in <code>{html.escape(entry)}</code>"
                weight = w_cand
                val_raw = left.strip()
            except ValueError:
                pass

        val = _norm_tag(val_raw) if kind in ("series", "char") else normalize_tag_group(val_raw)
        if not val:
            return [], f"Missing tag name in <code>{html.escape(entry)}</code>"
        out.append({"kind": kind, "value": val, "weight": weight})
    if not out:
        return [], "Usage: <code>/focus add series honkai:_star_rail 2, series chainsaw_man 3</code>"
    return out, None


def _build_sources_view(cfg: Config, state: State) -> Tuple[str, dict]:
    active = set(cfg.sources)
    wp_txt = ", ".join(cfg.wp_sources) if cfg.wp_sources else "(follow active sources)"
    src_meta = [
        ("danbooru", "Danbooru", "general anime/game art + character discovery"),
        ("yandere", "Yande.re", "high-res scans & clean anime art"),
        ("konachan", "Konachan", "desktop & widescreen wallpapers"),
        ("gelbooru", "Gelbooru", "huge catalog (optional GELBOORU_API_KEY)"),
        ("wallhaven", "Wallhaven", "curated PC/mobile wallpapers (optional WALLHAVEN_API_KEY)"),
        ("pixiv", "Pixiv", "artist illustrations (needs PIXIV_REFRESH_TOKEN; multi-page works post as albums)"),
    ]
    rows = [
        f"{'✅' if k in active else '⬜'} <b>{lbl}</b> (<code>{k}</code>) — <i>{desc}</i>"
        for k, lbl, desc in src_meta
    ]
    text = "\n".join([
        "🌐 <b>Image Sources</b>",
        "",
        *rows,
        "",
        f"• Active batch sources: <code>{html.escape(', '.join(cfg.sources))}</code>",
        f"• Wallpaper sources: <code>{html.escape(wp_txt)}</code>",
        "",
        "<b>Commands:</b>",
        "• <code>/sources use danbooru,yandere</code> · <code>/sources wp wallhaven</code>",
        "• <code>/post from wallhaven cyberpunk 3</code> · <code>/wallpaper pc from konachan</code>",
    ])
    toggles = [
        (
            {"text": f"✅ {lbl}", "callback_data": f"src:toggle:{k}", "style": "success"}
            if k in active
            else {"text": f"⬜ {lbl}", "callback_data": f"src:toggle:{k}"}
        )
        for k, lbl, _ in src_meta
    ]
    wp_wh_btn: Dict[str, str] = {"text": "🖼 WP: Wallhaven", "callback_data": "src:wp:wallhaven"}
    wp_auto_btn: Dict[str, str] = {"text": "🖼 WP: Follow Main", "callback_data": "src:wp:auto"}
    if cfg.wp_sources == ["wallhaven"]:
        wp_wh_btn["style"] = "primary"
    elif not cfg.wp_sources:
        wp_auto_btn["style"] = "primary"
    kb = {
        "inline_keyboard": [
            toggles[:3],
            toggles[3:],
            [
                {"text": "Danbooru Only", "callback_data": "src:preset:danbooru"},
                {"text": "All Boorus", "callback_data": "src:preset:boorus"},
                {"text": "All 5", "callback_data": "src:preset:all"},
            ],
            [wp_wh_btn, wp_auto_btn],
            [{"text": "🔐 Credentials", "callback_data": "view:creds"}, {"text": "🩺 Test sources", "callback_data": "act:health"}],
            [{"text": "⬅️ Back to Dashboard", "callback_data": "view:dash"}],
        ]
    }
    return text, kb


def _extract_source_arg(args: List[str]) -> Tuple[str, List[str]]:
    """Extract optional 'from <source>' or 'source:<name>' from /post, /dryrun, /wallpaper args."""
    if not args:
        return "", []
    cleaned: List[str] = []
    src_name = ""
    i = 0
    while i < len(args):
        tok = args[i]
        low = tok.lower()
        if low in ("from", "src") and i + 1 < len(args) and _norm_source(args[i + 1]):
            src_name = _norm_source(args[i + 1])
            i += 2
            continue
        if (low.startswith("source:") or low.startswith("src:") or low.startswith("from:")) and _norm_source(low.split(":", 1)[1]):
            src_name = _norm_source(low.split(":", 1)[1])
            i += 1
            continue
        cleaned.append(tok)
        i += 1
    return src_name, cleaned


def _build_focus_view(cfg: Config, state: State) -> str:
    live = bool(state.get("focus"))
    tag_src = " <i>(live override)</i>" if live else " <i>(from .env)</i>"
    ser = ", ".join(cfg.series_tags) if cfg.series_tags else "(none)"
    stags = ", ".join(cfg.search_tags) if cfg.search_tags else "(none)"
    htags = cfg.default_hashtags or "(none)"
    lines = [
        f"🎯 <b>Bot Focus</b>{tag_src}",
        "",
        f"• Preset: <b>{html.escape(cfg.bot_preset)}</b>",
    ]
    if cfg.focus_items:
        total_w = sum(max(0.01, float(it.get("weight", 1.0))) for it in cfg.focus_items)
        lines.append(f"• Weighted mix (<b>{len(cfg.focus_items)}</b>):")
        for it in cfg.focus_items:
            w = float(it.get("weight", 1.0))
            pct = (w / total_w) * 100.0 if total_w > 0 else 0.0
            lines.append(
                f"  – <code>[{html.escape(it['kind'])}]</code> <code>{html.escape(it['value'])}</code> · "
                f"weight <b>{w:g}</b> ({pct:.0f}%)"
            )
    else:
        lines.append(f"• Series tags: <code>{html.escape(ser)}</code>")
        lines.append(f"• Search tags: <code>{html.escape(stags)}</code>")
    lines.extend([
        f"• Default hashtags: <code>{html.escape(htags)}</code>",
        f"• Active profile: <b>{html.escape(cfg.active_profile)}</b>",
        "",
        "<b>Switch / Mix live:</b>",
        "• <code>/focus add series honkai:_star_rail 2, series chainsaw_man 3</code>",
        "• <code>/focus add tags scenery 1, char furina_(genshin_impact) 2</code>",
        "• <code>/focus add tags #tan #swimsuit 2, tags #beach #bikini</code> — several tags in one entry = ALL must be on the post; commas make separate groups",
        "• <code>/focus del chainsaw_man</code> · <code>/focus weight chainsaw_man 5</code>",
        "• <code>/focus series honkai:_star_rail</code> · <code>/focus tags scenery</code>",
        "• <code>/focus genshin</code> · <code>/focus all</code> · <code>/focus reset</code>",
        "• <code>/tag gelbooru char firefly</code> · <code>/tag all scenery</code>",
    ])
    return "\n".join(lines)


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
    key = _characters_cache_key(cfg)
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
            {"text": "✅ Confirm", "callback_data": f"cf:{token}:yes", "style": "success"},
            {"text": "❌ Cancel", "callback_data": f"cf:{token}:no", "style": "danger"},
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
            "post": slim_post_dict(it.post),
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
            f"Post <code>{html.escape(shown_post_id(it.post))}</code> · Score <b>{it.post.get('score', 0)}</b> · {w}×{h}\n"
            f"Artist: <code>{html.escape(art_txt)}</code>"
        )
        kb = {
            "inline_keyboard": [[
                {"text": "✅ Approve & Post", "callback_data": f"ap:{aid}:yes", "style": "success"},
                {"text": "❌ Reject", "callback_data": f"ap:{aid}:no", "style": "danger"},
            ]]
        }
        delivered_mid = 0
        ambiguous_err = False
        for uid in sorted(cfg.admin_ids):
            try:
                res = tg_call(cfg, "sendPhoto", {
                    "chat_id": str(uid), "caption": cap, "parse_mode": "HTML",
                    "reply_markup": json.dumps(kb),
                }, [("photo", f"{post_file_stem(it.post)}.{it.ext}", it.path)])
                delivered_mid = int((res or {}).get("message_id") or 0) if isinstance(res, dict) else 1
                sent += 1
                break
            except TelegramError as exc:
                log(f"[WARN] approval preview failed for {shown_post_id(it.post)}: {exc}")
                if exc.ambiguous:
                    ambiguous_err = True
                    break
            except Exception as exc:
                log(f"[WARN] approval preview failed for {shown_post_id(it.post)}: {exc}")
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


def _build_credentials_view(cfg: Config) -> str:
    labels = {
        "danbooru_login": "Danbooru login", "danbooru_api_key": "Danbooru API key",
        "danbooru_url": "Danbooru URL", "gelbooru_user_id": "Gelbooru user ID",
        "gelbooru_api_key": "Gelbooru API key", "gelbooru_url": "Gelbooru URL",
        "konachan_login": "Konachan login", "konachan_api_key": "Konachan API key",
        "konachan_password_hash": "Konachan password hash", "konachan_url": "Konachan URL",
        "wallhaven_api_key": "Wallhaven API key", "wallhaven_url": "Wallhaven URL",
        "pixiv_refresh_token": "Pixiv refresh token",
    }
    rows = ["🔐 <b>Source API settings</b>"]
    for key, label in labels.items():
        value = str(getattr(cfg, _ADMIN_CREDENTIAL_ATTRIBUTES[key], "") or "")
        secret = "key" in key or "password_hash" in key or "token" in key
        if not value:
            shown = "❌ not set"
        elif secret:
            shown = "✅ ••••" + value[-4:]
        else:
            shown = "✅ " + value
        rows.append(f"• {label}: <code>{html.escape(shown)}</code>")
    rows.extend([
        "",
        "Set: <code>/credentials set gelbooru_user_id 12345</code>",
        "Set key: <code>/credentials set gelbooru_api_key YOUR_KEY</code> <i>(your message is auto-deleted)</i>",
        "Konachan: <code>/credentials set konachan_login USERNAME</code> and <code>/credentials set konachan_api_key KEY</code> (legacy hash also supported)",
        "Clear: <code>/credentials clear gelbooru_api_key</code>",
        "Stored in <code>data/admin_credentials.json</code> and excluded from bot backups.",
    ])
    return "\n".join(rows)


def _creds_keyboard() -> dict:
    return {"inline_keyboard": [
        [{"text": "🩺 Test sources", "callback_data": "act:health"}, {"text": "🌐 Sources", "callback_data": "view:sources"}],
        [{"text": "🧾 Environment", "callback_data": "view:env"}, {"text": "⬅️ Back to Dashboard", "callback_data": "view:dash"}],
    ]}


_ENV_GROUPS: List[Tuple[str, str, List[str]]] = [
    ("core", "🧩 Core", ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "ADMIN_USER_ID", "SOURCES", "BOT_PRESET", "ACTIVE_PROFILE",
                          "SERIES_TAGS", "SEARCH_TAGS", "CHARACTERS", "CHARACTER_TAGS", "MASCOT_TAGS", "STRICT_CHARACTER", "TZ"]),
    ("sched", "📅 Schedule", ["INTERVAL_MINUTES", "IMAGES_PER_RUN", "SCHEDULE_SLOTS", "QUIET_HOURS", "MISSED_SLOT_POLICY",
                              "DAILY_POST_LIMIT", "APPROVAL_MODE", "SEND_AS", "MAX_MB", "MAX_HISTORY"]),
    ("filters", "🔍 Filters", ["RATING", "MIN_SCORE", "MIN_POSTS", "MIN_ASPECT", "MAX_ASPECT", "SCORE_WEIGHT", "ARTIST_CREDIT",
                               "DEFAULT_HASHTAGS", "EXTRA_HASHTAGS", "DISCOVER_MAX_CHARS"]),
    ("gender", "🎲 Gender", ["GENDER", "FEMALE_CHANCE", "MALE_CHANCE", "GENDER_MAX_STREAK", "GENDER_OVERRIDES",
                             "FAVORITES", "FAVORITES_CHANCE", "FAVORITES_MIN", "FAVORITES_MAX"]),
    ("media", "🖼 Wallpaper & variants", ["WALLPAPER_PER_DAY", "WALLPAPER_HOUR", "WALLPAPER_TYPE", "WALLPAPER_COUNT", "WALLPAPER_SEND",
                                          "WALLPAPER_MAX_MB", "WALLPAPER_MIN_PX", "WALLPAPER_SOURCES", "VARIANT_PER_DAY", "VARIANT_HOUR",
                                          "VARIANT_MAX", "VARIANT_SEND", "VARIANT_SOURCES"]),
    ("events", "🎂 Events", ["BIRTHDAYS", "BIRTHDAY_HOUR", "BIRTHDAY_IMAGES", "BIRTHDAY_MESSAGE", "CUSTOM_BIRTHDAYS", "HOYOLAB_OFFICIAL",
                             "HOYOLAB_BIRTHDAYS", "HOYOLAB_CALENDARS", "HOYOLAB_SPECIALS", "HOYOLAB_WALLPAPERS", "HOYOLAB_UID",
                             "HOYOLAB_INTERVAL_MINUTES"]),
    ("keys", "🔐 Source keys", ["DANBOORU_LOGIN", "DANBOORU_API_KEY", "GELBOORU_USER_ID", "GELBOORU_API_KEY", "KONACHAN_LOGIN",
                                "KONACHAN_API_KEY", "KONACHAN_PASSWORD_HASH", "WALLHAVEN_API_KEY", "PIXIV_REFRESH_TOKEN", "GITHUB_TOKEN"]),
    ("infra", "🛠 Infra & updates", ["DANBOORU_URL", "GELBOORU_URL", "KONACHAN_URL", "YANDERE_URL", "WALLHAVEN_URL", "PIXIV_MIN_BOOKMARKS", "PIXIV_ALLOW_AI", "PIXIV_ALBUMS", "PIXIV_ALBUM_MAX", "PIXIV_TAG_MAP", "TELEGRAM_API",
                                      "SELF_UPDATE", "SELF_UPDATE_URL", "SELF_UPDATE_HOURS", "SELF_UPDATE_SHA256", "DATA_DIR", "PORT",
                                      "RUN_MODE", "BACKUP_INTERVAL_HOURS", "BACKUP_GIST_ID", "BACKUP_GIST_FILE", "BACKUP_CHAT_ID",
                                      "INDEX_POSTS", "INDEX_PIN", "INDEX_MESSAGE_IDS", "SAUCE_LOOKUP_ENABLED", "SAUCE_DB_PATH"]),
]
_ENV_SECRET_RE = re.compile(r"(TOKEN|API_KEY|PASSWORD|HASH|SHA256|_LOGIN|USER_ID)", re.I)


def _env_line(name: str, ov: dict) -> str:
    raw = os.environ.get(name)
    alias = _OVERRIDE_ALIASES.get(name.lower())
    editable = bool(alias) and name.lower() not in _ENV_ONLY_KEYS
    if raw is None or not raw.strip():
        shown = "—"
    elif _ENV_SECRET_RE.search(name) or name in ("TELEGRAM_CHAT_ID", "BACKUP_CHAT_ID", "BACKUP_GIST_ID"):
        shown = "✅ set" + (" (••••" + raw.strip()[-3:] + ")" if len(raw.strip()) > 8 else "")
    else:
        shown = raw.strip()
        shown = shown[:56] + "…" if len(shown) > 57 else shown
    live = ""
    if editable and alias in ov:
        lv = ov[alias]
        lv_txt = ",".join(map(str, lv)) if isinstance(lv, (list, tuple, set)) else str(lv)
        live = f" ⚡ <b>{html.escape(lv_txt[:40])}</b>"
    mark = "🟢" if editable else "🔁"
    return f"{mark} <code>{name}</code> = <code>{html.escape(shown)}</code>{live}"


def _env_keyboard(active: str = "") -> dict:
    def _b(key: str, label: str) -> dict:
        if active == key:
            return {"text": f"{label} ✓", "callback_data": f"envg:{key}", "style": "primary"}
        return {"text": label, "callback_data": f"envg:{key}"}
    btns = [_b(k, lbl) for k, lbl, _ in _ENV_GROUPS]
    rows = [btns[i:i + 2] for i in range(0, len(btns), 2)]
    rows.append([{"text": "🔐 Credentials", "callback_data": "view:creds"}, {"text": "🩺 Test sources", "callback_data": "act:health"}])
    rows.append([{"text": "⬅️ Back to Dashboard", "callback_data": "view:dash"}])
    return {"inline_keyboard": rows}


def _build_env_view(cfg: Config, state: State, group: str = "core", query: str = "") -> Tuple[str, dict]:
    ov = state.get("overrides") or {}
    ov = ov if isinstance(ov, dict) else {}
    legend = "🟢 live-editable with <code>/set</code> · 🔁 restart / host-env only · ⚡ live override value"
    q = query.strip().upper()
    if q:
        names = [n for _, _, ns in _ENV_GROUPS for n in ns if q in n]
        if not names:
            return f"🧾 <b>Environment</b> — nothing matches <code>{html.escape(q)}</code>", _env_keyboard()
        body = [_env_line(n, ov) for n in names[:40]]
        return "\n".join([f"🧾 <b>Environment</b> — search <code>{html.escape(q)}</code>", "", *body, "", legend]), _env_keyboard()
    key = group if any(g[0] == group for g in _ENV_GROUPS) else "core"
    _, title, names = next(g for g in _ENV_GROUPS if g[0] == key)
    lines = [f"🧾 <b>Environment · {title}</b>", "<i>Effective values on this host (secrets are masked).</i>", ""]
    lines += [_env_line(n, ov) for n in names]
    lines += ["", legend, "Edit: <code>/set &lt;NAME&gt; &lt;value&gt;</code> · Search: <code>/env &lt;text&gt;</code>"]
    if key in ("keys", "infra"):
        lines.append("Source keys &amp; URLs: <code>/credentials</code>. Others change in your host's <code>.env</code>, then <code>/restart</code>.")
    return "\n".join(lines), _env_keyboard(key)


def _health_report(cfg: Config) -> str:
    """Ping Telegram and every enabled source once, with timings. Safe to call from the action thread."""
    rows = ["🩺 <b>Health check</b>", ""]
    t0 = time.time()
    try:
        tg_call(cfg, "getMe", {})
        rows.append(f"✅ Telegram API · {int((time.time() - t0) * 1000)} ms")
    except Exception as exc:
        rows.append(f"❌ Telegram API · {html.escape(str(exc)[:90])}")
    active = set(cfg.sources)
    for src in VALID_SOURCES:
        t1 = time.time()
        tag = "anime" if src == "wallhaven" else ("原神" if src == "pixiv" else "solo")
        flag = "" if src in active else " <i>(disabled)</i>"
        try:
            posts = fetch_source_posts(cfg, src, tag, wp_kind="pc" if src == "wallhaven" else "")
            ms = int((time.time() - t1) * 1000)
            if posts:
                rows.append(f"✅ <b>{src}</b>{flag} · {len(posts)} posts · {ms} ms")
            else:
                hint = ""
                if src == "gelbooru" and not (cfg.gelbooru_user_id and cfg.gelbooru_api_key):
                    hint = " — add Gelbooru credentials (<code>/credentials</code>)"
                elif src == "danbooru" and time.time() < _DAN_REFUSED.get(tag, 0.0):
                    hint = " — Danbooru refused this query"
                rows.append(f"⚠️ <b>{src}</b>{flag} · 0 posts · {ms} ms{hint}")
        except Exception as exc:
            rows.append(f"❌ <b>{src}</b>{flag} · {html.escape(str(exc)[:90])}")
    backup = "✅ Gist configured" if (os.environ.get("BACKUP_GIST_ID") and os.environ.get("GITHUB_TOKEN")) else "⬜ Gist backup not configured"
    rows += ["", f"{backup} · Self-update: <b>{'on' if _env_on('SELF_UPDATE') else 'off'}</b>"]
    return "\n".join(rows)



_HELP_TABS = [
    ("posting", "📤 Posting"),
    ("config", "⚙️ Config & /set"),
    ("focus", "🎯 Focus & Tags"),
    ("chars", "👥 Chars & Favs"),
    ("schedule", "📅 Schedule & Queue"),
    ("system", "🛠 Maintenance"),
]


def _help_keyboard(active: str = "") -> dict:
    def _btn(sec: str, label: str) -> dict:
        if active == sec:
            return {"text": f"{label} ✓", "callback_data": f"hlp:{sec}", "style": "primary"}
        return {"text": label, "callback_data": f"hlp:{sec}"}
    return {
        "inline_keyboard": [
            [_btn("posting", "📤 Posting"), _btn("config", "⚙️ Config & /set"), _btn("focus", "🎯 Focus & Tags")],
            [_btn("chars", "👥 Chars & Favs"), _btn("schedule", "📅 Schedule & Queue"), _btn("system", "🛠 Maintenance")],
            [{"text": "⬅️ Back to Dashboard", "callback_data": "view:dash"}],
        ]
    }


def _build_help_view(topic: str = "overview") -> Tuple[str, dict]:
    t = (topic or "overview").strip().lower()
    if t in ("post", "posts", "wallpaper", "official"):
        t = "posting"
    elif t in ("set", "unset", "cfg", "settings"):
        t = "config"
    elif t in ("tag", "tags", "series", "profile", "profiles"):
        t = "focus"
    elif t in ("char", "fav", "favs", "favorites", "pool", "gender", "birthday", "birthdays"):
        t = "chars"
    elif t in ("sched", "queue", "approvals", "approval"):
        t = "schedule"
    elif t in ("maint", "backup", "restore", "ban", "logs", "update"):
        t = "system"

    if t == "posting":
        lines = [
            "📤 <b>Help · On-Demand Posting &amp; Previews</b>",
            "",
            "• <code>/post</code> — Post a normal scheduled batch right now",
            "• <code>/post 8</code> — Post a normal batch of 8 images (1..10)",
            "• <code>/post furina</code> / <code>/post furina 3</code> — Solo character spotlight",
            "• <code>/post reze_(chainsaw_man) q 5</code> — Spotlight filtered to rating <code>q</code>",
            "• <code>/post reze_(chainsaw_man) s,q 5</code> — Combined ratings (<code>s</code> or <code>q</code>)",
            "• <code>/post reze_(chainsaw_man) s 3,q 5</code> — Multi-rating counts (3 <code>s</code> + 5 <code>q</code>)",
            "• <code>/post reze, swimsuit q 5</code> — Multi-tag AND search (use <code>,</code> or <code>+</code>)",
            "• <code>/post s 3,q 5</code> — Normal batch with per-rating counts",
            "• <code>/post from wallhaven cyberpunk 3</code> — Post from a specific source (<code>danbooru|yandere|konachan|gelbooru|wallhaven|pixiv</code>)",
            "• <code>/wallpaper [pc|mobile] [from &lt;source&gt;]</code> — Trigger uncompressed wallpaper drop (optional source)",
            "• <code>/dryrun [same args as /post]</code> — Test picks &amp; see scores/IDs in DM without sending",
            "• <code>/official</code> — Check HoYoLAB official feed right now",
            "• <code>/index</code> — Publish or edit channel #tag index post(s)",
        ]
    elif t == "config":
        lines = [
            "⚙️ <b>Help · Live Config, /set &amp; /filter</b>",
            "",
            "• <code>/config</code> — Interactive tabbed config browser with quick toggles",
            "• <code>/config &lt;section|all&gt;</code> — Jump to a tab (<code>schedule</code>, <code>focus</code>, <code>filters</code>, <code>gender</code>, <code>wallpaper</code>, <code>events</code>, <code>system</code>, <code>overrides</code>) or dump all",
            "• <code>/set</code> — List every category &amp; settable key",
            "• <code>/set &lt;key&gt; &lt;value&gt;</code> — Override any runtime setting (short key OR exact <code>.env</code> name, e.g. <code>/set WALLPAPER_TYPE mobile</code>)",
            "• <code>/set &lt;key&gt; none</code> — Clear a list/text setting (hashtags, quiet_hours, schedule_slots, mascots, etc.)",
            "• <code>/unset &lt;key&gt;</code> — Revert a single live override back to its <code>.env</code> default",
            "• <code>/resetconfig</code> — Revert all live overrides + focus + profile back to <code>.env</code>",
            "• <code>/filter</code> — Show active <code>require_tags</code> &amp; <code>exclude_tags</code>",
            "• <code>/filter require+ highres</code> / <code>require- highres</code> — Add/remove required tag",
            "• <code>/filter exclude+ comic</code> / <code>exclude- comic</code> — Add/remove excluded tag",
        ]
    elif t == "focus":
        lines = [
            "🎯 <b>Help · Focus, Weighted Mixing, Profiles &amp; Tags</b>",
            "",
            "• <code>/sources</code> — Interactive source toggles (Danbooru, Yande.re, Konachan, Gelbooru, Wallhaven)",
            "• <code>/sources use yandere,konachan</code> · <code>/sources wp wallhaven</code>",
            "• <code>/focus</code> — Show current preset, weighted mix, tags, and hashtags",
            "• <code>/focus series honkai:_star_rail</code> — Switch to a series (auto-discovers chars)",
            "• <code>/focus tags scenery, night_sky</code> — Switch to pure tag search mode",
            "• <code>/focus add series honkai:_star_rail 2, series chainsaw_man 3</code> — Mix multiple series/tags/chars by weight",
            "• <code>/focus add tags #tan #swimsuit 2, tags #beach #bikini</code> — tag groups: every tag in a group must be on the post (rarest first; extra tags beyond two are checked locally); <code>-tag</code> excludes",
            "• <code>/focus del &lt;tag&gt;</code> / <code>/focus weight &lt;tag&gt; &lt;w&gt;</code> — Remove or re-weight an entry in the mix",
            "• <code>/focus genshin</code> / <code>/focus all</code> — Switch to Genshin roster or all Danbooru",
            "• <code>/focus hashtags #HSR #Anime</code> (or <code>none</code>) — Override default caption hashtags",
            "• <code>/focus reset</code> — Revert focus back to <code>.env</code>",
            "• <code>/tag [source|all] [series|char|artist|general] &lt;query&gt;</code> — Search source tag catalogs",
            "• <code>/profiles</code> / <code>/setprofile &lt;name&gt;</code> — View or switch quality profiles",
        ]
    elif t == "chars":
        lines = [
            "👥 <b>Help · Characters, Pool, Gender, Favorites &amp; Birthdays</b>",
            "",
            "• <code>/pool</code> — Summary of cached character pool (F / M / unknown counts)",
            "• <code>/pool female|male|unknown|&lt;search&gt;</code> — List or search characters in cache",
            "• <code>/char</code> / <code>/char find &lt;query&gt;</code> — View custom chars or search Danbooru tags",
            "• <code>/char add name=tag1|tag2</code> / <code>/char del &lt;name&gt;</code> — Add/remove custom character",
            "• <code>/genderfix &lt;name&gt; &lt;male|female|clear&gt;</code> — Fix misdetected character gender live",
            "• <code>/mascot</code> / <code>/mascot add &lt;tag&gt;</code> / <code>del &lt;tag&gt;</code> — View or manage mascot tags live",
            "• <code>/fav</code> / <code>/fav add &lt;name&gt; [weight]</code> / <code>/fav del &lt;name&gt;</code> — Manage favorites",
            "• <code>/birthdays</code> — Today's &amp; upcoming birthdays (next 14 days)",
            "• <code>/birthdays add &lt;name&gt; &lt;MM-DD&gt;</code> / <code>del &lt;name&gt;</code> — Manage custom birthdays live",
            "• <code>/refreshchars</code> — Clear &amp; rebuild <code>characters.json</code> cache from Danbooru",
        ]
    elif t == "schedule":
        lines = [
            "📅 <b>Help · Schedule, Queue &amp; Approvals</b>",
            "",
            "• <code>/start</code> / <code>/status</code> — Interactive status dashboard",
            "• <code>/stats</code> — Today's &amp; 7-day analytics, queue depth, failure count",
            "• <code>/pause</code> / <code>/resume</code> — Pause or resume scheduled posting",
            "• <code>/schedule</code> — View daily slots, quiet hours, and daily limit counter",
            "• <code>/skip</code> — Skip the next scheduled slot or interval batch",
            "• <code>/smart</code> — Quality filter, learning from channel reactions, best posting hours",
            "• <code>/joins</code> — Auto-approve new channel join requests (<code>/joins on|off</code>)",
            "• <code>/queue</code> — Inspect pending, partially delivered, and failed queue items",
            "• <code>/retry</code> / <code>/retry uncertain</code> — Re-queue failed (or ambiguous) items",
            "• <code>/clearqueue</code> — Clear pending queue items (with confirmation)",
            "• <code>/approvals</code> — List pending manual approvals &amp; uncertain writes",
            "• <code>/reconcile &lt;id&gt; delivered|retry|discard</code> / <code>/clearuncertain</code> — Resolve uncertain previews",
        ]
    elif t == "system":
        lines = [
            "🛠 <b>Help · Moderation, Backups, Logs &amp; Updates</b>",
            "",
            "• <code>/logs [n]</code> — Show last <code>n</code> console log lines (default 25, max 60)",
            "• <code>/ban &lt;post_id&gt;</code> — Permanently block a Danbooru post ID",
            "• <code>/unban &lt;post_id&gt;</code> — Remove a post ID from history blocklist",
            "• <code>/backup</code> — Push snapshot to GitHub Gist + send portable <code>.zip</code>",
            "• <code>/restore gist</code> — Restore <code>data/</code> from GitHub Gist and restart",
            "• Send/reply <code>.zip</code> with <code>/restore</code> — Restore <code>data/</code> from backup zip",
            "• <code>/credentials</code> — Manage local API keys &amp; source URLs (excluded from backups)",
            "• <code>/update</code> — Pull latest script from GitHub and restart",
            "• <code>/restart</code> — Restart bot process cleanly",
        ]
    else:
        lines = [
            "📖 <b>Admin Command Reference</b>",
            "",
            "Everything from <code>.env</code> (except tokens/secrets) can be controlled live from this DM:",
            "",
            "• <b>Posting:</b> <code>/post</code> (supports <code>char</code>, <code>tag1, tag2</code>, <code>rating</code>, <code>s 3,q 5</code>), <code>/dryrun</code>, <code>/wallpaper</code>, <code>/official</code>, <code>/index</code>",
            "• <b>Live Config:</b> <code>/config</code>, <code>/set &lt;key&gt; &lt;val&gt;</code>, <code>/unset &lt;key&gt;</code>, <code>/resetconfig</code>, <code>/filter</code>",
            "• <b>Focus &amp; Tags:</b> <code>/focus</code> (single or weighted <code>/focus add</code>), <code>/tag</code>, <code>/profiles</code>, <code>/setprofile</code>",
            "• <b>Chars &amp; Events:</b> <code>/pool</code>, <code>/char</code>, <code>/mascot</code>, <code>/genderfix</code>, <code>/fav</code>, <code>/birthdays</code>, <code>/refreshchars</code>",
            "• <b>Schedule &amp; Queue:</b> <code>/start</code>, <code>/stats</code>, <code>/pause</code>, <code>/resume</code>, <code>/schedule</code>, <code>/skip</code>, <code>/queue</code>, <code>/approvals</code>",
            "• <b>Maintenance:</b> <code>/logs</code>, <code>/credentials</code>, <code>/ban</code>, <code>/unban</code>, <code>/backup</code>, <code>/restore</code>, <code>/update</code>, <code>/restart</code>",
            "",
            "Tap a topic below for full syntax &amp; examples, or run <code>/help all</code>.",
        ]
    return "\n".join(lines), _help_keyboard(t if t != "overview" else "")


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
    sauce_commands = [
        {"command": "sauce", "description": "Find image sources"},
        {"command": "sfw", "description": "Safe source search"},
        {"command": "nsfw", "description": "Search adult source databases"},
        {"command": "art", "description": "Search art databases"},
        {"command": "anime", "description": "Find anime episode from frame"},
        {"command": "spoiler", "description": "Toggle NSFW result spoilers"},
        {"command": "setmask", "description": "Set SauceNAO database filter"},
        {"command": "setkey", "description": "Set personal SauceNAO key"},
        {"command": "delkey", "description": "Remove personal SauceNAO key"},
        {"command": "quota", "description": "View search quota and cache"},
    ] if cfg.sauce_lookup_enabled else []
    if cfg.sauce_lookup_enabled:
        try:
            tg_call(cfg, "setMyCommands", {"commands": json.dumps(sauce_commands + [
                {"command": "start", "description": "Show bot help"},
                {"command": "help", "description": "Show bot help"},
            ])})
        except Exception as exc:
            log(f"[WARN] could not register reverse-search commands: {exc}")
    cmds_json = json.dumps(ADMIN_MENU_COMMANDS + sauce_commands)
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


def _admin_command_loop(cfg: Config, hist: History, state: State, sauce_bot=None) -> None:
    """Single Telegram long-poller for admin controls and optional reverse-image search."""
    offset = 0
    try:
        tg_call(cfg, "deleteWebhook", {"drop_pending_updates": "true"})
    except Exception as exc:
        log(f"[WARN] deleteWebhook failed: {exc}")
    _register_admin_menu(cfg)
    _notify_admins_started(cfg, hist, state)
    if cfg.admin_ids:
        log(f"[INFO] admin DM dashboard enabled for {len(cfg.admin_ids)} admin(s)")
    if sauce_bot is not None:
        log("[INFO] SauceNAO/trace.moe reverse image search enabled")

    back_kb = {"inline_keyboard": [[{"text": "⬅️ Back to Dashboard", "callback_data": "view:dash"}]]}

    while not STOP.is_set():
        try:
            updates = tg_call(
                cfg,
                "getUpdates",
                {
                    "offset": str(offset),
                    "timeout": "25",
                    "allowed_updates": '["message","callback_query","inline_query","message_reaction_count","chat_join_request"]',
                },
            )
            if not isinstance(updates, list):
                continue
            for upd in updates:
                offset = max(offset, int(upd.get("update_id") or 0) + 1)

                if isinstance(upd.get("chat_join_request"), dict):
                    try:
                        _handle_join_request(cfg, upd["chat_join_request"])
                    except Exception as exc:
                        log(f"[WARN] join request skipped: {exc}")
                    continue
                if isinstance(upd.get("message_reaction_count"), dict):
                    try:
                        _smart_on_reaction_count(cfg, upd["message_reaction_count"])
                    except Exception as exc:
                        log(f"[WARN] reaction update skipped: {exc}")
                    continue
                inline_query = upd.get("inline_query")
                if sauce_bot is not None and isinstance(inline_query, dict):
                    sauce_bot._submit(sauce_bot.handle_inline_query, inline_query)
                    continue
                incoming_message = upd.get("message")
                if sauce_bot is not None and isinstance(incoming_message, dict):
                    chat = incoming_message.get("chat") or {}
                    sender = (incoming_message.get("from") or {}).get("id")
                    msg_text = str(incoming_message.get("text") or incoming_message.get("caption") or "").strip()
                    cmd = msg_text.split()[0].split("@")[0].lower() if msg_text.startswith("/") else ""
                    sauce_commands = {"/sauce", "/sfw", "/nsfw", "/art", "/anime", "/spoiler",
                                      "/setmask", "/setkey", "/delkey", "/quota"}
                    if cmd in ("/start", "/help") and sender not in cfg.admin_ids:
                        sauce_commands.add(cmd)
                    has_private_image = (
                        str(chat.get("type") or "") == "private" and not cmd
                        and sauce_bot.extract_image_info(incoming_message) is not None
                    )
                    if cmd in sauce_commands or has_private_image:
                        sauce_bot.handle_message(incoming_message)
                        continue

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
                                state.set("focus", {})
                                state.set("active_profile", None)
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
                    elif data.startswith("cfg:"):
                        sec = data.split(":", 1)[1].strip().lower()
                        txt, kb = _build_config_view(cfg, state, sec)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                        else:
                            _send_admin_msg(cfg, chat_id, txt, kb)
                        toast = f"Config: {sec}"
                    elif data.startswith("hlp:"):
                        topic = data.split(":", 1)[1].strip().lower()
                        txt, kb = _build_help_view(topic)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                        else:
                            _send_admin_msg(cfg, chat_id, txt, kb)
                        toast = f"Help: {topic}"
                    elif data.startswith("src:"):
                        _, act_s, val_s = (data.split(":", 2) + ["", ""])[:3]
                        if act_s == "toggle":
                            cur_s = list(cfg.sources)
                            if val_s in cur_s:
                                if len(cur_s) <= 1:
                                    toast = "Keep at least 1 active source"
                                else:
                                    cur_s.remove(val_s)
                                    _set_override(cfg, state, "sources", ",".join(cur_s))
                                    toast = f"Disabled {val_s}"
                            else:
                                cur_s.append(val_s)
                                _set_override(cfg, state, "sources", ",".join(cur_s))
                                toast = f"Enabled {val_s}"
                        elif act_s == "preset":
                            preset_map = {
                                "danbooru": "danbooru",
                                "boorus": "danbooru,yandere,konachan,gelbooru",
                                "all": "danbooru,yandere,konachan,gelbooru,wallhaven",
                            }
                            _set_override(cfg, state, "sources", preset_map.get(val_s, "danbooru"))
                            toast = f"Sources → {val_s}"
                        elif act_s == "wp":
                            _set_override(cfg, state, "wp_sources", val_s)
                            toast = f"WP sources → {val_s}"
                        stxt, skb = _build_sources_view(cfg, state)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, stxt, skb)
                    elif data.startswith("cset:"):
                        _, sec, key, val = (data.split(":", 3) + ["", "", ""])[:4]
                        if key == "_pause":
                            new_p = not bool(state.get("paused", False))
                            state.set("paused", new_p)
                            WAKE.set()
                            toast = "⏸ Paused" if new_p else "▶️ Resumed"
                        elif key == "_skip":
                            if cfg.schedule_slots:
                                today = local_today()
                                sched = state.get("scheduler_slots") or {}
                                done_s = set(sched.get("done") or []) | set(sched.get("skipped") or []) if sched.get("date") == today else set()
                                nxt = next((sl for sl in cfg.schedule_slots if sl["time"] not in done_s), None)
                                if nxt:
                                    _mark_schedule_slot(state, nxt["time"], kind="skipped", today=today)
                                    toast = f"⏭ Skipped {nxt['time']}"
                                else:
                                    toast = "No slots left today"
                            else:
                                state.set("skip_next_interval", True)
                                toast = "⏭ Next batch skipped"
                        elif key == "_reset":
                            _, ckb = _create_confirm(state, "resetconfig")
                            _send_admin_msg(cfg, chat_id, "⚠️ Clear all live overrides and restart?", ckb)
                            toast = "Confirm reset"
                        else:
                            ok, _ = _set_override(cfg, state, key, val)
                            toast = f"{key} → {val}" if ok else "Update failed"
                        if key != "_reset":
                            txt, kb = _build_config_view(cfg, state, sec)
                            if msg_id:
                                _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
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
                                    "id": f"{str(p_obj.get('_source') or 'danbooru')}_approved_post_{pid}",
                                    "source": str(p_obj.get("_source") or "danbooru"),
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
                            if SMART is not None and cfg.smart_learning:
                                SMART.record_feedback(p_obj, False)
                            hist.add(int(p_obj.get("id") or 0), str(p_obj.get("md5") or ""))
                            _sync_slot_approval_state(state, str(ap_rec.get("slot_time") or ""))
                            toast = "❌ Rejected"
                            if msg_id:
                                try:
                                    tg_call(cfg, "editMessageCaption", {"chat_id": chat_id, "message_id": str(msg_id), "caption": f"❌ Rejected post <code>{html.escape(shown_post_id(p_obj))}</code>.", "parse_mode": "HTML"})
                                except Exception:
                                    pass
                        else:
                            if SMART is not None and cfg.smart_learning:
                                SMART.record_feedback(ap_rec.get("post") or {}, True)
                            _sync_slot_approval_state(state, str(ap_rec.get("slot_time") or ""))
                            toast = "✅ Queued to publish"
                            WAKE.set()
                            if msg_id:
                                p_obj = ap_rec.get("post") or {}
                                try:
                                    tg_call(cfg, "editMessageCaption", {"chat_id": chat_id, "message_id": str(msg_id), "caption": f"✅ Approved post <code>{html.escape(shown_post_id(p_obj))}</code> — queued for delivery...", "parse_mode": "HTML"})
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
                        txt, kb = _build_config_view(cfg, state)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                    elif data == "view:sources":
                        txt, kb = _build_sources_view(cfg, state)
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                    elif data == "view:creds":
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, _build_credentials_view(cfg), _creds_keyboard())
                    elif data == "view:env" or data.startswith("envg:"):
                        txt, kb = _build_env_view(cfg, state, data.split(":", 1)[1] if data.startswith("envg:") else "core")
                        if msg_id:
                            _edit_admin_msg(cfg, chat_id, msg_id, txt, kb)
                    elif data == "act:health":
                        toast = "🩺 Testing sources..."
                        _queue_action("health", chat_id)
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
                    elif data == "act:variant":
                        toast = "🎭 Queued paired variant album"
                        _queue_action("variant", chat_id)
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
                    topic = args[0].strip().lower() if args else "overview"
                    if topic == "all":
                        for hk, _ in _HELP_TABS:
                            htxt, _ = _build_help_view(hk)
                            _send_admin_msg(cfg, chat_id, htxt)
                    else:
                        htxt, hkb = _build_help_view(topic)
                        _send_admin_msg(cfg, chat_id, htxt, hkb)
                elif cmd == "/stats":
                    _send_admin_msg(cfg, chat_id, _build_stats_view(cfg, hist, state))
                elif cmd == "/logs":
                    n = int(args[0]) if args and args[0].isdigit() else 25
                    _send_admin_msg(cfg, chat_id, _build_logs_view(n))
                elif cmd in ("/tag", "/findtag"):
                    if not args:
                        _send_admin_msg(
                            cfg, chat_id,
                            "🔍 <b>Search Source Tag Catalogs</b>\n\n"
                            "Usage: <code>/tag [source|all] [series|char|artist|general] &lt;query&gt;</code>\n"
                            "Examples:\n"
                            "• <code>/tag gelbooru char firefly</code>\n"
                            "• <code>/tag all scenery</code>\n"
                            "• <code>/tag series star rail</code> (searches active sources)"
                        )
                    else:
                        source_list = list(cfg.sources) or ["danbooru"]
                        cat_filter = ""
                        q_parts = args
                        explicit_src = _norm_source(args[0]) if args else ""
                        if explicit_src:
                            source_list = [explicit_src]
                            q_parts = args[1:]
                        elif args and args[0].lower() == "all":
                            source_list = list(VALID_SOURCES)
                            q_parts = args[1:]
                        if len(q_parts) >= 2 and q_parts[0].lower() in _DANBOORU_CAT_IDS:
                            cat_filter = q_parts[0].lower()
                            q_parts = q_parts[1:]
                        q_str = " ".join(q_parts).strip()
                        try:
                            hits = []
                            errors = []
                            for source_name in source_list:
                                try:
                                    source_hits = _search_source_tags(cfg, source_name, q_str, category=cat_filter, limit=8)
                                    hits.extend((source_name, *hit) for hit in source_hits)
                                except Exception as source_exc:
                                    errors.append(f"{source_name}: {str(source_exc)[:90]}")
                            if not hits:
                                tail = ("\n\n" + html.escape("; ".join(errors))) if errors else ""
                                _send_admin_msg(cfg, chat_id, f"No tags found for <code>{html.escape(q_str)}</code> in <code>{html.escape(', '.join(source_list))}</code>.{tail}")
                            else:
                                rows = []
                                for src, tname, cat_label, cnt in hits:
                                    count_label = f"{cnt:,} posts" if cnt else "count unavailable"
                                    rows.append(f"• <code>{html.escape(tname)}</code> <i>[{html.escape(src)} · {html.escape(cat_label)}]</i> — {count_label}")
                                cat_hdr = f" ({cat_filter})" if cat_filter else ""
                                err_tail = ("\n\nSome sources failed: " + html.escape("; ".join(errors))) if errors else ""
                                _send_admin_msg(
                                    cfg, chat_id,
                                    f"🔍 <b>Tag results for '{html.escape(q_str)}'</b>{html.escape(cat_hdr)}\n\n"
                                    + "\n".join(rows) + err_tail
                                )
                        except Exception as exc:
                            _send_admin_msg(cfg, chat_id, f"❌ Tag search failed: <code>{html.escape(str(exc)[:200])}</code>")
                elif cmd in ("/sources", "/source"):
                    if not args:
                        stxt, skb = _build_sources_view(cfg, state)
                        _send_admin_msg(cfg, chat_id, stxt, skb)
                    else:
                        sub = args[0].strip().lower()
                        rest_s = " ".join(args[1:]).strip()
                        if sub in ("use", "set") and rest_s:
                            ok, reply = _set_override(cfg, state, "sources", rest_s)
                            _send_admin_msg(cfg, chat_id, ("✅ " if ok else "❌ ") + reply)
                        elif sub == "add" and rest_s:
                            add_s = parse_sources_list(rest_s)
                            if not add_s:
                                _send_admin_msg(cfg, chat_id, f"❌ Unknown source. Valid: <code>{', '.join(VALID_SOURCES)}</code>")
                            else:
                                merged = list(dict.fromkeys(list(cfg.sources) + add_s))
                                ok, reply = _set_override(cfg, state, "sources", ",".join(merged))
                                _send_admin_msg(cfg, chat_id, ("✅ " if ok else "❌ ") + reply)
                        elif sub in ("del", "rm", "remove") and rest_s:
                            drop = set(parse_sources_list(rest_s))
                            kept = [s for s in cfg.sources if s not in drop]
                            if not kept:
                                _send_admin_msg(cfg, chat_id, "❌ Must keep at least one active source.")
                            else:
                                ok, reply = _set_override(cfg, state, "sources", ",".join(kept))
                                _send_admin_msg(cfg, chat_id, ("🗑 " if ok else "❌ ") + reply)
                        elif sub in ("wp", "wallpaper") and rest_s:
                            ok, reply = _set_override(cfg, state, "wp_sources", rest_s)
                            _send_admin_msg(cfg, chat_id, ("✅ " if ok else "❌ ") + reply)
                        else:
                            stxt, skb = _build_sources_view(cfg, state)
                            _send_admin_msg(cfg, chat_id, stxt, skb)
                elif cmd == "/focus":
                    if not args:
                        _send_admin_msg(cfg, chat_id, _build_focus_view(cfg, state))
                    else:
                        sub = args[0].strip().lower()
                        rest = " ".join(args[1:]).strip()
                        def _clear_focus_ov() -> None:
                            ov_cur = dict(state.get("overrides") or {})
                            changed_ov = False
                            for fk in ("bot_preset", "series_tags", "search_tags", "default_hashtags"):
                                if fk in ov_cur:
                                    ov_cur.pop(fk, None)
                                    changed_ov = True
                            if changed_ov:
                                state.set("overrides", ov_cur)

                        if sub == "reset":
                            _clear_focus_ov()
                            state.set("focus", {})
                            apply_state_overrides(cfg, state)
                            _send_admin_msg(cfg, chat_id, "♻️ Focus reverted to <code>.env</code> defaults.\n\n" + _build_focus_view(cfg, state))
                        elif sub == "genshin":
                            _clear_focus_ov()
                            state.set("focus", {
                                "bot_preset": "genshin",
                                "series_tags": ["genshin_impact"],
                                "search_tags": [],
                                "default_hashtags": "#genshin_impact",
                            })
                            apply_state_overrides(cfg, state)
                            _queue_action("refreshchars", chat_id)
                            _send_admin_msg(cfg, chat_id, "✅ Focus switched to <b>Genshin Impact</b> (rebuilding character cache...).")
                        elif sub == "all":
                            _clear_focus_ov()
                            state.set("focus", {
                                "bot_preset": "all",
                                "series_tags": [],
                                "search_tags": [],
                                "default_hashtags": "",
                            })
                            apply_state_overrides(cfg, state)
                            _send_admin_msg(cfg, chat_id, "✅ Focus switched to <b>all</b> (general Danbooru art).")
                        elif sub == "series":
                            if not rest:
                                _send_admin_msg(cfg, chat_id, "Usage: <code>/focus series honkai:_star_rail</code> (comma-separated for multiple).\nFind official tags with <code>/tag series &lt;name&gt;</code>.")
                            else:
                                stags = [_norm_tag(t) for t in re.split(r"[,;]+", rest) if t.strip()]
                                try:
                                    rows = dan_get_json(cfg, _EP_TAGS, {
                                        _Q_NAME_COMMA: ",".join(stags),
                                        "limit": "20",
                                        "only": _F_NAME_COUNT,
                                    })
                                    counts = {str(r["name"]): int(r.get("post_count") or 0) for r in (rows if isinstance(rows, list) else []) if isinstance(r, dict) and r.get("name")}
                                    missing = [t for t in stags if counts.get(t, 0) <= 0]
                                except Exception:
                                    missing = []
                                if missing:
                                    _send_admin_msg(
                                        cfg, chat_id,
                                        f"❌ Tag(s) not found on Danbooru: <code>{html.escape(', '.join(missing))}</code>\n"
                                        f"Try <code>/tag series {html.escape(missing[0].replace('_', ' '))}</code> to find the exact official tag."
                                    )
                                else:
                                    auto_ht = " ".join(h for h in (_tag_to_hashtag(s) for s in stags) if h)
                                    _clear_focus_ov()
                                    state.set("focus", {
                                        "bot_preset": "series",
                                        "series_tags": stags,
                                        "search_tags": [],
                                        "default_hashtags": auto_ht,
                                    })
                                    apply_state_overrides(cfg, state)
                                    _queue_action("refreshchars", chat_id)
                                    _send_admin_msg(
                                        cfg, chat_id,
                                        f"✅ Focus switched to series: <code>{html.escape(', '.join(stags))}</code>\n"
                                        f"Hashtags: <code>{html.escape(auto_ht or '(none)')}</code> · Discovering top characters..."
                                    )
                        elif sub == "tags":
                            if not rest:
                                _send_admin_msg(cfg, chat_id, "Usage: <code>/focus tags scenery, night_sky</code>")
                            else:
                                qtags = [g for g in (normalize_tag_group(t) for t in re.split(r"[,;]+", rest)) if g]
                                cur_f = dict(state.get("focus") or {})
                                cur_f["bot_preset"] = "tags"
                                _clear_focus_ov()
                                cur_f["search_tags"] = qtags
                                cur_f.setdefault("series_tags", [])
                                cur_f.setdefault("default_hashtags", "")
                                state.set("focus", cur_f)
                                apply_state_overrides(cfg, state)
                                _send_admin_msg(cfg, chat_id, f"✅ Focus switched to tag mode: <code>{html.escape(', '.join(qtags))}</code>.")
                        elif sub == "add":
                            entries, err = _parse_focus_add_entries(rest)
                            if err:
                                _send_admin_msg(cfg, chat_id, f"❌ {err}")
                            else:
                                check_tags = [e["value"] for e in entries if e["kind"] in ("series", "char")]
                                missing: List[str] = []
                                if check_tags:
                                    try:
                                        rows = dan_get_json(cfg, _EP_TAGS, {
                                            _Q_NAME_COMMA: ",".join(check_tags),
                                            "limit": "40",
                                            "only": _F_NAME_COUNT,
                                        })
                                        counts = {
                                            str(r["name"]): int(r.get("post_count") or 0)
                                            for r in (rows if isinstance(rows, list) else [])
                                            if isinstance(r, dict) and r.get("name")
                                        }
                                        missing = [t for t in check_tags if counts.get(t, 0) <= 0]
                                    except Exception:
                                        missing = []
                                if missing:
                                    _send_admin_msg(
                                        cfg, chat_id,
                                        f"❌ Tag(s) not found on Danbooru: <code>{html.escape(', '.join(missing))}</code>\n"
                                        f"Try <code>/tag {html.escape(missing[0].replace('_', ' '))}</code> to find the exact official tag."
                                    )
                                else:
                                    cur_items: List[dict] = list(cfg.focus_items)
                                    if not cur_items:
                                        for s in cfg.series_tags:
                                            cur_items.append({"kind": "series", "value": s, "weight": 1.0})
                                        for qt in cfg.search_tags:
                                            cur_items.append({"kind": "tags", "value": qt, "weight": 1.0})
                                    for ne in entries:
                                        matched = next((x for x in cur_items if x["kind"] == ne["kind"] and (
                                            x["value"] == ne["value"]
                                            or (ne["kind"] == "tags" and tag_group_key(x["value"]) == tag_group_key(ne["value"])))), None)
                                        if matched:
                                            matched["weight"] = ne["weight"]
                                        else:
                                            cur_items.append(ne)
                                    ser_list = [x["value"] for x in cur_items if x["kind"] == "series"]
                                    tag_list = [x["value"] for x in cur_items if x["kind"] == "tags"]
                                    auto_ht = " ".join(h for h in (_tag_to_hashtag(s) for s in ser_list) if h)
                                    _clear_focus_ov()
                                    state.set("focus", {
                                        "bot_preset": "mixed",
                                        "items": cur_items,
                                        "series_tags": ser_list,
                                        "search_tags": tag_list,
                                        "default_hashtags": auto_ht,
                                    })
                                    apply_state_overrides(cfg, state)
                                    warn: List[str] = []
                                    for ne in entries:
                                        if ne["kind"] == "tags":
                                            try:
                                                if _count_posts(cfg, " ".join(ne["value"].split()[:2])) <= 0:
                                                    warn.append(ne["value"])
                                            except Exception:
                                                pass
                                    wtxt = ("\n⚠️ No Danbooru posts for: <code>" + html.escape("; ".join(warn))
                                            + "</code>. Check the spelling with <code>/tag &lt;name&gt;</code>.") if warn else ""
                                    _send_admin_msg(cfg, chat_id, "✅ Updated weighted focus mix!" + wtxt + "\n\n" + _build_focus_view(cfg, state))
                        elif sub in ("del", "remove", "rm"):
                            if not rest:
                                _send_admin_msg(cfg, chat_id, "Usage: <code>/focus del honkai:_star_rail</code>")
                            else:
                                target = _norm_tag(rest)
                                gk = tag_group_key(rest)
                                cur_items = [x for x in cfg.focus_items if _norm_tag(x["value"]) != target and x["value"].lower() != rest.strip().lower()
                                             and not (x["kind"] == "tags" and tag_group_key(x["value"]) == gk)]
                                if len(cur_items) == len(cfg.focus_items):
                                    _send_admin_msg(cfg, chat_id, f"❌ <code>{html.escape(rest)}</code> is not in the current focus mix.")
                                else:
                                    _clear_focus_ov()
                                    if cur_items:
                                        ser_list = [x["value"] for x in cur_items if x["kind"] == "series"]
                                        tag_list = [x["value"] for x in cur_items if x["kind"] == "tags"]
                                        auto_ht = " ".join(h for h in (_tag_to_hashtag(s) for s in ser_list) if h)
                                        state.set("focus", {
                                            "bot_preset": "mixed",
                                            "items": cur_items,
                                            "series_tags": ser_list,
                                            "search_tags": tag_list,
                                            "default_hashtags": auto_ht,
                                        })
                                    else:
                                        state.set("focus", {"bot_preset": "all", "items": [], "series_tags": [], "search_tags": [], "default_hashtags": ""})
                                    apply_state_overrides(cfg, state)
                                    _send_admin_msg(cfg, chat_id, f"🗑 Removed <code>{html.escape(rest)}</code> from focus.\n\n" + _build_focus_view(cfg, state))
                        elif sub == "weight":
                            w_parts = rest.split()
                            if len(w_parts) < 2:
                                _send_admin_msg(cfg, chat_id, "Usage: <code>/focus weight chainsaw_man 5</code>")
                            else:
                                try:
                                    new_w = float(w_parts[-1])
                                    if new_w <= 0:
                                        raise ValueError
                                except ValueError:
                                    _send_admin_msg(cfg, chat_id, "❌ Weight must be a positive number (e.g. <code>2</code> or <code>1.5</code>).")
                                else:
                                    t_raw = " ".join(w_parts[:-1]).strip()
                                    t_norm = _norm_tag(t_raw)
                                    cur_items = [dict(x) for x in cfg.focus_items]
                                    hit = next((x for x in cur_items if _norm_tag(x["value"]) == t_norm or x["value"].lower() == t_raw.lower()
                                               or (x["kind"] == "tags" and tag_group_key(x["value"]) == tag_group_key(t_raw))), None)
                                    if not hit:
                                        _send_admin_msg(cfg, chat_id, f"❌ <code>{html.escape(t_raw)}</code> is not in the current focus mix.")
                                    else:
                                        hit["weight"] = new_w
                                        cur_f = dict(state.get("focus") or {})
                                        cur_f["bot_preset"] = "mixed"
                                        cur_f["items"] = cur_items
                                        _clear_focus_ov()
                                        state.set("focus", cur_f)
                                        apply_state_overrides(cfg, state)
                                        _send_admin_msg(cfg, chat_id, f"⚖️ Updated weight for <code>{html.escape(hit['value'])}</code> → <b>{new_w:g}</b>\n\n" + _build_focus_view(cfg, state))
                        elif sub == "hashtags":
                            if not rest:
                                _send_admin_msg(cfg, chat_id, "Usage: <code>/focus hashtags #HonkaiStarRail #HSR</code> or <code>/focus hashtags none</code>")
                            else:
                                cur_f = dict(state.get("focus") or {
                                    "bot_preset": cfg.bot_preset,
                                    "items": list(cfg.focus_items),
                                    "series_tags": list(cfg.series_tags),
                                    "search_tags": list(cfg.search_tags),
                                })
                                ht_val = "" if rest.lower() == "none" else " ".join(t if t.startswith("#") else "#" + t for t in rest.split())
                                _clear_focus_ov()
                                cur_f["default_hashtags"] = ht_val
                                state.set("focus", cur_f)
                                apply_state_overrides(cfg, state)
                                _send_admin_msg(cfg, chat_id, f"✅ Default hashtags set to <code>{html.escape(ht_val or '(none)')}</code>.")
                        else:
                            _send_admin_msg(cfg, chat_id, _build_focus_view(cfg, state))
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
                    sec = args[0].strip().lower() if args else "overview"
                    if sec == "all":
                        for tab_key, _ in _CONFIG_TABS:
                            if tab_key == "overrides":
                                continue
                            txt, _ = _build_config_view(cfg, state, tab_key)
                            _send_admin_msg(cfg, chat_id, txt)
                    else:
                        txt, kb = _build_config_view(cfg, state, sec)
                        _send_admin_msg(cfg, chat_id, txt, kb)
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
                                int(raw_pid) if raw_pid is not None and not isinstance(raw_pid, bool) else None
                                pid_txt = shown_post_id(post_d) if raw_pid is not None and not isinstance(raw_pid, bool) else "?"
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
                                    "id": f"{str(p_obj.get('_source') or 'danbooru')}_approved_post_{pid}",
                                    "source": str(p_obj.get("_source") or "danbooru"),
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
                elif cmd == "/joins":
                    sub = (args[0].lower() if args else "")
                    if sub in ("on", "off"):
                        ok, msg_ = _set_override(cfg, state, "auto_approve_joins", sub)
                        _send_admin_msg(cfg, chat_id, f"✅ Auto-approve new join requests: <b>{sub.upper()}</b>" if ok else f"⚠️ {html.escape(str(msg_))}")
                    else:
                        last = JOIN_STATS["last"]
                        _send_admin_msg(cfg, chat_id, "\n".join([
                            "🚪 <b>Join requests</b>",
                            f"Auto-approve new requests: <b>{'ON' if cfg.auto_approve_joins else 'OFF'}</b> (<code>/joins on|off</code>)",
                            f"This session: seen <b>{int(JOIN_STATS['seen'])}</b> · approved <b>{int(JOIN_STATS['approved'])}</b> · "
                            f"bots declined <b>{int(JOIN_STATS['declined'])}</b> · errors {int(JOIN_STATS['errors'])}"
                            + (f" · last {time.strftime('%H:%M:%S', time.localtime(last))}" if last else ""),
                            "",
                            "<i>The bot must be an admin of the channel with the “invite users” right. Telegram only tells bots about "
                            "<b>new</b> requests; to approve the ones already waiting, use the forwarder's user session: "
                            "<code>/fwd joins</code> (tg-channel-forwarder).</i>",
                        ]))
                elif cmd == "/smart":
                    sub = (args[0].lower() if args else "")
                    if sub == "reset":
                        if SMART is not None:
                            SMART.reset()
                        _send_admin_msg(cfg, chat_id, "🧹 Learned data cleared. Learning starts over from new posts.")
                    else:
                        lines = ["🧠 <b>Smart layer</b>",
                                 f"Quality filter: <b>{'ON' if cfg.smart_quality else 'OFF'}</b> · Learning: <b>{'ON' if cfg.smart_learning else 'OFF'}</b> · "
                                 f"Timing: <b>{'ON' if cfg.smart_timing else 'OFF'}</b>", ""]
                        lines += SMART.summary_lines() if SMART is not None else ["Not available."]
                        lines += ["", "<i>Toggle with</i> <code>/set smart_quality off</code>, <code>smart_learning</code>, <code>smart_timing</code>."
                                  " <code>/smart reset</code> forgets what was learned."]
                        _send_admin_msg(cfg, chat_id, "\n".join(lines))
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
                elif cmd == "/env":
                    txt, kb = _build_env_view(cfg, state, "core", " ".join(args))
                    _send_admin_msg(cfg, chat_id, txt, kb)
                elif cmd in ("/health", "/ping"):
                    _send_admin_msg(cfg, chat_id, "🩺 Testing Telegram and every source...")
                    _queue_action("health", chat_id)
                elif cmd in ("/credentials", "/credential"):
                    if not args:
                        _send_admin_msg(cfg, chat_id, _build_credentials_view(cfg), _creds_keyboard())
                    elif len(args) >= 2 and args[0].lower() == "clear":
                        key = args[1].lower()
                        if key not in _ADMIN_CREDENTIAL_ATTRIBUTES:
                            _send_admin_msg(cfg, chat_id, "❌ Unknown key. Use <code>/credentials</code> to see supported keys.")
                        else:
                            _save_admin_credential(cfg, key, None)
                            _send_admin_msg(cfg, chat_id, f"✅ Cleared <code>{html.escape(key)}</code>; its environment default is active.")
                    elif len(args) >= 3 and args[0].lower() == "set":
                        key = args[1].lower()
                        value = " ".join(args[2:]).strip()
                        try:
                            if key not in _ADMIN_CREDENTIAL_ATTRIBUTES:
                                raise ValueError("unknown key; use /credentials to see supported keys")
                            _save_admin_credential(cfg, key, value)
                            gone = ""
                            try:                                           # never leave a pasted key sitting in the chat
                                tg_call(cfg, "deleteMessage", {"chat_id": chat_id, "message_id": str(msg.get("message_id"))})
                                gone = " Your message with the value was deleted from this chat."
                            except Exception:
                                gone = " ⚠️ Delete your message with the key yourself."
                            _send_admin_msg(cfg, chat_id, f"✅ Saved <code>{html.escape(key)}</code> locally.{gone}")
                        except ValueError as exc:
                            _send_admin_msg(cfg, chat_id, f"❌ {html.escape(str(exc))}")
                    else:
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/credentials</code>, <code>/credentials set &lt;key&gt; &lt;value&gt;</code>, or <code>/credentials clear &lt;key&gt;</code>")
                elif cmd == "/set":
                    if not args:
                        cat_lines = [
                            "⚙️ <b>Live Settings</b> — Usage: <code>/set &lt;key&gt; &lt;value&gt;</code>",
                            "<i>Accepts short keys OR exact .env variable names (e.g. <code>WALLPAPER_TYPE</code>).</i>",
                            "",
                            *[f"• <b>{c}</b>: <code>{', '.join(ks)}</code>" for c, ks in _SET_CATEGORY_KEYS.items()],
                            "",
                            "Browse interactively: <code>/config</code> · Revert one: <code>/unset &lt;key&gt;</code>",
                        ]
                        _send_admin_msg(cfg, chat_id, "\n".join(cat_lines))
                    elif len(args) == 1:
                        cat = args[0].strip().lower()
                        if cat in _SET_CATEGORY_KEYS:
                            txt, kb = _build_config_view(cfg, state, cat)
                            _send_admin_msg(cfg, chat_id, txt, kb)
                        else:
                            _send_admin_msg(cfg, chat_id, f"Usage: <code>/set {html.escape(args[0])} &lt;value&gt;</code>\nUse <code>none</code> to clear list/text settings, or <code>/unset {html.escape(args[0])}</code> to revert to <code>.env</code>.")
                    else:
                        ok, reply = _set_override(cfg, state, args[0], " ".join(args[1:]))
                        _send_admin_msg(cfg, chat_id, ("✅ " if ok else "❌ ") + reply)
                elif cmd == "/unset":
                    if not args:
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/unset &lt;key&gt;</code> (reverts one live setting back to <code>.env</code>)")
                    else:
                        ok, reply = _unset_override(cfg, state, args[0])
                        _send_admin_msg(cfg, chat_id, ("♻️ " if ok else "❌ ") + reply)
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
                                rows = dan_get_json(cfg, _EP_TAGS, {
                                    _Q_NAME_COMMA: ",".join(tags),
                                    "limit": "20",
                                    "only": _F_NAME_COUNT,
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
                elif cmd in ("/dryrun", "/preview"):
                    src_arg, clean_args = _extract_source_arg(args)
                    char_arg, r_plan, cnt_arg = _parse_post_args(clean_args)
                    _send_admin_msg(cfg, chat_id, "🧪 Running dry-run preview (nothing will be posted or recorded)...")
                    _queue_action("dryrun", chat_id, {"char": char_arg, "count": cnt_arg, "rating_plan": r_plan, "source": src_arg})
                elif cmd == "/pool":
                    try:
                        chars = apply_gender_overrides(cfg, get_characters(cfg))
                    except Exception as exc:
                        _send_admin_msg(cfg, chat_id, f"❌ Could not load character pool: <code>{html.escape(str(exc)[:200])}</code>")
                    else:
                        if not chars:
                            _send_admin_msg(cfg, chat_id, "👥 Character pool is empty (tag/all mode active, or run <code>/refreshchars</code>).")
                        else:
                            f_l = sorted(k for k, v in chars.items() if v.get("gender") == "female")
                            m_l = sorted(k for k, v in chars.items() if v.get("gender") == "male")
                            ms_l = sorted(k for k, v in chars.items() if v.get("gender") == "mascot")
                            u_l = sorted(k for k, v in chars.items() if v.get("gender") not in ("female", "male", "mascot"))
                            sub = args[0].strip().lower() if args else ""
                            if sub in ("female", "f", "male", "m", "mascot", "mascots", "unknown", "u", "?"):
                                if sub in ("female", "f"):
                                    chosen, hdr = f_l, "👩 Female"
                                elif sub in ("male", "m"):
                                    chosen, hdr = m_l, "👨 Male"
                                elif sub in ("mascot", "mascots"):
                                    chosen, hdr = ms_l, "🐾 Mascot"
                                else:
                                    chosen, hdr = u_l, "❓ Unknown"
                                body_parts: List[str] = []
                                used_len = 0
                                for nm in chosen:                       # fit as many names as one Telegram message allows
                                    piece = html.escape(nm)
                                    if used_len + len(piece) + 2 > 3400:
                                        break
                                    body_parts.append(piece)
                                    used_len += len(piece) + 2
                                body = ", ".join(body_parts) + (f" ... (+{len(chosen) - len(body_parts)})" if len(body_parts) < len(chosen) else "")
                                _send_admin_msg(cfg, chat_id, f"{hdr} <b>Pool ({len(chosen)})</b>\n\n{body or '<i>(none)</i>'}")
                            elif args:
                                q = " ".join(args).strip().lower()
                                matches = [
                                    f"• <b>{html.escape(k)}</b> ({v.get('gender', '?')}) — <code>{html.escape(', '.join(v.get('tags') or []))}</code>"
                                    for k, v in sorted(chars.items())
                                    if q in k.lower() or any(q in t for t in (v.get("tags") or []))
                                ]
                                _send_admin_msg(
                                    cfg, chat_id,
                                    f"🔍 <b>Pool Search '{html.escape(q)}' ({len(matches)})</b>\n\n"
                                    + ("\n".join(matches[:25]) if matches else "<i>No matching characters in pool.</i>")
                                )
                            else:
                                _send_admin_msg(
                                    cfg, chat_id,
                                    f"👥 <b>Character Pool ({len(chars)} total)</b>\n\n"
                                    f"• 👩 Female: <b>{len(f_l)}</b>\n"
                                    f"• 👨 Male: <b>{len(m_l)}</b>\n"
                                    f"• 🐾 Mascots: <b>{len(ms_l)}</b>\n"
                                    f"• ❓ Unknown: <b>{len(u_l)}</b>\n\n"
                                    "Inspect: <code>/pool female</code> · <code>/pool male</code> · <code>/pool mascots</code> · <code>/pool &lt;name&gt;</code>"
                                )
                elif cmd in ("/birthdays", "/bday"):
                    sub = args[0].strip().lower() if args else ""
                    if sub == "add" and len(args) >= 3:
                        md = args[-1].strip()
                        cname = " ".join(args[1:-1]).strip().lower()
                        if not re.fullmatch(r"\d{2}-\d{2}", md) or not cname:
                            _send_admin_msg(cfg, chat_id, "Usage: <code>/birthdays add Rem 02-02</code>")
                        else:
                            cb = dict(cfg.custom_birthdays)
                            cb[cname] = md
                            raw_cb = ", ".join(f"{k}={v}" for k, v in sorted(cb.items()))
                            ok, reply = _set_override(cfg, state, "custom_birthdays", raw_cb)
                            if ok and not cfg.birthdays:
                                _set_override(cfg, state, "birthdays", "on")
                            _send_admin_msg(cfg, chat_id, ("🎂 " if ok else "❌ ") + reply)
                    elif sub in ("del", "rm", "remove") and len(args) >= 2:
                        cname = " ".join(args[1:]).strip().lower()
                        cb = dict(cfg.custom_birthdays)
                        if cname in cb:
                            del cb[cname]
                            raw_cb = ", ".join(f"{k}={v}" for k, v in sorted(cb.items())) if cb else "none"
                            _set_override(cfg, state, "custom_birthdays", raw_cb)
                            _send_admin_msg(cfg, chat_id, f"🗑 Removed custom birthday for <b>{html.escape(cname.title())}</b>.")
                        else:
                            _send_admin_msg(cfg, chat_id, f"❌ No custom birthday found for <code>{html.escape(cname)}</code>.")
                    else:
                        lt = time.localtime()
                        leap = _is_leap(lt.tm_year)
                        table: Dict[str, str] = {}
                        if cfg.bot_preset == "genshin":
                            table.update(BIRTHDAYS)
                        table.update(cfg.custom_birthdays)
                        upcoming: List[Tuple[int, str, str]] = []
                        for offset_d in range(15):
                            t_lt = time.localtime(time.time() + offset_d * 86400)
                            md = time.strftime("%m-%d", t_lt)
                            for bname, bmd in table.items():
                                if bmd == md or (md == "02-28" and not leap and bmd == "02-29"):
                                    upcoming.append((offset_d, md, bname.title()))
                        rows = [
                            f"{'🎂' if od == 0 else '•'} <code>{md}</code> — <b>{html.escape(bn)}</b>" + (" <i>(TODAY)</i>" if od == 0 else "")
                            for od, md, bn in upcoming[:25]
                        ]
                        _send_admin_msg(
                            cfg, chat_id,
                            f"🎂 <b>Birthdays</b> (enabled: <b>{'ON' if cfg.birthdays else 'OFF'}</b> · at <b>{_fmt_clock(cfg.bday_minute)}</b> · custom: <b>{len(cfg.custom_birthdays)}</b>)\n\n"
                            + ("\n".join(rows) if rows else "<i>No birthdays in the next 14 days for current preset.</i>")
                            + "\n\nAdd/remove: <code>/birthdays add Rem 02-02</code> · <code>/birthdays del rem</code>"
                        )
                elif cmd == "/genderfix":
                    if len(args) < 2 or args[-1].strip().lower() not in ("male", "female", "clear", "del"):
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/genderfix &lt;name&gt; &lt;male|female|clear&gt;</code>")
                    else:
                        gval = args[-1].strip().lower()
                        cname = " ".join(args[:-1]).strip().lower()
                        go = dict(cfg.gender_overrides)
                        if gval in ("clear", "del"):
                            if cname in go:
                                del go[cname]
                                raw_go = ", ".join(f"{k}={v}" for k, v in sorted(go.items())) if go else "none"
                                _set_override(cfg, state, "gender_overrides", raw_go)
                                _send_admin_msg(cfg, chat_id, f"♻️ Cleared gender override for <b>{html.escape(cname)}</b>.")
                            else:
                                _send_admin_msg(cfg, chat_id, f"❌ No gender override for <code>{html.escape(cname)}</code>.")
                        else:
                            go[cname] = gval
                            raw_go = ", ".join(f"{k}={v}" for k, v in sorted(go.items()))
                            ok, reply = _set_override(cfg, state, "gender_overrides", raw_go)
                            _send_admin_msg(cfg, chat_id, ("✅ " if ok else "❌ ") + reply)
                elif cmd in ("/mascot", "/mascots"):
                    sub = args[0].strip().lower() if args else ""
                    if not args:
                        cur = list(cfg.mascots)
                        body = ", ".join(f"<code>{html.escape(m)}</code>" for m in cur) if cur else "<i>(none registered)</i>"
                        _send_admin_msg(
                            cfg, chat_id,
                            f"🐾 <b>Registered Mascots ({len(cur)})</b>\n\n"
                            f"{body}\n\n"
                            "Manage live:\n"
                            "• <code>/mascot add pochita, meowy</code>\n"
                            "• <code>/mascot del pochita</code>\n"
                            "• <code>/mascot clear</code>"
                        )
                    elif sub == "add" and len(args) >= 2:
                        new_tags = [
                            _norm_tag(t.strip().lstrip("#"))
                            for t in re.split(r"[,;\s]+", " ".join(args[1:]))
                            if t.strip().lstrip("#")
                        ]
                        merged = list(dict.fromkeys(list(cfg.mascots) + new_tags))
                        ok, _ = _set_override(cfg, state, "mascots", ", ".join(merged))
                        _send_admin_msg(
                            cfg, chat_id,
                            f"🐾 Registered mascots ({len(cfg.mascots)}): <code>{html.escape(', '.join(cfg.mascots))}</code>" if ok else "❌ Could not update mascots."
                        )
                    elif sub in ("del", "rm", "remove") and len(args) >= 2:
                        drop = {
                            _norm_tag(t.strip().lstrip("#"))
                            for t in re.split(r"[,;\s]+", " ".join(args[1:]))
                            if t.strip().lstrip("#")
                        }
                        kept = [m for m in cfg.mascots if m not in drop]
                        if len(kept) == len(cfg.mascots):
                            _send_admin_msg(cfg, chat_id, f"❌ Not found in mascots: <code>{html.escape(', '.join(sorted(drop)))}</code>")
                        else:
                            _set_override(cfg, state, "mascots", ", ".join(kept) if kept else "none")
                            rem_txt = ", ".join(cfg.mascots) if cfg.mascots else "(none)"
                            _send_admin_msg(cfg, chat_id, f"🗑 Updated mascots: <code>{html.escape(rem_txt)}</code>")
                    elif sub == "clear":
                        _set_override(cfg, state, "mascots", "none")
                        _send_admin_msg(cfg, chat_id, "♻️ Cleared all registered mascots.")
                    else:
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/mascot</code> · <code>/mascot add meowy</code> · <code>/mascot del pochita</code> · <code>/mascot clear</code>")
                elif cmd == "/filter":
                    if not args:
                        req_s = ", ".join(sorted(cfg.require)) or "(none)"
                        exc_s = ", ".join(sorted(cfg.exclude)) or "(none)"
                        _send_admin_msg(
                            cfg, chat_id,
                            f"🔍 <b>Active Tag Filters</b>\n\n"
                            f"• <b>Require:</b> <code>{html.escape(req_s)}</code>\n"
                            f"• <b>Exclude:</b> <code>{html.escape(exc_s)}</code>\n\n"
                            "Update live:\n"
                            "• <code>/filter require+ highres</code> · <code>/filter require- solo</code>\n"
                            "• <code>/filter exclude+ comic</code> · <code>/filter exclude- 4koma</code>\n"
                            "Ban a character even inside a focused series: <code>/filter exclude+ #furina_(genshin_impact)</code> (any tag works, <code>#</code> optional, several at once with spaces or commas)"
                        )
                    elif len(args) >= 2 and args[0].lower() in ("require+", "require-", "exclude+", "exclude-"):
                        op = args[0].lower()
                        toks = [_norm_tag(t.strip().lstrip("#")) for t in re.split(r"[,;\s]+", " ".join(args[1:])) if t.strip().lstrip("#")]
                        is_req = op.startswith("require")
                        cur_set = set(cfg.require if is_req else cfg.exclude)
                        if op.endswith("+"):
                            cur_set.update(toks)
                        else:
                            cur_set.difference_update(toks)
                        key = "require_tags" if is_req else "exclude_tags"
                        val = ",".join(sorted(cur_set)) if cur_set else "none"
                        ok, reply = _set_override(cfg, state, key, val)
                        _send_admin_msg(cfg, chat_id, ("✅ " if ok else "❌ ") + reply)
                    else:
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/filter require+ highres</code> · <code>/filter exclude+ comic</code>")
                elif cmd == "/ban":
                    if not args or not args[0].isdigit():
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/ban &lt;danbooru_post_id&gt;</code>")
                    else:
                        pid = int(args[0])
                        hist.add(pid, "")
                        _send_admin_msg(cfg, chat_id, f"🚫 Post <code>{pid}</code> added to history blocklist.")
                elif cmd == "/unban":
                    if not args or not args[0].isdigit():
                        _send_admin_msg(cfg, chat_id, "Usage: <code>/unban &lt;danbooru_post_id&gt;</code>")
                    else:
                        pid = int(args[0])
                        removed = hist.remove(pid)
                        _send_admin_msg(
                            cfg, chat_id,
                            f"✅ Post <code>{pid}</code> removed from history blocklist." if removed else f"Post <code>{pid}</code> was not in history."
                        )
                elif cmd == "/post":
                    src_arg, clean_args = _extract_source_arg(args)
                    char_arg, r_plan, cnt_arg = _parse_post_args(clean_args)
                    r_desc = ""
                    if r_plan:
                        r_desc = " [" + ", ".join(
                            (",".join(rl) if rl else "any") + (f"×{rc}" if rc > 0 else "")
                            for rl, rc in r_plan
                        ) + "]"
                    s_desc = f" from <b>{html.escape(src_arg)}</b>" if src_arg else ""
                    label_txt = (f"spotlight for <b>{html.escape(char_arg)}</b>" if char_arg else "normal batch") + s_desc + html.escape(r_desc)
                    _send_admin_msg(cfg, chat_id, f"📤 Queued {label_txt}...")
                    _queue_action("post", chat_id, {"char": char_arg, "count": cnt_arg, "rating_plan": r_plan, "source": src_arg})
                elif cmd == "/wallpaper":
                    src_arg, clean_args = _extract_source_arg(args)
                    kind = clean_args[0].lower() if clean_args and clean_args[0].lower() in ("pc", "mobile") else cfg.wp_type
                    s_desc = f" from <b>{html.escape(src_arg)}</b>" if src_arg else ""
                    _send_admin_msg(cfg, chat_id, f"🖼 Queued <b>{kind}</b> wallpaper drop{s_desc}...")
                    _queue_action("wallpaper", chat_id, {"kind": kind, "source": src_arg})
                elif cmd in ("/variant", "/variants"):
                    src_arg, clean_args = _extract_source_arg(args)
                    q_arg = " ".join(clean_args).strip()
                    s_desc = f" from <b>{html.escape(src_arg)}</b>" if src_arg else ""
                    lbl_txt = (f"paired variant album for <b>{html.escape(q_arg)}</b>" if q_arg else "paired variant album") + s_desc
                    _send_admin_msg(cfg, chat_id, f"🎭 Queued {lbl_txt}...")
                    _queue_action("variant", chat_id, {"query": q_arg, "source": src_arg})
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


def _parse_rating_tokens(spec: str) -> Optional[List[str]]:
    """Parse 's,q' or 'sfw' or 'any' -> ['s', 'q'] or [] (any), or None if invalid."""
    low = (spec or "").strip().lower()
    if not low:
        return None
    if low in ("any", "all"):
        return []
    out: List[str] = []
    for tok in re.split(r"[,\s]+", low):
        if not tok:
            continue
        mapped = _RATING_WORDS.get(tok, tok)
        if mapped not in ("g", "s", "q", "e"):
            return None
        if mapped not in out:
            out.append(mapped)
    return out if out else None


def _parse_post_args(args: List[str]) -> Tuple[str, Optional[List[Tuple[List[str], int]]], int]:
    """Parse /post arguments into (char_query, rating_plan, total_count).
    Supports:
      /post
      /post 5
      /post reze_(chainsaw_man)
      /post reze_(chainsaw_man) 5
      /post reze_(chainsaw_man) q 5
      /post reze_(chainsaw_man) s,q 5
      /post reze_(chainsaw_man) s 3,q 5
      /post q 5  |  /post s,q 5  |  /post s 3,q 5
    """
    raw = " ".join(args or []).strip()
    if not raw:
        return "", None, 0
    if raw.isdigit():
        return "", None, max(1, min(10, int(raw)))

    # 1. Per-rating count pairs: e.g. 's 3,q 5' or 's 3, q 5'
    r_word = r"(?:general|safe|sfw|sensitive|questionable|explicit|any|all|[gsqe])"
    pair_re = re.compile(rf"(?:^|\s)({r_word}\s+\d+(?:\s*,\s*{r_word}\s+\d+)+)$", re.I)
    m = pair_re.search(raw)
    if m:
        tail = m.group(1)
        prefix = raw[:m.start()].strip()
        plan: List[Tuple[List[str], int]] = []
        total = 0
        for seg in tail.split(","):
            seg_p = seg.strip().split()
            r_list = _parse_rating_tokens(seg_p[0])
            cnt = max(1, min(10, int(seg_p[1])))
            if r_list is not None:
                plan.append((r_list, cnt))
                total += cnt
        if plan:
            return prefix, plan, total

    # 2. Optional trailing count + optional rating list (e.g. 'q 5', 's,q 5', 'q')
    toks = raw.split()
    cnt_arg = 0
    if toks and toks[-1].isdigit() and len(toks) >= 2:
        cnt_arg = max(1, min(10, int(toks[-1])))
        toks = toks[:-1]
    rest = " ".join(toks).strip()

    rlist_re = re.compile(rf"(?:^|\s)({r_word}(?:\s*,\s*(?:general|safe|sfw|sensitive|questionable|explicit|[gsqe]))*)$", re.I)
    m2 = rlist_re.search(rest)
    if m2:
        tail = m2.group(1)
        r_list = _parse_rating_tokens(tail)
        if r_list is not None:
            prefix = rest[:m2.start()].strip()
            return prefix, [(r_list, cnt_arg)], cnt_arg

    return rest, None, cnt_arg


def _parse_explicit_tag_query(raw: str) -> List[str]:
    """Comma or plus separates AND terms; spaces inside a term become tag underscores."""
    if "," not in raw and "+" not in raw:
        return []
    terms = [_norm_tag(part) for part in re.split(r"[,+]", raw) if part.strip()]
    return terms if len(terms) >= 2 else []


def _run_spotlight(cfg: Config, hist: History, char_query: str, count: int = 0, state: Optional[State] = None,
                   rating_plan: Optional[List[Tuple[List[str], int]]] = None,
                   source_override: str = "") -> Tuple[int, str]:
    """Post a solo spotlight album for a requested character name or tag."""
    query_tags = _parse_explicit_tag_query(char_query)
    if query_tags:
        label = " + ".join(pretty_name(t) for t in query_tags)
        info = {"tags": query_tags, "_query_tags": query_tags, "gender": "unknown"}
    else:
        chars = apply_gender_overrides(cfg, get_characters(cfg))
        want = char_query.strip().lower()
        label = next((l for l, v in chars.items()
                      if l.lower() == want or {default_tag(want), _norm_tag(want)} & set(v["tags"])), None)
        if label:
            info = dict(chars[label])
            info["_in_roster"] = True
        else:
            resolved_tag = default_tag(want, cfg.series_tags)
            try:
                matches = _search_danbooru_tags(cfg, want, "char", limit=3)
                if matches:
                    resolved_tag = matches[0][0]
            except Exception:
                pass
            label = pretty_name(want)
            info = {"tags": [resolved_tag], "gender": "unknown"}

    orig_bday_count = cfg.bday_count
    orig_bday_msg = cfg.bday_message
    try:
        cfg.bday_count = count or cfg.count
        eff_plan = None
        if rating_plan:
            eff_plan = [(rl, rc if rc > 0 else (count or cfg.count)) for rl, rc in rating_plan]
        cfg.bday_message = f"✨ {label} Spotlight"
        n = run_birthday(cfg, hist, label, info, state=state, kind_label="spotlight", rating_plan=eff_plan, source_override=source_override)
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
            if action == "dryrun":
                char_q = str(payload.get("char") or "").strip()
                src_ov = str(payload.get("source") or "").strip()
                cnt = int(payload.get("count") or 0)
                r_plan = payload.get("rating_plan")
                if not isinstance(r_plan, list):
                    r_plan = None
                want = cnt or cfg.count
                SESSION_STATS["busy"] = "dry-run preview..."
                orig_ratings = list(cfg.ratings)
                try:
                    if r_plan and not char_q:
                        total_picked = 0
                        for rl, rc in r_plan:
                            cfg.ratings = list(rl)
                            total_picked += run_once(cfg, hist, dry_run=True, state=state, count_override=(rc or want), source_override=src_ov)
                        note = f"🧪 Dry-run picked <b>{total_picked}</b> image(s) (see <code>/logs</code> for exact post IDs)."
                    elif char_q:
                        _, prof = get_active_profile(cfg, state)
                        seg_pfilters = profile_filters(cfg, prof)
                        eff_ratings = r_plan[0][0] if r_plan else (list(seg_pfilters["ratings"]) if seg_pfilters.get("ratings") else list(cfg.ratings))
                        cfg.ratings = list(eff_ratings)
                        seg_pfilters["ratings"] = list(eff_ratings)
                        narrow = f"rating:{','.join(cfg.ratings)}" if (cfg.ratings and any(r in ("q", "e") for r in cfg.ratings)) else ("solo" if "solo" in seg_pfilters["require"] else "")
                        d_srcs = _source_fallback_order([src_ov] if src_ov else (list(cfg.sources) or ["danbooru"])) or ["danbooru"]
                        query_tags = _parse_explicit_tag_query(char_q)
                        use_series_check = False
                        batch_gender = ""
                        if query_tags:
                            label = " + ".join(pretty_name(t) for t in query_tags)
                            qtag = ",".join(query_tags[:2])
                            own_tags = None
                        else:
                            chars = apply_gender_overrides(cfg, get_characters(cfg))
                            want_low = char_q.lower()
                            label = next((l for l, v in chars.items() if l.lower() == want_low or {default_tag(want_low), _norm_tag(want_low)} & set(v["tags"])), None)
                            qtag = random.choice(chars[label]["tags"]) if label else default_tag(want_low, cfg.series_tags)
                            own_tags = set(chars[label]["tags"]) if label else {qtag}
                            use_series_check = bool(label)
                            raw_g = str(chars[label].get("gender") or "").lower() if label else ""
                            batch_gender = raw_g if raw_g in ("female", "male") else ""
                        posts: List[dict] = []
                        ok_posts: List[dict] = []
                        seen_md5: Set[str] = set()
                        for d_src in d_srcs:
                            source_qtag = (
                                ",".join(query_tags if d_src == "wallhaven" else query_tags[:2])
                                if query_tags else qtag
                            )
                            try:
                                source_posts = fetch_source_posts(cfg, d_src, source_qtag, "" if query_tags else narrow)
                            except Exception as exc:
                                log(f"[WARN] dry-run source {d_src} failed for '{source_qtag}': {exc}")
                                continue
                            if query_tags and d_src != "wallhaven" and len(query_tags) > 2:
                                extra = set(query_tags[2:])
                                source_posts = [
                                    p for p in source_posts
                                    if extra <= {t.lower() for t in str(p.get("tag_string") or "").split()}
                                ]
                            source_posts = [p for p in source_posts
                                            if not (p.get("md5") and str(p["md5"]).lower() in seen_md5)]
                            seen_md5.update(str(p["md5"]).lower() for p in source_posts if p.get("md5"))
                            posts.extend(source_posts)
                            ordered_posts = order_posts(cfg, source_posts, preferred_artists=seg_pfilters.get("preferred_artists"))
                            ok_posts.extend(
                                p for p in ordered_posts
                                if post_is_acceptable(
                                    cfg, hist, set(), p, own_tags, pfilters=seg_pfilters, state=state,
                                    series_check=use_series_check, batch_gender=batch_gender,
                                ) and choose_variant(cfg, p, pfilters=seg_pfilters)
                            )
                            if len(ok_posts) >= want:
                                break                          # like a real run: fall back to the next source until enough
                        lines_d = [
                            f"• <code>{html.escape(shown_post_id(p))}</code> [{html.escape(str(p.get('_source') or 'danbooru'))}] · rating <b>{p.get('rating')}</b> · score <b>{p.get('score')}</b> · {p.get('image_width')}×{p.get('image_height')}"
                            for p in ok_posts[:want]
                        ]
                        qtag_disp = ", ".join(query_tags) if query_tags else qtag
                        note = (
                            f"🧪 <b>Dry-run for {html.escape(label or pretty_name(qtag))}</b> (<code>{html.escape(qtag_disp)}</code> · {html.escape(', '.join(d_srcs))})\n"
                            f"Found {len(ok_posts)}/{len(posts)} matching posts:\n" + ("\n".join(lines_d) if lines_d else "<i>(none matched)</i>")
                        )
                    else:
                        n_dry = run_once(cfg, hist, dry_run=True, state=state, count_override=want, source_override=src_ov)
                        note = f"🧪 Dry-run picked <b>{n_dry}</b> image(s) (check <code>/logs</code> for picked post IDs)."
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, note)
                finally:
                    cfg.ratings = orig_ratings
            elif action == "post":
                rem_day = _daily_remaining(cfg, state)
                if rem_day is not None and rem_day <= 0:
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"⛔ Daily post limit ({cfg.daily_limit}) reached for today.")
                    continue
                char_q = str(payload.get("char") or "").strip()
                src_ov = str(payload.get("source") or "").strip()
                cnt = int(payload.get("count") or 0)
                r_plan = payload.get("rating_plan")
                if not isinstance(r_plan, list):
                    r_plan = None
                want = cnt or cfg.count
                if rem_day is not None:
                    want = min(want, rem_day)
                SESSION_STATS["busy"] = f"posting {char_q or 'batch'}..."
                if char_q:
                    capped_plan = r_plan
                    if r_plan and rem_day is not None:
                        capped_plan = []
                        left = rem_day
                        for rl, rc in r_plan:
                            if left <= 0:
                                break
                            ask = min(rc if rc > 0 else cfg.count, left)
                            capped_plan.append((rl, ask))
                            left -= ask
                    n_sp, msg = _run_spotlight(cfg, hist, char_q, want, state=state, rating_plan=capped_plan, source_override=src_ov)
                    if n_sp:
                        _bump_daily_posted(state, n_sp)
                        record_analytics(state, "published", n_sp, profile="spotlight")
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, msg)
                elif r_plan:
                    orig_ratings = list(cfg.ratings)
                    total_sent = 0
                    try:
                        for rl, rc in r_plan:
                            rem_now = _daily_remaining(cfg, state)
                            if rem_now is not None and rem_now <= 0:
                                break
                            ask = rc if rc > 0 else cfg.count
                            if rem_now is not None:
                                ask = min(ask, rem_now)
                            cfg.ratings = list(rl)
                            n_seg = run_once(cfg, hist, state=state, count_override=ask, source_override=src_ov)
                            if n_seg:
                                total_sent += n_seg
                                SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n_seg
                                SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                                _bump_daily_posted(state, n_seg)
                                pname, _ = get_active_profile(cfg, state)
                                record_analytics(state, "published", n_seg, profile=pname)
                    finally:
                        cfg.ratings = orig_ratings
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"✅ Posted <b>{total_sent}</b> image(s)." if total_sent else "⚠️ Nothing new to post.")
                else:
                    n = run_once(cfg, hist, state=state, count_override=want, source_override=src_ov)
                    if n:
                        SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                        SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                        _bump_daily_posted(state, n)
                        pname, _ = get_active_profile(cfg, state)
                        record_analytics(state, "published", n, profile=pname)
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"✅ Posted <b>{n}</b> image(s)." if n else "⚠️ Nothing new to post.")
            elif action == "health":
                if chat_id:
                    _send_admin_msg(cfg, chat_id, _health_report(cfg), {"inline_keyboard": [[
                        {"text": "🔐 Credentials", "callback_data": "view:creds"},
                        {"text": "⬅️ Dashboard", "callback_data": "view:dash"}]]})
            elif action == "variant":
                rem_day = _daily_remaining(cfg, state)
                if rem_day is not None and rem_day <= 0:
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"⛔ Daily post limit ({cfg.daily_limit}) reached for today.")
                    continue
                q_arg = str(payload.get("query") or "").strip()
                src_ov = str(payload.get("source") or "").strip()
                SESSION_STATS["busy"] = f"variant album {q_arg or ''}...".strip()
                n = run_variant(cfg, hist, state=state, query_override=q_arg, source_override=src_ov)
                if n:
                    SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                    SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                    _bump_daily_posted(state, n)
                    record_analytics(state, "published", n, profile="variant")
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"🎭 Sent paired variant album (<b>{n}</b> image(s))." if n else "⚠️ No paired variant set found matching current filters.")
            elif action == "wallpaper":
                rem_day = _daily_remaining(cfg, state)
                if rem_day is not None and rem_day <= 0:
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"⛔ Daily post limit ({cfg.daily_limit}) reached for today.")
                    continue
                kind = str(payload.get("kind") or cfg.wp_type)
                src_ov = str(payload.get("source") or "").strip()
                ask = min(cfg.wp_count, rem_day) if rem_day is not None else cfg.wp_count
                SESSION_STATS["busy"] = f"{kind} wallpaper..."
                chars = apply_gender_overrides(cfg, get_characters(cfg))
                n = run_wallpaper(cfg, hist, chars, kind, count_override=ask, state=state, source_override=src_ov)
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
                ms_c = sum(1 for v in chars.values() if v.get("gender") == "mascot")
                ms_part = f" / <b>{ms_c}🐾</b>" if ms_c else ""
                why = ""
                b = _LAST_CHAR_BUILD
                if b.get("only_chars"):
                    why = f"\n⚠️ <code>CHARACTERS</code> is set ({b['only_chars']} name(s)), so only those are used. Clear it with <code>/set characters none</code>."
                elif b.get("wanted") and len(chars) < b["wanted"] * 0.5:
                    why = (f"\n⚠️ Of {b['wanted']} candidates, {b.get('dropped', 0)} tag(s) were dropped (fewer than "
                           f"<code>MIN_POSTS={cfg.min_posts}</code> posts, or Danbooru returned no count; {b.get('validated', 0)} counts received). Check the log.")
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"🧹 Character cache rebuilt: <b>{len(chars)}</b> total (<b>{f_c}F / {m_c}M</b>{ms_part}).{why}")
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
                        _send_admin_msg(cfg, chat_id, f"✅ Published approved post <code>{html.escape(shown_post_id(item.post))}</code>." if n else f"⚠️ Failed to publish post <code>{html.escape(shown_post_id(item.post))}</code>.")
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
    sauce_bot = None
    if cfg.sauce_lookup_enabled and state is not None:
        try:
            os.environ.setdefault("SAUCE_DB_PATH", str(cfg.data_dir / "sauce_cache.sqlite3"))
            from sauce_lookup import BotDatabase, GlobalPacer, TelegramBot as SauceTelegramBot
            sauce_db = BotDatabase(os.environ["SAUCE_DB_PATH"])
            sauce_db.prune_expired()
            sauce_bot = SauceTelegramBot(cfg.token, sauce_db, GlobalPacer())
        except Exception as exc:
            log(f"[ERROR] could not initialize reverse image search: {exc}")
    if (cfg.admin_ids or sauce_bot is not None) and state is not None:
        threading.Thread(target=_admin_command_loop, args=(cfg, hist, state, sauce_bot), daemon=True).start()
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
                        _send_admin_msg(cfg, n_chat, f"✅ Published approved post <code>{html.escape(shown_post_id(q_item.get('post') or {'id': q_item.get('post_id')}))}</code>." if ok else f"⚠️ Failed to publish post <code>{html.escape(shown_post_id(q_item.get('post') or {'id': q_item.get('post_id')}))}</code> (queued for retry).")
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
            elif state is not None and _smart_skip_now(cfg, state):
                pass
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


_UTC_NAMES = ("", "UTC", "GMT", "UCT", "ETC/UTC", "ETC/GMT", "Z")
DEFAULT_TZ = "Asia/Kolkata"


def apply_default_timezone(env_path: Path) -> None:
    """Default to India time. An explicit TZ in .env always wins; a real TZ other than UTC (hosts inject
    TZ=UTC everywhere) is kept; plain UTC/unset becomes Asia/Kolkata, with a fixed-offset fallback."""
    in_file = ""
    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?TZ\s*=\s*(.*)$", line)
            if m:
                in_file = m.group(1).split(" #")[0].strip().strip("\"'")
    except OSError:
        pass
    if in_file:
        return                                        # chosen explicitly in .env (already applied by load_env_file)
    if os.environ.get("TZ", "").strip().upper() not in _UTC_NAMES:
        return                                        # the host supplied a real timezone
    os.environ["TZ"] = DEFAULT_TZ
    if hasattr(time, "tzset"):
        time.tzset()
        if time.timezone == 0 and not time.daylight:  # no tz database on this server
            os.environ["TZ"] = "IST-5:30"
            time.tzset()


def main() -> int:
    env_path = Path(__file__).resolve().parent / ".env"
    load_env_file(env_path)
    apply_default_timezone(env_path)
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
    mode.add_argument("--variant", action="store_true", help="send one paired variant album now and exit")
    mode.add_argument("--birthday", metavar="NAME", help="post that character's birthday spotlight now and exit")
    mode.add_argument("--post-index", action="store_true", help="publish/refresh the character index posts and exit")
    mode.add_argument("--check-official", action="store_true", help="check HoYoLAB for official birthday/calendar posts, publish any new items, and exit")
    args = ap.parse_args()
    if not any((args.once, args.loop, args.check, args.dry_run, args.wallpaper, args.variant, args.post_index, args.birthday, args.check_official)) \
            and (os.environ.get("RUN_MODE") or "").strip().lower() == "loop":
        args.loop = True                              # hosts that cannot pass --loop: RUN_MODE=loop

    cfg = Config()
    tzname = os.environ.get("TZ", "")
    log(f"[INFO] timezone: {time.strftime('%Z (UTC%z)')}" + (f"  [TZ={tzname}]" if tzname else ""))
    if tzname and time.timezone == 0 and not time.daylight and \
            tzname.upper() not in _UTC_NAMES:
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
    hist = History(cfg.data_dir / _HISTORY_FILE, max_entries=cfg.max_history)
    global SMART
    SMART = SmartStore(cfg.data_dir / "smart.json")
    state = State(cfg.data_dir / "state.json")
    migrate_state(state)
    JobManager(state).recover_stale_jobs()
    ContentQueue(state).recover_stale_items()
    if args.wallpaper:
        n = run_wallpaper(cfg, hist, apply_gender_overrides(cfg, get_characters(cfg)), args.wallpaper)
        return 0 if n else 1
    if args.variant:
        n = run_variant(cfg, hist, state=state)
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
