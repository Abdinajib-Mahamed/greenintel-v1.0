# GreenIntel — research report (academic portfolio research notes)

**Publication scope:** This is a documentation-only academic portfolio update to the public stable v1.0 baseline. The v1.1 and v1.2e features, candidate weights, audio assets, field datasets and associated development code described here are local research work, not included in this update. Installation instructions apply to v1.0 only.

## Motivation and question

The research prototype explores accessible image-based maize disease screening for
Somali and East African communities. Its central technical question is how a model
trained on controlled images behaves under new capture conditions, and how
uncertainty, explanations and input safeguards should communicate the limitations.

## Baseline

The existing README documents ImageNet-pretrained MobileNetV2, transfer learning,
training-only augmentation, class weighting, dropout and deterministic class-wise
image splitting of PlantVillage data after exact duplicate checks. The documented
test set has 578 images, of which 556 saved predictions were correct (locally rechecked 2026-12-15). High scores can occur on wrong predictions; the stable
policy does not enable an arbitrary rejection threshold by default.

## Field adaptation and leakage

The field-model plan and collection protocol describe source and consent records,
file and decoded-pixel hashes, perceptual similarity flags, manual review of
related images and single-split assignment of connected visual groups. Related
images can inflate image-level evaluation; grouping is intended to reduce this
risk. The protocol and tools exist, but their existence does not prove that the
reported candidate split is leakage-free.

The earlier project brief reports 617 images, 537 cross-split near-duplicate
pairs, 360 visual groups and a grouped split of 371/124/122
(train/validation/internal holdout). These are historical claims requiring the
original manifests, group assignment, audit configuration and evaluation records.
The uploaded documentation alone does not establish those counts or their
relationship to the candidate weights.

A local manifest check on 2026-12-15 found two 617-row manifests with train/val/locked_test counts of 368/122/127 but different file SHA-256 digests. Neither was linked to the historical grouped evaluation. See [experimental results](EXPERIMENTAL_RESULTS.md) for the digests and limitations.

## Experimental architecture

The v1.2e integration separates Healthy/Diseased routing from three-way disease
classification. Each model normalizes raw input internally. A separate
compatibility loader preserves the original weight bytes. The user explicitly
opts into the candidate; stable v1.0 remains the default. Engineering tests
cover real model loading, routing, Grad-CAM, integrity and rollback.

## Evaluation and limitations

The historical grouped-holdout candidate result is 86.07% accuracy and 0.8061
macro-F1, not independently reproduced. The stable image-level PlantVillage
accuracy is 96.19%; the evaluation sets differ, so these are not a head-to-head
improvement comparison. Common Rust and Gray Leaf Spot remain weaknesses in the
reported candidate results. External field validation is absent.

The weather module describes environmental favorability, not outbreak probability.
The bilingual UI and optional speech address accessibility, not model accuracy.
Grad-CAM highlights model-sensitive regions, not confirmed pathology.

## Reproducibility and future research

Recover original training/evaluation artifacts, split manifests and per-image
predictions; verify grouping and hashes; reproduce metrics using frozen models
and held-out labels. Future research should examine uncertainty measures under
capture shift, compare at matched validation coverage, and assess independent
test performance by disease and subgroup. Measure device runtime and memory
before claiming mobile/offline deployment readiness.

## Contribution and attribution

Abdinajib Mahamed identifies GreenIntel as his individual project and confirms responsibility for its technical development. This ownership statement is self-reported; it does not independently establish the authorship of individual code changes or the provenance of every experiment.
This is an internal project report, not a peer-reviewed publication.
