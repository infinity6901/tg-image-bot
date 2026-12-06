#!/usr/bin/env python3
"""
SauceNAO + trace.moe Reverse Image Search Telegram Bot.

Features:
- Zero required third-party dependencies (Python 3.9+ standard library).
- Exact-match SQLite cache: Telegram file_unique_id + SHA-256.
- Global outbound request pacer to protect the server IP from burst throttles.
- Strict 1:1 per-user Bring-Your-Own-Key (/setkey in DM only; never pooled).
- Automatic trace.moe anime fallback when SauceNAO similarity is below threshold.
- Custom SauceNAO dbmask / dbmaski filters + dedicated commands (/sauce, /sfw,
  /nsfw, /art, /anime, /setmask, /spoiler).
- NSFW spoiler wrapping (<tg-spoiler>) for adult SauceNAO and trace.moe hits.
- Telegram inline mode (@yourbot [sfw|art|nsfw|anime] <image_url>).
- Token-safe uploads: downloads image bytes via getFile instead of passing bot URLs.

Environment variables:
    BOT_TOKEN           Telegram bot token from @BotFather (required)
    SAUCENAO_API_KEY    Optional default SauceNAO API key (needed unless using /setkey or /anime)
    TRACE_MOE_API_KEY   Optional trace.moe sponsor key (x-trace-key header)
    SAUCENAO_DBMASK     Optional default SauceNAO dbmask bitmask integer
    SAUCENAO_DBMASKI    Optional default SauceNAO dbmaski (exclude) bitmask integer
    DB_PATH             SQLite database path (default: sauce_cache.db)
    MIN_SIMILARITY      SauceNAO confidence floor in % (default: 70.0)
    TRACE_MIN_SIM       trace.moe confidence floor in % (default: 87.0)
    MIN_REQ_INTERVAL    Global minimum seconds between SauceNAO calls (default: 2.5)
    CACHE_TTL_DAYS      Days to keep cached results (default: 30)
    SELF_UPDATE         1 = auto-update from SELF_UPDATE_URL at start & periodically (default: 0)
    SELF_UPDATE_HOURS   Hours between periodic update checks (default: 6; 0 = startup only)
    SELF_UPDATE_URL     HTTPS raw URL of sauce_bot.py for self-updates
    SELF_UPDATE_SHA256  Optional 64-char hex SHA-256 pin for downloaded updates
    ADMIN_USER_ID       Comma-separated Telegram user IDs allowed to run /update, /backup, /restore
    BACKUP_GIST_ID      Optional private GitHub Gist ID for backup + auto-restore on wipe
    GITHUB_TOKEN        GitHub token with 'gist' scope (required when BACKUP_GIST_ID is set)
    SAUCE_BACKUP_GIST_FILE  Filename inside the Gist (default: sauce_bot_backup.json)
    BACKUP_INTERVAL_HOURS  Hours between auto-backups (default: 12; 0 = manual /backup only)
"""

from __future__ import annotations

import hashlib
import hmac
import html
import http.client
import ipaddress
import json
import logging
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Configuration & SauceNAO Database Bitmasks
# ---------------------------------------------------------------------------


