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
import html
import json
import os
import queue
import random
from collections import deque
import re
import shutil
import signal
import sys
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
from typing import Dict, Iterator, List, Optional, Set, Tuple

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


def env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "").strip() or default)
    except ValueError:
        return default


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


class Config:
    def __init__(self) -> None:
        e = os.environ.get
        self.token = (e("TELEGRAM_BOT_TOKEN") or "").strip()
        self.chat_id = (e("TELEGRAM_CHAT_ID") or "").strip()
        self.count = env_int("IMAGES_PER_RUN", 5, 1, 10)
        self.interval = env_int("INTERVAL_MINUTES", 60, 1, 24 * 60)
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
        self.min_aspect = env_float("MIN_ASPECT", 0.6)
        self.max_aspect = env_float("MAX_ASPECT", 1.2)
        self.base_alias_text = e("CHARACTER_TAGS") or ""
        self.alias_text = self.base_alias_text
        self.only_chars = [c.strip() for c in (e("CHARACTERS") or "").split(",") if c.strip()]
        self.score_power = env_float("SCORE_WEIGHT", 1.0)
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
        self.wp_max_bytes = int(env_float("WALLPAPER_MAX_MB", 8) * 1024 * 1024)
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
    def __init__(self, code: int, desc: str) -> None:
        super().__init__(f"Telegram error {code}: {desc}")
        self.code = code
        self.desc = desc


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
            last_err = TelegramError(0, f"network error: {exc}")
            time.sleep(3 * (attempt + 1))
            continue
        if resp.get("ok"):
            return resp.get("result")
        code = int(resp.get("error_code") or 0)
        desc = str(resp.get("description") or "unknown error")
        last_err = TelegramError(code, desc)
        if code == 429:
            time.sleep(min(int((resp.get("parameters") or {}).get("retry_after", 5)) + 1, 60))
            continue
        if code >= 500:
            time.sleep(3 * (attempt + 1))
            continue
        raise last_err  # 4xx: retrying will not help
    raise last_err or TelegramError(0, "failed")


# --------------------------------------------------------------------------------------
# History (what was already sent)
# --------------------------------------------------------------------------------------

class History:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.ids: Set[int] = set()
        self.md5: Set[str] = set()
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self.ids = {int(i) for i in data.get("ids", [])}
                self.md5 = {str(m) for m in data.get("md5", [])}
            except Exception as exc:
                backup = path.with_suffix(".corrupt")
                shutil.copy2(path, backup)
                log(f"[WARN] history file unreadable ({exc}); kept a copy at {backup.name}, starting fresh")

    def seen(self, post_id: int, md5: str) -> bool:
        return post_id in self.ids or (bool(md5) and md5 in self.md5)

    def add(self, post_id: int, md5: str) -> None:
        self.ids.add(post_id)
        if md5:
            self.md5.add(md5)
        self._save()

    def add_many(self, pairs: List[Tuple[int, str]]) -> None:
        for post_id, md5 in pairs:
            self.ids.add(post_id)
            if md5:
                self.md5.add(md5)
        self._save()                                      # one disk write for the whole album

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"ids": sorted(self.ids), "md5": sorted(self.md5)},
                                  separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, self.path)


