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


class Groups(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(bot.normalize_tag_group("#tan #Swimsuit"), "tan swimsuit")
        self.assertEqual(bot.normalize_tag_group("tan+#swimsuit"), "tan swimsuit")
        self.assertEqual(bot.normalize_tag_group("6+girls beach"), "6+girls beach")
        self.assertEqual(bot.tag_group_key("#b #a"), bot.tag_group_key("a b"))

    def test_parse_add(self):
        ents, err = bot._parse_focus_add_entries("tags #tan #swimsuit 2, tags #beach #bikini, series dandadan")
        self.assertIsNone(err)
        self.assertEqual(ents, [
            {"kind": "tags", "value": "tan swimsuit", "weight": 2.0},
            {"kind": "tags", "value": "beach bikini", "weight": 1.0},
            {"kind": "series", "value": "dandadan", "weight": 1.0},
        ])
        ents, _ = bot._parse_focus_add_entries("tags scenery=3")
        self.assertEqual(ents[0], {"kind": "tags", "value": "scenery", "weight": 3.0})

    def test_split_and_filter(self):
        self.assertEqual(bot.split_group_query("tan swimsuit"), ("tan swimsuit", []))
        self.assertEqual(bot.split_group_query("a b c -d"), ("a b", ["c", "-d"]))
        posts = [{"id": 1, "tag_string": "a b c"}, {"id": 2, "tag_string": "a b"}, {"id": 3, "tag_string": "a b c d"}]
        got = bot.filter_extra_tags(posts, ["c", "-d"])
        self.assertEqual([p["id"] for p in got], [1])
        self.assertEqual(bot.filter_extra_tags(posts, ["rating:g"]), posts)

    def test_search_uses_two_tags_and_filters_rest(self):
        cfg = bot.Config()
        seen = {}
        orig_fetch, orig_pick, orig_order = bot.fetch_source_posts, bot._pick_from, bot._order_for_tag
        bot.fetch_source_posts = lambda c, src, q, *a, **k: (seen.setdefault("q", q), [{"id": 1, "tag_string": "a b c"}, {"id": 2, "tag_string": "a b"}])[1]
        bot._pick_from = lambda c, h, cl, posts, *a, **k: seen.setdefault("ids", [p["id"] for p in posts]) and None
        bot._order_for_tag = lambda q, chain: ["danbooru"]
        try:
            bot._pick_from_active_sources(cfg, None, set(), Path("."), "x", "a", "a b c", ["danbooru"])
        finally:
            bot.fetch_source_posts, bot._pick_from, bot._order_for_tag = orig_fetch, orig_pick, orig_order
        self.assertEqual(seen["q"], "a b")
        self.assertEqual(seen["ids"], [1])


if __name__ == "__main__":
    unittest.main()


class Exclude(unittest.TestCase):
    def test_excluded_character_is_rejected_inside_a_focused_series(self):
        cfg = bot.Config()
        cfg.ratings, cfg.min_score, cfg.require = set(), -999, set()
        cfg.exclude = {"furina_(genshin_impact)"}
        hist = bot.History(Path(tempfile.mkdtemp()) / "h.json")
        post = {"id": 1, "md5": "a", "rating": "g", "score": 10, "file_url": "http://x/a.jpg",
                "tag_string": "1girl solo furina_(genshin_impact) genshin_impact",
                "tag_string_copyright": "genshin_impact", "tag_string_character": "furina_(genshin_impact)"}
        rej = {}
        self.assertFalse(bot.post_is_acceptable(cfg, hist, set(), post, required_series=["genshin_impact"], rej=rej))
        cfg.exclude = set()
        self.assertTrue(bot.post_is_acceptable(cfg, hist, set(), dict(post, id=2, md5="b"), required_series=["genshin_impact"]))


    def test_loose_exclude_matching(self):
        tags = {"1girl", "felix_argyle", "rem_(re:zero)", "re:zero_kara_hajimeru_isekai_seikatsu"}
        self.assertTrue(bot.excluded_loose({"felixargyle"}, tags))          # the hashtag spelling
        self.assertTrue(bot.excluded_loose({"felix_argyle"}, tags))
        self.assertTrue(bot.excluded_loose({"rem"}, tags))                  # no '_(series)' needed
        self.assertTrue(bot.excluded_loose({"rem_(re:zero)"}, tags))
        self.assertFalse(bot.excluded_loose({"ram"}, tags))
        self.assertFalse(bot.excluded_loose(set(), tags))
