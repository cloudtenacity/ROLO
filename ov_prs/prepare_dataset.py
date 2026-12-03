"""Link downloaded APRS panoramas into the OV-PanoReferSeg data layout."""

import argparse
import csv
import os
from collections import defaultdict
from pathlib import Path

from ov_prs.config_panoworld import BENCHMARK_SPLITS, DATA_ROOT


IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def image_links(aprs_root, data_root):
    by_name = defaultdict(list)
    for split in ("train", "test"):
        folder = aprs_root / split
        if not folder.is_dir():
            raise ValueError(f"Missing APRS image directory: {folder}")
        for image in folder.iterdir():
            if image.is_file() and image.suffix.lower() in IMAGE_SUFFIXES:
                by_name[image.name].append(image)

    links = {}
    unmatched = set()
    for split in BENCHMARK_SPLITS:
        table = data_root / split / "annotations.csv"
        with table.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            required = ("unique_name", "category", "aprs_filename")
            if not set(required).issubset(reader.fieldnames or []):
                raise ValueError(f"Missing annotation columns in {table}")
            for row in reader:
                parts = [row[key] for key in required]
                if any(not part or part in {".", ".."} or Path(part).name != part for part in parts):
                    raise ValueError(f"Invalid filename or category at {table}:{reader.line_num}")
                name, category, filename = parts
                matches = by_name.get(filename, [])
                if len(matches) != 1:
                    unmatched.add(filename)
                    continue
                image = matches[0]
                target = table.parent / "data" / category / "original" / f"{name}{image.suffix.lower()}"
                if target in links:
                    raise ValueError(f"Duplicate annotation path: {target}")
                links[target] = image

    if unmatched:
        examples = ", ".join(sorted(unmatched)[:5])
        raise ValueError(f"Expected one APRS image for each filename. {len(unmatched)} missing or ambiguous: {examples}")
    return links


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aprs-root", required=True, type=Path, help="Root of the downloaded APRS train/ and test/ folders")
    parser.add_argument("--data-root", default=DATA_ROOT, type=Path, help="Root of the extracted OV-PanoReferSeg archive")
    args = parser.parse_args()

    try:
        links = image_links(args.aprs_root.resolve(), args.data_root.resolve())
        for target, image in links.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                target.symlink_to(os.path.relpath(image, target.parent))
            except FileExistsError:
                if not target.is_file() or not target.samefile(image):
                    raise ValueError(f"A different file already exists at {target}")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Prepared {len(links)} panorama paths in {args.data_root.resolve()}")


if __name__ == "__main__":
    main()
