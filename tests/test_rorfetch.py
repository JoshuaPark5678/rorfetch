"""Tests for rorfetch.

The main program is an executable file without a .py extension, so it is
loaded with SourceFileLoader instead of a normal import. Run the suite
with:

    make test
"""

import json
import random
import shutil
import tempfile
import unittest
import urllib.error
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = ROOT / "rorfetch"


def load_program():
    """Load the rorfetch script as a module."""
    loader = SourceFileLoader("rorfetch_program", str(PROGRAM))
    spec = spec_from_loader("rorfetch_program", loader)
    module = module_from_spec(spec)
    loader.exec_module(module)
    return module


rorfetch = load_program()


def sample_item():
    """Return a small item dictionary shaped like a dataset entry."""
    return {
        "name": "Test Item",
        "slug": "test-item",
        "rarity": "Legendary",
        "color": "Red",
        "description": "Does a thing. (+1 per stack)",
        "stack_type": "Linear",
        "cooldown": "None",
        "image_url": "https://example.com/test.webp",
        "image_large_url": "https://example.com/test.png",
    }


def default_config():
    """Return a copy of the built-in defaults."""
    return json.loads(json.dumps(rorfetch.DEFAULTS))


def sprite_height(card):
    """Return the height of the white sprite drawn on a card."""
    from PIL import Image

    image = Image.open(card).convert("RGBA")
    pixels = image.load()
    top = image.height
    bottom = -1

    for y in range(image.height):
        for x in range(image.width):
            red, green, blue, alpha = pixels[x, y]

            if alpha > 20 and red > 240 and green > 240 and blue > 240:
                top = min(top, y)
                bottom = max(bottom, y)

    return bottom - top + 1


class TestDataset(unittest.TestCase):
    def setUp(self):
        self.items = rorfetch.load_items(ROOT / "data" / "items.json")

    def test_dataset_is_not_empty(self):
        self.assertGreater(len(self.items), 100)

    def test_every_item_has_required_fields(self):
        for item in self.items:
            self.assertTrue(item["name"])
            self.assertTrue(item["slug"])
            self.assertTrue(item["rarity"])
            self.assertTrue(item["image_url"].startswith("https://"))

    def test_slugs_are_unique(self):
        slugs = set()

        for item in self.items:
            self.assertNotIn(item["slug"], slugs)
            slugs.add(item["slug"])

    def test_every_item_has_an_icon_url(self):
        for item in self.items:
            self.assertTrue(item["image_icon_url"].startswith("https://"))
            self.assertIn(item["image_source"], ("wiki", "api"))

    def test_rarities_are_known(self):
        for item in self.items:
            self.assertIn(item["rarity"], rorfetch.RARITY_ORDER)

    def test_rarity_order_matches_the_dataset(self):
        # Advertising a rarity that has no items makes --rarity useless,
        # so the two lists must stay in sync.
        present = []

        for item in self.items:
            rarity = item["rarity"]

            if rarity not in present:
                present.append(rarity)

        self.assertEqual(set(present), set(rorfetch.RARITY_ORDER))


