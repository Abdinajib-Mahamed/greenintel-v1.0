# GreenIntel v1.2 field-model development plan

Date: 2026-10-15 (Africa/Nairobi). Status: proposal only; collection, downloads,
training, deployment and model replacement are not authorized by this document.

## 1. Protect the completed v1.1 state

Current branch: `feature/somali-voice-tts`; HEAD `3c1efbc` (Phase 1).
The completed voice work is still uncommitted. Inspection and tests do not create
a recovery checkpoint. Obtain approval for a scoped v1.1 commit before v1.2 work.
Do not use blanket staging: the unused uncertainty clip and this v1.2 plan should
not enter the v1.1 implementation commit.

Fresh verification: **88 passed, 0 failed**, separate processes in the current
TensorFlow environment: contract 6, Grad-CAM 7, policy 5, UI 2, weather 21,
translation 4, offline 12, TTS 13, latency 13, farmer voice 5.
Exact primary/detailed Somali wording, absence of weather/technical terms in voice,
local-clip selection, cache reuse, failure recovery and English behavior pass.
`docs/FARMER_LANGUAGE_REVIEW.md` exists and retains provisional human-review status.
Four active clips match their manifest SHA-256 values: Blight 8.678 s, Common Rust
7.334 s, Gray Leaf Spot 8.358 s, Healthy 7.894 s. No audio was regenerated.

Disease-model SHA-256 freshly verified:
`45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80`.
Protected references inspected:

- `main`: `eb21d7000a6e094041d2ebd476b5e216f5cc93f6`
- `backup/v1.1-phase1`: `3c1efbc75de0bb833a4e7816ce32664fb6057e3f`

### Proposed v1.1 commit contents

Modified tracked files: `.gitignore`, `app.py`, `translations.py`, `weather_ui.py`,
`docs/V1_1_EXPERIMENT.md`.

New source/docs/tests: `speech_summary.py`, `tts_service.py`, `tts_worker.py`,
`tts_clips.py`, `requirements-tts.txt`, `scripts/setup_tts.py`,
`scripts/prepare_tts_clips.py`, `scripts/benchmark_tts.py`,
`scripts/benchmark_tts_latency.py`, `tests/test_tts.py`,
`tests/test_tts_latency.py`, `tests/test_farmer_voice.py`,
`docs/FARMER_LANGUAGE_REVIEW.md`.

New required assets under
`assets/somali-voice/8ddd841a6b4303b2bf778ea8ce93ea2ef349d182/`:
`manifest.json`, `blight.wav`, `common-rust.wav`, `gray-leaf-spot.wav`, `healthy.wav`.
Retain existing model/source/license attribution and experimental non-commercial
restrictions. The installed MMS weights are not part of this commit.

### Exclude from that commit

- Already ignored: `.venv/`, `.tts-venv/`, `.tts-models/`, `.tts-benchmark/`, Python
  caches, existing local dataset directories, secrets, temporary logs/archives.
- `assets/somali-voice/8ddd841a6b4303b2bf778ea8ce93ea2ef349d182/uncertainty.wav` is
  **untracked, not currently ignored**, unused and absent from the active manifest.
  Leave it unstaged; propose a later approved removal or exact ignore rule. Do not
  ignore the entire voice directory because four active clips are required.
- This planning document belongs to a separate later planning commit, not v1.1.
- `data_v1_2/` is **not yet ignored**. Before acquiring data, approve an ignore rule
  for raw data, generated checkpoints and run outputs, while retaining small
  manifests/configs/reports in version control. No ignore rules changed today.

After approval: make a reviewed v1.1 checkpoint, record its exact SHA and optionally
an approved immutable release tag. Only then create a proposed
`codex/v1.2-field-model` branch from that checkpoint. No branches/tags created now.

## 2. Problem and evidence limits

The existing classifier is trained on controlled PlantVillage images. The target
problem is dependable screening of close-up maize leaves in real farms, with a
separate gate for unsupported inputs. Localization and audio do not establish field
accuracy. Avoid allowing a confident four-class answer to imply that an arbitrary
input is maize or that an unsupported disease belongs to a supported class.

