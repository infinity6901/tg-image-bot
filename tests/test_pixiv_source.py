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


if __name__ == "__main__":
    unittest.main()