class TestSelection(unittest.TestCase):
    def setUp(self):
        self.items = [
            {"name": "Bundle of Fireworks", "slug": "bundle", "rarity": "Common", "image_url": "x"},
            {"name": "Fireworks Rocket", "slug": "rocket", "rarity": "Common", "image_url": "x"},
            {"name": "Aegis", "slug": "aegis", "rarity": "Legendary", "image_url": "x"},
        ]

    def test_exact_match_wins(self):
        result = rorfetch.filter_items(self.items, "Aegis", [])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Aegis")

    def test_partial_match_finds_one(self):
        result = rorfetch.filter_items(self.items, "aeg", [])
        self.assertEqual(result[0]["name"], "Aegis")

    def test_ambiguous_partial_match_fails(self):
        with self.assertRaises(rorfetch.Fail):
            rorfetch.filter_items(self.items, "fireworks", [])

    def test_unknown_name_fails(self):
        with self.assertRaises(rorfetch.Fail):
            rorfetch.filter_items(self.items, "nothing like this", [])

    def test_rarity_filter(self):
        result = rorfetch.filter_items(self.items, None, ["Legendary"])
        self.assertEqual(len(result), 1)

    def test_normalise_rarities_is_case_insensitive(self):
        result = rorfetch.normalise_rarities(["legendary,common"])
        self.assertEqual(result, ["Legendary", "Common"])

    def test_unknown_rarity_fails(self):
        with self.assertRaises(rorfetch.Fail):
            rorfetch.normalise_rarities(["mythic"])

    def test_multiword_rarity_is_matched_when_quoted(self):
        result = rorfetch.normalise_rarities(["Elite Equipment"])
        self.assertEqual(result, ["Equipment"])

    def test_lunar_equipment_alias_uses_lunar_items(self):
        result = rorfetch.normalise_rarities(["Lunar Equipment"])
        self.assertEqual(result, ["Lunar"])

    def test_chest_mode_never_picks_non_chest_rarities(self):
        items = [
            {"name": "Common One", "slug": "c1", "rarity": "Common", "image_url": "x"},
            {"name": "Common Two", "slug": "c2", "rarity": "Common", "image_url": "x"},
            {"name": "Boss One", "slug": "b1", "rarity": "Boss", "image_url": "x"},
        ]
        rng = random.Random(7)

        for _ in range(100):
            picked = rorfetch.pick_item(
                rng, items, "chest", rorfetch.DEFAULTS["selection"]["weights"], "small"
            )
            self.assertEqual(picked["rarity"], "Common")

    def test_chest_mode_rejects_rarities_that_are_not_in_chests(self):
        items = [
            {"name": "Boss One", "slug": "b1", "rarity": "Boss", "image_url": "x"},
        ]

        with self.assertRaises(rorfetch.Fail):
            rorfetch.pick_item(
                random.Random(1),
                items,
                "chest",
                rorfetch.DEFAULTS["selection"]["weights"],
                "small",
            )

    def test_rarity_weights_do_not_depend_on_item_counts(self):
        # Four commons and one legendary, with equal rarity weights. The
        # legendary must still be picked about half the time.
        items = [
            {"name": "C1", "slug": "c1", "rarity": "Common", "image_url": "x"},
            {"name": "C2", "slug": "c2", "rarity": "Common", "image_url": "x"},
            {"name": "C3", "slug": "c3", "rarity": "Common", "image_url": "x"},
            {"name": "C4", "slug": "c4", "rarity": "Common", "image_url": "x"},
            {"name": "L1", "slug": "l1", "rarity": "Legendary", "image_url": "x"},
        ]
        weights = {"Common": 1, "Legendary": 1}
        rng = random.Random(11)
        legendary = 0

        for _ in range(400):
            picked = rorfetch.pick_item(rng, items, "weighted", weights, "small")

            if picked["rarity"] == "Legendary":
                legendary = legendary + 1

        self.assertGreater(legendary, 120)
        self.assertLess(legendary, 280)


class TestConfig(unittest.TestCase):
    def test_deep_merge_keeps_unset_keys(self):
        merged = rorfetch.deep_merge({"a": 1, "b": {"c": 2, "d": 3}}, {"b": {"c": 9}})
        self.assertEqual(merged["a"], 1)
        self.assertEqual(merged["b"]["c"], 9)
        self.assertEqual(merged["b"]["d"], 3)

    def test_invalid_colour_is_rejected(self):
        with self.assertRaises(rorfetch.Fail):
            rorfetch.hex_to_rgb("not-a-colour")

    def test_rarity_override(self):
        config = default_config()
        config["theme"]["rarity_colors"]["Common"] = "#123456"
        self.assertEqual(rorfetch.rarity_color({"rarity": "Common"}, config), "#123456")

    def test_unknown_rarity_uses_api_colour(self):
        item = {"rarity": "Mystery", "color": "Green"}
        self.assertEqual(rorfetch.rarity_color(item, default_config()), "#3DD68C")

    def test_legacy_weighted_config_still_works(self):
        temporary = Path(tempfile.mkdtemp())
        try:
            path = temporary / "config.json"
            path.write_text('{"selection": {"weighted": true}}', encoding="utf-8")
            config = rorfetch.load_config(path)
            self.assertEqual(config["selection"]["mode"], "weighted")
        finally:
            shutil.rmtree(temporary)

    def test_old_art_mode_names_are_translated(self):
        config = default_config()
        config["art"]["mode"] = "always"
        rorfetch.validate_config(config)
        self.assertEqual(config["art"]["mode"], "chafa")

        config["art"]["mode"] = "never"
        rorfetch.validate_config(config)
        self.assertEqual(config["art"]["mode"], "none")


class TestFormatting(unittest.TestCase):
    def test_braces_are_escaped(self):
        self.assertEqual(rorfetch.escape_format_text("{user}"), "{{user}")

    def test_colour_uses_fastfetch_syntax(self):
        text = rorfetch.colorize("#FF0000", "hello")
        self.assertEqual(text, "{##FF0000}hello{#}")

    def test_wrap_uses_configured_width(self):
        config = default_config()
        config["layout"]["max_width"] = 30
        item = sample_item()
        item["description"] = "one two three four five six seven eight nine ten"

        lines = rorfetch.wrap_description(item, config, terminal_width=200, logo_columns=25)

        for line in lines:
            self.assertLessEqual(len(line), 30)

    def test_no_image_gives_more_room(self):
        config = default_config()
        config["layout"]["max_width"] = 0
        item = sample_item()
        item["description"] = "a b c"

        with_logo = rorfetch.wrap_description(item, config, 100, 25)
        without_logo = rorfetch.wrap_description(item, config, 100, 0)

        self.assertEqual(len(with_logo), 1)
        self.assertEqual(len(without_logo), 1)

    def test_module_list_starts_with_item_name(self):
        config = default_config()
        item = sample_item()
        modules = rorfetch.build_module_list(item, config, 120, 25)

        first = modules[0]
        self.assertEqual(first["type"], "custom")
        self.assertIn("Test Item", first["format"])

    def test_meaningful_value(self):
        self.assertFalse(rorfetch.meaningful_value("None"))
        self.assertFalse(rorfetch.meaningful_value(""))
        self.assertTrue(rorfetch.meaningful_value("Linear"))


