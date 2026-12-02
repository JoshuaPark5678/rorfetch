# Changelog

All notable changes to rorfetch are recorded here.

## 1.2.1 - 2026-12-02

- Item sprites now draw at a consistent size: the clear border is trimmed
  and the sprite is scaled to the same longest edge, so 128 px and 256 px
  wiki icons no longer look different sizes
- Sprites are centred on their visible pixels rather than the canvas
- Cached cards carry a layout version, so the new scaling replaces old
  cards automatically

## 1.2.0 - 2026-12-02

- Item icons now come from the community wiki at 128 or 256 px instead of
  the API's 33 px thumbnails, with the API image as a fallback
- Icon cache names include a hash of the image URL, so a dataset update
  downloads the new image instead of reusing the old one
- Cards inherit the icon hash, so they are rebuilt when the source image
  changes
- Added a mapping for the ten items whose API names differ from the wiki
  file names

## 1.1.0 - 2026-12-02

- Native item images in Kitty, WezTerm and Ghostty, at full resolution
- `--image` and `art.mode` choose between `auto`, `kitty`, `chafa` and
  `none`
- `--chest` selects items using real small chest odds, `--chest large`
  uses large chest odds
- `selection.mode` replaces the old `selection.weighted` flag, which is
  still read for compatibility
- Rarity weights are now applied per rarity instead of per item, so a
  large rarity does not become more likely than its weight
- Removed "Lunar Equipment" and "Elite Equipment" from the rarity list,
  since the API files those items under Lunar and Equipment. Both names
  still work as aliases.
- Clearer errors for unknown rarities, including a hint about quoting
  names that contain spaces
- `--doctor` reports the selected image renderer

## 1.0.0 - 2026-12-02

First release.

- Random Risk of Rain 2 item next to fastfetch output
- Item name, rarity, description, stacking type and cooldown
- Rarity coloured card behind the icon (Pillow, optional)
- ANSI art rendering through chafa, with a native Kitty image fallback
- Icon and art caching under `~/.cache/rorfetch`
- Item selection by name, rarity and seed
- Optional rarity weighting that follows in-game drop chance
- `--list`, `--rarities`, `--json`, `--prefetch`, `--offline`,
  `--refresh`, `--clear-cache`, `--print-config`, `--doctor`
- Dataset builder that reads the community Risk of Rain 2 API
- Configuration file with defaults, merged over built-in values
- Unit tests for selection, formatting, config and output generation
