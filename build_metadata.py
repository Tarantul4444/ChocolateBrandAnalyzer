"""Reproduce the two CSV files for the original seven-brand dataset."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
BACKGROUNDS = ["light_table", "dark_table", "snow", "velour", "hand"]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_metadata(brands):
    rows = []
    for brand in sorted(brands):
        for number in range(1, 31):
            photo = DATA / "test" / brand / f"{brand}_{number:02d}.jpg"
            # Six photos per background, three per lighting condition.
            index = number - 1
            position = index % 3
            rows.append({
                "file": photo.relative_to(ROOT).as_posix(),
                "brand": brand,
                "background": BACKGROUNDS[index // 6],
                "lighting": "daylight" if index % 6 < 3 else "low_light",
                "angle": "angled" if position == 1 else "front",
                "occluded": int(position == 2),
                # The photographer used one physical package per brand.
                "package_id": f"{brand}_01",
                "sha256": hashlib.sha256(photo.read_bytes()).hexdigest(),
            })
    return rows


def web_sources(splits, brands):
    sources = {}
    for brand in sorted(brands):
        for row in read_csv(DATA / "candidates" / brand / "sources.csv"):
            sources[brand, row["file"]] = row["source_page"]

    rows = []
    for item in splits:
        brand, name = item["brand"], item["file"]
        page = urlsplit(sources[brand, name])
        if page.scheme not in ("http", "https") or not page.hostname or page.username:
            raise ValueError(f"Invalid source for {name}")
        # Remove tracking parameters while preserving product identifiers.
        params = [part for part in page.query.split("&")
                  if part.split("=")[0] not in ("srsltid", "pseudoid")]
        link = page._replace(query="&".join(params), fragment="").geturl()
        rows.append({"brand": brand, "file": name, "source_page": link})
    return rows


def save_or_check(path, rows, check):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    content = buffer.getvalue()
    if check or path.exists():
        if path.read_text(encoding="utf-8-sig") != content:
            raise ValueError(f"Different content in {path}. File left unchanged.")
        print(f"{path.name}: verified {len(rows)} rows")
    else:
        path.write_bytes(content.encode("utf-8"))
        print(f"{path.name}: created {len(rows)} rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Compare without writing")
    parser.add_argument("--table", choices=["test", "web", "both"], default="both")
    args = parser.parse_args()
    splits = read_csv(DATA / "splits.csv")
    brands = {row["brand"] for row in splits}
    if args.table in ("test", "both"):
        save_or_check(DATA / "test_metadata.csv", test_metadata(brands), args.check)
    if args.table in ("web", "both"):
        save_or_check(DATA / "web_sources.csv", web_sources(splits, brands), args.check)
