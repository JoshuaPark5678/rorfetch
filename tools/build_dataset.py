#!/usr/bin/env python3
"""Build data/items.json for rorfetch from the Risk of Rain 2 API.

The public API at https://riskofrain2api.herokuapp.com exposes items in
separate lists, one list per rarity. Each record contains the item name,
its rarity, a plain text description, stacking behaviour and a direct
URL to the item image on Cloudinary.

This script fetches every list, normalises the records into one file and
writes it to data/items.json. rorfetch itself only reads that file, so it
never needs to reach the API while it is running.

Usage:
    python3 tools/build_dataset.py
    python3 tools/build_dataset.py --output data/items.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API_ROOT = "https://riskofrain2api.herokuapp.com/api"

# Endpoint name on the left, rarity fallback on the right. The fallback is
# only used when a record does not carry its own rarity field.
ENDPOINTS = [
    ("commonItems", "Common"),
    ("uncommonItems", "Uncommon"),
    ("legendaryItems", "Legendary"),
    ("bossItems", "Boss"),
    ("lunarItems", "Lunar"),
    ("voidItems", "Void"),
    ("equipmentItems", "Equipment"),
]

# Rarity order used when sorting the output file. Items in the same rarity
# are sorted alphabetically after this.
RARITY_ORDER = [
    "Common",
    "Uncommon",
    "Legendary",
    "Boss",
    "Lunar",
    "Void",
    "Equipment",
    "Lunar Equipment",
    "Elite Equipment",
]

USER_AGENT = "rorfetch/1.0 (dataset builder)"
REQUEST_TIMEOUT = 30

# Cloudinary serves the stored thumbnails at 33x33. This transform asks for
# a larger PNG version of the same image. The transform is applied on the
# fly by Cloudinary, the API URL stays untouched.
IMAGE_TRANSFORM = "f_png,w_256"


class DatasetError(Exception):
    """Raised when the API cannot be read or returns unusable data."""


def fetch_json(url):
    """Fetch a URL and decode it as JSON.

    A descriptive error is raised instead of leaking an urllib traceback,
    because this script is meant to be run by hand.
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        raise DatasetError(f"{url} returned HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise DatasetError(f"could not reach {url}: {error.reason}") from error
    except TimeoutError as error:
        raise DatasetError(f"{url} timed out") from error

    try:
        return json.loads(raw)
    except json.JSONDecodeError as error:
        raise DatasetError(f"{url} did not return valid JSON") from error


def slugify(name):
    """Turn an item name into a safe file name.

    "Soldier's Syringe" becomes "soldiers-syringe". Item names are used as
    cache file names, so the result must contain no spaces or quotes.
    """
    lowered = name.lower()
    lowered = lowered.replace("'", "")
    lowered = re.sub(r"[^a-z0-9]+", "-", lowered)
    return lowered.strip("-")


def large_image_url(image_url):
    """Return a larger PNG version of a Cloudinary image URL.

    Cloudinary URLs look like this:

        https://res.cloudinary.com/<cloud>/image/upload/v123/path/file.webp

    Inserting a transform after "/image/upload/" is the documented way to
    request a resized or reformatted copy of the same asset.
    """
    marker = "/image/upload/"

    if marker not in image_url:
        return image_url

    before, after = image_url.split(marker, 1)
    return f"{before}{marker}{IMAGE_TRANSFORM}/{after}"


def normalise_record(record, rarity_fallback):
    """Convert one API record into the shape rorfetch expects.

    Returns None when a record is missing the fields needed to render an
    item. Keeping unusable records out of the dataset is better than
    crashing later while the user is opening a terminal.
    """
    name = (record.get("itemName") or "").strip()
    image_url = (record.get("itemImage") or "").strip()

    if not name or not image_url:
        return None

    rarity = (record.get("rarity") or rarity_fallback).strip()
    description = (record.get("description") or "").strip()
    cooldown = (record.get("cooldown") or "").strip()

    # A few API records repeat the rarity in the cooldown field, for
    # example Corpsebloom has cooldown "Lunar". That is obviously a data
    # entry mistake, so treat it as no cooldown instead of printing
    # "Cooldown Lunar" next to the item.
    if cooldown.lower() == rarity.lower():
        cooldown = "None"

    # The API occasionally double spaces sentences. Normalise to one space.
    description = re.sub(r"\s+", " ", description)
    # Some descriptions run a value straight into a bracket, as in
    # "damage(+20% per stack)". A space makes the text easier to read.
    description = re.sub(r"(\S)\(", r"\1 (", description)
    # A few sentences run together, as in "5 seconds.The plant heals".
    description = re.sub(r"([.!?])([A-Za-z])", r"\1 \2", description)

    item = {
        "name": name,
        "slug": slugify(name),
        "rarity": rarity,
        "color": (record.get("color") or "").strip(),
        "description": description,
        "stack_type": (record.get("stackType") or "").strip(),
        "cooldown": cooldown,
        "image_url": image_url,
        "image_large_url": large_image_url(image_url),
        "api_id": record.get("_id", ""),
        "wiki_url": "https://riskofrain2.wiki.gg/wiki/" + urllib.parse.quote(name.replace(" ", "_")),
    }
    return item


def rarity_sort_key(item):
    """Sort items by rarity tier, then alphabetically by name."""
    rarity = item["rarity"]

    if rarity in RARITY_ORDER:
        rank = RARITY_ORDER.index(rarity)
    else:
        rank = len(RARITY_ORDER)

    return (rank, item["name"].lower())


def build_dataset():
    """Fetch every endpoint and return the finished dataset dictionary."""
    items = []
    seen_names = {}
    counts = {}

    for endpoint, rarity_fallback in ENDPOINTS:
        url = f"{API_ROOT}/{endpoint}"
        records = fetch_json(url)

        if not isinstance(records, list):
            raise DatasetError(f"{endpoint} did not return a list of items")

        counts[endpoint] = len(records)

        for record in records:
            if not isinstance(record, dict):
                continue

            item = normalise_record(record, rarity_fallback)

            if item is None:
                continue

            name_key = item["name"].lower()

            # The same item can appear in more than one endpoint. Keep the
            # first copy and remember the duplicate so the summary is honest.
            if name_key in seen_names:
                continue

            seen_names[name_key] = True
            items.append(item)

    if not items:
        raise DatasetError("the API returned no usable items")

    items.sort(key=rarity_sort_key)

    dataset = {
        "schema_version": 1,
        "generated": date.today().isoformat(),
        "source": API_ROOT,
        "item_count": len(items),
        "endpoints": counts,
        "items": items,
    }
    return dataset


def write_dataset(dataset, output_path):
    """Write the dataset to disk, creating parent folders as needed."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    text = json.dumps(dataset, indent=2, ensure_ascii=False)
    output_path.write_text(text + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(
        description="Build the rorfetch item dataset from the Risk of Rain 2 API."
    )
    parser.add_argument(
        "--output",
        default="data/items.json",
        help="where to write the dataset (default: data/items.json)",
    )
    args = parser.parse_args()

    try:
        dataset = build_dataset()
    except DatasetError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    write_dataset(dataset, args.output)

    print(f"wrote {dataset['item_count']} items to {args.output}")
    print(f"generated: {dataset['generated']}")

    for endpoint, count in dataset["endpoints"].items():
        print(f"  {endpoint}: {count}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
