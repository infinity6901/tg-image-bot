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


class PixivSetTests(unittest.TestCase):
    def test_set_pixiv_settings(self):
        cfg = bot.Config()
        state = bot.State(Path(tempfile.mkdtemp()) / "state.json")
        for key, val in (("pixiv_min_bookmarks", "50"), ("pixiv_allow_ai", "on"), ("pixiv_albums", "off"),
                         ("pixiv_album_max", "6"), ("pixiv_tag_map", "furina=フリーナ; hu tao=胡桃")):
            ok, msg = bot._set_override(cfg, state, key, val)
            self.assertTrue(ok, (key, msg))
        self.assertEqual(cfg.pixiv_min_bookmarks, 50)
        self.assertTrue(cfg.pixiv_allow_ai)
        self.assertFalse(cfg.pixiv_albums)
        self.assertEqual(cfg.pixiv_album_max, 6)
        self.assertEqual(cfg.pixiv_tag_map.get("furina"), "フリーナ")
        self.assertFalse(bot._set_override(cfg, state, "pixiv_album_max", "50")[0])
        self.assertFalse(bot._set_override(cfg, state, "pixiv_tag_map", "nonsense")[0])

    def test_settings_survive_reapply(self):
        cfg = bot.Config()
        state = bot.State(Path(tempfile.mkdtemp()) / "state.json")
        bot._set_override(cfg, state, "pixiv_min_bookmarks", "75")
        cfg.pixiv_min_bookmarks = 1
        bot.apply_state_overrides(cfg, state)
        self.assertEqual(cfg.pixiv_min_bookmarks, 75)


class SourceChainTests(unittest.TestCase):
    def cfg(self, token="", fallback=True):
        c = bot.Config()
        c.pixiv_refresh_token = token
        c.source_fallback = fallback
        return c

    def test_chain_order_and_pixiv_needs_token(self):
        self.assertEqual(bot._source_chain(self.cfg(), ["danbooru"]), ["danbooru", "gelbooru", "konachan", "yandere"])
        self.assertEqual(bot._source_chain(self.cfg("tok"), ["danbooru"]),
                         ["danbooru", "gelbooru", "pixiv", "konachan", "yandere"])

    def test_requested_source_goes_first(self):
        self.assertEqual(bot._source_chain(self.cfg("tok"), ["pixiv"])[:3], ["pixiv", "danbooru", "gelbooru"])

    def test_fallback_can_be_turned_off(self):
        self.assertEqual(bot._source_chain(self.cfg("tok", fallback=False), ["pixiv"]), ["pixiv"])

    def test_set_source_fallback(self):
        cfg = self.cfg()
        state = bot.State(Path(tempfile.mkdtemp()) / "state.json")
        self.assertTrue(bot._set_override(cfg, state, "source_fallback", "off")[0])
        self.assertFalse(cfg.source_fallback)


class ConfigViewTests(unittest.TestCase):
    def setUp(self):
        self.cfg = bot.Config()
        self.state = bot.State(Path(tempfile.mkdtemp()) / "state.json")

    def test_sources_and_variants_pages(self):
        txt, kb = bot._build_config_view(self.cfg, self.state, "sources")
        for needle in ("source_fallback", "pixiv_min_bookmarks", "pixiv_albums", "pixiv_tag_map", "variant_sources", "sources"):
            self.assertIn(needle, txt)
        vtxt, _ = bot._build_config_view(self.cfg, self.state, "variants")
        for needle in ("variant_per_day", "variant_hour", "variant_max", "variant_send"):
            self.assertIn(needle, vtxt)
        wtxt, _ = bot._build_config_view(self.cfg, self.state, "wallpaper")
        self.assertNotIn("variant_per_day", wtxt)

    def test_aliases_and_overview(self):
        for name, marker in (("pixiv", "Sources, Fallback"), ("variant", "Variant Albums"), ("fallback", "Sources, Fallback")):
            self.assertIn(marker, bot._build_config_view(self.cfg, self.state, name)[0])
        ov, kb = bot._build_config_view(self.cfg, self.state, "overview")
        self.assertIn("Sources:", ov)
        self.assertIn("Variants:", ov)
        buttons = {b["callback_data"] for row in kb["inline_keyboard"] for b in row}
        self.assertTrue({"cfg:sources", "cfg:variants"} <= buttons)

    def test_every_category_key_is_settable(self):
        for cat, keys in bot._SET_CATEGORY_KEYS.items():
            for k in keys:
                self.assertIn(k, bot._OVERRIDE_ALIASES.values(), (cat, k))
        self.assertIn("sources", bot._SET_CATEGORY_KEYS)
        self.assertIn("variants", bot._SET_CATEGORY_KEYS)

    def test_all_tabs_render(self):
        for key, _ in bot._CONFIG_TABS:
            txt, _kb = bot._build_config_view(self.cfg, self.state, key)
            self.assertTrue(txt)


if __name__ == "__main__":
    unittest.main()
