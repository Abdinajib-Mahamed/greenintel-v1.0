# Experimental results and evidence status (review draft)

## Current local verification — 2026-12-15

| Check | Result | Evidence |
|---|---|---|
| Stable Git blob vs origin/main | Match | Local terminal output, blob e842509fc4a0eed7a8b30cd4a94b65d4444630c1 |
| Candidate checksums | 3/3 match | SHA-256 comparison against integration metadata |
| Stable direct model load | Pass | Input (None, 256, 256, 3), output (None, 4) |
| Raw candidate Stage 1 load | Fails | Newer Dense serialization field incompatible with Keras 3.9.2 |
| Both real candidate models via project loader | Pass | Hierarchical test module |
| Complete suite | 130 tests, OK | 175.893 seconds |
| Hierarchical subset rerun | 11 tests, OK | 54.427 seconds |

The 11 tests are included in the 130; do not add the counts. These results are
software verification, not field performance.

## Stable baseline — saved-prediction recheck (2026-12-15)

Local terminal output from `training_reports/test_metrics.json`, `split_counts.json` and a Python CSV recheck confirms the historical PlantVillage image-level baseline: 2,696 training, 578 validation and 578 test images (3,852 total); 556/578 correct (96.1938%), macro-F1 0.946354257 and weighted-F1 0.962158817. The recorded confusion matrix contains 13 Blight-to-GLS errors and 9 GLS-to-Blight errors. All 13 training-report artifacts are tracked locally by Git.

| Retrospective maximum-score cutoff | Withheld correct | Withheld wrong | Retained predictions | Retained wrong | Coverage |
|---|---:|---:|---:|---:|---:|
| None | 0 | 0 | 578 | 22 | 100% |
| 0.90 | 48 | 18 | 512 | 4 | 88.58% |
| 0.95 | 79 | 20 | 479 | 2 | 82.87% |
| 0.99 | 156 | 22 | 400 | 0 | 69.20% |

These counts were recalculated from the saved CSV locally on 2026-12-15; they are not a fresh inference run or independent validation. The cutoffs were applied retrospectively to this test set and are not recommended deployment thresholds. Zero retained errors at 0.99 on this sample is not a guarantee on new inputs. Scores are not calibrated probabilities of diagnostic correctness.

## Historical internal grouped-holdout comparison (not reproduced)

| Model | Accuracy | Macro-F1 |
|---|---:|---:|
| Stable v1.0 on reported field holdout | 43.44% | 0.2772 |
| v1.2c | 83.61% | 0.7889 |
| v1.2e | 86.07% | 0.8061 |

The first two rows are from the earlier project brief only. The third is also
recorded in `models/v1_2e/integration_metadata.json`. No row has been tied here to a verified evaluation manifest and per-image predictions. The earlier 371/124/122 split differs from the previously inspected manifest (368/122/127); do not assume either is the evaluation split. Do not treat these
as independently verified or externally validated.

| v1.2e class | Reported recall |
|---|---:|
| Healthy | 100% |
| Northern Leaf Blight | 100% |
| Common Rust | 55.56% |
| Gray Leaf Spot | 72.22% |

Reported recall values are recorded in the integration metadata. A separate
historical validation result is not a substitute for independent holdout
evaluation. No calibration or external field-performance claim is supported.

## Local field-manifest check — 2026-12-15

Both local `field4_split_manifest.csv` files contain 617 rows and identical
split counts: train 368, val 122, locked_test 127. Their SHA-256 digests differ:

| Manifest path (relative to the local project) | SHA-256 |
|---|---|
| `data_v1_2/field4_split_manifest.csv` | `d59fad7aa6abf888a798dbc82f101745445982618402eb5af71abf361f6fa4c8` |
| `data_v1_2/greenintel_v1_2_field4/field4_split_manifest.csv` | `13ddb56eb0b62f84b65de4a64b6a222112e68c3b9d1db9ea5d4a6450e337aae4` |

The different digests establish that the files are not byte-identical; they do
not establish whether image membership or grouping differs. Counts do not prove
unique images, split independence, licensing, or label correctness. Neither
manifest has been linked to the historically reported 371/124/122 grouped split
or the 86.07% candidate result. The reported result remains unreproduced.

## Evidence needed before a reproducibility claim

- Original group-aware manifests and dataset permissions.
- Exact model/checkpoint identities, evaluation code, class mapping and thresholds.
- Per-image predictions, ground-truth provenance, confusion matrices and metric
  calculation, including group membership and split integrity.
- Independent evaluation on representative images collected outside development.

No retraining is needed merely to reproduce a frozen-model evaluation.


## Research Artifact Verification — December 25, 2026

The recovered grouped dataset manifest is available at `research/manifests/field4_grouped_split_manifest_v1_2c.csv`.

Local verification confirmed:

- Total images: 617
- Training images: 371
- Validation images: 124
- Locked holdout images: 122
- Unique visual groups: 360
- Groups crossing dataset splits: 0
- Missing group identifiers: 0

Class distribution:

| Class | Images |
|---|---:|
| Common Rust | 135 |
| Gray Leaf Spot | 91 |
| Healthy | 113 |
| Northern Leaf Blight | 278 |

These checks establish group-level split integrity within the recovered manifest. They do not independently establish the completeness of visual grouping or the absence of all possible data leakage.

### Earlier Field Experiment

The saved evaluation artifact at `research/evaluations/v1_2_field_evaluation.json` records a separate experiment involving 127 locked test images.

| Metric | Baseline | Fine-tuned |
|---|---:|---:|
| Validation accuracy | 48.36% | 92.62% |
| Test accuracy | 44.09% | 90.55% |
| Macro-F1 | 0.2612 | 0.8751 |

The saved confusion matrix contains 115 correct predictions out of 127 test images, consistent with the reported test accuracy.

### Grouped Hierarchical Experiment

The historical v1.2e candidate achieved a reported internal grouped holdout accuracy of 86.07% and macro-F1 of 0.8061.

The recovered manifest matches the historically reported dataset split counts. However, the exact association between this manifest, the released model weights, and the reported evaluation has not been independently established.

The two experiments must not be treated as directly comparable because their evaluation partitions differ. Neither establishes independent field performance or deployment readiness.
