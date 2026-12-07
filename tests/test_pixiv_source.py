import json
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


_REAL_WIKI_NAME = bot._pixiv_wiki_name


def _no_wiki(cfg, tag):
    return ""                                   # tests never call Danbooru's wiki unless they mock dan_get_json


bot._pixiv_wiki_name = _no_wiki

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


class PixivNamesAndFilters(unittest.TestCase):
    def setUp(self):
        bot._pixiv_wiki_name = _REAL_WIKI_NAME
        self.addCleanup(lambda: setattr(bot, "_pixiv_wiki_name", _no_wiki))
        self.cfg = bot.Config()
        self.cfg.data_dir = Path(tempfile.mkdtemp())
        bot._PIXIV_AUTO.clear()
        bot._PIXIV_AUTO_LOADED[0] = True
        self.hist = bot.History(self.cfg.data_dir / "h.json", 1000) if hasattr(bot, "History") else None

    def test_pick_jp_prefers_short_cjk_alias(self):
        self.assertEqual(bot._pixiv_pick_jp(["Furina de Fontaine", "フリーナ・ド・フォンテーヌ", "フリーナ", "芙宁娜"]), "芙宁娜")
        self.assertEqual(bot._pixiv_pick_jp(["only english"]), "")
        self.assertEqual(bot._pixiv_pick_jp(None), "")

    def test_wiki_lookup_is_cached_and_used_in_search_word(self):
        calls = []

        def fake(cfg, path, params):
            calls.append((path, dict(params)))
            return [{"title": params["search[title]"], "other_names": ["ネフェルト", "Nefert"]}]

        old = bot.dan_get_json
        bot.dan_get_json = fake
        try:
            self.assertEqual(bot._pixiv_word(self.cfg, "nefert_(some_game)"), "ネフェルト")
            self.assertEqual(bot._pixiv_word(self.cfg, "nefert_(some_game)"), "ネフェルト")
        finally:
            bot.dan_get_json = old
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "wiki_pages.json")
        saved = json.loads((self.cfg.data_dir / "pixiv_names.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["nefert_(some_game)"], "ネフェルト")

    def test_wiki_failure_falls_back_to_english_and_retries_later(self):
        def boom(cfg, path, params):
            raise RuntimeError("blocked")

        old = bot.dan_get_json
        bot.dan_get_json = boom
        try:
            self.assertEqual(bot._pixiv_word(self.cfg, "zzz_nobody_(genshin_impact)"), "zzz nobody 原神")
        finally:
            bot.dan_get_json = old
        self.assertNotIn("zzz_nobody_(genshin_impact)", bot._PIXIV_AUTO)

    def test_custom_map_beats_wiki(self):
        self.cfg.pixiv_tag_map = {"furina": "カスタム"}
        self.assertEqual(bot._pixiv_word(self.cfg, "furina_(genshin_impact)"), "カスタム")

    def _accept(self, tags, own=None, **cfgset):
        from types import SimpleNamespace
        cfg = bot.Config()
        cfg.ratings, cfg.min_score, cfg.exclude, cfg.require = [], 0, {"comic", "4koma"}, set()
        for k, v in cfgset.items():
            setattr(cfg, k, v)
        post = {"id": 5 * 10 ** 12 + 1, "md5": "px:1", "_source": "pixiv", "rating": "g", "score": 500, "tag_string": " ".join(tags)}
        return bot.post_is_acceptable(cfg, SimpleNamespace(seen=lambda a, b: False), set(), post, own_tags=own)

    def test_exclude_tags_match_japanese_pixiv_tags(self):
        self.assertTrue(self._accept(["フリーナ", "原神"]))
        self.assertFalse(self._accept(["フリーナ", "漫画"]))
        self.assertFalse(self._accept(["フリーナ", "4コマ漫画"]))

    def test_strict_char_rejects_other_roster_character(self):
        own = {"furina_(genshin_impact)"}
        self.assertFalse(self._accept(["フリーナ", "ヌヴィレット"], own, strict_char=True))
        self.assertTrue(self._accept(["フリーナ", "ヌヴィレット"], own, strict_char=False))
        self.assertTrue(self._accept(["フリーナ", "原神"], own, strict_char=True))

    def test_other_roster_character_detected(self):
        own = {"furina_(genshin_impact)"}
        self.assertTrue(bot._pixiv_other_character(self.cfg, {"フリーナ", "ヌヴィレット"}, own))
        self.assertFalse(bot._pixiv_other_character(self.cfg, {"フリーナ", "原神", "女の子"}, own))
        self.assertFalse(bot._pixiv_other_character(self.cfg, {"フリーナ(原神)"}, own))


if __name__ == "__main__":
    unittest.main()
