import csv
import hashlib
from itertools import combinations
from pathlib import Path

import imagehash
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
APPROVED = ROOT / "data" / "approved"
REPORT = ROOT / "duplicate_pairs.csv"
MAX_DISTANCE = 6

if not APPROVED.is_dir():
    raise SystemExit(f"Папка не найдена: {APPROVED}")

images = []
for path in sorted(APPROVED.glob("*/*")):
    if not path.is_file() or path.suffix.lower() not in {
        ".jpg", ".jpeg", ".png", ".webp"
    }:
        continue

    try:
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original).convert("RGB")
            pixels = f"{image.size}:".encode() + image.tobytes()
            exact_hash = hashlib.sha256(pixels).hexdigest()
            visual_hash = imagehash.phash(image)
    except OSError:
        print(f"Не удалось прочитать: {path.relative_to(ROOT)}")
        continue

    images.append((path, exact_hash, visual_hash))

matches = []
for (left, left_exact, left_visual), (right, right_exact, right_visual) in combinations(images, 2):
    distance = left_visual - right_visual
    exact = left_exact == right_exact
    if exact or distance <= MAX_DISTANCE:
        matches.append((
            "exact" if exact else "visual_candidate",
            distance,
            left.parent.name,
            right.parent.name,
            left.relative_to(ROOT).as_posix(),
            right.relative_to(ROOT).as_posix(),
        ))

matches.sort(key=lambda row: (row[0] != "exact", row[1]))

with REPORT.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["type", "distance", "brand_1", "brand_2", "file_1", "file_2"])
    writer.writerows(matches)

print(f"Проверено фото: {len(images)}")
print(f"Найдено пар для просмотра: {len(matches)}")
print(f"Отчёт: {REPORT}")