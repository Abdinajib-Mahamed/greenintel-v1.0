# Model card: completed maize MobileNetV2 run

Completed UTC: 2026-10-07T05:50:46.687562+00:00
Selected checkpoint: fine_best
Held-out image-level accuracy: 0.9619377162629758
Full per-class metrics: training_reports/test_metrics.json

Input: 256 x 256 RGB float32 [0,255]; model includes [-1,+1] normalization.
Output: 0 Blight (Northern Leaf Blight), 1 Common Rust, 2 Gray Leaf Spot, 3 Healthy.
Blight here is not an umbrella diagnosis for all blights.
Source: unaugmented PlantVillage maize raw/color; immutable revision, deduplication
and split manifests recorded. No PlantDoc or field training is claimed.
Intended use: educational/research classification and portfolio demonstration.
Not validated for operational crop diagnosis or non-maize inputs.
Design: held-out image-level test set; validation-only model selection; exact
duplicates excluded. Same-leaf/plant and background leakage may remain.
Next studies: grouped splits, independent field evaluation, unseen-input rejection,
calibration and subgroup/error analysis. See README.md for the full limitations.
