"""Tests for rorfetch.

The main program is an executable file without a .py extension, so it is
loaded with SourceFileLoader instead of a normal import. Run the suite
with:

    make test
"""

import json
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

    def test_rarities_are_known(self):
        for item in self.items:
            self.assertIn(item["rarity"], rorfetch.RARITY_ORDER)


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


class TestFastfetchConfig(unittest.TestCase):
    def test_no_art_gives_no_logo(self):
        config = default_config()
        result = rorfetch.build_fastfetch_config(sample_item(), config, None, None)

        self.assertEqual(result["logo"]["type"], "none")
        self.assertIn("modules", result)

    def test_art_gives_file_logo(self):
        config = default_config()
        art = Path("/tmp/example.ans")
        result = rorfetch.build_fastfetch_config(sample_item(), config, art, None)

        self.assertEqual(result["logo"]["type"], "file-raw")
        self.assertEqual(result["logo"]["source"], str(art))

    def test_written_config_is_valid_json(self):
        config = default_config()
        generated = rorfetch.build_fastfetch_config(sample_item(), config, None, None)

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
