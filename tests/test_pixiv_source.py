import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "1:test")
os.environ.setdefault("TELEGRAM_CHAT_ID", "-1")
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["PIXIV_TAG_MAP"] = "foo bar=ふー"

_root = Path(__file__).resolve().parent.parent
_name = next(n for n in ("danbooru_tg_bot", "universal_danbooru_bot") if (_root / (n + ".py")).exists())
bot = __import__(_name)


class PixivWordTests(unittest.TestCase):
    def setUp(self):
        self.cfg = bot.Config()

    def test_builtin_name(self):
        self.assertEqual(bot._pixiv_word(self.cfg, "furina_(genshin_impact)"), "フリーナ")

    def test_unmapped_name_uses_english_and_series(self):
        self.assertEqual(bot._pixiv_word(self.cfg, "some_one_(genshin_impact)"), "some one 原神")

    def test_user_map_and_narrow(self):
        self.assertEqual(bot._pixiv_word(self.cfg, "foo_bar_(x)", "1girl"), "ふー 女の子")

    def test_source_registered(self):
        self.assertEqual(bot._norm_source("pix"), "pixiv")
        self.assertIn("pixiv", bot.VALID_SOURCES)

    def test_synthetic_tags(self):
        tags, _ = bot._pixiv_synth_tags({"tags": [{"name": "ソロ", "translated_name": None}, {"name": "女の子", "translated_name": "girl"}]})
        self.assertIn("solo", tags.split())
        self.assertIn("1girl", tags.split())


class PixivPagesTests(unittest.TestCase):
    def post(self, pages=3):
        return {"id": bot._scoped_post_id("pixiv", 777), "_raw_id": "777", "_source": "pixiv", "md5": "px:777",
                "file_ext": "png", "file_url": "https://i.pximg.net/a_p0.png", "_page": 0,
                "_pixiv_pages": [{"url": f"https://i.pximg.net/a_p{n}.png", "large": f"https://i.pximg.net/l_p{n}.jpg"}
                                 for n in range(pages)]}

    def test_multi_page_work_has_variants(self):
        self.assertTrue(bot._has_variants(self.post(3)))
        self.assertFalse(bot._has_variants(self.post(0)))

    def test_page_posts(self):
        pages = bot._pixiv_page_posts(self.post(3))
        self.assertEqual([p["_page"] for p in pages], [1, 2])
        self.assertEqual(pages[0]["_raw_id"], "777_p1")
        self.assertEqual(pages[0]["large_file_url"], "https://i.pximg.net/l_p1.jpg")
        self.assertEqual(len({p["id"] for p in pages} | {self.post()["id"]}), 3)

    def test_family_starts_with_seed(self):
        fam = bot._fetch_variant_family(bot.Config(), self.post(3))
        self.assertEqual([p["_page"] for p in fam], [0, 1, 2])


if __name__ == "__main__":
    unittest.main()