class TestImageRenderer(unittest.TestCase):
    def test_forced_renderers(self):
        config = default_config()

        config["art"]["mode"] = "none"
        self.assertEqual(rorfetch.choose_image_renderer(config), "none")

        config["art"]["mode"] = "chafa"
        self.assertEqual(rorfetch.choose_image_renderer(config), "chafa")

        config["art"]["mode"] = "kitty"
        self.assertEqual(rorfetch.choose_image_renderer(config), "kitty")


class TestCardScaling(unittest.TestCase):
    def test_different_canvas_sizes_draw_at_the_same_size(self):
        # Wiki icons arrive as 128 and 256 px canvases. Both must draw the
        # sprite at the same size on the card, otherwise the 128 px items
        # look shrunken next to the 256 px ones.
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow is not installed")

        temporary = Path(tempfile.mkdtemp())
        original_cache = rorfetch.CACHE_DIR
        rorfetch.CACHE_DIR = temporary

        try:
            heights = []

            for size in (128, 256):
                icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                draw = ImageDraw.Draw(icon)
                left = size * 3 // 8
                draw.rectangle(
                    (left, 0, size - left, size),
                    fill=(255, 255, 255, 255),
                )
                icon_path = temporary / f"icon-{size}.png"
                icon.save(icon_path)

                card = rorfetch.compose_card(
                    icon_path, sample_item(), default_config(), True
                )
                heights.append(sprite_height(card))

            self.assertGreater(heights[0], 0)
            self.assertAlmostEqual(heights[0], heights[1], delta=2)
        finally:
            rorfetch.CACHE_DIR = original_cache
            shutil.rmtree(temporary)


class TestIconUrls(unittest.TestCase):
    def test_prefers_the_wiki_icon(self):
        item = {
            "image_url": "https://example.com/api.webp",
            "image_large_url": "https://example.com/api.png",
            "image_icon_url": "https://example.com/wiki.png",
        }
        self.assertEqual(rorfetch.icon_url(item), "https://example.com/wiki.png")

    def test_falls_back_to_the_api_image(self):
        item = {
            "image_url": "https://example.com/api.webp",
            "image_large_url": "https://example.com/api.png",
        }
        self.assertEqual(rorfetch.icon_url(item), "https://example.com/api.png")

        old_item = {"image_url": "https://example.com/api.webp"}
        self.assertEqual(rorfetch.icon_url(old_item), "https://example.com/api.webp")


class TestFastfetchConfig(unittest.TestCase):
    def test_no_art_gives_no_logo(self):
        config = default_config()
        result = rorfetch.build_fastfetch_config(sample_item(), config, "none", None, None)

        self.assertEqual(result["logo"]["type"], "none")
        self.assertIn("modules", result)

    def test_art_gives_file_logo(self):
        config = default_config()
        art = Path("/tmp/example.ans")
        result = rorfetch.build_fastfetch_config(sample_item(), config, "chafa", art, None)

        self.assertEqual(result["logo"]["type"], "file-raw")
        self.assertEqual(result["logo"]["source"], str(art))

    def test_kitty_renderer_uses_a_native_image(self):
        config = default_config()
        card = Path("/tmp/example.png")
        result = rorfetch.build_fastfetch_config(sample_item(), config, "kitty", None, card)

        self.assertEqual(result["logo"]["type"], "kitty-direct")
        self.assertEqual(result["logo"]["source"], str(card))
        self.assertEqual(result["logo"]["width"], config["logo"]["width"])
        self.assertEqual(result["logo"]["height"], config["logo"]["height"])

    def test_kitty_without_a_card_gives_no_logo(self):
        config = default_config()
        result = rorfetch.build_fastfetch_config(sample_item(), config, "kitty", None, None)

        self.assertEqual(result["logo"]["type"], "none")

    def test_written_config_is_valid_json(self):
        config = default_config()
        generated = rorfetch.build_fastfetch_config(
            sample_item(), config, "none", None, None
        )

        temporary = Path(tempfile.mkdtemp())
        try:
            path = temporary / "config.json"
            path.write_text(json.dumps(generated), encoding="utf-8")
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["logo"]["type"], "none")
        finally:
            shutil.rmtree(temporary)


class TestNetworkHelpers(unittest.TestCase):
    def test_http_get_reports_errors(self):
        with self.assertRaises(OSError):
            rorfetch.http_get("https://127.0.0.1:9/definitely-not-listening")


if __name__ == "__main__":
    unittest.main()