Repository evidence, not new field evaluation:

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| `MODEL_CARD.md`, `training_reports/test_metrics.json` | Image-level PlantVillage test: 578 images, accuracy 0.9619377163, macro-F1 0.9463542570 | Independent farm performance |
| Same report: Blight recall 0.9122/F1 0.9247; Gray Leaf Spot recall 0.8831/F1 0.8608; 13 Blight-to-GLS and 9 GLS-to-Blight errors | Existing controlled-test confusion worth investigating | A measured rate of those failures in farms |
| `MODEL_CARD.md` | Same-leaf/plant and background leakage may remain despite exact deduplication | Proof that group leakage has been eliminated |
| `V1_VALIDATION.md`, `prediction_policy.json` | Automatic validator removed; explicit maize confirmation; confidence threshold null; unsupported inputs may be confidently misclassified | Validated maize-gate accuracy or calibrated field uncertainty |
| `translations.py` About text | Reports earlier generic validators producing false rejections | A retained labeled validator test set or quantified false-rejection rate |
| `INSPECTION.md` | Historical missing-model mock returned Healthy 50%; it was removed | A current model failure; do not present that old behavior as current evidence |
| Existing `images.jpg` regression and software tests | Stable prediction/Grad-CAM behavior | Expert ground truth or field diagnostic validity for that image |

No structured, expert-labeled current field-failure corpus or current field error
rate was found in the inspected project. User-observed failures should become an
auditable failure log before drawing conclusions. Do not invent examples, diagnoses,
counts or accuracy claims. Required failure record: original image/hash, consent and
rights, capture context, immutable model/policy versions, predicted vector, expert
label and confidence, gate/quality decision, failure category and reviewer notes.
Known development failures belong in development data, not the final blind test.

## 3. Proposed structure (do not create yet)

```text
data_v1_2/
  disease/
    train/
    val/
    field_test/
  maize_gate/
    train/
    val/
    field_test/
```

Every disease split will contain explicit folders `Blight/`, `Common Rust/`,
`Gray Leaf Spot/`, `Healthy/`. Every gate split will contain `Maize Leaf/`,
`Other Plant/`, `Non-Plant/`. A manifest, not alphabetical folder discovery, fixes
class order. Planned code/config/manifests/reports live outside ignored raw-data
directories in a future dedicated v1.2 development area; no files other than this
plan are created now.

## 4. Dataset requirements and labeling

- Retain licensed, original-resolution images with provenance, collection consent,
  permitted uses and attribution. Strip personal information from public exports;
  keep exact farm coordinates/private records access-controlled.
- Collect target-region diversity across farms, seasons, cultivars, phones,
  lighting, backgrounds, viewing angles, disease severity and leaf age. Include
  healthy leaves under difficult lighting and realistic mild/early disease.
- Initial budgeting target, subject to feasibility/review: at least 500 unique
  plant groups per disease class for development and 100 independent plant groups
  per class for external testing; gate targets at least 500 development and 200
  external groups per class. These are proposed sampling floors, not sufficiency
  guarantees. Determine final sample sizes with clustered confidence-interval and
  subgroup power requirements before collection. Repeated photos do not raise the
  count of independent plants.
- Use at least five development farms and three unseen external farms if feasible,
  with multiple devices and an independently collected season/time block. Publish
  gaps rather than claiming geographic or seasonal generalization without coverage.
- Two independent qualified reviewers label disease images; adjudicate disagreements.
  Record evidence method and diagnostic confidence. Escalate ambiguous cases for
  appropriate expert confirmation; a photograph alone is not pathogen proof.
- `Blight` means **Northern Leaf Blight only**, as the original source folder proves.
  Internal order remains `[Blight, Common Rust, Gray Leaf Spot, Healthy]`.
- `Healthy` means no supported disease signs confirmed by the review protocol,
  not guaranteed absence of all disease. Do not force mixed infection, other
  disease, nutrient stress, insect damage or ambiguous leaves into the four classes.
  Keep them in a separately annotated challenge/quarantine inventory. Do not add
  an undocumented fifth output or silently discard them from robustness reporting.
- Gate order proposed: `[Maize Leaf, Other Plant, Non-Plant]`. Maize Leaf means a
  recognizable real maize leaf suitable for the intended close-up task, regardless
  of supported disease. Other Plant includes other plant species and non-leaf
  plant material; mark maize stems/cobs as explicit subgroups. Non-Plant includes
  people, animals, objects, scenery without a target plant and display/screenshot
  captures. Mixed/ambiguous scenes are quarantined and tested as challenge inputs;
  reviewers must approve these boundary rules before labeling.
- Include hard gate negatives: similar leaves, grass, other crops, printed/digital
  leaf images, hands/backgrounds and blurred/partial subjects. A maize gate must
  not be treated as an unsupported-disease detector.