def load_env_file(path: Path) -> None:
    """Load KEY=VALUE pairs from a .env file; existing host env vars win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip()
        if val[:1] in ("'", '"') and val.find(val[0], 1) > 0:
            val = val[1 : val.find(val[0], 1)]
        else:
            val = re.split(r"(?:^|\s)#", val, maxsplit=1)[0].strip()
        if key and key not in os.environ:
            os.environ[key] = val


load_env_file(Path(__file__).resolve().parent / ".env")


def _env_float(name: str, default: float, minimum: float | None = None) -> float:
    raw = os.environ.get(name, "").strip()
    try:
        value = float(raw) if raw else default
    except ValueError:
        value = default
    if value != value or value in (float("inf"), float("-inf")):
        value = default
    return max(minimum, value) if minimum is not None else value


def _env_optional_int(name: str) -> int | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        return int(raw, 0)
    except ValueError:
        return None


def build_bitmask(*index_ids: int) -> int:
    """Combine SauceNAO numeric index IDs into a single dbmask/dbmaski integer."""
    mask = 0
    for idx in index_ids:
        if idx >= 0:
            mask |= 1 << idx
    return mask


# Common SauceNAO index IDs (also visible in each SauceNAO result's header.index_id)
SAUCENAO_INDEXES: dict[str, int] = {
    "h_magazines": 0,
    "h_game_cg": 2,
    "doujinshidb": 3,
    "pixiv": 5,
    "pixiv_historical": 6,
    "seiga": 8,
    "danbooru": 9,
    "nijie": 11,
    "yandere": 12,
    "fakku": 16,
    "h_misc_nh": 18,
    "anime": 21,
    "h_anime": 22,
    "gelbooru": 25,
    "konachan": 26,
    "sankaku": 27,
    "anime_pictures": 28,
    "e621": 29,
    "deviantart": 34,
    "mangadex": 37,
    "h_misc_eh": 38,
    "artstation": 39,
    "furaffinity": 40,
    "twitter": 41,
    "kemono": 43,
    "skeb": 44,
}

NSFW_INDEX_IDS: set[int] = {
    SAUCENAO_INDEXES["h_magazines"],
    SAUCENAO_INDEXES["h_game_cg"],
    SAUCENAO_INDEXES["doujinshidb"],
    SAUCENAO_INDEXES["fakku"],
    SAUCENAO_INDEXES["h_misc_nh"],
    SAUCENAO_INDEXES["h_anime"],
    SAUCENAO_INDEXES["h_misc_eh"],
    SAUCENAO_INDEXES["kemono"],
}

ART_INDEX_IDS: tuple[int, ...] = (
    SAUCENAO_INDEXES["pixiv"],
    SAUCENAO_INDEXES["pixiv_historical"],
    SAUCENAO_INDEXES["seiga"],
    SAUCENAO_INDEXES["danbooru"],
    SAUCENAO_INDEXES["yandere"],
    SAUCENAO_INDEXES["gelbooru"],
    SAUCENAO_INDEXES["konachan"],
    SAUCENAO_INDEXES["sankaku"],
    SAUCENAO_INDEXES["anime_pictures"],
    SAUCENAO_INDEXES["deviantart"],
    SAUCENAO_INDEXES["artstation"],
    SAUCENAO_INDEXES["twitter"],
    SAUCENAO_INDEXES["skeb"],
)

# Built-in presets: (dbmask, dbmaski)
MASK_PRESETS: dict[str, tuple[int | None, int | None]] = {
    "all": (None, None),
    "sfw": (None, build_bitmask(*sorted(NSFW_INDEX_IDS))),
    "nsfw": (
        build_bitmask(
            *sorted(NSFW_INDEX_IDS),
            SAUCENAO_INDEXES["pixiv"],
            SAUCENAO_INDEXES["danbooru"],
            SAUCENAO_INDEXES["gelbooru"],
            SAUCENAO_INDEXES["yandere"],
            SAUCENAO_INDEXES["sankaku"],
            SAUCENAO_INDEXES["e621"],
            SAUCENAO_INDEXES["twitter"],
        ),
        None,
    ),
    "art": (build_bitmask(*ART_INDEX_IDS), None),
}

BOT_TOKEN = (os.environ.get("BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN", "")).strip()
DEFAULT_SAUCENAO_KEY = os.environ.get("SAUCENAO_API_KEY", "").strip()
TRACE_MOE_API_KEY = os.environ.get("TRACE_MOE_API_KEY", "").strip()
DEFAULT_DBMASK = _env_optional_int("SAUCENAO_DBMASK")
DEFAULT_DBMASKI = _env_optional_int("SAUCENAO_DBMASKI")
DB_PATH = os.environ.get("SAUCE_DB_PATH") or "sauce_cache.db"
MIN_SIMILARITY = _env_float("MIN_SIMILARITY", 70.0, 0.0)
TRACE_MIN_SIM = _env_float("TRACE_MIN_SIM", 87.0, 0.0)
MIN_REQ_INTERVAL = _env_float("MIN_REQ_INTERVAL", 2.5, 0.0)
CACHE_TTL_SECONDS = int(_env_float("CACHE_TTL_DAYS", 30.0, 0.0) * 86400)
MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024  # Telegram Bot API standard limit (20 MB)
MAX_INLINE_BYTES = 10 * 1024 * 1024  # Keep inline URL fetches fast (<10s window)

SAUCENAO_URL = "https://saucenao.com/search.php"
TRACE_MOE_URL = "https://api.trace.moe/search"

ADMIN_IDS: set[int] = {int(x) for x in re.findall(r"\d+", os.environ.get("ADMIN_USER_ID", ""))}
SELF_UPDATE_URL = os.environ.get("SELF_UPDATE_URL", "").strip()
SELF_UPDATE_SHA256 = os.environ.get("SELF_UPDATE_SHA256", "").strip().lower()

BACKUP_GIST_ID = os.environ.get("BACKUP_GIST_ID", "").strip().rstrip("/").rsplit("/", 1)[-1]
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
BACKUP_GIST_FILE = (
    os.environ.get("SAUCE_BACKUP_GIST_FILE", "").strip() or "sauce_bot_backup.json"
)
try:
    BACKUP_INTERVAL_HOURS = max(0.0, float(os.environ.get("BACKUP_INTERVAL_HOURS", "12").strip() or "12"))
except ValueError:
    BACKUP_INTERVAL_HOURS = 12.0
MAX_GIST_RESPONSE_BYTES = 25 * 1024 * 1024

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("sauce_bot")
_USER_AGENT = "TelegramSauceBot/1.0"
_ERR_PUBLIC_URL = "Only public http(s) image URLs are allowed."


# ---------------------------------------------------------------------------
# Self-Update (modeled after danbooru_tg_bot.py)
# ---------------------------------------------------------------------------


def _env_on(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _self_update_hours() -> float:
    try:
        return max(0.0, float(os.environ.get("SELF_UPDATE_HOURS", "6").strip() or "6"))
    except ValueError:
        return 6.0


class _HTTPSOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != "https":
            raise ValueError("Update URL redirected away from HTTPS")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# Loads a candidate file without running main(), then builds its core objects.
_CHECK_CODE = """
import runpy, sys
g = runpy.run_path(sys.argv[1], run_name="_selfcheck")
assert callable(g["main"])
db = g["BotDatabase"](":memory:")
g["TelegramBot"]("check", db, g["GlobalPacer"](0)).pool.shutdown()
db.close()
"""


def _startup_check(path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, "-c", _CHECK_CODE, str(path)], capture_output=True, timeout=30
    )
    if proc.returncode != 0:
        raise ValueError("New version failed the startup check; keeping the current one")


def rollback_update() -> bool:
    """Restore the .bak copy and remember the bad version so it is not reinstalled."""
    me = Path(__file__).resolve()
    backup = me.with_name(me.name + ".bak")
    if not backup.exists():
        return False
    bad = hashlib.sha256(me.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
    me.with_name(me.name + ".bad").write_text(bad, encoding="utf-8")
    shutil.copy2(backup, me)
    return True


def self_update() -> str:
    """Download the newest script and replace this file. Returns 'updated', 'current', or 'failed'."""
    url = os.environ.get("SELF_UPDATE_URL", SELF_UPDATE_URL).strip()
    expected_sha256 = os.environ.get("SELF_UPDATE_SHA256", SELF_UPDATE_SHA256).strip().lower()
    if not url:
        log.warning("Self-update skipped: SELF_UPDATE_URL is not configured.")
        return "failed"

    me = Path(__file__).resolve()
    try:
        if expected_sha256 and not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
            raise ValueError("SELF_UPDATE_SHA256 must be a 64-character hexadecimal SHA-256")
        parsed_url = urllib.parse.urlsplit(url)
        if (
            parsed_url.scheme != "https"
            or not parsed_url.hostname
            or parsed_url.username
            or parsed_url.password
        ):
            raise ValueError("SELF_UPDATE_URL must be an HTTPS URL without embedded credentials")

        req = urllib.request.Request(
            url, headers={"User-Agent": _USER_AGENT, "Cache-Control": "no-cache"}
        )
        opener = urllib.request.build_opener(_HTTPSOnlyRedirect())
        with opener.open(req, timeout=30) as resp:
            raw = resp.read(5 * 1024 * 1024 + 1)
        if len(raw) > 5 * 1024 * 1024:
            raise ValueError("Downloaded update is unexpectedly large")
        # SELF_UPDATE_SHA256 is intentionally optional so admins can track a live HTTPS
        # branch URL without re-pinning every commit, or set a pin for strict releases.
        if expected_sha256 and not hmac.compare_digest(
            hashlib.sha256(raw).hexdigest(), expected_sha256
        ):
            raise ValueError("Downloaded file SHA-256 does not match SELF_UPDATE_SHA256")

        text = raw.decode("utf-8").replace("\r\n", "\n")
        if "def main(" not in text or "search_saucenao" not in text:
            raise ValueError("Downloaded file does not look like sauce_bot.py")
        compile(text, str(me), "exec")

        if text == me.read_text(encoding="utf-8").replace("\r\n", "\n"):
            return "current"

        bad = me.with_name(me.name + ".bad")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if bad.exists() and bad.read_text(encoding="utf-8").strip() == digest:
            raise ValueError("This version was rolled back earlier; publish a new one")

        tmp = me.with_name(me.name + ".new")
        try:
            with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            _startup_check(tmp)
            shutil.copy2(me, me.with_name(me.name + ".bak"))
            os.replace(tmp, me)
        finally:
            tmp.unlink(missing_ok=True)
        return "updated"
    except Exception as exc:
        log.warning("Self-update skipped: %s", exc)
        return "failed"


def restart_self(
    bot: "TelegramBot | None" = None,
    db: "BotDatabase | None" = None,
    updated: bool = True,
) -> None:
    """Cleanly close resources and re-exec this script with the same arguments."""
    log.info("Restarting...")
    os.environ["_SAUCEBOT_RESTARTED"] = "1"
    if updated:
        os.environ["_SAUCEBOT_UPDATED"] = "1"
    else:
        os.environ.pop("_SAUCEBOT_UPDATED", None)
    if bot is not None:
        try:
            bot.pool.shutdown(wait=True, cancel_futures=True)
        except Exception:
            pass
    if db is not None:
        try:
            db.close()
        except Exception:
            pass
    # Re-exec with the arguments this process was started with, keeping only plain option-like tokens.
    safe_args = [a for a in sys.argv[1:] if re.fullmatch(r"[\w./:=,@+-]{1,200}", a)]
    try:
        os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve()), *safe_args])
    except OSError:
        log.exception("Could not restart; exiting so the process manager can restart.")
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# SQLite Storage: Cache + Per-User BYOK & Custom Masks + Chat Spoiler Prefs
# ---------------------------------------------------------------------------


class BotDatabase:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        try:
            os.chmod(path, 0o600)  # the database holds user API keys
        except OSError:
            log.warning("Could not restrict permissions on the database file.")

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS search_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_unique_id TEXT,
                    sha256 TEXT NOT NULL,
                    dhash TEXT,
                    mode TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_cache_fuid ON search_cache(file_unique_id, mode);
                CREATE INDEX IF NOT EXISTS idx_cache_sha ON search_cache(sha256, mode);

                CREATE TABLE IF NOT EXISTS user_keys (
                    user_id INTEGER PRIMARY KEY,
                    api_key TEXT NOT NULL,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS user_masks (
                    user_id INTEGER PRIMARY KEY,
                    dbmask INTEGER,
                    dbmaski INTEGER,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_settings (
                    chat_id INTEGER PRIMARY KEY,
                    nsfw_spoilers INTEGER NOT NULL DEFAULT 1,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS quota_state (
                    key_hash TEXT PRIMARY KEY,
                    short_remaining INTEGER,
                    short_limit INTEGER,
                    long_remaining INTEGER,
                    long_limit INTEGER,
                    updated_at REAL NOT NULL
                );
                """
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def prune_expired(self) -> int:
        """Delete expired search_cache rows older than CACHE_TTL_SECONDS."""
        cutoff = time.time() - CACHE_TTL_SECONDS
        with self._lock:
            cur = self._conn.execute("DELETE FROM search_cache WHERE created_at < ?", (cutoff,))
            self._conn.commit()
            return cur.rowcount

    def export_backup(self) -> dict[str, Any]:
        """Export non-expired cache, user keys/masks, and chat spoiler settings."""
        self.prune_expired()
        with self._lock:
            cache_rows = [
                dict(r)
                for r in self._conn.execute(
                    "SELECT file_unique_id, sha256, dhash, mode, result_json, created_at FROM search_cache"
                ).fetchall()
            ]
            mask_rows = [
                dict(r)
                for r in self._conn.execute(
                    "SELECT user_id, dbmask, dbmaski, updated_at FROM user_masks"
                ).fetchall()
            ]
            chat_rows = [
                dict(r)
                for r in self._conn.execute(
                    "SELECT chat_id, nsfw_spoilers, updated_at FROM chat_settings"
                ).fetchall()
            ]
        return {
            "v": 1,
            "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "search_cache": cache_rows,
            # API credentials remain local and are never uploaded in a backup.
            "user_keys": [],
            "user_masks": mask_rows,
            "chat_settings": chat_rows,
        }

    def import_backup(self, payload: dict[str, Any]) -> dict[str, int]:
        """Restore rows from a backup payload into SQLite without duplicating existing keys."""
        if not isinstance(payload, dict) or "search_cache" not in payload:
            raise ValueError("Invalid backup payload")
        cutoff = time.time() - CACHE_TTL_SECONDS
        counts = {"cache": 0, "keys": 0, "masks": 0, "chats": 0}
        with self._lock:
            for r in payload.get("search_cache") or []:
                try:
                    if not isinstance(r, dict) or float(r.get("created_at", 0)) < cutoff:
                        continue
                    if not isinstance(r.get("sha256"), str) or not isinstance(r.get("mode"), str) \
                            or not isinstance(r.get("result_json"), str):
                        continue
                    json.loads(r["result_json"])
                except (TypeError, ValueError):
                    continue
                exists = self._conn.execute(
                    "SELECT 1 FROM search_cache WHERE sha256 = ? AND mode = ? LIMIT 1",
                    (r.get("sha256", ""), r.get("mode", "")),
                ).fetchone()
                if not exists:
                    self._conn.execute(
                        """
                        INSERT INTO search_cache (file_unique_id, sha256, dhash, mode, result_json, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            r.get("file_unique_id"),
                            r["sha256"],
                            r.get("dhash"),
                            r["mode"],
                            r["result_json"],
                            float(r["created_at"]),
                        ),
                    )
                    counts["cache"] += 1
            for r in payload.get("user_masks") or []:
                if isinstance(r, dict) and isinstance(r.get("user_id"), (int, str)) and str(r["user_id"]).lstrip("-").isdigit():
                    self._conn.execute(
                        """
                        INSERT INTO user_masks (user_id, dbmask, dbmaski, updated_at)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(user_id) DO UPDATE SET dbmask = excluded.dbmask, dbmaski = excluded.dbmaski, updated_at = excluded.updated_at
                        """,
                        (int(r["user_id"]), r.get("dbmask"), r.get("dbmaski"), float(r.get("updated_at", time.time()))),
                    )
                    counts["masks"] += 1
            for r in payload.get("chat_settings") or []:
                if isinstance(r, dict) and isinstance(r.get("chat_id"), (int, str)) and str(r["chat_id"]).lstrip("-").isdigit():
                    self._conn.execute(
                        """
                        INSERT INTO chat_settings (chat_id, nsfw_spoilers, updated_at)
                        VALUES (?, ?, ?)
                        ON CONFLICT(chat_id) DO UPDATE SET nsfw_spoilers = excluded.nsfw_spoilers, updated_at = excluded.updated_at
                        """,
                        (int(r["chat_id"]), int(r.get("nsfw_spoilers", 1)), float(r.get("updated_at", time.time()))),
                    )
                    counts["chats"] += 1
            self._conn.commit()
        return counts

    # -- Cache operations --

    def get_cached_by_fuid(self, file_unique_id: str, mode: str) -> dict[str, Any] | None:
        cutoff = time.time() - CACHE_TTL_SECONDS
        with self._lock:
            row = self._conn.execute(
                """
                SELECT result_json FROM search_cache
                WHERE file_unique_id = ? AND mode = ? AND created_at >= ?
                ORDER BY created_at DESC LIMIT 1
                """,
                (file_unique_id, mode, cutoff),
            ).fetchone()
        return json.loads(row["result_json"]) if row else None

    def get_cached_by_bytes(self, sha256_hex: str, mode: str) -> dict[str, Any] | None:
        cutoff = time.time() - CACHE_TTL_SECONDS
        with self._lock:
            row = self._conn.execute(
                """
                SELECT result_json FROM search_cache
                WHERE sha256 = ? AND mode = ? AND created_at >= ?
                ORDER BY created_at DESC LIMIT 1
                """,
                (sha256_hex, mode, cutoff),
            ).fetchone()
            if row:
                return json.loads(row["result_json"])

        return None

    def save_cache(
        self,
        file_unique_id: str,
        sha256_hex: str,
        mode: str,
        payload: dict[str, Any],
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO search_cache (file_unique_id, sha256, dhash, mode, result_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (file_unique_id, sha256_hex, None, mode, json.dumps(payload), time.time()),
            )
            self._conn.commit()

    def cache_count(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) AS n FROM search_cache").fetchone()
        return int(row["n"]) if row else 0

    # -- Per-user 1:1 BYOK operations --

    def set_user_key(self, user_id: int, api_key: str) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO user_keys (user_id, api_key, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET api_key = excluded.api_key, updated_at = excluded.updated_at
                """,
                (user_id, api_key, time.time()),
            )
            self._conn.commit()

    def get_user_key(self, user_id: int) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT api_key FROM user_keys WHERE user_id = ?", (user_id,)
            ).fetchone()
        return str(row["api_key"]) if row else None

    def delete_user_key(self, user_id: int) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM user_keys WHERE user_id = ?", (user_id,))
            self._conn.commit()
            return cur.rowcount > 0

    # -- Per-user custom dbmask / dbmaski filters --

    def set_user_mask(self, user_id: int, dbmask: int | None, dbmaski: int | None) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO user_masks (user_id, dbmask, dbmaski, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    dbmask = excluded.dbmask,
                    dbmaski = excluded.dbmaski,
                    updated_at = excluded.updated_at
                """,
                (user_id, dbmask, dbmaski, time.time()),
            )
            self._conn.commit()

    def get_user_mask(self, user_id: int) -> tuple[int | None, int | None]:
        with self._lock:
            row = self._conn.execute(
                "SELECT dbmask, dbmaski FROM user_masks WHERE user_id = ?", (user_id,)
            ).fetchone()
        if not row:
            return None, None
        return row["dbmask"], row["dbmaski"]

    def clear_user_mask(self, user_id: int) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM user_masks WHERE user_id = ?", (user_id,))
            self._conn.commit()
            return cur.rowcount > 0

    # -- Per-chat NSFW spoiler toggle (defaults to ON) --

    def get_nsfw_spoilers(self, chat_id: int) -> bool:
        with self._lock:
            row = self._conn.execute(
                "SELECT nsfw_spoilers FROM chat_settings WHERE chat_id = ?", (chat_id,)
            ).fetchone()
        return bool(row["nsfw_spoilers"]) if row else True

    def toggle_nsfw_spoilers(self, chat_id: int) -> bool:
        new_val = not self.get_nsfw_spoilers(chat_id)
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO chat_settings (chat_id, nsfw_spoilers, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(chat_id) DO UPDATE SET
                    nsfw_spoilers = excluded.nsfw_spoilers,
                    updated_at = excluded.updated_at
                """,
                (chat_id, 1 if new_val else 0, time.time()),
            )
            self._conn.commit()
        return new_val

    # -- Quota tracking --

    @staticmethod
    def _hash_key(api_key: str) -> str:
        return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]

    def update_quota(
        self,
        api_key: str,
        short_remaining: int | None,
        short_limit: int | None,
        long_remaining: int | None,
        long_limit: int | None,
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO quota_state (key_hash, short_remaining, short_limit, long_remaining, long_limit, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(key_hash) DO UPDATE SET
                    short_remaining = excluded.short_remaining,
                    short_limit = excluded.short_limit,
                    long_remaining = excluded.long_remaining,
                    long_limit = excluded.long_limit,
                    updated_at = excluded.updated_at
                """,
                (
                    self._hash_key(api_key),
                    short_remaining,
                    short_limit,
                    long_remaining,
                    long_limit,
                    time.time(),
                ),
            )
            self._conn.commit()

    def get_quota(self, api_key: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM quota_state WHERE key_hash = ?",
                (self._hash_key(api_key),),
            ).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Private GitHub Gist Backup & Auto-Restore
# ---------------------------------------------------------------------------


def _gist_headers() -> dict[str, str]:
    return {
        "User-Agent": _USER_AGENT,
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
    }


def _read_bounded_gist_response(resp: Any, max_bytes: int, expected_host: str) -> bytes:
    final_url = urllib.parse.urlsplit(resp.geturl())
    if final_url.scheme != "https" or (final_url.hostname or "").lower() != expected_host.lower():
        raise ValueError(f"Unexpected Gist redirect host: {final_url.hostname or 'unknown'}")
    declared = resp.headers.get("Content-Length")
    if declared:
        try:
            too_big = int(declared) > max_bytes
        except ValueError:
            too_big = False  # malformed header; the bounded read below still enforces the cap
        if too_big:
            raise ValueError("Gist response exceeds size limit")
    raw = resp.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("Gist response exceeds size limit")
    return raw


def backup_to_gist(db: BotDatabase) -> str:
    """Push current SQLite snapshot to the configured private GitHub Gist."""
    if not (BACKUP_GIST_ID and GITHUB_TOKEN):
        raise RuntimeError("BACKUP_GIST_ID and GITHUB_TOKEN are not set")
    payload = db.export_backup()
    content = json.dumps(payload, separators=(",", ":"))
    body = json.dumps({"files": {BACKUP_GIST_FILE: {"content": content}}}).encode("utf-8")
    url = f"https://api.github.com/gists/{urllib.parse.quote(BACKUP_GIST_ID)}"
    req = urllib.request.Request(url, data=body, headers=_gist_headers(), method="PATCH")
    with urllib.request.urlopen(req, timeout=30) as resp:
        resp.read()
    kb = len(content.encode("utf-8")) / 1024.0
    log.info("Gist backup saved: %s (%.1f KB)", BACKUP_GIST_FILE, kb)
    return f"{BACKUP_GIST_FILE} ({kb:.1f} KB, {len(payload['search_cache'])} cached)"


def restore_from_gist(db: BotDatabase) -> dict[str, int]:
    """Fetch snapshot from the configured private GitHub Gist and import into SQLite."""
    if not (BACKUP_GIST_ID and GITHUB_TOKEN):
        raise RuntimeError("BACKUP_GIST_ID and GITHUB_TOKEN are not set")
    url = f"https://api.github.com/gists/{urllib.parse.quote(BACKUP_GIST_ID)}"
    req = urllib.request.Request(url, headers=_gist_headers(), method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        gist = json.loads(
            _read_bounded_gist_response(resp, MAX_GIST_RESPONSE_BYTES, "api.github.com").decode("utf-8")
        )
    finfo = (gist.get("files") or {}).get(BACKUP_GIST_FILE)
    if not isinstance(finfo, dict):
        raise FileNotFoundError(f"'{BACKUP_GIST_FILE}' not found in Gist")
    if finfo.get("truncated") and finfo.get("raw_url"):
        raw_url = str(finfo["raw_url"])
        parsed_raw = urllib.parse.urlsplit(raw_url)
        if parsed_raw.scheme != "https" or (parsed_raw.hostname or "").lower() != "gist.githubusercontent.com":
            raise ValueError("Gist raw URL must use HTTPS on gist.githubusercontent.com")
        rreq = urllib.request.Request(raw_url, headers=_gist_headers())
        with urllib.request.urlopen(rreq, timeout=30) as rresp:
            raw_text = _read_bounded_gist_response(
                rresp, MAX_GIST_RESPONSE_BYTES, "gist.githubusercontent.com"
            ).decode("utf-8")
    else:
        raw_text = str(finfo.get("content") or "")
    counts = db.import_backup(json.loads(raw_text))
    log.info("Gist backup restored: %s", counts)
    return counts


def maybe_auto_restore_gist(db: BotDatabase, is_fresh_db: bool) -> None:
    """On a fresh/wiped host, auto-restore from private GitHub Gist if configured."""
    if not is_fresh_db or not (BACKUP_GIST_ID and GITHUB_TOKEN):
        return
    try:
        counts = restore_from_gist(db)
        log.info("Fresh container auto-restored from Gist: %s", counts)
    except FileNotFoundError:
        log.info("Gist has no '%s' yet; starting fresh.", BACKUP_GIST_FILE)
    except Exception as exc:
        log.warning("Gist auto-restore skipped: %s", exc)


# ---------------------------------------------------------------------------
# Global Outbound Pacer (protects server IP from SauceNAO burst throttles)
# ---------------------------------------------------------------------------


class GlobalPacer:
    def __init__(self, min_interval: float = MIN_REQ_INTERVAL) -> None:
        self.min_interval = min_interval
        self._lock = threading.Lock()
        self._next_allowed = 0.0
        self._key_until: dict[str, float] = {}

    def wait_turn(self, max_wait: float | None = None, key: str = "") -> bool:
        with self._lock:
            now = time.monotonic()
            if len(self._key_until) > 256:  # drop expired entries so the dict can't grow unbounded
                self._key_until = {k: t for k, t in self._key_until.items() if t > now}
            # A throttled key is refused at once, so other keys are not delayed.
            if self._key_until.get(key, 0.0) > now:
                return False
            slot = max(now, self._next_allowed)
            if max_wait is not None and slot - now > max_wait:
                return False
            self._next_allowed = slot + self.min_interval
        time.sleep(max(0.0, slot - now))  # sleep outside the lock
        return True

    def backoff(self, key: str, seconds: float) -> None:
        with self._lock:
            self._key_until[key] = time.monotonic() + seconds


# ---------------------------------------------------------------------------
# HTTP, Multipart & Safe Public URL Fetch Helpers (stdlib only)
# ---------------------------------------------------------------------------


def build_multipart_body(
    field_name: str, filename: str, content_type: str, data: bytes
) -> tuple[bytes, str]:
    """Build a multipart/form-data payload and return (body_bytes, content_type_header)."""
    boundary = f"----SauceBotBoundary{uuid.uuid4().hex}"
    parts = [
        f"--{boundary}\r\n".encode("ascii"),
        (
            f'Content-Disposition: form-data; name="{field_name}"; '
            f'filename="{filename}"\r\n'
        ).encode("utf-8"),
        f"Content-Type: {content_type}\r\n\r\n".encode("ascii"),
        data,
        f"\r\n--{boundary}--\r\n".encode("ascii"),
    ]
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def http_json(
    url: str,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 30,
) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                body = json.loads(raw)
            except ValueError:
                return 502, {"error": "Upstream returned a non-JSON response"}
            if not isinstance(body, dict):
                return 502, {"error": "Upstream returned an unexpected JSON shape"}
            return resp.status, body
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except Exception:
            body = None
        if not isinstance(body, dict):
            body = {"error": (raw or str(exc))[:300]}
        return exc.code, body


def _public_connection(address, timeout=None, source_address=None):
    """Resolve once, require public IPs, and connect to exactly a checked IP."""
    host, port = address
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    ips = [info[4][0] for info in infos if info[4]]
    if not ips:
        raise ValueError(_ERR_PUBLIC_URL)
    for ip in ips:
        parsed = ipaddress.ip_address(ip.split("%")[0])
        if not parsed.is_global or parsed.is_multicast:
            raise ValueError(_ERR_PUBLIC_URL)
    error: OSError = OSError("Host did not resolve.")
    for ip in ips:
        try:
            return socket.create_connection((ip, port), timeout, source_address)
        except OSError as exc:
            error = exc
    raise error


class _SafeHTTPConnection(http.client.HTTPConnection):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._create_connection = _public_connection


class _SafeHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._create_connection = _public_connection


class _SafeHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_SafeHTTPConnection, req)


class _SafeHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_SafeHTTPSConnection, req)


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).scheme not in ("http", "https"):
            raise ValueError(_ERR_PUBLIC_URL)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_public_image(url: str, timeout: int = 7, max_bytes: int = MAX_INLINE_BYTES) -> bytes:
    """Download image bytes from a public http(s) URL; redirects are checked too."""
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        raise ValueError(_ERR_PUBLIC_URL)
    # Empty ProxyHandler: a proxy would bypass the IP check.
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), _SafeHTTPHandler(), _SafeHTTPSHandler(),
        _SafeRedirectHandler()
    )
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with opener.open(req, timeout=timeout) as resp:
        data = resp.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("Image URL exceeds inline size limit.")
    return data


# ---------------------------------------------------------------------------
# Search Engines: SauceNAO + trace.moe
# ---------------------------------------------------------------------------


def _safe_int(val: Any) -> int | None:
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _is_saucenao_match_nsfw(index_id: int | None, index_name: str, hidden: int) -> bool:
    if hidden > 0:
        return True
    if index_id is not None and index_id in NSFW_INDEX_IDS:
        return True
    lower = index_name.lower()
    return any(tok in lower for tok in ("h-magazine", "h-game", "h-misc", "h-anime", "fakku", "doujinshi"))


def search_saucenao(
    image_bytes: bytes,
    api_key: str,
    pacer: GlobalPacer,
    db: BotDatabase,
    numres: int = 6,
    dbmask: int | None = None,
    dbmaski: int | None = None,
    timeout: int = 35,
    max_wait: float | None = None,
    hide: int | None = None,
) -> dict[str, Any]:
    """Upload raw image bytes to SauceNAO JSON API with global IP pacing and dbmask filters."""
    if not pacer.wait_turn(max_wait=max_wait, key=api_key):
        return {"engine": "saucenao", "error": "rate_limited", "matches": []}

    query_params: dict[str, str] = {
        "output_type": "2",
        "numres": str(numres),
        "api_key": api_key,
    }
    if dbmask is not None:
        query_params["dbmask"] = str(dbmask)
    elif dbmaski is not None:
        query_params["dbmaski"] = str(dbmaski)
    else:
        query_params["db"] = "999"

    if hide is not None:
        query_params["hide"] = str(hide)

    params = urllib.parse.urlencode(query_params)
    body, content_type = build_multipart_body(
        "file", "image.jpg", "application/octet-stream", image_bytes
    )
    status, payload = http_json(
        f"{SAUCENAO_URL}?{params}",
        data=body,
        headers={
            "Content-Type": content_type,
            "User-Agent": _USER_AGENT,
        },
        timeout=timeout,
    )

    if status == 429:
        pacer.backoff(api_key, 30.0)
        return {"engine": "saucenao", "error": "rate_limited", "matches": []}
    if status != 200:
        hdr = payload.get("header")
        msg = (hdr.get("message") if isinstance(hdr, dict) else None) or payload.get("error") or f"HTTP {status}"
        return {"engine": "saucenao", "error": str(msg), "matches": []}

    header = payload.get("header", {}) or {}
    short_rem = _safe_int(header.get("short_remaining"))
    short_lim = _safe_int(header.get("short_limit"))
    long_rem = _safe_int(header.get("long_remaining"))
    long_lim = _safe_int(header.get("long_limit"))
    db.update_quota(api_key, short_rem, short_lim, long_rem, long_lim)

    if short_rem is not None and short_rem <= 0:
        pacer.backoff(api_key, 30.0)

    api_status = _safe_int(header.get("status"))
    if api_status is not None and api_status < 0:
        return {
            "engine": "saucenao",
            "error": str(header.get("message", "SauceNAO returned an error")),
            "matches": [],
        }

    parsed_matches: list[dict[str, Any]] = []
    for item in payload.get("results") or []:
        if not isinstance(item, dict):
            continue
        h = item.get("header") or {}
        d = item.get("data") or {}
        if not isinstance(h, dict) or not isinstance(d, dict):
            continue
        try:
            sim = float(h.get("similarity", 0.0))
        except (TypeError, ValueError):
            sim = 0.0

        index_id = _safe_int(h.get("index_id"))
        index_name = str(h.get("index_name", ""))
        hidden = _safe_int(h.get("hidden")) or 0
        is_nsfw = _is_saucenao_match_nsfw(index_id, index_name, hidden)

        material_str = str(d.get("material") or "").strip()
        raw_source = str(d.get("source") or "").strip()
        source_as_title = "" if _looks_like_url(raw_source) else raw_source
        title = (
            str(d.get("title") or "").strip()
            or str(d.get("eng_name") or "").strip()
            or str(d.get("jp_name") or "").strip()
            or source_as_title
            or ""
        )
        if title and material_str and title.lower() == material_str.lower():
            title = ""
        creator = (
            d.get("member_name")
            or d.get("creator")
            or d.get("author_name")
            or d.get("twitter_user_handle")
            or ""
        )
        if isinstance(creator, list):
            creator = ", ".join(str(x) for x in creator if x)

        urls = [str(u) for u in (d.get("ext_urls") or []) if isinstance(u, str)]
        extra_src_url = _extract_source_page_url(raw_source)
        if extra_src_url and extra_src_url not in urls:
            urls.append(extra_src_url)

        parsed_matches.append(
            {
                "similarity": sim,
                "index_id": index_id,
                "index_name": index_name,
                "is_nsfw": is_nsfw,
                "thumbnail": str(h.get("thumbnail", "")),
                "title": str(title),
                "creator": str(creator),
                "characters": str(d.get("characters", "")),
                "material": material_str,
                "part": str(d.get("part", "")),
                "est_time": str(d.get("est_time", "")),
                "urls": urls,
            }
        )

    parsed_matches.sort(key=lambda m: m["similarity"], reverse=True)
    return {
        "engine": "saucenao",
        "error": None,
        "matches": parsed_matches,
        "quota": {
            "short_remaining": short_rem,
            "long_remaining": long_rem,
        },
    }


_TRACE_LOCK = threading.Lock()
_trace_blocked_until = 0.0


def search_tracemoe(image_bytes: bytes, timeout: int = 35) -> dict[str, Any]:
    """Upload raw image bytes to trace.moe API with AniList info and border cropping."""
    global _trace_blocked_until
    with _TRACE_LOCK:
        if _trace_blocked_until > time.monotonic():
            return {"engine": "tracemoe", "error": "rate_limited", "matches": []}
    body, content_type = build_multipart_body(
        "image", "frame.jpg", "application/octet-stream", image_bytes
    )
    headers = {
        "Content-Type": content_type,
        "User-Agent": _USER_AGENT,
    }
    if TRACE_MOE_API_KEY:
        headers["x-trace-key"] = TRACE_MOE_API_KEY

    status, payload = http_json(
        f"{TRACE_MOE_URL}?anilistInfo&cutBorders",
        data=body,
        headers=headers,
        timeout=timeout,
    )
    if status == 429:
        with _TRACE_LOCK:
            _trace_blocked_until = time.monotonic() + 30.0
        return {"engine": "tracemoe", "error": "rate_limited", "matches": []}
    if status != 200 or payload.get("error"):
        return {
            "engine": "tracemoe",
            "error": str(payload.get("error") or f"HTTP {status}"),
            "matches": [],
        }

    matches: list[dict[str, Any]] = []
    for item in (payload.get("result") or [])[:3]:
        if not isinstance(item, dict):
            continue
        try:
            sim_pct = float(item.get("similarity", 0.0)) * 100.0
        except (TypeError, ValueError):
            continue
        anilist = item.get("anilist")
        title = ""
        anilist_url = ""
        is_adult = False
        if isinstance(anilist, dict):
            titles = anilist.get("title") or {}
            title = (
                titles.get("english")
                or titles.get("romaji")
                or titles.get("native")
                or ""
            )
            aid = anilist.get("id")
            if aid:
                anilist_url = f"https://anilist.co/anime/{aid}"
            is_adult = bool(anilist.get("isAdult", False))
        elif anilist:
            anilist_url = f"https://anilist.co/anime/{anilist}"

        try:
            ts_from = max(0.0, float(item.get("from", 0.0)))
            mins, secs = divmod(int(ts_from), 60)
        except (TypeError, ValueError, OverflowError):
            ts_from, mins, secs = 0.0, 0, 0
        hrs, mins = divmod(mins, 60)
        ts_str = f"{hrs:02d}:{mins:02d}:{secs:02d}" if hrs else f"{mins:02d}:{secs:02d}"

        urls = [u for u in [anilist_url] if u]
        matches.append(
            {
                "similarity": sim_pct,
                "is_nsfw": is_adult,
                "thumbnail": str(item.get("image", "")),
                "title": str(title or item.get("filename", "Unknown Anime")),
                "episode": str(item.get("episode") or "?"),
                "timestamp": ts_str,
                "urls": urls,
            }
        )

    return {"engine": "tracemoe", "error": None, "matches": matches}


# ---------------------------------------------------------------------------
# Message Formatting (with optional <tg-spoiler> for NSFW results)
# ---------------------------------------------------------------------------


def _is_http_url(url: Any) -> bool:
    if not isinstance(url, str) or len(url) > 2000:
        return False
    parts = urllib.parse.urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def _looks_like_url(text: Any) -> bool:
    if not isinstance(text, str):
        return False
    s = text.strip()
    return s.startswith(("http://", "https://")) or _is_http_url(s)


_PXIMG_ID_RE = re.compile(r"/(\d{5,12})(?:_p\d+|[._-])")


def _extract_source_page_url(raw_source: str) -> str:
    """Convert a raw SauceNAO source URL (like i.pximg.net) into a clickable page URL when possible."""
    s = (raw_source or "").strip()
    if not _is_http_url(s):
        return ""
    parts = urllib.parse.urlsplit(s)
    host = (parts.hostname or "").lower()
    if host.endswith(("pximg.net", "pixiv.net")) and not parts.path.lower().startswith(("/artworks/", "/en/artworks/")):
        q = urllib.parse.parse_qs(parts.query)
        pid = (q.get("illust_id") or q.get("pid") or q.get("id") or [""])[0]
        if not pid.isdigit():
            m = _PXIMG_ID_RE.search(parts.path)
            pid = m.group(1) if m else ""
        if pid:
            return f"https://www.pixiv.net/artworks/{pid}"           # also old i1.pixiv.net / img.pixiv.net file links
        if "/users/" in parts.path or "member.php" in parts.path:
            return s
        return ""
    if parts.path.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp4", ".webm")):
        return ""                                  # a direct file link is not a page a person can browse
    if any(cdn in host for cdn in ("pbs.twimg.com", "cdn.donmai.us", "img3.gelbooru.com", "files.yande.re")):
        return ""
    return s


_PIXIV_ARTIST_RE = re.compile(r"\(pixiv(\d{3,12})\)", re.I)


def _url_label(url: str) -> str:
    host = urllib.parse.urlparse(url).netloc.lower().replace("www.", "")
    labels = {
        "pixiv.net": "Pixiv",
        "danbooru.donmai.us": "Danbooru",
        "gelbooru.com": "Gelbooru",
        "yande.re": "Yande.re",
        "konachan.com": "Konachan",
        "konachan.net": "Konachan",
        "sankakucomplex.com": "Sankaku",
        "e621.net": "e621",
        "kemono.su": "Kemono",
        "kemono.party": "Kemono",
        "twitter.com": "Twitter / X",
        "x.com": "X",
        "anilist.co": "AniList",
        "mangadex.org": "MangaDex",
        "artstation.com": "ArtStation",
        "deviantart.com": "DeviantArt",
        "skeb.jp": "Skeb",
        "nhentai.net": "nHentai",
        "e-hentai.org": "E-Hentai",
        "fakku.net": "FAKKU",
    }
    for domain, label in labels.items():
        if domain in host:
            return label
    return host or "Source"


def _maybe_spoiler(text: str, use_spoiler: bool) -> str:
    escaped = html.escape(text)
    return f"<tg-spoiler>{escaped}</tg-spoiler>" if use_spoiler else escaped


def format_result_message(
    result: dict[str, Any],
    from_cache: bool = False,
    nsfw_spoilers: bool = True,
    force_nsfw_tag: bool = False,
) -> tuple[str, dict[str, Any]]:
    """Format search output into Telegram HTML text + inline keyboard markup."""
    engine = result.get("engine", "saucenao")
    matches = result.get("matches") or []
    cache_tag = " (cached)" if from_cache else ""

    buttons: list[list[dict[str, str]]] = []
    lines: list[str] = []

    if engine == "tracemoe":
        top = matches[0] if matches else None
        if top and top["similarity"] >= TRACE_MIN_SIM:
            is_nsfw = bool(top.get("is_nsfw")) or force_nsfw_tag
            spoiler = is_nsfw and nsfw_spoilers
            nsfw_badge = " [NSFW]" if is_nsfw else ""
            lines.append(
                f"<b>Anime Match ({top['similarity']:.1f}%){nsfw_badge}</b>{cache_tag}"
            )
            lines.append(f"<b>Title:</b> {_maybe_spoiler(top['title'], spoiler)}")
            lines.append(
                f"<b>Episode:</b> {html.escape(top['episode'])} at <code>{html.escape(top['timestamp'])}</code>"
            )
            if any(_is_http_url(u) for u in top["urls"]):
                buttons.append(
                    [{"text": _url_label(u), "url": u} for u in top["urls"] if _is_http_url(u)][:2]
                )
        else:
            best = f" (best: {top['similarity']:.1f}%)" if top else ""
            lines.append(f"<b>No confident anime match found</b>{best}{cache_tag}")
    else:
        confident = [m for m in matches if m["similarity"] >= MIN_SIMILARITY]
        if confident:
            top = confident[0]
            is_nsfw = bool(top.get("is_nsfw")) or force_nsfw_tag
            spoiler = is_nsfw and nsfw_spoilers
            nsfw_badge = " [NSFW]" if is_nsfw else ""
            lines.append(
                f"<b>Source Found ({top['similarity']:.1f}%){nsfw_badge}</b>{cache_tag}"
            )
            raw_title = str(top.get("title") or "").strip()
            cached_src_url = _extract_source_page_url(raw_title) if _looks_like_url(raw_title) else ""
            display_title = "" if _looks_like_url(raw_title) else raw_title
            if display_title and top["material"] and display_title.lower() == str(top["material"]).strip().lower():
                display_title = ""
            if display_title:
                lines.append(f"<b>Title:</b> {_maybe_spoiler(display_title, spoiler)}")
            if top["creator"]:
                lines.append(f"<b>Artist:</b> {_maybe_spoiler(top['creator'], spoiler)}")
            if top["characters"]:
                lines.append(
                    f"<b>Characters:</b> {_maybe_spoiler(top['characters'], spoiler)}"
                )
            if top["material"]:
                lines.append(f"<b>Series:</b> {_maybe_spoiler(top['material'], spoiler)}")
            if top["part"] or top["est_time"]:
                ep_bits = " ".join(
                    b
                    for b in [
                        f"Ep {top['part']}" if top["part"] else "",
                        top["est_time"],
                    ]
                    if b
                )
                lines.append(f"<b>Scene:</b> {html.escape(ep_bits)}")
            if top.get("index_id") is not None:
                lines.append(f"<i>Index #{top['index_id']}</i>")

            seen_urls: set[str] = set()
            seen_labels: set[str] = set()
            row: list[dict[str, str]] = []
            cand_urls: list[str] = []
            for m in confident[:3]:
                cand_urls.extend(m["urls"])
            if cached_src_url:
                cand_urls.append(cached_src_url)
            pm = _PIXIV_ARTIST_RE.search(str(top.get("creator") or ""))
            if pm and not any("pixiv.net" in u for u in cand_urls):
                cand_urls.append(f"https://www.pixiv.net/users/{pm.group(1)}")   # artist profile when no artwork link
            for u in cand_urls:
                if not _is_http_url(u):
                    continue
                norm_u = u.strip().rstrip("/")
                lbl = _url_label(u)
                if norm_u in seen_urls or lbl in seen_labels:
                    continue
                seen_urls.add(norm_u)
                seen_labels.add(lbl)
                row.append({"text": lbl, "url": u})
                if len(row) == 2:
                    buttons.append(row)
                    row = []
            if row:
                buttons.append(row)
        else:
            best = (
                f" (top SauceNAO hit was {matches[0]['similarity']:.1f}%)"
                if matches
                else ""
            )
            lines.append(f"<b>No confident match found</b>{best}{cache_tag}")
            lines.append("Try manual search on another index:")
            buttons.append(
                [
                    {"text": "SauceNAO", "url": "https://saucenao.com/"},
                    {"text": "IQDB", "url": "https://iqdb.org/"},
                ]
            )
            buttons.append(
                [
                    {"text": "ascii2d", "url": "https://ascii2d.net/"},
                    {"text": "trace.moe", "url": "https://trace.moe/"},
                ]
            )

    markup = {"inline_keyboard": buttons} if buttons else {}
    return "\n".join(lines), markup


# ---------------------------------------------------------------------------
# Inline Query Helpers
# ---------------------------------------------------------------------------


def parse_inline_query(query: str) -> tuple[str, str | None]:
    """Parse '@bot [sfw|nsfw|art|anime] <image_url>' -> (preset, url_or_none)."""
    parts = query.strip().split()
    if not parts:
        return "all", None
    preset = "all"
    url_candidate = parts[0]
    if parts[0].lower() in ("sfw", "nsfw", "art", "anime", "all") and len(parts) >= 2:
        preset = parts[0].lower()
        url_candidate = parts[1]
    if url_candidate.startswith(("http://", "https://")):
        return preset, url_candidate
    return preset, None


def build_inline_articles(
    result: dict[str, Any],
    from_cache: bool = False,
    nsfw_spoilers: bool = True,
    force_nsfw_tag: bool = False,
) -> list[dict[str, Any]]:
    """Build Telegram InlineQueryResultArticle entries from a search result."""
    text, markup = format_result_message(
        result,
        from_cache=from_cache,
        nsfw_spoilers=nsfw_spoilers,
        force_nsfw_tag=force_nsfw_tag,
    )
    engine = result.get("engine", "saucenao")
    matches = result.get("matches") or []
    floor = TRACE_MIN_SIM if engine == "tracemoe" else MIN_SIMILARITY
    top = next((m for m in matches if m["similarity"] >= floor), None)

    if top:
        is_nsfw = bool(top.get("is_nsfw")) or force_nsfw_tag
        badge = "[NSFW] " if is_nsfw else ""
        raw_t = str(top.get("title") or "").strip()
        nice_t = ("" if _looks_like_url(raw_t) else raw_t) or str(top.get("characters") or "").strip() or str(top.get("material") or "").strip() or "Source Match"
        title = f"{badge}{top['similarity']:.1f}% — {nice_t}"
        desc_parts = []
        if engine == "tracemoe":
            desc_parts.append(f"Ep {top.get('episode', '?')} at {top.get('timestamp', '')}")
        else:
            if top.get("creator"):
                desc_parts.append(f"by {top['creator']}")
            if top.get("urls"):
                desc_parts.append(_url_label(top["urls"][0]))
        description = " • ".join(p for p in desc_parts if p) or "Tap to send formatted source"
    else:
        title = "No confident match found"
        description = "Tap to send fallback search links (SauceNAO, IQDB, ascii2d, trace.moe)"

    article: dict[str, Any] = {
        "type": "article",
        "id": hashlib.sha256(f"{title}:{text}".encode("utf-8")).hexdigest()[:32],
        "title": title[:120],
        "description": description[:160],
        "input_message_content": {
            "message_text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
    }
    if markup:
        article["reply_markup"] = markup
    return [article]



BOT_COMMANDS: list[dict[str, str]] = [
    {"command": "start", "description": "Show bot usage & commands"},
    {"command": "sauce", "description": "Find image source (all DBs + trace.moe)"},
    {"command": "sfw", "description": "Search SFW SauceNAO databases"},
    {"command": "nsfw", "description": "Search NSFW/H + booru databases"},
    {"command": "art", "description": "Search illustration, booru & Twitter DBs"},
    {"command": "anime", "description": "Search trace.moe for anime frames"},
    {"command": "spoiler", "description": "Toggle NSFW spoiler tags in this chat"},
    {"command": "setmask", "description": "Set custom SauceNAO dbmask/dbmaski"},
    {"command": "setkey", "description": "Set personal SauceNAO API key (DM only)"},
    {"command": "delkey", "description": "Remove personal SauceNAO API key"},
    {"command": "quota", "description": "View cache stats & remaining quota"},
    {"command": "help", "description": "Show bot usage & commands"},
]

ADMIN_COMMANDS: list[dict[str, str]] = BOT_COMMANDS + [
    {"command": "backup", "description": "Push cache & settings to GitHub Gist (admin DM)"},
    {"command": "restore", "description": "Restore cache & settings from Gist (admin DM)"},
    {"command": "update", "description": "Pull latest script & restart (admin DM)"},
]

# ---------------------------------------------------------------------------
# Telegram Bot API Client (stdlib long polling)
# ---------------------------------------------------------------------------


class TelegramBot:
    def __init__(self, token: str, db: BotDatabase, pacer: GlobalPacer) -> None:
        self.token = token
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.file_base_url = f"https://api.telegram.org/file/bot{token}"
        self.db = db
        self.pacer = pacer
        self.pool = ThreadPoolExecutor(max_workers=8)
        self.restart_pending = False

    def api(
        self, method: str, payload: dict[str, Any] | None = None, timeout: int = 35
    ) -> dict[str, Any]:
        data = json.dumps(payload or {}).encode("utf-8")
        _, resp = http_json(
            f"{self.base_url}/{method}",
            data=data,
            headers={"Content-Type": "application/json"},
            timeout=timeout,
        )
        return resp

    def send_message(
        self,
        chat_id: int,
        text: str,
        reply_to: int | None = None,
        reply_markup: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_to is not None:
            payload["reply_to_message_id"] = reply_to
        if reply_markup:
            payload["reply_markup"] = reply_markup
        return self.api("sendMessage", payload)

    def edit_message(
        self,
        chat_id: int,
        message_id: int,
        text: str,
        reply_markup: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        return self.api("editMessageText", payload)

    def register_commands(self) -> None:
        """Register Telegram / command autocomplete menus (public + admin DM)."""
        try:
            self.api("setMyCommands", {"commands": BOT_COMMANDS})
        except Exception as exc:
            log.warning("Could not register default bot commands: %s", exc)
        for uid in sorted(ADMIN_IDS):
            try:
                self.api(
                    "setMyCommands",
                    {
                        "commands": ADMIN_COMMANDS,
                        "scope": {"type": "chat", "chat_id": uid},
                    },
                )
            except Exception as exc:
                log.warning("Could not register admin commands for %s: %s", uid, exc)

    def answer_inline_query(
        self,
        inline_query_id: str,
        results: list[dict[str, Any]],
        cache_time: int = 60,
        is_personal: bool = True,
        timeout: int = 15,
    ) -> dict[str, Any]:
        return self.api(
            "answerInlineQuery",
            {
                "inline_query_id": inline_query_id,
                "results": results,
                "cache_time": cache_time,
                "is_personal": is_personal,
            },
            timeout=timeout,
        )

    def download_file_bytes(self, file_id: str) -> bytes:
        info = self.api("getFile", {"file_id": file_id})
        if not info.get("ok"):
            raise RuntimeError(info.get("description", "getFile failed"))
        result = info["result"]
        if int(result.get("file_size", 0)) > MAX_DOWNLOAD_BYTES:
            raise ValueError("Image exceeds Telegram's 20 MB Bot API limit.")
        file_path = result["file_path"]
        req = urllib.request.Request(f"{self.file_base_url}/{file_path}")
        with urllib.request.urlopen(req, timeout=35) as resp:
            data = resp.read(MAX_DOWNLOAD_BYTES + 1)
        if len(data) > MAX_DOWNLOAD_BYTES:
            raise ValueError("Image exceeds Telegram's 20 MB Bot API limit.")
        return data

    @staticmethod
    def extract_image_info(msg: dict[str, Any]) -> tuple[str, str] | None:
        """Return (file_id, file_unique_id) from a photo or image document message."""
        if msg.get("photo"):
            largest = msg["photo"][-1]
            return largest["file_id"], largest["file_unique_id"]
        doc = msg.get("document")
        if doc and str(doc.get("mime_type", "")).startswith("image/"):
            return doc["file_id"], doc["file_unique_id"]
        return None

    def _resolve_masks(self, user_id: int, preset: str) -> tuple[int | None, int | None, str]:
        """Resolve (dbmask, dbmaski, cache_mode_key) for a preset + user/env overrides."""
        if preset == "anime":
            return None, None, "anime"
        if preset in ("sfw", "nsfw", "art"):
            dbmask, dbmaski = MASK_PRESETS[preset]
            suffix = ":hide3" if preset == "sfw" else ""
            return dbmask, dbmaski, f"{preset}:{dbmask}:{dbmaski}{suffix}"

        # Default "all" / "/sauce": user /setmask -> env override -> all DBs (db=999)
        u_mask, u_maski = self.db.get_user_mask(user_id)
        if u_mask is not None or u_maski is not None:
            return u_mask, u_maski, f"custom:{u_mask}:{u_maski}"
        if DEFAULT_DBMASK is not None or DEFAULT_DBMASKI is not None:
            return DEFAULT_DBMASK, DEFAULT_DBMASKI, f"env:{DEFAULT_DBMASK}:{DEFAULT_DBMASKI}"
        return None, None, "all"

    def _run_lookup(
        self,
        image_bytes: bytes,
        user_id: int,
        preset: str,
        timeout: int = 35,
        max_wait: float | None = None,
        deadline: float | None = None,
    ) -> dict[str, Any]:
        def _rem_timeout(cap: int) -> int:
            if deadline is None:
                return cap
            rem = deadline - time.monotonic()
            # Keep two seconds available to format and submit the inline answer.
            if rem <= 2.0:
                return 0
            return max(1, min(cap, int(rem - 2.0)))

        dbmask, dbmaski, _ = self._resolve_masks(user_id, preset)
        if preset == "anime":
            t = _rem_timeout(timeout)
            if t <= 0:
                return {"engine": "tracemoe", "error": "Inline time budget exceeded", "matches": []}
            return search_tracemoe(image_bytes, timeout=t)

        api_key = self.db.get_user_key(user_id) or DEFAULT_SAUCENAO_KEY
        if not api_key:
            return {"engine": "saucenao", "error": "no_api_key", "matches": []}

        eff_wait = max_wait
        t_sn = timeout
        if deadline is not None:
            remaining = deadline - time.monotonic()
            reserve = 2.0
            wait_cap = max(0.0, remaining - reserve - 1.0)
            eff_wait = min(max_wait, wait_cap) if max_wait is not None else wait_cap
            t_sn = min(timeout, int(remaining - eff_wait - reserve))
        if t_sn <= 0:
            return {"engine": "saucenao", "error": "Inline time budget exceeded", "matches": []}

        result = search_saucenao(
            image_bytes,
            api_key,
            self.pacer,
            self.db,
            dbmask=dbmask,
            dbmaski=dbmaski,
            timeout=t_sn,
            max_wait=eff_wait,
            hide=3 if preset == "sfw" else None,
        )
        top_sim = result["matches"][0]["similarity"] if result.get("matches") else 0.0

        # Auto-fallback to trace.moe when searching all/sfw and SauceNAO misses
        if preset in ("all", "sfw") and (
            result.get("error") == "rate_limited" or top_sim < MIN_SIMILARITY
        ):
            t_tm = _rem_timeout(timeout)
            if t_tm <= 0:
                return result
            tm_res = search_tracemoe(image_bytes, timeout=t_tm)
            tm_top = tm_res["matches"][0]["similarity"] if tm_res.get("matches") else 0.0
            if not tm_res.get("error") and tm_top >= TRACE_MIN_SIM:
                if preset == "sfw" and tm_res["matches"][0].get("is_nsfw"):
                    return result
                return tm_res

        return result

    def handle_search(
        self,
        chat_id: int,
        user_id: int,
        reply_to: int,
        file_id: str,
        file_unique_id: str,
        preset: str = "all",
    ) -> None:
        _, _, mode = self._resolve_masks(user_id, preset)
        nsfw_spoilers = self.db.get_nsfw_spoilers(chat_id)
        force_nsfw_tag = preset == "nsfw"

        # 1. Fast cache hit by Telegram file_unique_id (zero downloads, zero API calls)
        cached = self.db.get_cached_by_fuid(file_unique_id, mode)
        if cached:
            text, markup = format_result_message(
                cached,
                from_cache=True,
                nsfw_spoilers=nsfw_spoilers,
                force_nsfw_tag=force_nsfw_tag,
            )
            self.send_message(chat_id, text, reply_to=reply_to, reply_markup=markup)
            return

        status_msg = self.send_message(chat_id, "Searching...", reply_to=reply_to)
        status_id = status_msg.get("result", {}).get("message_id")

        def finish(text: str, markup: dict[str, Any] | None = None) -> None:
            if status_id:
                self.edit_message(chat_id, status_id, text, reply_markup=markup)
            else:
                self.send_message(chat_id, text, reply_to=reply_to, reply_markup=markup)

        try:
            image_bytes = self.download_file_bytes(file_id)
        except Exception as exc:
            finish(f"Could not download image: {html.escape(str(exc))}")
            return

        # 2. Content cache hit by exact SHA-256
        sha256_hex = hashlib.sha256(image_bytes).hexdigest()
        cached_bytes = self.db.get_cached_by_bytes(sha256_hex, mode)
        if cached_bytes:
            self.db.save_cache(file_unique_id, sha256_hex, mode, cached_bytes)
            text, markup = format_result_message(
                cached_bytes,
                from_cache=True,
                nsfw_spoilers=nsfw_spoilers,
                force_nsfw_tag=force_nsfw_tag,
            )
            finish(text, markup)
            return

        # 3. Query API(s)
        try:
            result = self._run_lookup(image_bytes, user_id, preset)
        except Exception as exc:
            log.warning("Search failed: %s", type(exc).__name__)
            finish("Search failed. Please try again.")
            return
        if result.get("error") == "no_api_key":
            finish("No SauceNAO API key is configured. Set one in DM with <code>/setkey</code>.")
            return
        if result.get("error") == "rate_limited":
            finish(
                "SauceNAO rate limit reached. Wait 30 seconds or set your own key in DM via <code>/setkey</code>."
            )
            return
        if result.get("error"):
            finish(f"Search error: {html.escape(str(result['error']))}")
            return

        self.db.save_cache(file_unique_id, sha256_hex, mode, result)
        text, markup = format_result_message(
            result,
            from_cache=False,
            nsfw_spoilers=nsfw_spoilers,
            force_nsfw_tag=force_nsfw_tag,
        )
        finish(text, markup)

    def handle_inline_query(self, iq: dict[str, Any]) -> None:
        iq_id = iq.get("id")
        user_id = (iq.get("from") or {}).get("id")
        query = (iq.get("query") or "").strip()
        if not iq_id or user_id is None:
            return

        preset, url = parse_inline_query(query)
        if not url:
            help_article = [
                {
                    "type": "article",
                    "id": "inline_usage_help",
                    "title": "Paste an image URL to find its source",
                    "description": "Usage: @bot [sfw|nsfw|art|anime] https://example.com/image.jpg",
                    "input_message_content": {
                        "message_text": (
                            "<b>Inline Usage:</b>\n"
                            "Type <code>@bot https://...</code> (or prefix with "
                            "<code>sfw</code>, <code>nsfw</code>, <code>art</code>, or <code>anime</code>)."
                        ),
                        "parse_mode": "HTML",
                    },
                }
            ]
            self.answer_inline_query(iq_id, help_article, cache_time=10, is_personal=True)
            return

        deadline = time.monotonic() + 8.5  # reserve time to submit the answer before Telegram's deadline

        def answer(results: list[dict[str, Any]], cache_time: int) -> None:
            remaining = max(1, min(2, int(deadline - time.monotonic())))
            self.answer_inline_query(
                iq_id, results, cache_time=cache_time, is_personal=True, timeout=remaining
            )

        _, _, mode = self._resolve_masks(user_id, preset)
        url_key = f"url:{hashlib.sha256(url.encode('utf-8')).hexdigest()[:32]}"
        force_nsfw_tag = preset == "nsfw"

        # Inline queries expire in ~10s, so check URL cache first
        cached = self.db.get_cached_by_fuid(url_key, mode)
        if cached:
            articles = build_inline_articles(
                cached, from_cache=True, nsfw_spoilers=True, force_nsfw_tag=force_nsfw_tag
            )
            answer(articles, cache_time=60)
            return

        try:
            fetch_budget = int(deadline - time.monotonic() - 2.5)
            if fetch_budget <= 0:
                raise TimeoutError("Inline search time budget exceeded")
            image_bytes = fetch_public_image(url, timeout=min(4, fetch_budget))
        except Exception as exc:
            err_article = [
                {
                    "type": "article",
                    "id": "inline_fetch_error",
                    "title": "Could not load image URL",
                    "description": str(exc)[:140],
                    "input_message_content": {
                        "message_text": f"Could not fetch image URL: {html.escape(str(exc))}",
                        "parse_mode": "HTML",
                    },
                }
            ]
            answer(err_article, cache_time=5)
            return

        sha256_hex = hashlib.sha256(image_bytes).hexdigest()
        cached_bytes = self.db.get_cached_by_bytes(sha256_hex, mode)
        if cached_bytes:
            self.db.save_cache(url_key, sha256_hex, mode, cached_bytes)
            articles = build_inline_articles(
                cached_bytes, from_cache=True, nsfw_spoilers=True, force_nsfw_tag=force_nsfw_tag
            )
            answer(articles, cache_time=60)
            return

        # Keep total inline latency safely under Telegram's 10-second expiry
        try:
            lookup_deadline = deadline - 2.0
            if time.monotonic() >= lookup_deadline:
                raise TimeoutError("Inline search time budget exceeded")
            result = self._run_lookup(
                image_bytes, user_id, preset, timeout=6, max_wait=1.5, deadline=lookup_deadline
            )
        except Exception as exc:
            log.warning("Inline search failed: %s", type(exc).__name__)
            result = {"error": "Search failed. Please try again.", "matches": []}
        if result.get("error"):
            err_msg = (
                "Rate limited — try again in 30s"
                if result["error"] == "rate_limited"
                else str(result["error"])
            )
            err_article = [
                {
                    "type": "article",
                    "id": "inline_api_error",
                    "title": "Search failed",
                    "description": err_msg[:140],
                    "input_message_content": {
                        "message_text": f"Search failed: {html.escape(err_msg)}",
                        "parse_mode": "HTML",
                    },
                }
            ]
            answer(err_article, cache_time=5)
            return

        self.db.save_cache(url_key, sha256_hex, mode, result)
        articles = build_inline_articles(
            result, from_cache=False, nsfw_spoilers=True, force_nsfw_tag=force_nsfw_tag
        )
        answer(articles, cache_time=60)

    def handle_message(self, msg: dict[str, Any]) -> None:
        chat = msg.get("chat") or {}
        chat_id = chat.get("id")
        chat_type = chat.get("type", "private")
        user_id = (msg.get("from") or {}).get("id")
        msg_id = msg.get("message_id")
        if chat_id is None or user_id is None or msg_id is None:
            return

        text = (msg.get("text") or msg.get("caption") or "").strip()
        cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
        args = text.split()[1:] if text.startswith("/") else []

        if cmd in ("/start", "/help"):
            help_text = (
                "<b>Reverse Image Source Bot</b>\n"
                "Send a photo in DM, reply with a command in groups, or use inline mode "
                "<code>@bot [sfw|nsfw|art|anime] &lt;image_url&gt;</code>.\n\n"
                "<b>Search Commands:</b>\n"
                "• <code>/sauce</code> — Search all SauceNAO DBs (+ trace.moe fallback)\n"
                "• <code>/sfw</code> — Filtered search (adult results reduced, not guaranteed)\n"
                "• <code>/nsfw</code> — Search NSFW/H + booru SauceNAO DBs\n"
                "• <code>/art</code> — Search illustration, booru, and Twitter DBs only\n"
                "• <code>/anime</code> — Search trace.moe directly for anime frames\n\n"
                "<b>Settings &amp; Filters:</b>\n"
                "• <code>/spoiler</code> — Toggle NSFW <code>&lt;tg-spoiler&gt;</code> tags in this chat\n"
                "• <code>/setmask dbmask &lt;int&gt;</code> or <code>/setmask dbmaski &lt;int&gt;</code> — Custom SauceNAO bitmask\n"
                "• <code>/setmask clear</code> — Reset custom bitmask\n"
                "• <code>/setkey &lt;key&gt;</code> — Set personal SauceNAO API key (DM only)\n"
                "• <code>/delkey</code> — Remove personal API key\n"
                "• <code>/quota</code> — View cache stats, active masks, and remaining quota\n"
                "• <code>/backup</code> — Push cache &amp; settings to GitHub Gist (admin DM)\n"
                "• <code>/restore</code> — Restore cache &amp; settings from Gist (admin DM)\n"
                "• <code>/update</code> — Pull latest script from SELF_UPDATE_URL (admin DM)"
            )
            self.send_message(chat_id, help_text, reply_to=msg_id)
            return

        if cmd == "/spoiler":
            enabled = self.db.toggle_nsfw_spoilers(chat_id)
            state = "ON (NSFW titles & tags hidden behind spoilers)" if enabled else "OFF (plain text)"
            self.send_message(
                chat_id, f"NSFW spoiler tags for this chat: <b>{state}</b>.", reply_to=msg_id
            )
            return

        if cmd == "/setmask":
            if not args:
                u_mask, u_maski = self.db.get_user_mask(user_id)
                self.send_message(
                    chat_id,
                    (
                        f"<b>Your custom SauceNAO mask:</b>\n"
                        f"• <code>dbmask</code>: {u_mask}\n"
                        f"• <code>dbmaski</code>: {u_maski}\n\n"
                        "Usage:\n"
                        "<code>/setmask dbmask 999</code> (include only these bits)\n"
                        "<code>/setmask dbmaski 32768</code> (exclude these bits)\n"
                        "<code>/setmask clear</code> (reset to default)"
                    ),
                    reply_to=msg_id,
                )
                return
            sub = args[0].lower()
            if sub == "clear":
                self.db.clear_user_mask(user_id)
                self.send_message(chat_id, "Cleared your custom SauceNAO bitmask.", reply_to=msg_id)
                return
            if sub in ("dbmask", "dbmaski") and len(args) >= 2:
                try:
                    val = int(args[1], 0)
                    if val < 0:
                        raise ValueError
                except ValueError:
                    self.send_message(
                        chat_id, "Bitmask must be a non-negative integer (decimal or 0x hex).", reply_to=msg_id
                    )
                    return
                if sub == "dbmask":
                    self.db.set_user_mask(user_id, val, None)
                else:
                    self.db.set_user_mask(user_id, None, val)
                self.send_message(
                    chat_id,
                    f"Saved your custom <code>{sub}={val}</code> for <code>/sauce</code> searches.",
                    reply_to=msg_id,
                )
                return
            self.send_message(
                chat_id,
                "Usage: <code>/setmask dbmask &lt;int&gt;</code>, <code>/setmask dbmaski &lt;int&gt;</code>, or <code>/setmask clear</code>.",
                reply_to=msg_id,
            )
            return

        if cmd == "/setkey":
            if chat_type != "private":
                try:  # remove any pasted key from the group, if the bot is allowed to
                    self.api("deleteMessage", {"chat_id": chat_id, "message_id": msg_id}, timeout=10)
                except Exception:
                    pass
                self.send_message(
                    chat_id,
                    "For privacy, send <code>/setkey</code> in a private DM. I tried to delete your message; if your key is still visible, delete it and regenerate the key.",
                    reply_to=None,
                )
                return
            if not args or len(args[0]) < 16:
                self.send_message(
                    chat_id,
                    "Usage: <code>/setkey YOUR_SAUCENAO_API_KEY</code>",
                    reply_to=msg_id,
                )
                return
            self.db.set_user_key(user_id, args[0].strip())
            self.send_message(
                chat_id,
                "Saved your personal SauceNAO API key. It will only be used for your own searches.",
                reply_to=msg_id,
            )
            return

        if cmd == "/delkey":
            removed = self.db.delete_user_key(user_id)
            reply = (
                "Removed your personal API key. You'll use the bot's default key now."
                if removed
                else "You don't have a personal API key saved."
            )
            self.send_message(chat_id, reply, reply_to=msg_id)
            return

        if cmd == "/quota":
            user_key = self.db.get_user_key(user_id)
            active_key = user_key or DEFAULT_SAUCENAO_KEY
            key_label = "Personal key" if user_key else "Bot default key"
            q = self.db.get_quota(active_key) if active_key else None
            u_mask, u_maski = self.db.get_user_mask(user_id)
            spoiler_status = "ON" if self.db.get_nsfw_spoilers(chat_id) else "OFF"
            lines = [
                f"<b>Active key:</b> {key_label}",
                f"<b>Cached results:</b> {self.db.cache_count()}",
                "<b>Cache matching:</b> exact image matches only",
                f"<b>NSFW spoilers (this chat):</b> {spoiler_status}",
                f"<b>Custom mask:</b> dbmask={u_mask}, dbmaski={u_maski}",
            ]
            if q:
                lines.append(
                    f"<b>Last SauceNAO 30s quota:</b> {q['short_remaining']}/{q['short_limit']}"
                )
                lines.append(
                    f"<b>Last SauceNAO daily quota:</b> {q['long_remaining']}/{q['long_limit']}"
                )
            else:
                lines.append("<b>SauceNAO quota:</b> No searches recorded for this key yet.")
            self.send_message(chat_id, "\n".join(lines), reply_to=msg_id)
            return

        if cmd in ("/backup", "/restore"):
            if chat_type != "private":
                return
            if not ADMIN_IDS or user_id not in ADMIN_IDS:
                self.send_message(
                    chat_id,
                    f"Admin only. Set <code>ADMIN_USER_ID</code> to enable <code>{cmd}</code>.",
                    reply_to=msg_id,
                )
                return
            if not (BACKUP_GIST_ID and GITHUB_TOKEN):
                self.send_message(
                    chat_id,
                    "Set <code>BACKUP_GIST_ID</code> and <code>GITHUB_TOKEN</code> to use Gist backups.",
                    reply_to=msg_id,
                )
                return
            try:
                if cmd == "/backup":
                    info = backup_to_gist(self.db)
                    self.send_message(chat_id, f"Gist backup saved: <code>{html.escape(info)}</code>", reply_to=msg_id)
                else:
                    counts = restore_from_gist(self.db)
                    self.send_message(
                        chat_id,
                        f"Restored from Gist: {counts['cache']} cached, {counts['masks']} masks, {counts['chats']} chats. API keys are never included in Gist backups.",
                        reply_to=msg_id,
                    )
            except Exception as exc:
                self.send_message(chat_id, f"Gist {cmd[1:]} failed: <code>{html.escape(str(exc)[:200])}</code>", reply_to=msg_id)
            return

        if cmd == "/update":
            if chat_type != "private":
                return
            if not ADMIN_IDS or user_id not in ADMIN_IDS:
                self.send_message(
                    chat_id,
                    "Admin only. Set <code>ADMIN_USER_ID</code> to your Telegram user ID to enable <code>/update</code>.",
                    reply_to=msg_id,
                )
                return
            self.send_message(chat_id, "Checking for updates...", reply_to=msg_id)
            status = self_update()
            if status == "updated":
                self.restart_pending = True  # run_forever restarts after confirming
                self.send_message(chat_id, "Updated! Restarting now...", reply_to=msg_id)
            elif status == "current":
                self.send_message(chat_id, "Already on the latest version.", reply_to=msg_id)
            else:
                self.send_message(chat_id, "Update check failed (check logs or SELF_UPDATE_URL).", reply_to=msg_id)
            return

        # Dedicated search commands + DM auto-search
        cmd_to_preset = {
            "/sauce": "all",
            "/sfw": "sfw",
            "/nsfw": "nsfw",
            "/art": "art",
            "/anime": "anime",
        }

        target_msg = msg
        preset = cmd_to_preset.get(cmd, "")
        should_search = False

        if preset:
            should_search = True
            if not self.extract_image_info(msg) and msg.get("reply_to_message"):
                target_msg = msg["reply_to_message"]
        elif chat_type == "private" and self.extract_image_info(msg):
            should_search = True
            preset = "all"

        if not should_search:
            return

        img_info = self.extract_image_info(target_msg)
        if not img_info:
            self.send_message(
                chat_id,
                "Attach a photo or reply to one with <code>/sauce</code>, <code>/sfw</code>, <code>/nsfw</code>, <code>/art</code>, or <code>/anime</code>.",
                reply_to=msg_id,
            )
            return

        file_id, file_unique_id = img_info
        self._submit(
            self.handle_search, chat_id, user_id, msg_id, file_id, file_unique_id, preset
        )

    def _submit(self, fn, *args: Any) -> None:
        """Run fn on the worker pool and log failures (futures hide them)."""
        def task() -> None:
            try:
                fn(*args)
            except Exception as exc:
                log.warning("%s failed: %s", fn.__name__, type(exc).__name__)

        self.pool.submit(task)

    def run_forever(self) -> None:
        log.info("Starting SauceNAO Telegram bot...")
        self.register_commands()
        offset = 0
        last_update_check = time.time()
        last_backup_check = time.time()
        while True:
            try:
                resp = self.api(
                    "getUpdates",
                    {
                        "offset": offset,
                        "timeout": 25,
                        "allowed_updates": ["message", "inline_query"],
                    },
                    timeout=35,
                )
                if not resp.get("ok"):
                    log.warning("getUpdates error: %s", resp)
                    time.sleep(3)
                    continue
                os.environ.pop("_SAUCEBOT_UPDATED", None)  # new version is polling
                for update in resp.get("result") or []:
                    offset = max(offset, int(update["update_id"]) + 1)
                    if "message" in update:
                        self.handle_message(update["message"])
                    elif "inline_query" in update:
                        self._submit(self.handle_inline_query, update["inline_query"])
                if (
                    BACKUP_GIST_ID
                    and GITHUB_TOKEN
                    and BACKUP_INTERVAL_HOURS > 0
                    and (time.time() - last_backup_check) >= BACKUP_INTERVAL_HOURS * 3600
                ):
                    last_backup_check = time.time()
                    self._submit(backup_to_gist, self.db)
                hours = _self_update_hours()
                if _env_on("SELF_UPDATE") and hours > 0 and (time.time() - last_update_check) >= hours * 3600:
                    last_update_check = time.time()
                    def _bg_update_check() -> None:
                        if self_update() == "updated":
                            self.restart_pending = True
                    self._submit(_bg_update_check)
                if self.restart_pending:
                    # Tell Telegram these updates are handled, or they are redelivered.
                    ack = self.api(
                        "getUpdates", {"offset": offset, "limit": 1, "timeout": 0}
                    )
                    if ack.get("ok"):
                        restart_self(self, self.db)
            except KeyboardInterrupt:
                log.info("Shutting down...")
                break
            except Exception as exc:
                log.exception("Polling loop error: %s", exc)
                time.sleep(3)


def main() -> None:
    if _env_on("SELF_UPDATE") and not os.environ.get("_SAUCEBOT_RESTARTED"):
        if self_update() == "updated":
            restart_self()
    if not BOT_TOKEN:
        raise SystemExit("Missing BOT_TOKEN environment variable.")
    if not DEFAULT_SAUCENAO_KEY:
        log.warning("SAUCENAO_API_KEY is not set; only /anime and per-user /setkey searches will work.")
    try:
        is_fresh_db = not os.path.exists(DB_PATH)
        db = BotDatabase(DB_PATH)
        maybe_auto_restore_gist(db, is_fresh_db)
        db.prune_expired()
        pacer = GlobalPacer(MIN_REQ_INTERVAL)
        bot = TelegramBot(BOT_TOKEN, db, pacer)
    except Exception:
        if os.environ.get("_SAUCEBOT_UPDATED") and rollback_update():
            log.exception("Updated version failed to start; rolled back.")
            restart_self(updated=False)
        raise
    try:
        bot.run_forever()
    finally:
        # Drop queued jobs and let running ones finish before closing the database.
        bot.pool.shutdown(wait=True, cancel_futures=True)
        db.close()


if __name__ == "__main__":
    main()
