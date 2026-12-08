import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "1:test")
os.environ.setdefault("TELEGRAM_CHAT_ID", "-1001")
os.environ["DATA_DIR"] = tempfile.mkdtemp()

_root = Path(__file__).resolve().parent.parent
_name = next(n for n in ("danbooru_tg_bot", "universal_danbooru_bot") if (_root / (n + ".py")).exists())
bot = __import__(_name)


def feats(artist="a1", char="c1", series="s1", tags=("smile",), hour=12):
    return {"artists": [artist], "chars": [char], "series": [series], "tags": list(tags), "hour": hour, "source": "danbooru"}


def store_with(posts):
    """posts: list of (features, reaction_points or None). All are old enough to count."""
    st = bot.SmartStore(Path(tempfile.mkdtemp()) / "smart.json")
    for i, (f, pts) in enumerate(posts):
        st.record([1000 + i], f)
        st.posts[-1]["ts"] = time.time() - 6 * 3600
        if pts is not None:
            st.posts[-1]["m"] = {str(1000 + i): pts}
    st._model = None
    return st


class Reactions(unittest.TestCase):
    def test_points(self):
        r = [{"type": {"type": "emoji", "emoji": "🔥"}, "total_count": 3},
             {"type": {"type": "emoji", "emoji": "👎"}, "total_count": 1},
             {"type": {"type": "custom_emoji", "custom_emoji_id": "x"}, "total_count": 2}]
        self.assertEqual(bot.reaction_points(r), 3 * 2.0 - 2.0 + 2 * 1.0)
        self.assertEqual(bot.reaction_points(None), 0.0)


class Learning(unittest.TestCase):
    def test_inactive_without_reaction_data(self):
        st = store_with([(feats(), None)] * 20)
        self.assertFalse(st.model()["active"])
        self.assertEqual(st.mult("artist", "a1"), 1.0)
        self.assertIn("admin", " ".join(st.summary_lines()))

    def test_learns_favourite_and_weak_artist_and_hours(self):
        posts = []
        for i in range(10):
            posts.append((feats(artist="loved", char="ca", hour=20), 10.0))
            posts.append((feats(artist="meh", char="cb", hour=4), 1.0))
        st = store_with(posts)
        self.assertTrue(st.model()["active"])
        self.assertGreater(st.mult("artist", "loved"), 1.3)
        self.assertLess(st.mult("artist", "meh"), 0.8)
        self.assertGreater(st.hour_mult(20), 1.2)
        self.assertLess(st.hour_mult(4), 0.8)
        self.assertEqual(st.hours_ranked()[0][0], 20)
        good = {"tag_string_artist": "loved", "tag_string_character": "ca", "tag_string_copyright": "s1", "tag_string": "x"}
        bad = {"tag_string_artist": "meh", "tag_string_character": "cb", "tag_string_copyright": "s1", "tag_string": "x"}
        unknown = {"tag_string_artist": "new", "tag_string_character": "cz", "tag_string_copyright": "s1", "tag_string": "x"}
        self.assertGreater(st.boost_for_post(good), 1.5)
        self.assertLess(st.boost_for_post(bad), 0.7)
        self.assertAlmostEqual(st.boost_for_post(unknown), 1.0, places=1)
        self.assertGreater(st.item_boost("character", "cA"), 1.0)

    def test_small_samples_are_shrunk(self):
        posts = [(feats(artist="common"), 4.0) for _ in range(12)] + [(feats(artist="once"), 40.0)]
        st = store_with(posts)
        self.assertEqual(st.mult("artist", "once"), 1.0)           # one post is not enough evidence

    def test_recent_posts_not_counted_and_persistence(self):
        st = store_with([(feats(), 5.0)] * 12)
        st.record([5000], feats())                                  # brand new: reactions not settled
        self.assertEqual(st.model()["n"], 12)
        st.update_reactions(5000, 9.0)
        again = bot.SmartStore(st.path)
        self.assertEqual(len(again.posts), 13)
        self.assertEqual(again.posts[-1]["m"], {"5000": 9.0})
        again.reset()
        self.assertEqual(bot.SmartStore(st.path).posts, [])


