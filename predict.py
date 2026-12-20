"""Local CPU inference for the frozen E4 seed 42 checkpoint."""
import argparse
import csv
import hashlib
from functools import lru_cache
from pathlib import Path

import torch
from PIL import Image, ImageOps
from torchvision import transforms
from torchvision.models import resnet18

ROOT = Path(__file__).resolve().parent
CLASSES = ("bounty", "kinder_bueno", "kitkat", "mars", "milky_way", "snickers", "twix")
with (ROOT / "results/frozen_models.csv").open(encoding="utf-8", newline="") as stream:
    CONFIG = next(row for row in csv.DictReader(stream)
                  if row["experiment"] == "E4" and row["seed"] == "42")

TEMPERATURE = float(CONFIG["temperature"])
THRESHOLD = float(CONFIG["threshold"])
NORMALIZE = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
])


@lru_cache(maxsize=1)
def load_model():
    path = ROOT / CONFIG["checkpoint"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != CONFIG["sha256"]:
        raise ValueError("Checkpoint does not match frozen_models.csv")
    model = resnet18(weights=None, num_classes=len(CLASSES))
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return model.eval()


def preprocess(image):
    if image.width * image.height > 40_000_000:
        raise ValueError("Image exceeds 40 megapixels.")
    rgb = ImageOps.exif_transpose(image).convert("RGB")
    padded = ImageOps.pad(rgb, (224, 224), method=Image.Resampling.BILINEAR,
                          color=(128, 128, 128))
    return NORMALIZE(padded)


@torch.inference_mode()
def predict(image, threshold=THRESHOLD):
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1.")
    x = preprocess(image).unsqueeze(0)
    logits = load_model()(x)[0]
    probabilities = torch.softmax(logits.double() / TEMPERATURE, dim=0)
    scores = dict(zip(CLASSES, probabilities.tolist()))
    top = max(scores, key=scores.get)
    return (top if scores[top] >= threshold else None), scores


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    parser.add_argument("--threshold", type=float, default=THRESHOLD)
    args = parser.parse_args()
    try:
        with Image.open(args.photo) as photo:
            answer, scores = predict(photo, args.threshold)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.error(str(error))
    print("Decision:", answer or "Please retake the photo")
    for brand, score in sorted(scores.items(), key=lambda pair: -pair[1]):
        print(f"{brand:15} {score:.2%}")
