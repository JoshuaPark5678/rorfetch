# rorfetch

`rorfetch` is fastfetch with a Risk of Rain 2 item as the logo. It picks
an item, draws its icon next to your system information, and prints the
item's rarity and effect underneath the name.

```
  ┌────────────────┐    Armor-Piercing Rounds
  │                │    Common item
  │   item sprite  │    Deal an addition 20% damage (+20% per stack) to bosses
  │                │    Stacking  Linear
  └────────────────┘
                        jesh@sleeper
                        OS  Arch Linux x86_64
                        Host  83KT (IdeaPad 5 2-in-1 14AKP10)
                        Kernel  Linux 7.3.6-arch1-2
                        CPU  AMD Ryzen AI 7 350 (16) @ 2.00 GHz
                        Memory  8.19 GiB / 14.29 GiB (57%)
                        ...
```

The item is different on every run unless you ask for a specific one.
Icons are downloaded once from the community Risk of Rain 2 API and then
cached, so a normal run makes no network requests.

## Features

- Random item on every run, with optional rarity weighting
- Item name, rarity, effect text, stacking type and cooldown
- Rarity coloured card behind the icon
- Works without a graphics protocol: the icon is rendered as ANSI art by
  chafa, so it also works in Alacritty, tmux and over SSH
- Native Kitty image support when chafa is not installed
- Icons and rendered art cached under `~/.cache/rorfetch`
- Offline mode, prefetch mode and a `--doctor` check
- Text-only mode that still shows the item information
- All flags of fastfetch can be passed through

## Requirements

| Program | Needed for | Install (Arch) |
| --- | --- | --- |
| fastfetch | the system information | `pacman -S fastfetch` |
| Python 3.9 or newer | running rorfetch | `pacman -S python` |
| chafa | turning the icon into terminal art | `pacman -S chafa` |
| Pillow | drawing the rarity card | `pacman -S python-pillow` |

Pillow is optional. Without it the icon is used directly, without the
rounded card. Without chafa, rorfetch tries the terminal's native image
protocol and otherwise prints the item block without a picture.

A truecolour terminal is recommended. Any modern terminal emulator works.

## Install

```sh
cd ~/dev/rorfetch
make install
```

That creates a symlink at `~/.local/bin/rorfetch`. Make sure that folder
is on your `PATH`, then run:

```sh
rorfetch
```

To install by hand:

```sh
ln -sf ~/dev/rorfetch/rorfetch ~/.local/bin/rorfetch
chmod +x ~/dev/rorfetch/rorfetch
```

To remove it:

```sh
make uninstall
```

## Usage

```
rorfetch                          pick a random item
rorfetch --rarity legendary       pick a random legendary
rorfetch --rarity common,uncommon pick from two rarities
rorfetch --item aegis             show a specific item
rorfetch --item fire              unique partial name match
rorfetch --seed 42                reproducible pick
rorfetch --weighted               weight the pick by rarity
rorfetch --list                   list every item, grouped by rarity
rorfetch --rarities               show item counts per rarity
rorfetch --json                   print the chosen item and exit
rorfetch --no-image               no picture, just the item text
rorfetch --prefetch               download every icon now
rorfetch --offline                never touch the network
rorfetch --refresh                ignore the cache for this run
rorfetch --clear-cache            delete all cached files
rorfetch --doctor                 check the environment
rorfetch --print-config           print the generated fastfetch config
rorfetch --init                   write a default config file
rorfetch --init --force           overwrite an existing config file
```

### Full option list