class Hooks(unittest.TestCase):
    def setUp(self):
        self.cfg = bot.Config()
        self.cfg.chat_id = "-1001"
        self.cfg.smart_learning = True
        self.store = bot.SmartStore(Path(tempfile.mkdtemp()) / "smart.json")
        self.p = mock.patch.object(bot, "SMART", self.store)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def item(self):
        post = {"id": 1, "tag_string_artist": "art", "tag_string_character": "momo", "tag_string_copyright": "dandadan",
                "tag_string": "smile momo art dandadan solo", "_source": "danbooru"}
        return bot.Picked(post, "Momo", Path("x.jpg"), "jpg")

    def test_caption_then_send_is_recorded(self):
        it = self.item()
        bot.make_caption(self.cfg, [it])
        bot._smart_after_send(self.cfg, {"chat_id": "-1001"}, [{"message_id": 7}, {"message_id": 8}])
        self.assertEqual(self.store.posts[0]["mids"], [7, 8])
        self.assertEqual(self.store.posts[0]["artists"], ["art"])
        self.assertEqual(self.store.posts[0]["tags"], ["smile", "solo"])
        bot.make_caption(self.cfg, [it])                           # a DM (other chat) must not be recorded
        bot._smart_after_send(self.cfg, {"chat_id": "123"}, {"message_id": 9})
        bot._smart_after_send(self.cfg, {"chat_id": "-1001"}, {"message_id": 10})   # no caption context left
        self.assertEqual(len(self.store.posts), 1)

    def test_reaction_update(self):
        it = self.item()
        bot.make_caption(self.cfg, [it])
        bot._smart_after_send(self.cfg, {"chat_id": "-1001"}, {"message_id": 7})
        rc = {"chat": {"id": -1001}, "message_id": 7, "reactions": [{"type": {"type": "emoji", "emoji": "❤"}, "total_count": 4}]}
        bot._smart_on_reaction_count(self.cfg, rc)
        self.assertEqual(self.store.posts[0]["m"], {"7": 8.0})
        bot._smart_on_reaction_count(self.cfg, {**rc, "chat": {"id": -999}, "message_id": 7})   # other chat ignored
        self.assertEqual(self.store.posts[0]["m"], {"7": 8.0})


class Quality(unittest.TestCase):
    def test_multiplier(self):
        self.assertLess(bot.smart_quality_multiplier({"tag_string": "comic solo"}), 0.5)
        self.assertGreater(bot.smart_quality_multiplier({"tag_string": "absurdres", "fav_count": 150}), 1.8)
        self.assertLess(bot.smart_quality_multiplier({"tag_string": "x", "up_score": 10, "down_score": -8}), 0.6)
        self.assertEqual(bot.smart_quality_multiplier({"tag_string": "x"}), 1.0)

    def test_hard_reject_watermark(self):
        cfg = bot.Config()
        cfg.smart_quality = True
        hist = bot.History(Path(tempfile.mkdtemp()) / "h.json")
        base = {"id": 5, "md5": "a" * 32, "rating": "g", "score": 99, "tag_string": "1girl solo", "tag_string_copyright": "",
                "tag_string_character": "", "tag_string_artist": ""}
        cfg.ratings = None
        rej = {}
        self.assertTrue(bot.post_is_acceptable(cfg, hist, set(), dict(base)))
        self.assertFalse(bot.post_is_acceptable(cfg, hist, set(), {**base, "id": 6, "md5": "b" * 32, "tag_string": "1girl watermark"}, rej=rej))
        self.assertEqual(rej, {"low_quality_tag": 1})
        cfg.smart_quality = False
        self.assertTrue(bot.post_is_acceptable(cfg, hist, set(), {**base, "id": 7, "md5": "c" * 32, "tag_string": "1girl solo watermark"}))


class Feedback(unittest.TestCase):
    def post(self, artist, char="c1"):
        return {"id": 1, "tag_string_artist": artist, "tag_string_character": char, "tag_string_copyright": "s1",
                "tag_string": f"{artist} {char} s1 smile"}

    def test_approvals_teach_without_any_reactions(self):
        st = bot.SmartStore(Path(tempfile.mkdtemp()) / "smart.json")
        for _ in range(6):
            st.record_feedback(self.post("liked"), True)
            st.record_feedback(self.post("disliked"), False)
        m = st.model()
        self.assertTrue(m["fb_active"] and not m["r_active"] and m["active"])
        self.assertGreater(st.mult("artist", "liked"), 1.3)
        self.assertLess(st.mult("artist", "disliked"), 0.7)
        self.assertEqual(st.hour_mult(12), 1.0)                      # approvals say nothing about audience timing
        self.assertGreater(st.boost_for_post(self.post("liked")), st.boost_for_post(self.post("disliked")) * 2)
        again = bot.SmartStore(st.path)
        self.assertEqual(len(again.fb), 12)
        text = " ".join(st.summary_lines())
        self.assertIn("Approvals: <b>12</b>", text)
        st.reset()
        self.assertEqual(bot.SmartStore(st.path).fb, [])

    def test_too_few_choices_do_nothing(self):
        st = bot.SmartStore(Path(tempfile.mkdtemp()) / "smart.json")
        for _ in range(5):
            st.record_feedback(self.post("liked"), True)
        self.assertFalse(st.model()["active"])
        self.assertEqual(st.mult("artist", "liked"), 1.0)


