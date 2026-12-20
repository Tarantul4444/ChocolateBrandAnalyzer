# Chocolate Brand Analyzer

How well does a classifier trained on web images recognize chocolate bars in phone photos? Can it tell when to ask for a better picture?

I trained a CNN from scratch and fine-tuned ResNet-18 on seven brands. I also tried a fully connected network and compared training with and without augmentation. The [project notebook](Final.ipynb) contains the experiments, plots and error analysis for DSSC5113, Option A.

## Main results

Mean macro-F1 across five seeds, including every prediction before rejection.

| Model | Web validation (211 images) | Phone test (210 photos) | Drop, percentage points |
|---|---:|---:|---:|
| CNN with augmentation (E2) | 0.8987 | 0.4610 | 43.77 |
| ResNet-18 with augmentation (E4) | 0.9836 | 0.8034 | 18.02 |

ResNet-18 led by **34.24 percentage points** on phone photos. The [paired 95% bootstrap interval](results/bootstrap_intervals.csv) was 29.55 to 39.05 points. I photographed one package per brand, so these results mainly describe changes in shooting conditions.

At a calibrated confidence threshold of 0.90, ResNet-18 answered on 60.95% of phone photos and achieved 98.35% accuracy among accepted predictions, averaged across seeds. The [failure gallery](results/failure_gallery.csv) includes a confident mistake that passed this threshold.

## Guides

| Goal | Start here |
|---|---|
| Collect images with SerpApi, label them, check duplicates, split data or extend the phone set | [Dataset](Dataset.md) |
| Train a model, resume the experiment list or interpret logs and checkpoints | [Training and validation](Training.md) |
| Reproduce scores from CSVs, understand calibration and inspect failures | [Testing and metrics](Test_and_Metrics.md) |

**To check the main result without model weights**, run section 27 of [Final.ipynb](Final.ipynb) from the project root. It reads saved predictions and calculates all three confidence intervals.

## Setup

The experiments used Windows, Python 3.13.1 and an NVIDIA GeForce RTX 3060 Laptop GPU. [requirements.txt](requirements.txt) pins the direct dependencies, including PyTorch builds for CUDA 12.8. Run these commands in PowerShell from the project root.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Select the `.venv` kernel in VS Code or start JupyterLab with `.\.venv\Scripts\python.exe -m jupyterlab`. Training and final evaluation are disabled by default.

## Run the demo on a new photo

The [CPU demo](predict.py) uses ResNet-18 from experiment E4, seed 42. The repository includes the [trained weights](runs/E4_42/best.pt), so you can run the demo without a separate download or training step. Before loading the model, the script verifies the checkpoint's SHA-256 hash against the [model list](results/frozen_models.csv).

Place a photo named `demo.jpg` in the project root or replace the path below.

```powershell
.\.venv\Scripts\python.exe predict.py "demo.jpg"
```

The script prints the decision and probabilities for all seven brands. Below 0.90 it asks for another photo. To demonstrate how the rule changes, append `--threshold 0.80`. This affects only that invocation. You can also run the last cell of section 35 independently.

The model always scores the same seven brands. An unfamiliar product can still receive a high confidence score.

## Web demo

[Try Chocolate Brand Analyzer on Hugging Face](https://huggingface.co/spaces/Tarantul4444/chocolate-brand-analyzer)

Choose a wrapper photo or use your phone camera. The first prediction downloads about 45 MB of model weights. ONNX Runtime Web runs in your browser, so the photo stays on your device. Moving the slider changes the acceptance rule. Browser resizing can give slightly different scores from Pillow. The reported metrics use the original PyTorch pipeline.

### Run locally

From the project root, with the project environment active and the E4 seed 42 checkpoint in place, run the following commands.

```powershell
python -m pip install -r deploy/requirements.txt
python deploy/deploy_space.py
python -m http.server 7860 --bind 127.0.0.1 --directory deploy
```

Open [the local demo](http://127.0.0.1:7860). Internet access is required for ONNX Runtime Web from jsDelivr. The export script checks the checkpoint hash and compares ONNX and PyTorch predictions on a sample tensor.

### Publish your own Space

To create a new public Static Space named `chocolate-brand-analyzer`, use a write-enabled Hugging Face token. The script publishes only the Space README, HTML and downloadable ONNX model. It stops if the Space already exists.

```powershell
hf auth login
python deploy/deploy_space.py --publish
```