Metadata per item: stable ID, original path/hash, decoded-pixel hash, source/license,
farm/site, plant/leaf, capture session/date, device, reviewer/adjudication history,
label/confidence, severity/conditions, duplicate group, task eligibility and split.
Missing group identifiers imply grouping by a conservative source/session unit;
exclude unverifiable provenance from claims of independent external evaluation.

## 5. Deduplication, splitting and leakage prevention

1. Preserve immutable originals. Detect exact bytes with SHA-256 and decoded RGB
   duplicates after orientation handling; record exclusion decisions in a manifest.
2. Search near-duplicates (resizes, crops, recompression, video bursts) using
   perceptual similarity with human review. Do not assume a perceptual threshold is
   universally correct; validate it on representative examples and version it.
3. Build connected groups of duplicate families, plant/leaf, session and farm/source.
   Deduplicate and assign groups before any augmentation or training.
4. Use farm-grouped development train/validation allocation, approximately 80/20
   where feasible. Preserve class/severity coverage without breaking group isolation.
   Use grouped folds inside development data if one split is unstable.
5. Reserve external field_test from unseen farms/collection campaigns before
   development. An independent custodian locks labels and an immutable manifest.
   No threshold tuning, calibration, checkpoint selection or error-driven edits
   use that set. After inspection drives changes, treat it as historical evidence
   and obtain a new untouched final cohort.
6. Apply the same split/group registry across disease and gate tasks: an image or
   related plant/farm used for either model's training must not enter either final
   external test. Check overlap against original PlantVillage training manifests
   and all borrowed sources; augmented copies stay in their parent's split.
7. Do not learn normalization, sampling, class weights or calibration parameters
   from external test data. Separate curated labeled unknown-input challenges from
   the four-class scores, and report end-to-end failures on them.

## 6. Proposed augmentation and disease fine-tuning

No training now. Keep the production inference and model untouched throughout
experiments. Use a separate reproducible TensorFlow training environment/config.

- Begin with the current frozen v1.0 model evaluated on adjudicated development
  data as the baseline. Also retain the original controlled test as a compatibility
  benchmark; it has already been inspected and is not new external evidence.
- Proposed candidate: MobileNetV2 with four outputs in the existing order and the
  existing 256x256 RGB/raw-float input contract and in-model normalization. Never
  normalize twice. Copy a baseline artifact into a separately named experiment;
  do not save over the current model. Record initialization SHA and random seeds.
- First train the candidate head with the backbone frozen; then selectively unfreeze
  upper blocks at a smaller learning rate. Keep batch-normalization statistics
  frozen initially. Proposed starting search: head LR 1e-3/1e-4, fine-tuning LR
  1e-5/1e-6, modest batch sizes fitting measured hardware memory. These are trial
  configurations, not approved optimal settings. Choose via grouped validation
  macro-F1 and minimum class recall, with early stopping and retained checkpoints.
- Train-only bounded flips/rotation, mild scale/crop and lighting/contrast variation;
  modest blur/compression only when label remains recognizable. Review augmented
  samples with a domain reviewer. Avoid extreme color changes, lesion-erasing crops
  and synthetic disease generation. Record all augmentation configuration and seeds.
- Compare field-only and licensed controlled-plus-field mixtures on the same
  validation groups. Use train-derived class weighting/sampling where needed; do
  not balance by copying near-duplicate images into evaluation sets.
- Estimate calibration/abstention on validation data or a reserved development
  calibration subset. Keep current production policy unchanged until explicit
  approval of a versioned candidate policy and its coverage/error tradeoff.

## 7. Proposed separate maize-leaf gate

Train a lightweight three-class MobileNetV2 candidate separately from the disease
classifier. Its job is input eligibility, not disease diagnosis. Record its own
preprocessing, class map, calibration, thresholds and failure behavior. Optimize
maize recall while controlling false acceptance of Other Plant and Non-Plant.
Select thresholds using validation only, including an explicit uncertain outcome
in decision logic without silently changing the three-class training ontology.

Evaluate in shadow mode before proposing enforcement: log gate decisions while
retaining existing confirmation/prediction behavior. A later integration proposal
must define pass/reject/uncertain handling, UI text, offline loading failure and
state invalidation. Do not quietly reintroduce the previous false-rejection problem.
Gate failure must be explicit; whether to fall back to manual confirmation or stop
screening requires approval. Test disease recall including losses from gate rejection.

## 8. Metrics and proposed acceptance gates

