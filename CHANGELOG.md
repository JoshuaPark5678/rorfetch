# Changelog

All notable changes to rorfetch are recorded here.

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
