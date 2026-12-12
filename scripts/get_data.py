"""Check, or fetch, the eight Olist CSVs the pipeline loads.

The canonical source is Kaggle (olistbr/brazilian-ecommerce, CC BY-NC-SA 4.0).
Kaggle needs a login, so --download uses a public Hugging Face copy pinned to
one commit. Either way the files are accepted only if their SHA-256 matches.

    python scripts/get_data.py --verify      # check files already in data/raw/olist
    python scripts/get_data.py --download    # fetch the pinned copy, then check
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "olist"
MIRROR = "https://huggingface.co/datasets/bulutttt/olist-raw-data/resolve/5acf1f37d7197d4979e714721a1ec13a7c3da728/"
SHA256 = {
    "olist_customers_dataset.csv": "983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2",
    "olist_order_items_dataset.csv": "0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279",
    "olist_order_payments_dataset.csv": "4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0",
    "olist_order_reviews_dataset.csv": "012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7",
    "olist_orders_dataset.csv": "8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf",
    "olist_products_dataset.csv": "3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc",
    "olist_sellers_dataset.csv": "1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e",
    "product_category_name_translation.csv": "a81f0d1f27b27e7293f761bc79e3ce8f348ee39c4b3ed3e49bde38f478586278",
}


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def problems(data_dir: Path) -> list[str]:
    """problems — one line per file that is missing or has an unexpected checksum."""
    found = []
    for name, expected in SHA256.items():
        path = data_dir / name
        if not path.is_file():
            found.append(f"missing: {name}")
        elif sha256_of(path) != expected:
            found.append(f"checksum mismatch: {name}")
    return found


def download(data_dir: Path) -> None:
    """download — fetch files that are missing or wrong; each lands via a temp file."""
    data_dir.mkdir(parents=True, exist_ok=True)
    for name, expected in SHA256.items():
        target = data_dir / name
        if target.is_file() and sha256_of(target) == expected:
            continue
        print(f"downloading {name}")
        partial = target.with_suffix(".part")
        try:
            with urllib.request.urlopen(MIRROR + name, timeout=60) as response, open(partial, "wb") as out:
                shutil.copyfileobj(response, out)
            if sha256_of(partial) != expected:
                raise SystemExit(f"checksum mismatch after download: {name}")
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", action="store_true", help="check files already present")
    mode.add_argument("--download", action="store_true", help="fetch the pinned public copy")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args(argv)

    if args.download:
        download(args.data_dir)
    issues = problems(args.data_dir)
    for issue in issues:
        print(issue)
    if issues:
        return 1
    print(f"all {len(SHA256)} files present and verified in {args.data_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
