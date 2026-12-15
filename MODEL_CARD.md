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

---

# Experimental v1.2e — candidate model card (local research only)

**Publication scope:** This is a documentation-only academic portfolio update to the public stable v1.0 baseline. The v1.1 and v1.2e features, candidate weights, audio assets, field datasets and associated development code described here are local research work, not included in this update. Installation instructions apply to v1.0 only.

## Intended use and version selection

Stable v1.0 is the default four-class maize-leaf screening model. v1.2e is an
opt-in research candidate, not a clinical or agricultural diagnosis, not approved
for field deployment, and not externally validated. Manual maize confirmation
and basic image-quality checks are not a learned crop gate.

## Model contract

| Model | Input | Output |
|---|---|---|
| Stable v1.0 | 256 × 256 × 3 | Four scores |
| v1.2e Stage 1 | 256 × 256 × 3 | Sigmoid P(Diseased) |
| v1.2e Stage 2 | 256 × 256 × 3 | Softmax: Northern Leaf Blight, Common Rust, Gray Leaf Spot |

Candidate inputs are raw RGB float32 values in [0,255], resized with bilinear
stretch after EXIF correction. Internal normalization is x/127.5 − 1.
Stage 1 values below 0.5 route to Healthy; above 0.5 route to Stage 2; equality is
Uncertain. Stage 2 maximum ties are Uncertain. Invalid values fail closed.
The boundary is not a validated abstention threshold.

Stage 1 and Stage 2 scores have different meanings. Stage 2 scores are conditional.
Do not multiply them or claim calibrated certainty. Healthy explanations use the
negative Stage 1 logit; specialist explanations use the selected disease logit.
Grad-CAM does not prove lesion location or explain the preceding routing decision.

## Artifact integrity and compatibility

The local stable model Git blob matches origin/main. The two candidate archives
and routing JSON match their recorded SHA-256 values. Exports use Keras 3.13.2;
the verified runtime uses TensorFlow 2.19.1 and Keras 3.9.2. Raw Keras loading of
Stage 1 fails on `quantization_config: null`. The existing compatibility loader
uses a temporary archive removing that null field only, preserving weights and
safe-mode loading. Real-model and Grad-CAM tests pass.

Candidate checksums are recorded in local `models/v1_2e/integration_metadata.json`, which is not included in this documentation-only update.

## Evaluation

Stable: PlantVillage image-level holdout (578 images), 96.19% accuracy,
macro-F1 0.9464; saved-prediction counts rechecked locally on 2026-12-15 (not fresh inference). Candidate: historical internal grouped holdout report, 86.07%
accuracy, macro-F1 0.8061; not independently reproduced in this audit.
External validation, dataset rights, original training provenance and candidate
evaluation linkage remain open. See `docs/EXPERIMENTAL_RESULTS.md`.

## Risks and limitations

Capture-condition shift, related-image leakage, disease-class overlap,
unsupported inputs, high-confidence mistakes, stage-routing error propagation,
and uncalibrated scores. No validated farmer impact or external field accuracy.
Candidate weights are not cleared for redistribution by this review.
