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
Item data comes from the community Risk of Rain 2 API, and the icons come
from the community wiki at 128 or 256 px, which is much sharper than the
API's 33 px thumbnails. Each icon is downloaded once and then cached, so a
normal run makes no network requests.

## Features

- Random item on every run, picked uniformly, by rarity weight, or with
  real chest odds
- Item name, rarity, effect text, stacking type and cooldown
- Rarity coloured card behind the icon
- Icons at the game's native 128 or 256 px, not the API's 33 px thumbnails
- Every sprite scaled to the same size, so tall and narrow items do not
  look smaller than square ones
- Native, full resolution image in Kitty, WezTerm and Ghostty
- ANSI art fallback rendered by chafa, so it also works in Alacritty,
  tmux and over SSH
- Icons, cards and rendered art cached under `~/.cache/rorfetch`
- Offline mode, prefetch mode and a `--doctor` check
- Text-only mode that still shows the item information
- All flags of fastfetch can be passed through

## Requirements

| Program | Needed for | Install (Arch) |
| --- | --- | --- |
| fastfetch | the system information | `pacman -S fastfetch` |
| Python 3.9 or newer | running rorfetch | `pacman -S python` |
| chafa | ANSI art fallback | `pacman -S chafa` |
| Pillow | drawing the rarity card | `pacman -S python-pillow` |

Both chafa and Pillow are optional. A terminal with Kitty graphics support
gets the sharp card image directly. Without one, chafa turns the card into
ANSI art. Without Pillow the raw icon is used, without the rounded card,
and without either the item block is printed without a picture.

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
rorfetch --chest                  use real small chest odds
rorfetch --chest large            use real large chest odds
rorfetch --list                   list every item, grouped by rarity
rorfetch --rarities               show item counts per rarity
rorfetch --json                   print the chosen item and exit
rorfetch --image kitty            force native images
rorfetch --image chafa            force ANSI art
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
| `--uniform` | Override the configured selection mode for one run |
| `--chest [SIZE]` | Use real chest odds, `small` by default or `large` |
| `--width N` | Logo width in terminal cells, overrides the config |
| `--height N` | Logo height in terminal cells, overrides the config |
| `--image MODE` | Picture style: `auto`, `kitty`, `chafa` or `none` |
| `--no-image` | Shortcut for `--image none` |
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

The first run downloads one icon (about 50 KB). Every later run is local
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
    "mode": "uniform",
    "weights": {
      "Common": 100,
      "Uncommon": 30,
      "Legendary": 4
    },
    "chest": "small"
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

`mode` decides how the item is chosen:

- `uniform` gives every item the same chance. This is the default.
- `weighted` uses the numbers in `weights` as relative probabilities for
  each rarity. The defaults follow how often each rarity shows up in a
  run, so legendaries are rare and commons are common. Rarities that are
  missing from `weights` cannot be picked. Unknown keys are ignored.
