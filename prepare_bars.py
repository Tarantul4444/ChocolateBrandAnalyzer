import argparse
import csv
import hashlib
import os
from getpass import getpass
from io import BytesIO
from pathlib import Path

import requests
from dotenv import load_dotenv
from PIL import Image, UnidentifiedImageError


PROJECT_DIR = Path(__file__).resolve().parent
DATA = PROJECT_DIR / "data"
RECOMMENDED_APPROVED = 130

QUERIES = {
    "snickers": "Snickers original chocolate bar single wrapper front packshot",
    "twix": "Twix original chocolate bar single wrapper front packshot",
    "bounty": "Bounty 57g blue wrapper",
    "mars": "Mars chocolate bar 51g wrapper",
    "milky_way": "Milky Way UK blue wrapper chocolate bar",
    "kitkat": "KitKat original 4 finger single wrapper front packshot",
    "kinder_bueno": "Kinder Bueno original single wrapper front packshot",
}

CSV_FIELDS = ["file", "source_page", "image_url", "query", "sha256"]


def download_brand(session, api_key, brand, target, max_pages):
    folder = DATA / "candidates" / brand
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "sources.csv"

    seen = set()
    if manifest.exists():
        with manifest.open(encoding="utf-8", newline="") as file:
            seen = {
                row["sha256"]
                for row in csv.DictReader(file)
                if (folder / row["file"]).is_file()
            }

    if len(seen) >= target:
        print(f"{brand}: уже есть {len(seen)} фото")
        return

    with manifest.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        if file.tell() == 0:
            writer.writeheader()

        for page in range(max_pages):
            response = session.get(
                "https://serpapi.com/search.json",
                params={
                    "engine": "google_images",
                    "q": QUERIES[brand],
                    "ijn": page,
                    "api_key": api_key,
                },
                timeout=30,
            )
            if not response.ok:
                raise RuntimeError(f"SerpApi вернул HTTP {response.status_code}")

            payload = response.json()
            if "error" in payload:
                raise RuntimeError("Проверь ключ и лимит запросов в SerpApi.")

            hits = payload.get("images_results", [])
            if not hits:
                break

            for hit in hits:
                image_url = hit.get("original") or ""
                source_page = hit.get("link") or ""
                if not image_url.startswith(("https://", "http://")) or not source_page:
                    continue

                try:
                    download = session.get(image_url, timeout=10)
                    download.raise_for_status()
                    with Image.open(BytesIO(download.content)) as image:
                        photo = image.convert("RGB")
                except (requests.RequestException, UnidentifiedImageError, OSError):
                    continue

                pixel_data = f"{photo.size}:".encode() + photo.tobytes()
                digest = hashlib.sha256(pixel_data).hexdigest()
                if digest in seen:
                    continue

                filename = f"{digest}.jpg"
                photo.save(folder / filename, quality=95)
                writer.writerow({
                    "file": filename,
                    "source_page": source_page,
                    "image_url": image_url,
                    "query": QUERIES[brand],
                    "sha256": digest,
                })
                file.flush()
                seen.add(digest)

                if len(seen) >= target:
                    break

            if len(seen) >= target:
                break

    print(f"{brand}: {len(seen)}/{target} фото")


def check_approved():
    print(f"Ориентир: {RECOMMENDED_APPROVED} отобранных фото на бренд")
    total = 0

    for brand in QUERIES:
        folder = DATA / "approved" / brand
        count = sum(path.is_file() for path in folder.glob("*.jpg"))
        total += count
        difference = RECOMMENDED_APPROVED - count

        if difference > 0:
            status = f"ниже ориентира на {difference}"
        else:
            status = "ориентир достигнут"

        print(f"{brand:14} {count:3} фото  {status}")

    print(f"Всего отобранных фото: {total}")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)

    download = commands.add_parser("download")
    download.add_argument("--per-brand", type=int, default=160)
    download.add_argument("--max-pages", type=int, default=8)

    commands.add_parser("check")
    args = parser.parse_args()

    if args.command == "check":
        check_approved()
        return

    if args.per_brand < 1 or not 1 <= args.max_pages <= 100:
        parser.error("--per-brand должен быть >= 1, а --max-pages от 1 до 100")

    load_dotenv(PROJECT_DIR / ".env")
    api_key = os.environ.get("SERPAPI_KEY") or getpass("SerpApi key: ").strip()
    if not api_key:
        parser.error("Нужен ключ SerpApi")

    with requests.Session() as session:
        for brand in QUERIES:
            try:
                download_brand(session, api_key, brand, args.per_brand, args.max_pages)
            except requests.RequestException:
                print(f"{brand}: ошибка сети, скачанные фото сохранены")
            except RuntimeError as error:
                raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()