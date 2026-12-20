# Training and validation

[Project overview](README.md) · [Dataset](Dataset.md) · [Testing and metrics](Test_and_Metrics.md)

Use [Final.ipynb](Final.ipynb) from the project root. Sections 1–17 set up the data, models and training functions. They require the local web images described in the [dataset guide](Dataset.md). Sections 20–22 summarize completed runs. To review the published comparison without downloading weights, see [section 27](Test_and_Metrics.md#reproduce-the-main-result).

## Experiment design

I used one fixed split of 632 training and 211 validation images. I repeated each configuration with seeds 17, 42, 73, 101 and 137. The table reports the mean and sample standard deviation of the best validation macro-F1 across those five seeds.

| ID | Architecture | Augmentation | Adam learning rate | Validation macro-F1 |
|---|---|---|---:|---:|
| E1 | CNN from scratch | No | 0.001 | 0.8823 ± 0.0438 |
| E2 | CNN from scratch | Yes | 0.001 | 0.8987 ± 0.0535 |
| E3 | ResNet-18, ImageNet weights | No | 0.0001 | 0.9798 ± 0.0023 |
| E4 | ResNet-18, ImageNet weights | Yes | 0.0001 | 0.9836 ± 0.0042 |
| E5 | MLP on flattened pixels | No | 0.0001 | 0.5689 ± 0.0062 |

E1 vs E2 and E3 vs E4 measure the effect of augmentation. E5 tests how a dense network handles the same images as E1. The main phone comparison is E4 vs E2.

### Inputs and checkpoints

- Read RGB images with EXIF orientation applied. Resize proportionally and pad to 224 × 224 with gray. Convert to a tensor and apply ImageNet channel normalization.
- Only E2 and E4 vary brightness (±25%), contrast (±20%), saturation (±10%) and rotation (±12°) during training. Validation uses the same deterministic transform as the phone test.
- Train with batches of 32, cross-entropy and Adam. ResNet-18 starts with `IMAGENET1K_V1` and a new seven-class output layer. All layers are trainable. The first run may download the pretrained weights.
- Save a checkpoint whenever validation macro-F1 strictly improves. Keep the earlier epoch on ties. Stop after five consecutive epochs without improvement or at 30 epochs.

## Run an experiment

Keep the original logs, checkpoints and evaluation files together. For a new training series, use a separate working copy with fresh `experiments.csv`, `runs/` and `results/` paths. The notebook contains checks specific to the original experiment.

1. Install the [dependencies](README.md#setup), prepare the web split and run sections 1–17.
2. Optionally enable `RUN_PILOT` in section 18 for one epoch of E1. Turn it off afterwards. Pilot results are excluded from the main comparison.
3. Run the setup cell in section 19. Choose the configurations and enable the training cell. The following settings run five seeds for E1.

```python
RUN_TRAINING = True
selected_experiments = ["E1"]
```

For the full series set `selected_experiments = experiment_ids`. Turn training off when finished. To launch a single attempt directly after section 17, use a separate cell.

```python
run_experiment("E2", 42, pilot=False)
```

The direct call always starts a new attempt. The section 19 loop skips completed experiment and seed pairs when both the history and checkpoint are present. It does not compare changed settings. Interrupted runs restart at epoch one.

## Read the run files

| File | Contents |
|---|---|
| [experiments.csv](experiments.csv) | One row per event. Pair `started` with `completed` or `failed` by folder. Includes seed, settings, device, versions, command, UTC time and status. |
| [runs/E4_42/history.csv](runs/E4_42/history.csv) | One row per epoch with training and validation loss, macro-F1 and elapsed seconds. Timing includes validation and excludes saving the checkpoint. |
| `runs/E4_42/best.pt` | PyTorch state dictionary for the best validation epoch. Architecture and preprocessing are defined separately. Weights are excluded from Git. |
| [results/frozen_models.csv](results/frozen_models.csv) | Ten selected E2/E4 checkpoints with file hashes, validation scores, temperatures and decision thresholds. |

The journal has 25 completed main runs, one completed pilot and one interrupted attempt. The interrupted E2 seed 42 attempt is logged under `runs/E2_42`. Its completed retry is [E2_42_v2](runs/E2_42_v2/history.csv). New attempts use suffixes such as `_v2` and `_v3`. The analysis uses the first completed attempt with both files available.

### Trace a number back to its source

For E4 seed 42, open the history linked above. The maximum `val_f1` occurs at epoch 12 and rounds to 0.9864. The same score appears in the completed event and the frozen model list. That checkpoint was selected for the demo using validation data. The main comparison averages all five seeds.

Training macro-F1 accumulates predictions while weights change. Validation macro-F1 uses the fixed weights at the end of the epoch. A higher validation score in one epoch can therefore occur even without data leakage.

## Before phone evaluation

Sections 23–24 fit one temperature per checkpoint on validation data and compare confidence thresholds. Section 24.1 reconstructs the original model list and verifies its reference hash. A fresh training run will have its own weights and hashes. Keep that study separate from the original manifest and phone results.
