import importlib.util
import unittest
from pathlib import Path

_root = Path(__file__).resolve().parent.parent
_script = next(p for p in ("danbooru_tg_bot.py", "universal_danbooru_bot.py") if (_root / p).exists())
_spec = importlib.util.spec_from_file_location("botmod", _root / _script)
bot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bot)


def P(tags, w=1000, h=1500, rating="g"):
    return {"tag_string": tags, "image_width": w, "image_height": h, "rating": rating}


class VariantFilter(unittest.TestCase):
    seed = P("1girl smile dress flower")

    def test_duplicate_tag_rejected(self):
        self.assertFalse(bot._variant_is_real(self.seed, [], P("1girl duplicate", rating="s")))

    def test_crop_shape_rejected(self):
        self.assertFalse(bot._variant_is_real(self.seed, [], P("1girl nude sky beach", 1500, 600, "q")))

    def test_near_identical_rejected(self):
        self.assertFalse(bot._variant_is_real(self.seed, [], P("1girl smile dress flower sky")))

    def test_real_variant_kept(self):
        self.assertTrue(bot._variant_is_real(self.seed, [], P("1girl nude sky beach", rating="q")))
        self.assertTrue(bot._variant_is_real(self.seed, [], P("1girl hat coat snow ribbon")))


class SameFile(unittest.TestCase):
    def test_identical_bytes(self):
        import tempfile
        d = Path(tempfile.mkdtemp())
        (d / "a.jpg").write_bytes(b"abc" * 100)
        (d / "b.jpg").write_bytes(b"abc" * 100)
        (d / "c.jpg").write_bytes(b"abd" * 100)
        self.assertTrue(bot._same_file(d / "a.jpg", d / "b.jpg"))
        self.assertFalse(bot._same_file(d / "a.jpg", d / "c.jpg"))

    def test_chopped_tags_constant(self):
        self.assertIn("cropped", bot._CHOPPED_TAGS)


if __name__ == "__main__":
    unittest.main()