| Option | Meaning |
| --- | --- |
| `--item NAME` | Exact name, or a unique part of a name, selects one item |
| `--rarity NAME` | Restrict the pool, repeatable or comma separated |
| `--seed N` | Seed the random generator, useful for screenshots |
| `--weighted` | Pick using `selection.weights` instead of uniformly |
| `--uniform` | Override a `weighted: true` config for one run |
| `--width N` | Logo width in terminal cells, overrides the config |
| `--height N` | Logo height in terminal cells, overrides the config |
| `--no-image` | Text only, no icon |
| `--json` | Print the selected item as JSON and exit |
| `--list` | List items, honouring `--item` and `--rarity` |
| `--rarities` | Print how many items each rarity has |
| `--print-config` | Print the fastfetch config instead of running it |
| `--prefetch` | Download every matching icon |
| `--refresh` | Ignore cached icons and art for this run |
| `--offline` | Fail softly instead of using the network |
| `--clear-cache` | Remove `~/.cache/rorfetch` |
| `--data PATH` | Use a different `items.json` |
| `--config PATH` | Use a different config file |
| `--init` | Write the built-in defaults to the config path |
| `--force` | Allow `--init` to overwrite an existing file |
| `--doctor` | Report missing programs, data and network access |

Anything rorfetch does not recognise is passed to fastfetch, so this
works:

```sh
rorfetch -- --logo-width 30 --structure title:os:cpu
```

### Run it when a terminal opens

Add one line to your shell config:

```sh
# ~/.zshrc or ~/.bashrc
rorfetch
```

The first run downloads one icon (about 2 KB). Every later run is local
and takes a few milliseconds plus fastfetch itself.

## Configuration

The config file is optional. Without it, the built-in defaults are used.

```sh
rorfetch --init          # writes ~/.config/rorfetch/config.json
```

The file is merged over the defaults, so you can keep only the keys you
want to change.

```json
{
  "logo": {
    "width": 22,
    "height": 11,
    "padding_right": 3,
    "card": true,
    "card_size": 320,
    "card_background": "#141414"
  },
  "selection": {
    "weighted": false,
    "weights": {
      "Common": 100,
      "Uncommon": 30,
      "Legendary": 4
    }
  },
  "layout": {
    "separator": "  ",
    "max_width": 72,
    "system_modules": ["title", "os", "kernel", "cpu", "gpu", "memory"]
  },
  "fastfetch": {
    "command": "fastfetch",
    "extra_args": []
  },
  "art": {
    "mode": "auto",
    "chafa_args": ["--symbols", "block+border", "--fill", "block"]
  },
  "theme": {
    "rarity_colors": {
      "Common": "#E8E8E8",
      "Legendary": "#FF5C5C"
    }
  }
}
```

### Logo

`width` and `height` are in terminal cells. A 22 by 11 logo is a good
size next to about twenty lines of system information. The logo always
fills the given cells, so change both numbers to keep the aspect ratio.

Set `card` to `false` to use the raw icon, or set `card_background` to a
colour that matches your terminal theme. `card_size` is the pixel size of
the generated PNG; 320 is sharp enough for the default logo size and
keeps the cache small.

### Selection

`weighted` uses the numbers in `weights` as relative probabilities. The
defaults roughly follow how often each rarity shows up in a run, so
legendaries are rare and commons are common. Missing rarities get a
weight of 1. Unknown weights are ignored.

### Layout

`system_modules` is a list of fastfetch modules. Any fastfetch module
name works, and the order is preserved. `max_width` caps the width of the
item description; set it to `0` to use all remaining space.

### Art

`mode` controls the picture:

- `auto` uses chafa when it is installed, then a native terminal image,
  then no picture
- `always` skips the native fallback (chafa or nothing)
- `never` is the same as `--no-image`

`chafa_args` are appended to the chafa command. Change the symbols if
your font does not render block characters well, for example to
`["--symbols", "ascii"]`.

### Theme

`theme.rarity_colors` overrides any rarity colour. Colours use `#RRGGBB`.
This is the place to adjust Commons for a light terminal background,
where the default near-white is hard to read.

## How it works

### 1. Item data

`data/items.json` is a generated snapshot of the item list. Each entry
looks like this:

```json
{
  "name": "Armor-Piercing Rounds",
  "slug": "armor-piercing-rounds",
  "rarity": "Common",
  "color": "White",
  "description": "Deal an addition 20% damage (+20% per stack) to bosses",
  "stack_type": "Linear",
  "cooldown": "none",
  "image_url": "https://.../Armor-Piercing_Rounds.webp",
  "image_large_url": "https://.../f_png,w_256/.../Armor-Piercing_Rounds.webp",
  "wiki_url": "https://riskofrain2.wiki.gg/wiki/Armor-Piercing_Rounds"
}
```