class Joins(unittest.TestCase):
    def setUp(self):
        self.cfg = bot.Config()
        self.cfg.chat_id = "-1001"
        for k in ("approved", "declined", "seen", "errors", "last"):
            bot.JOIN_STATS[k] = 0
        self.calls = []
        self.p = mock.patch.object(bot, "tg_call", lambda c, m, f=None, files=None: self.calls.append((m, f)))
        self.t = mock.patch.object(bot.time, "sleep", lambda *_: None)
        self.p.start(); self.t.start()

    def tearDown(self):
        self.p.stop(); self.t.stop()

    def req(self, **kw):
        return {"chat": {"id": -1001}, "from": {"id": 55, "is_bot": False, **kw}}

    def test_off_leaves_pending(self):
        self.cfg.auto_approve_joins = False
        bot._handle_join_request(self.cfg, self.req())
        self.assertEqual(self.calls, [])
        self.assertEqual(bot.JOIN_STATS["seen"], 1)

    def test_on_approves_humans_declines_bots_ignores_other_chats(self):
        self.cfg.auto_approve_joins = True
        bot._handle_join_request(self.cfg, self.req())
        bot._handle_join_request(self.cfg, self.req(is_bot=True))
        bot._handle_join_request(self.cfg, {"chat": {"id": -999}, "from": {"id": 1}})
        self.assertEqual([c[0] for c in self.calls], ["approveChatJoinRequest", "declineChatJoinRequest"])
        self.assertEqual(self.calls[0][1], {"chat_id": "-1001", "user_id": "55"})
        self.assertEqual((bot.JOIN_STATS["approved"], bot.JOIN_STATS["declined"]), (1, 1))

    def test_telegram_error_is_counted_not_raised(self):
        self.cfg.auto_approve_joins = True
        def boom(*a, **k):
            raise bot.TelegramError(400, "USER_ALREADY_PARTICIPANT")
        with mock.patch.object(bot, "tg_call", boom):
            bot._handle_join_request(self.cfg, self.req())
        self.assertEqual(bot.JOIN_STATS["errors"], 1)

    def test_set_joins(self):
        state = bot.State(Path(tempfile.mkdtemp()) / "state.json")
        ok, _ = bot._set_override(self.cfg, state, "joins", "on")
        self.assertTrue(ok and self.cfg.auto_approve_joins)


class SetCommand(unittest.TestCase):
    def test_set_and_config_view(self):
        cfg = bot.Config()
        state = bot.State(Path(tempfile.mkdtemp()) / "state.json")
        for key, val in (("smart_timing", "on"), ("smart_quality", "off"), ("learning", "off")):
            ok, msg = bot._set_override(cfg, state, key, val)
            self.assertTrue(ok, (key, msg))
        self.assertTrue(cfg.smart_timing)
        self.assertFalse(cfg.smart_quality)
        self.assertFalse(cfg.smart_learning)


class Timing(unittest.TestCase):
    def test_skips_weak_hour_at_most_twice(self):
        cfg = bot.Config()
        cfg.smart_timing = cfg.smart_learning = True
        posts = [(feats(hour=h), 10.0 if h == 20 else 1.0) for h in (20, 4) for _ in range(10)]
        store = store_with(posts)
        state = mock.MagicMock()
        counter = {"v": 0}
        state.get.side_effect = lambda k, d=None: counter["v"]
        state.set.side_effect = lambda k, v: counter.__setitem__("v", v)
        with mock.patch.object(bot, "SMART", store), mock.patch.object(bot.time, "localtime", return_value=time.struct_time((2026, 1, 1, 4, 0, 0, 0, 1, 0))):
            self.assertTrue(bot._smart_skip_now(cfg, state))
            self.assertTrue(bot._smart_skip_now(cfg, state))
            self.assertFalse(bot._smart_skip_now(cfg, state))        # never a third in a row
            cfg.smart_timing = False
            self.assertFalse(bot._smart_skip_now(cfg, state))


class Weights(unittest.TestCase):
    def test_order_posts_prefers_loved_artist(self):
        cfg = bot.Config()
        cfg.score_power = 0.0
        cfg.smart_learning = True
        cfg.smart_quality = False
        posts = [(feats(artist="loved"), 10.0) for _ in range(10)] + [(feats(artist="meh"), 1.0) for _ in range(10)]
        store = store_with(posts)
        cands = [{"id": i, "tag_string_artist": "loved" if i % 2 else "meh", "tag_string": "x", "score": 1} for i in range(40)]
        first_loved = 0
        with mock.patch.object(bot, "SMART", store):
            for _ in range(200):
                if bot.order_posts(cfg, cands)[0]["tag_string_artist"] == "loved":
                    first_loved += 1
        self.assertGreater(first_loved, 130)                       # clearly above the 100/200 coin flip


if __name__ == "__main__":
    unittest.main()
