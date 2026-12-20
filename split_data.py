"""Split approved web images into train and validation without moving originals."""
import csv
import hashlib
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageOps
from build_metadata import clean_source_page

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SEED = 42
MANIFEST = DATA / "splits.csv"


def make_groups(files):
    parent = {p: p for p in files}

    def find(p):
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    seen = {}
    for brand in sorted({p.parent.name for p in files}):
        sources = DATA / "candidates" / brand / "sources.csv"
        with sources.open(encoding="utf-8-sig", newline="") as stream:
            rows = {row["file"]: row for row in csv.DictReader(stream)}
        for p in files:
            if p.parent.name != brand:
                continue
            if p.name not in rows:
                raise ValueError(f"Missing source for {p}")
            for field in ("source_page", "image_url"):
                value = rows[p.name][field].strip().split("#")[0]
                if field == "source_page":
                    value = clean_source_page(value)
                if not value:
                    raise ValueError(f"Missing {field} for {p}")
                other = seen.setdefault((field, value), p)
                parent[find(p)] = find(other)

    with (ROOT / "duplicate_pairs.csv").open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            a, b = ROOT / row["file_1"], ROOT / row["file_2"]
            if a not in parent or b not in parent:
                raise ValueError("Refresh duplicate_pairs.csv with check_duplicates.py")
            parent[find(a)] = find(b)

    groups = defaultdict(list)
    for p in files:
        groups[find(p)].append(p)
    return list(groups.values())


def validation_files(files, groups):
    counts = Counter(p.parent.name for p in files)
    # Allocate rounding leftovers to classes with the largest remainders.
    remaining = {b: n // 4 for b, n in counts.items()}
    extra = round(len(files) / 4) - sum(remaining.values())
    for b in sorted(counts, key=lambda b: (-(counts[b] % 4), b))[:extra]:
        remaining[b] += 1

    random.Random(SEED).shuffle(groups)
    val = set()
    for group in groups:
        sizes = Counter(p.parent.name for p in group)
        if all(n <= remaining[b] for b, n in sizes.items()):
            val.update(group)
            for b, n in sizes.items():
                remaining[b] -= n
    if any(remaining.values()):
        raise ValueError(f"Cannot fill validation quotas with these groups: {remaining}")
    return val


def main():
    files = sorted(p for p in (DATA / "approved").glob("*/*") if p.is_file()
                   and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"})
    if not files:
        raise ValueError("No approved images")
    groups = make_groups(files)
    val = validation_files(files, groups)
    rows = []
    pixels = {}
    for index, group in enumerate(groups):
        for p in group:
            with Image.open(p) as image:
                rgb = ImageOps.exif_transpose(image).convert("RGB")
                key = rgb.size, hashlib.sha256(rgb.tobytes()).digest()
            if key in pixels:
                raise ValueError(f"Duplicate images: {p} and {pixels[key]}")
            pixels[key] = p
            split = "val" if p in val else "train"
            rows.append((split, p.parent.name, p.name, index,
                         hashlib.sha256(p.read_bytes()).hexdigest()))

    rows.sort()
    header = ["split", "brand", "file", "group_id", "sha256"]
    if MANIFEST.exists():
        with MANIFEST.open(encoding="utf-8", newline="") as stream:
            if list(csv.reader(stream)) != [header] + [list(map(str, r)) for r in rows]:
                raise ValueError("Existing splits.csv differs. Review before changing the split.")
    expected = {DATA / split / brand / name for split, brand, name, _, _ in rows}
    for split in ("train", "val"):
        for path in (DATA / split).rglob("*"):
            if path.is_file() and path not in expected:
                raise ValueError(f"Unexpected file: {path}")
    for split, brand, name, _, digest in rows:
        dest = DATA / split / brand / name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(DATA / "approved" / brand / name, dest)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
            raise ValueError(f"File mismatch: {dest}")
    if not MANIFEST.exists():
        with MANIFEST.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
    print("brand train val")
    for brand in sorted({p.parent.name for p in files}):
        subset = {p for p in files if p.parent.name == brand}
        print(brand, len(subset - val), len(subset & val))
    print("total", len(files) - len(val), len(val), "groups", len(groups))


if __name__ == "__main__":
    main()
