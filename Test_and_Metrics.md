# Testing and metrics

[Project overview](README.md) · [Dataset](Dataset.md) · [Training and validation](Training.md)

The final comparison uses **E4 (fine-tuned ResNet-18) vs E2 (CNN from scratch)**. Both use training augmentation. The unit of evaluation is a photo. Each model has five training seeds, so the ten checkpoints produce 2,100 predictions on 210 phone photos.

## Reproduce the main result

Open [Final.ipynb](Final.ipynb) from the project root and run section 27 from its first cell. This section imports its own dependencies and reads three files.

| Input | What it provides |
|---|---|
| [validation_logits.csv](results/validation_logits.csv) | Raw scores and targets for 211 web photos per checkpoint |
| [phone_predictions.csv](results/phone_predictions.csv) | Saved predictions, targets, logits, probabilities and acceptance decisions on phone photos |
| [phone_metrics.csv](results/phone_metrics.csv) | Per-seed scores to check against the recomputed values |

The section matches predictions by filename, checks all 20 validation and phone scores, then writes [bootstrap_intervals.csv](results/bootstrap_intervals.csv). No GPU, model weights or image downloads are needed for this comparison.

## What the numbers mean

Macro-F1 gives each of the seven brands equal weight. For each brand, F1 is twice the true positives divided by the sum of the actual and predicted counts. I average over brands within a run, then over seeds. All photos contribute, including rejected predictions.

| Comparison | Estimate, percentage points | 95% interval |
|---|---:|---:|
| Phone macro-F1, E4 minus E2 | 34.24 | 29.55 to 39.05 |
| CNN drop, validation minus phone | 43.77 | 38.68 to 49.26 |
| ResNet-18 drop, validation minus phone | 18.02 | 13.77 to 22.63 |

The CSV stores fractions. Multiply differences by 100 to get percentage points. The table uses unrounded scores for subtraction.

- **Paired comparison.** Draw 210 phone indices with replacement. Use exactly those indices for both models and every seed. Recalculate macro-F1 and average the differences over seeds.
- **Domain drop.** Independently draw 211 web indices and 210 phone indices with replacement. Calculate validation minus phone macro-F1 within each iteration for each model.
- **Intervals.** Use 10,000 iterations with seed 42 and the 2.5th and 97.5th percentiles. These intervals describe photo sampling with the trained models held fixed. The spread over training seeds is a separate measure.

The same physical package appears 30 times per brand. Related photos can make the intervals too narrow for generalization to new packaging designs.

## Calibration and rejection

Sections 23–24 fit a positive temperature T on validation logits by minimizing cross-entropy. The calibrated probabilities are `softmax(logits / T)`. The top class stays the same. Expected calibration error (ECE) averages the absolute gap between accuracy and confidence in ten bins, weighted by bin size.

For the demo, a wrong answer costs 10 illustrative units and a retake costs 1. If the probability of being correct is p, answering has expected cost 10 × (1 − p). I accept when p ≥ 0.90. This decision rule was fixed before looking at phone outcomes.

| Phone results, mean of five seeds | E2 | E4 |
|---|---:|---:|
| ECE before scaling | 0.1739 | 0.0597 |
| ECE after scaling | 0.1230 | 0.0477 |
| Accuracy on all photos | 49.62% | 82.76% |
| Coverage at 0.90 | 10.38% | 60.95% |
| Accuracy among accepted photos | 83.04% | 98.35% |

Coverage is the fraction of photos that receive an answer. Accuracy among accepted photos is undefined when coverage is zero. Those cells are intentionally blank in the curve CSVs. A 0.90 threshold cannot guarantee 90% accuracy on new data.

### Find the supporting files

| Analysis | Validation | Phone |
|---|---|---|
| Temperature, negative log-likelihood and ECE | [Calibration](results/validation_calibration.csv) | [Calibration](results/phone_calibration.csv) |
| Coverage and accuracy at 101 thresholds | [Validation curve](results/validation_coverage_curve.csv) | [Phone curve](results/phone_coverage_curve.csv) |
| Decisions at the fixed threshold | [Policy](results/validation_policy.csv) | [Selective metrics](results/phone_selective_metrics.csv) |

Sections 28–29 reuse the validation temperatures and threshold. The phone curves illustrate the trade-off. They were not used to select a new threshold.

## How the phone predictions were saved

Section 25 checks the hashes of the [frozen checkpoints](results/frozen_models.csv) and the [210 original test files](data/test_metadata.csv). It saves one CSV per checkpoint under `results/phone_parts/` and combines them into `phone_predictions.csv`. Section 26 computes macro-F1, accuracy and domain drop from those rows.

Leave `RUN_FINAL_TEST = False` for the published study. The combined CSV skips inference, and partial runs reuse existing checkpoint files. Once the model list exists, sections 23–24 keep recalculated validation tables in memory and preserve the four original CSVs. For a separate study, prepare new manifests, reference hashes and output paths before running inference.

## Inspect mistakes

Sections 30–33 cover [per-brand metrics](results/phone_per_brand.csv), [shooting conditions](results/phone_conditions.csv) and [12 selected errors](results/failure_gallery.csv). The gallery uses the four most confident mistakes in each view group for E4 seed 42. That checkpoint accepted 130 photos and made one error among them. It mistook Milky Way for Snickers with 99.93% confidence.

The saved Grad-CAM comparisons show [KitKat](results/gradcam_kitkat.png), [Milky Way](results/gradcam_milky_way.png) and [Twix](results/gradcam_twix.png). The overlays show regions supporting a class score. They cannot establish the cause of a mistake.