- `chest` copies the rarity chances of a real chest. The numbers come from
  the [Risk of Rain 2 wiki](https://riskofrain2.wiki.gg/wiki/Chests) and
  are rolled per rarity, then an item is picked from that rarity:

  | Chest | Common | Uncommon | Legendary |
  | --- | --- | --- | --- |
  | small | 79.2% | 19.8% | 0.99% |
  | large | 0% | 80% | 20% |

  `selection.chest` is `small` or `large`. Only rarities in the table are
  eligible, so Boss, Lunar, Void and Equipment items never appear in chest
  mode. Use `--uniform` or `--weighted` if you want them.

The `--chest`, `--weighted` and `--uniform` flags override the mode for a
single run. The individual chances are not affected by how many items a
rarity happens to contain.

`--rarity` uses the names above. Lunar and elite equipment are not
separate lists in the API: lunar equipment is filed under `Lunar` and
elite equipment under `Equipment`, so `--rarity 'Lunar Equipment'` picks
from all lunar items and `--rarity 'Elite Equipment'` from all equipment.

### Layout

`system_modules` is a list of fastfetch modules. Any fastfetch module
name works, and the order is preserved. `max_width` caps the width of the
item description; set it to `0` to use all remaining space.

### Art

`mode` controls the picture:

- `auto` uses a native terminal image when the terminal supports Kitty
  graphics, then ANSI art from chafa, then no picture. Pipes, SSH and tmux
  skip the native image, because a remote terminal cannot read the local
  file.
- `kitty` forces the native image. Use this when detection gets it wrong,
  for example inside a terminal multiplexer with Kitty passthrough
  enabled.
- `chafa` forces ANSI art, even when the terminal could show a native
  image.
- `none` is the same as `--no-image`.

Native images keep the full card resolution, which looks sharper than
block art. ANSI art is ordinary coloured text, so it survives pipes,
`tmux` and SSH.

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
  "image_icon_url": "https://riskofrain2.wiki.gg/images/Armor-Piercing_Rounds.png",
  "image_source": "wiki",
  "wiki_url": "https://riskofrain2.wiki.gg/wiki/Armor-Piercing_Rounds"
}
```

The file is built from the community API at
`riskofrain2api.herokuapp.com`. The API serves seven lists, one per
rarity. `tools/build_dataset.py` downloads all seven, normalises the
records, removes duplicates, and writes them in one sorted file.

While running, rorfetch only reads the local file. The network is used
once per icon, and never again after the icon is cached.

### 2. Icon and card

The API only stores the icon as a 33 by 33 WebP thumbnail, which looks
soft when enlarged for the terminal. The dataset builder therefore asks
the community wiki for the same icon, which it hosts at 128 or 256 px,
and stores that URL in `image_icon_url`. If the wiki does not have an
icon, the builder keeps the API image, enlarged to 256 px.

Icons are cached under a name that includes a short hash of their URL, so
updating the dataset downloads the larger image instead of reusing the
old thumbnail.

If Pillow is installed, the icon is drawn on a rounded square: a dark
plate, a rarity coloured border, and a thin inner line. The result is
cached as a PNG. Without Pillow the raw icon is used.

### 3. Picture

The card is shown in one of two ways:

- Native image: fastfetch's `kitty-direct` logo tells the terminal to
  read the cached PNG itself. The image keeps its full resolution and
  costs no extra rendering step.
- ANSI art: chafa turns the PNG into coloured block characters at the
  configured cell size. The art file is cached per item, size and rarity
  colour.

Native images are preferred in `auto` mode when the terminal can show
them. chafa is the fallback for everything else.

### 4. fastfetch

rorfetch writes a small config to `~/.cache/rorfetch/fastfetch.json`
containing:

- a `kitty-direct` or `file-raw` logo pointing at the card or the art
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

Run `rorfetch --doctor`. The `image` row says which renderer was chosen.
In `auto` mode, rorfetch prints no picture only when the terminal cannot
show native images and chafa is not installed.

### The picture is blocky instead of sharp

The terminal did not report Kitty graphics support, so rorfetch fell back
to chafa. In Kitty, WezTerm or Ghostty, `rorfetch --image kitty` forces
the native image. If that prints nothing, the terminal is not really
Kitty capable, for example because a multiplexer is blocking the
protocol. In that case keep chafa.

### The picture is blurry

The icons are the wiki's 128 or 256 px versions of the game artwork, so
`card_size` above that will not add detail. Lowering `logo.width` and
`logo.height` makes each terminal cell cover fewer pixels, which usually
looks sharper. Old cached thumbnails are ignored automatically; use
`rorfetch --clear-cache` if you want to remove them.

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

- Item data comes from the community API at
  `riskofrain2api.herokuapp.com`, which hosts images on Cloudinary.
- Item icons come from the community wiki at `riskofrain2.wiki.gg`,
  which hosts them at 128 or 256 px. The API thumbnail is the fallback.
- Chest rarity chances come from the community wiki's Chests page at
  `riskofrain2.wiki.gg/wiki/Chests`.
- Item names, descriptions and artwork belong to Hopoo Games and
  Gearbox Publishing. This is an unofficial fan project and is not
  affiliated with either company.
- The name "RorFetch" was used earlier for a personal fastfetch config
  shared on r/fastfetch. This project is an independent tool.
- `rorfetch` source code is released under the MIT licence. See
  `LICENSE`.

Icons are cached locally and are never redistributed with this
repository.
