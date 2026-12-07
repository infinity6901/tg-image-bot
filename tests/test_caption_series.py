import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "1:test")
os.environ.setdefault("TELEGRAM_CHAT_ID", "-1")
os.environ["DATA_DIR"] = tempfile.mkdtemp()

_root = Path(__file__).resolve().parent.parent
_name = next(n for n in ("danbooru_tg_bot", "universal_danbooru_bot") if (_root / (n + ".py")).exists())
bot = __import__(_name)

SERIES = ["dandadan", "kusuriya_no_hitorigoto", "yofukashi_no_uta"]


def cfg_with(series, default=None, extra=""):
    cfg = bot.Config()
    cfg.series_tags = list(series)
    cfg.default_hashtags = " ".join(bot._tag_to_hashtag(s) for s in series) if default is None else default
    cfg.hashtags = extra
    cfg.artist_credit = False
    return cfg


def pick(char, tag, copyrights=""):
    post = {"id": 1, "tag_string_copyright": copyrights, "tag_string_artist": ""}
    return bot.Picked(post, char, Path("x.jpg"), "jpg", tag=tag)


class SeriesCaption(unittest.TestCase):
    def test_only_the_posts_own_series(self):
        cfg = cfg_with(SERIES)
        cap = bot.make_caption(cfg, [pick("Ayase Momo", "ayase_momo", "dandadan")], "🖼 PC wallpaper")
        self.assertIn("#AyaseMomo", cap)
        self.assertIn("#dandadan", cap)
        self.assertNotIn("kusuriya", cap)
        self.assertNotIn("yofukashi", cap)

    def test_crossover_shows_both_but_not_the_third(self):
        cfg = cfg_with(SERIES)
        cap = bot.make_caption(cfg, [pick("Momo", "ayase_momo", "dandadan yofukashi_no_uta original")])
        self.assertIn("#dandadan", cap)
        self.assertIn("#yofukashi_no_uta", cap)
        self.assertNotIn("kusuriya", cap)

    def test_suffix_series_and_album(self):
        cfg = cfg_with(SERIES)
        cap = bot.make_caption(cfg, [pick("Maomao", "maomao_(kusuriya_no_hitorigoto)", ""),
                                     pick("Nazuna", "nanakusa_nazuna", "yofukashi_no_uta")])
        self.assertIn("#kusuriya_no_hitorigoto", cap)
        self.assertIn("#yofukashi_no_uta", cap)
        self.assertNotIn("dandadan", cap)

    def test_explicit_default_hashtags_stay_on_every_post(self):
        cfg = cfg_with(SERIES, default="#Official #Anime")
        cap = bot.make_caption(cfg, [pick("Ayase Momo", "ayase_momo", "dandadan")])
        self.assertIn("#Official", cap)
        self.assertIn("#Anime", cap)
        self.assertIn("#dandadan", cap)
        self.assertNotIn("kusuriya", cap)

    def test_single_series_focus_still_tags_posts_without_copyright(self):
        cfg = cfg_with(["dandadan"])
        cap = bot.make_caption(cfg, [pick("Ayase Momo", "ayase_momo", "")])
        self.assertIn("#dandadan", cap)

    def test_multi_series_unknown_series_adds_none(self):
        cfg = cfg_with(SERIES)
        cap = bot.make_caption(cfg, [pick("Someone", "someone", "")])
        self.assertEqual(cap.count("#"), 1)                       # just #Someone

    def test_manual_hashtags_kept(self):
        cfg = cfg_with(SERIES, extra="#Anime")
        cap = bot.make_caption(cfg, [pick("Ayase Momo", "ayase_momo", "dandadan")])
        self.assertIn("#Anime", cap)


if __name__ == "__main__":
    unittest.main()