class State:
    """Tiny key/value store (data/state.json) for 'already done today' markers and index post ids."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.fresh = not path.is_file()                  # True after a redeploy wiped data/
        self.data: Dict[str, object] = {}
        if not self.fresh:
            try:
                self.data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                self.data = {}

    def get(self, key: str, default=None):
        return self.data.get(key, default)

    def set(self, key: str, value) -> None:
        self.data[key] = value
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, separators=(",", ":")), encoding="utf-8")
            os.replace(tmp, self.path)
        except OSError:
            pass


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
    enough = [g for g in ("female", "male") if counts[g] >= cfg.count]
    if not enough:
        return "any"
    if cfg.gender in ("female", "male"):
        if cfg.gender not in enough:
            log(f"[WARN] GENDER={cfg.gender} only has {counts[cfg.gender]} character(s) (< {cfg.count}); falling back to 'any'")
            return "any"
        return cfg.gender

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


def choose_variant(cfg: Config, post: dict) -> Optional[Tuple[str, str]]:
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
    if not (cfg.min_aspect <= w / h <= cfg.max_aspect):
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
                       own_tags: Optional[Set[str]] = None) -> bool:
    pid = int(post.get("id") or 0)
    if not pid or pid in claimed or hist.seen(pid, str(post.get("md5") or "")):
        return False
    if cfg.ratings and post.get("rating") not in cfg.ratings:
        return False
    if int(post.get("score") or 0) < cfg.min_score:
        return False
    tags = set(str(post.get("tag_string") or "").lower().split())
    if cfg.strict_char and own_tags:
        chars_in_post = set(str(post.get("tag_string_character") or "").lower().split())
        if not chars_in_post <= own_tags:
            return False                                  # another character is tagged in this post
    return cfg.require <= tags and not (cfg.exclude & tags)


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
    """Send items to Telegram as ONE album with ONE caption (falls back to one by one)."""
    kind = as_kind or ("photo" if cfg.send_as == "photo" else "document")
    sent = 0
    if len(items) >= 2:
        media, files = [], []
        for i, it in enumerate(items):
            entry = {"type": kind, "media": f"attach://f{i}"}
            if i == 0:                                   # Telegram shows a caption under the whole
                entry["caption"] = make_caption(cfg, items, prefix, headline)   # album only if exactly one item has one
                entry["parse_mode"] = "HTML"
            media.append(entry)
            files.append((f"f{i}", f"{it.pid}.{it.ext}", it.path))
        try:
            tg_call(cfg, "sendMediaGroup", {"chat_id": cfg.chat_id, "media": json.dumps(media)}, files)
            hist.add_many([(it.pid, it.md5) for it in items])
            return len(items)
        except TelegramError as exc:
            log(f"[WARN] album failed ({exc.desc}); sending one by one")
    for it in items:
        try:
            tg_call(cfg, "send" + kind.capitalize(), {
                "chat_id": cfg.chat_id, "caption": make_caption(cfg, [it], prefix, headline), "parse_mode": "HTML",
            }, [(kind, f"{it.pid}.{it.ext}", it.path)])
            hist.add(it.pid, it.md5)
            sent += 1
        except TelegramError as exc:
            if 400 <= exc.code < 500 and exc.code != 429:
                log(f"[WARN] post {it.pid} rejected by Telegram ({exc.desc}); won't retry it")
                hist.add(it.pid, it.md5)            # permanently bad -> don't try again
            else:
                log(f"[WARN] post {it.pid} not sent: {exc}")
    return sent


def order_posts(cfg: Config, posts: List[dict]) -> List[dict]:
    """Random order, biased towards higher scores (weighted shuffle; SCORE_WEIGHT=0 -> uniform)."""
    posts = list(posts)
    if cfg.score_power <= 0:
        random.shuffle(posts)
        return posts

    def key(p: dict) -> float:
        w = max(int(p.get("score") or 0), 1) ** cfg.score_power
        return random.random() ** (1.0 / w)

    return sorted(posts, key=key, reverse=True)


def _pick_from(cfg: Config, hist: History, claimed: Set[int], posts: List[dict],
               tmp_root: Path, label: str, tag: str = "",
               own_tags: Optional[Set[str]] = None) -> Optional[Picked]:
    for post in order_posts(cfg, posts):
        if not post_is_acceptable(cfg, hist, claimed, post, own_tags):
            continue
        variant = choose_variant(cfg, post)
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


def run_once(cfg: Config, hist: History, dry_run: bool = False, state: Optional[State] = None) -> int:
    tmp_root = cfg.data_dir / "tmp"
    shutil.rmtree(tmp_root, ignore_errors=True)      # wipe leftovers of any crashed run
    tmp_root.mkdir(parents=True, exist_ok=True)
    picked: List[Picked] = []
    try:
        all_chars = apply_gender_overrides(cfg, get_characters(cfg))
        if not all_chars:
            log("[ERROR] no characters available")
            return 0
        gender = pick_run_gender(cfg, all_chars, state)
        labels = [l for l, v in all_chars.items() if gender == "any" or v["gender"] == gender]
        random.shuffle(labels)
        log(f"[INFO] this batch: {gender} characters ({len(labels)} to choose from)")
        claimed: Set[int] = set()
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
                item = _pick_from(cfg, hist, claimed, posts, tmp_root, label, tag, set(all_chars[label]["tags"]))
                time.sleep(1)                         # be polite to Danbooru
                if item:
                    break
            if item:
                picked.append(item)
                used.add(label)

        if not picked:
            log("[WARN] nothing new to send this round")
            return 0
        if dry_run:
            log(f"[DRY-RUN] would send {len(picked)} image(s); nothing sent or recorded")
            return len(picked)
        n = send_batch(cfg, hist, picked)
        log(f"[DONE] sent {n}/{len(picked)} image(s) to Telegram")
        return n
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)   # always free the disk


# --------------------------------------------------------------------------------------
# Extras: wallpaper drops, birthday spotlights, channel index
# --------------------------------------------------------------------------------------

def local_today() -> str:
    return time.strftime("%Y-%m-%d")


def wallpaper_slots(cfg: Config) -> List[int]:
    """Minutes after midnight of today's drops, spread evenly from WALLPAPER_HOUR."""
    n = cfg.wp_per_day
    return sorted((cfg.wp_minute + i * 1440 // n) % 1440 for i in range(n)) if n > 0 else []


def schedule_due(state: State, key: str, slots: List[int], hour: int) -> bool:
    """`hour` is the current time in minutes after midnight. True if the next unposted slot of today has
    arrived. A fresh state (data/ wiped by a redeploy)
    counts the slots already passed as done, so a redeploy never triggers an immediate extra post."""
    today = local_today()
    rec = state.get(key)
    if not isinstance(rec, dict):
        rec = {"date": today, "done": sum(1 for h in slots if h <= hour)}
        state.set(key, rec)
    elif rec.get("date") != today:
        rec = {"date": today, "done": 0}
        state.set(key, rec)
    done = int(rec.get("done", 0))
    return done < len(slots) and hour >= slots[done]


def mark_slot_done(state: State, key: str) -> None:
    rec = state.get(key) or {"date": local_today(), "done": 0}
    state.set(key, {"date": local_today(), "done": int(rec.get("done", 0)) + 1})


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
    """Send files (path, filename) as ONE album (single message if only one); caption under the album.
    Falls back to one message each if the album is refused. Returns (delivered flags, first message id)."""
    base = {"chat_id": cfg.chat_id}
    if reply_to:
        base["reply_parameters"] = json.dumps({"message_id": reply_to, "allow_sending_without_reply": True})
    if len(files) >= 2:
        media, up = [], []
        for i, (path, fname) in enumerate(files):
            entry = {"type": kind, "media": f"attach://f{i}"}
            if i == 0:
                entry["caption"] = caption
                entry["parse_mode"] = "HTML"
            media.append(entry)
            up.append((f"f{i}", fname, path))
        try:
            res = tg_call(cfg, "sendMediaGroup", {**base, "media": json.dumps(media)}, up)
            mid = int(res[0]["message_id"]) if isinstance(res, list) and res else None
            return [True] * len(files), mid
        except TelegramError as exc:
            log(f"[WARN] {kind} album failed ({exc.desc}); sending one by one")
    flags: List[bool] = []
    first: Optional[int] = None
    for i, (path, fname) in enumerate(files):
        fields = dict(base)
        if i == 0:
            fields["caption"] = caption
            fields["parse_mode"] = "HTML"
        try:
            res = tg_call(cfg, "send" + kind.capitalize(), fields, [(kind, fname, path)])
            flags.append(True)
            if first is None and isinstance(res, dict) and res.get("message_id"):
                first = int(res["message_id"])
        except TelegramError as exc:
            log(f"[WARN] {fname} not sent: {exc}")
            flags.append(False)
    return flags, first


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
    delivered = [a or b for a, b in zip(photo_ok, doc_ok)]
    hist.add_many([(it.pid, it.md5) for it, ok in zip(items, delivered) if ok])
    return sum(delivered)


def run_wallpaper(cfg: Config, hist: History, chars: Dict[str, dict], kind: str,
                  dry_run: bool = False) -> int:
    tmp_root = cfg.data_dir / "tmp_wp"
    shutil.rmtree(tmp_root, ignore_errors=True)
    tmp_root.mkdir(parents=True, exist_ok=True)
    picked: List[Picked] = []
    try:
        labels = list(chars)
        random.shuffle(labels)
        claimed: Set[int] = set()
        used: Set[str] = set()
        tries = 0
        for label in labels:
            if len(picked) >= cfg.wp_count or tries >= 30 or STOP.is_set():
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
                if label in used or not post_is_acceptable(cfg, hist, claimed, post, set(tags)):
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
            log(f"[WARN] no {kind} wallpaper found this time")
            return 0
        if dry_run:
            return len(picked)
        n = send_wallpapers(cfg, hist, picked, kind)
        log(f"[DONE] sent {n}/{len(picked)} wallpaper(s) to Telegram")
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


def run_birthday(cfg: Config, hist: History, label: str, info: dict) -> int:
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
            ok = [p for p in posts if post_is_acceptable(cfg, hist, claimed, p, set(tags))]
            log(f"[INFO] {label} ({tag}): {len(posts)} posts fetched, {len(ok)} pass the filters, "
                f"{sum(1 for p in ok if choose_variant(cfg, p))} sendable")
            while len(picked) < cfg.bday_count:
                item = _pick_from(cfg, hist, claimed, posts, tmp_root, label, tag, set(tags))
                if not item:
                    break
                picked.append(item)
        if not picked:
            log(f"[WARN] no images for {label}'s birthday")
            return 0
        headline = cfg.bday_message.replace("{name}", label).replace("{date}", time.strftime("%B %d").replace(" 0", " "))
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
    if cfg.wp_per_day > 0 and schedule_due(state, "wp", wallpaper_slots(cfg), now_min) and _retry_ok("wp", tick):
        try:
            if run_wallpaper(cfg, hist, chars, cfg.wp_type):
                mark_slot_done(state, "wp")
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
                    log(f"[INFO] it's {label}'s birthday!")
                    if run_birthday(cfg, hist, label, chars[label]):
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
        try:
            run_hoyolab_official(cfg, state)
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
        except Exception as exc:
            log(f"[WARN] scheduled Gist backup failed: {exc}")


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

            if kind == "birthday":
                if not cfg.hoyolab_birthdays:
                    continue
                today = local_today()
                done_today = bday_done.get(today, [])
                if title_val.lower() in done_today:
                    seen_ids.append(pid)
                    seen_set.add(pid)
                    continue
                quote = extract_hoyolab_quote(post)
                # HoYoverse often posts both the main illustration (with full quote) and a chibi post;
                # prefer posts that actually carry the character's birthday message.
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
                if any(flags):
                    posted += 1
                    done_today.append(title_val.lower())
                    bday_done = {today: done_today}
                    seen_ids.append(pid)
                    seen_set.add(pid)
                    log(f"[HOYOLAB] posted official birthday card for {title_val} (post {pid})")

            elif kind in ("calendar", "wallpaper", "special"):
                if kind == "calendar" and not cfg.hoyolab_calendars:
                    continue
                if kind == "wallpaper" and not cfg.hoyolab_wallpapers:
                    continue
                if kind == "special" and not cfg.hoyolab_specials:
                    continue
                files_to_send: List[Tuple[Path, str]] = []
                for idx, u in enumerate(img_urls[:10], start=1):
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
                if any(flags):
                    posted += 1
                    seen_ids.append(pid)
                    seen_set.add(pid)
                    log(f"[HOYOLAB] posted official {kind}: {title_val} ({sum(flags)} img)")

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
            else:
                log(f"[OK] bot is {m.get('status')} in the chat")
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
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    restored: List[str] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for fname in BACKUP_DATA_FILES:
            if fname not in zf.namelist():
                continue
            raw = zf.read(fname).decode("utf-8")
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                continue
            dest = cfg.data_dir / fname
            tmp = dest.with_suffix(".tmp")
            tmp.write_text(json.dumps(parsed, separators=(",", ":")), encoding="utf-8")
            os.replace(tmp, dest)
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
        return False, "Allowed keys: interval, count, rating, gender, female_chance, male_chance, max_streak, min_score, fav_chance, fav_min, fav_max"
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
        "• <code>/set &lt;key&gt; &lt;val&gt;</code> — Live override (interval, count, rating, gender, female_chance, max_streak, min_score)",
        "• <code>/resetconfig</code> — Revert live overrides to .env",
        "• <code>/fav [add|del] &lt;name&gt; [weight]</code> — Manage favorites",
        "• <code>/char [add|del|find] ...</code> — Add, remove, or search custom characters",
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
                    if not sender or int(sender) not in cfg.admin_ids:
                        continue
                    toast = ""
                    if data.startswith("g:"):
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
                if not sender or int(sender) not in cfg.admin_ids or not text.startswith("/"):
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
                elif cmd == "/logs":
                    n = int(args[0]) if args and args[0].isdigit() else 25
                    _send_admin_msg(cfg, chat_id, _build_logs_view(n))
                elif cmd == "/config":
                    _send_admin_msg(cfg, chat_id, _build_config_view(cfg, state))
                elif cmd == "/resetconfig":
                    state.set("overrides", {})
                    state.set("favorites_override", None)
                    _send_admin_msg(cfg, chat_id, "♻️ Live overrides cleared. Restarting to reload .env defaults...")
                    _queue_action("restart", chat_id)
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
                        _send_admin_msg(cfg, chat_id, "📥 Restoring from GitHub Gist...")
                        _queue_action("restore_gist", chat_id)
                    elif isinstance(doc, dict) and doc.get("file_id"):
                        _send_admin_msg(cfg, chat_id, "📥 Downloading & restoring backup .zip...")
                        _queue_action("restore_zip", chat_id, {"file_id": str(doc["file_id"])})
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


def _run_spotlight(cfg: Config, hist: History, char_query: str, count: int = 0) -> Tuple[bool, str]:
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
        n = run_birthday(cfg, hist, label, info)
        if n:
            SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
            SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
            return True, f"✅ Sent <b>{n}</b> image(s) for <b>{html.escape(label)}</b>."
        return False, f"⚠️ No new matching images found for <b>{html.escape(label)}</b>."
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
                char_q = str(payload.get("char") or "").strip()
                cnt = int(payload.get("count") or 0)
                SESSION_STATS["busy"] = f"posting {char_q or 'batch'}..."
                if char_q:
                    _, msg = _run_spotlight(cfg, hist, char_q, cnt)
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, msg)
                else:
                    n = run_once(cfg, hist, state=state)
                    if n:
                        SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                        SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                    if chat_id:
                        _send_admin_msg(cfg, chat_id, f"✅ Posted <b>{n}</b> image(s)." if n else "⚠️ Nothing new to post.")
            elif action == "wallpaper":
                kind = str(payload.get("kind") or cfg.wp_type)
                SESSION_STATS["busy"] = f"{kind} wallpaper..."
                chars = apply_gender_overrides(cfg, get_characters(cfg))
                n = run_wallpaper(cfg, hist, chars, kind)
                if n:
                    SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                if chat_id:
                    _send_admin_msg(cfg, chat_id, f"🖼 Sent <b>{n}</b> {kind} wallpaper(s)." if n else f"⚠️ No {kind} wallpaper found.")
            elif action == "official":
                SESSION_STATS["busy"] = "checking HoYoLAB..."
                n = run_hoyolab_official(cfg, state)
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
    while not STOP.is_set():
        paused = bool(state.get("paused", False)) if state is not None else False
        if not paused:
            SESSION_STATS["busy"] = "posting batch..."
            try:
                n = run_once(cfg, hist, state=state)
                if n:
                    SESSION_STATS["sent"] = int(SESSION_STATS["sent"]) + n
                    SESSION_STATS["batches"] = int(SESSION_STATS["batches"]) + 1
                _Health.status_text = f"last run {time.strftime('%Y-%m-%d %H:%M:%S')}: {n} sent"
            except Exception as exc:                       # never let the loop die
                SESSION_STATS["errors"] = int(SESSION_STATS["errors"]) + 1
                log(f"[ERROR] batch failed: {exc}")
            finally:
                SESSION_STATS["busy"] = ""
            if state is not None and not STOP.is_set():
                run_extras(cfg, hist, state)
        if state is not None and not STOP.is_set():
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
                last_update_check = _drain_admin_actions(cfg, hist, state, last_update_check)
            last_update_check = _handle_self_update(cfg, last_update_check, force=False)
            paused = bool(state.get("paused", False)) if state is not None else False
            if state is not None and not paused and not STOP.is_set() and time.time() < next_run - 1:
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
    mode.add_argument("--check-official", action="store_true", help="check HoYoLAB now for official birthday/calendar posts and exit")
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
    hist = History(cfg.data_dir / "history.json")
    state = State(cfg.data_dir / "state.json")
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
        return 0 if run_birthday(cfg, hist, label, chars[label]) else 1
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