Report per-class precision/recall/F1/support, macro-F1, balanced accuracy, ordinary
accuracy and confusion matrices. Report disease-to-Healthy misses, each disease
pair confusion, severity and farm/device/lighting subgroup performance. Include
calibration/reliability, Brier score, ECE with declared bins, coverage versus
selective error, unsupported-input false acceptance, gate false rejection and
end-to-end performance. Give 95% uncertainty intervals clustered by farm/plant;
with too few groups, explicitly withhold strong generalization claims.

Provisional engineering thresholds for human approval **before** final test access:

- Disease external macro-F1 >=0.90; recall >=0.90 for each disease class; Healthy
  precision >=0.95; report lower confidence bounds and require disease-recall lower
  bounds >=0.85 and Healthy-precision lower bound >=0.90. A small/inconclusive
  sample does not count as a pass.
- Candidate external macro-F1 improvement over current model >=0.03 absolute, with
  paired farm/plant-bootstrap 95% interval excluding zero; no disease recall drops
  >0.02 absolute. If baseline is already near ceiling, revise criteria through
  explicit review before opening the locked final test, not after seeing results.
- Original controlled-test accuracy drop <=0.01 absolute from 0.9619377163, alongside
  per-class regression review. Do not optimize repeatedly against that test.
- Gate maize recall >=0.98; false-acceptance rates <=0.02 separately for Other Plant
  and Non-Plant; require lower 95% maize-recall bound >=0.95 and upper false-acceptance
  bounds <=0.05. Measure end-to-end disease recall >=0.90 including gate rejections.
- Unsupported disease/ambiguous challenge outcomes, subgroup harms and high-confidence
  errors require explicit reviewer sign-off; passing aggregate numbers alone cannot
  approve deployment. Demonstrate declared validation-selected abstention behavior.
- All current 88 software tests remain applicable; keep v1.0 exact-output regression
  tests tied to its immutable artifact. Add separate v1.2 expected-output contracts;
  never rewrite historical evidence to imply new weights have identical predictions.
- On this machine, measure disease+gate warm p95 and peak memory without concurrent
  benchmarks. Proposed budget: warm combined latency <=2x the measured current
  classifier baseline and combined inference memory <=1.5x its measured baseline,
  with no OOM or speech-worker interference. Record cold startup/offline behavior.
- Verify Grad-CAM compatibility/finite maps for the candidate, metadata/class order,
  security/licensing, localization/voice mapping, cached-result invalidation and
  reproducible runs. Obtain farmer/agronomist review and explicit replacement approval.

These values are proposed release gates, not field performance claims, guarantees
or established agronomic safety thresholds. Failed or inconclusive gates mean keep
v1.0 active and continue experiments without quietly relaxing acceptance criteria.

## 9. Naming, release boundaries and rollback

Use separate identifiers, for example
`greenintel-disease-v1.2.0-rc01` and `greenintel-maize-gate-v1.2.0-rc01`.
Bundle each with model weights, artifact SHA, metadata, explicit ordered labels,
preprocessing signature, training code commit, dataset/split manifest hashes,
environment lock, evaluation report and policy version. Voice and weather versions
remain independent. Distinguish app v1.1 from its unchanged v1.0 disease artifact.

Keep candidates outside existing production paths. No overwrite of
`maize_disease_detection_model.keras`, `model_metadata.json`, policy or historical
training reports. Deployment selection, if later approved, must switch a verified
model/metadata/policy/gate bundle atomically and invalidate incompatible sessions.
Candidate probabilities will change by design; never present them as identical to
the old model. Weather remains a separate service/risk engine.

Rollback restores the approved v1.1 application checkpoint plus unchanged disease
model/metadata/policy and the previously approved gate setting (currently no learned
gate). Retain hashes and an offline restore package. Smoke-test image confirmation,
known regression, Grad-CAM, English/Somali narration, four local clips and weather
failure behavior. Roll back on class/preprocessing mismatch, operational failures,
unacceptable false rejection or adjudicated field-performance regression. Record
the trigger and preserve candidate evidence for investigation; do not edit reports.

## 10. Exact next step

Request approval for the explicitly scoped v1.1 commit above, excluding the unused
uncertainty clip and this plan. No staging or commit has been done. Once that
checkpoint is approved and recorded, propose the separate v1.2 branch and an
expert-reviewed field-failure capture/labeling protocol, data rights and acceptance
criteria. Obtain collection approval before collecting or downloading images.
No dataset directories, downloads, model training or production changes were made
in preparing this plan.