The file is built from the community API at
`riskofrain2api.herokuapp.com`. The API serves seven lists, one per
rarity. `tools/build_dataset.py` downloads all seven, normalises the
records, removes duplicates, and writes them in one sorted file.

While running, rorfetch only reads the local file. The API is used once
per icon, and never again after the icon is cached.

### 2. Icon and card

The API stores the icon as a small WebP thumbnail. The dataset builder
rewrites each image URL into a Cloudinary transform that returns a
256 by 256 PNG instead, which is a better size for the terminal.

If Pillow is installed, the icon is drawn on a rounded square: a dark
plate, a rarity coloured border, and a thin inner line. The result is
cached as a PNG. Without Pillow the raw icon is used.

### 3. Terminal art

chafa turns the PNG into ANSI block art at exactly the configured cell
size. This is why rorfetch works everywhere: the output is plain text
with colour codes, not an image protocol. The art file is cached per
item, size and rarity colour.

### 4. fastfetch

rorfetch writes a small config to `~/.cache/rorfetch/fastfetch.json`
containing:

- a `file-raw` logo pointing at the art file
- three custom modules for the item name, rarity and description
- optional `Stacking` and `Cooldown` rows
- a separator and the system modules from the config

fastfetch then prints that config. `--print-config` shows the file
without running fastfetch, which is the quickest way to debug a layout
problem.

### Cache layout

```
~/.cache/rorfetch/
  icons/    downloaded item icons, one PNG per item
  cards/    composed rarity cards
  art/      chafa output, one file per item and size
  fastfetch.json
```

Delete the folder with `rorfetch --clear-cache`. Cached files are never
committed to the repository.

## Updating the item data

The API still receives new items, so the snapshot can be refreshed:

```sh
cd ~/dev/rorfetch
python3 tools/build_dataset.py
```

The builder prints how many records came from each endpoint and writes
`data/items.json`. Nothing else needs to change. If the API ever moves,
only `API_ROOT` in `tools/build_dataset.py` needs a new address.

## Troubleshooting

### No picture appears

Run `rorfetch --doctor`. If chafa and Pillow are missing, the tool still
works but prints no image. Install both for the full effect.

### The picture is blurry

The API's source images are small thumbnails. `card_size` above 320 will
not add detail. Lowering `logo.width` and `logo.height` makes each
terminal cell cover fewer pixels, which usually looks sharper.

### Colours are hard to read

Commons use a near-white colour which disappears on a light background.
Override it in `theme.rarity_colors`, for example:

```json
"theme": { "rarity_colors": { "Common": "#333333" } }
```

### A run is slow the first time

The first run for an item downloads its icon and renders the art. Use
`rorfetch --prefetch` once to do that for every item.

### It fails without a network

Icons that are already cached still work. Use `--offline` to skip the
download attempt entirely. Uncached items fall back to text only.

### The layout breaks in a narrow window

Lower `logo.width` and `logo.height`, or set `layout.max_width` to a
smaller number so descriptions wrap sooner.

## Development

```
rorfetch                  the program itself
data/items.json           generated item snapshot
tools/build_dataset.py    rebuilds data/items.json from the API
tests/test_rorfetch.py    unit tests
config.example.json       a full config with the default values
```

Run the tests:

```sh
make test
```

The tests do not need a network connection, except for the one test that
checks error handling on a closed port.

## Credits and licence

- Item data and icons come from the community API at
  `riskofrain2api.herokuapp.com`, which hosts the images on Cloudinary.
- Item names, descriptions and artwork belong to Hopoo Games and
  Gearbox Publishing. This is an unofficial fan project and is not
  affiliated with either company.
- The name "RorFetch" was used earlier for a personal fastfetch config
  shared on r/fastfetch. This project is an independent tool.
- `rorfetch` source code is released under the MIT licence. See
  `LICENSE`.

Icons are cached locally and are never redistributed with this
repository.
