import importlib
import json
import os
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def load(**env):
    os.environ.update({"SAUCE_DB_PATH": ":memory:", **env})
    sys.modules.pop("sauce_lookup", None)
    return importlib.import_module("sauce_lookup")


class ConfigTests(unittest.TestCase):
    def test_bad_numeric_env_falls_back(self):
        m = load(MIN_SIMILARITY="abc", TRACE_MIN_SIM="inf", MIN_REQ_INTERVAL="", CACHE_TTL_DAYS="nan")
        self.assertEqual(m.MIN_SIMILARITY, 70.0)
        self.assertEqual(m.TRACE_MIN_SIM, 87.0)
        self.assertEqual(m.MIN_REQ_INTERVAL, 2.5)
        self.assertEqual(m.CACHE_TTL_SECONDS, 30 * 86400)


class HelperTests(unittest.TestCase):
    def setUp(self):
        self.m = load()

    def test_http_url_filter(self):
        self.assertTrue(self.m._is_http_url("https://example.com/a"))
        self.assertFalse(self.m._is_http_url("javascript:alert(1)"))
        self.assertFalse(self.m._is_http_url("tg://resolve?domain=x"))
        self.assertFalse(self.m._is_http_url(None))

    def test_pacer_prunes_expired_keys(self):
        pacer = self.m.GlobalPacer(min_interval=0.0)
        for i in range(300):
            pacer._key_until[f"k{i}"] = 0.001
        pacer.wait_turn(key="x")
        self.assertLess(len(pacer._key_until), 10)

    def test_pacer_refuses_backed_off_key(self):
        pacer = self.m.GlobalPacer(min_interval=0.0)
        pacer.backoff("a", 60)
        self.assertFalse(pacer.wait_turn(key="a"))
        self.assertTrue(pacer.wait_turn(key="b"))


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.db = self.m.BotDatabase(":memory:")

    def test_import_skips_malformed_rows(self):
        now = time.time()
        payload = {
            "search_cache": [
                None,
                {"sha256": 1},
                {"sha256": "a", "mode": "m", "result_json": "{bad", "created_at": now},
                {"sha256": "b", "mode": "m", "result_json": "{}", "created_at": now},
            ],
            "user_masks": [{"user_id": "x"}, {"user_id": 5, "dbmask": 1}],
            "chat_settings": [{"chat_id": "zz"}, {"chat_id": -100, "nsfw_spoilers": 0}],
        }
        self.assertEqual(self.db.import_backup(payload), {"cache": 1, "keys": 0, "masks": 1, "chats": 1})

    def test_invalid_payload_rejected(self):
        with self.assertRaises(ValueError):
            self.db.import_backup({"nope": 1})

    def test_backup_excludes_keys(self):
        self.db.set_user_key(1, "k" * 20)
        self.assertNotIn("k" * 20, json.dumps(self.db.export_backup()))


class GistTests(unittest.TestCase):
    def test_bad_content_length_does_not_raise(self):
        m = load()

        class Resp:
            headers = {"Content-Length": "abc"}

            def geturl(self):
                return "https://api.github.com/x"

            def read(self, n):
                return b"{}"

        self.assertEqual(m._read_bounded_gist_response(Resp(), 100, "api.github.com"), b"{}")


class PixivLinkTests(unittest.TestCase):
    def test_old_pixiv_file_and_member_illust_links(self):
        m = load()
        f = m._extract_source_page_url
        self.assertEqual(f("http://i2.pixiv.net/img-original/img/2016/01/01/00/00/00/12345678_p0.png"),
                         "https://www.pixiv.net/artworks/12345678")
        self.assertEqual(f("http://www.pixiv.net/member_illust.php?mode=medium&illust_id=555666"),
                         "https://www.pixiv.net/artworks/555666")
        self.assertEqual(f("https://pbs.twimg.com/media/a.jpg"), "")

    def test_artist_profile_button_when_no_pixiv_link(self):
        m = load()
        result = {"engine": "saucenao", "matches": [{
            "similarity": 90.0, "index_id": 9, "index_name": "Danbooru", "is_nsfw": False, "thumbnail": "",
            "title": "", "creator": "mako (pixiv24827938)", "characters": "", "material": "", "part": "",
            "est_time": "", "urls": ["https://danbooru.donmai.us/post/show/1"]}]}
        _, markup = m.format_result_message(result)
        urls = [b["url"] for row in markup["inline_keyboard"] for b in row]
        self.assertIn("https://www.pixiv.net/users/24827938", urls)


if __name__ == "__main__":
    unittest.main()
