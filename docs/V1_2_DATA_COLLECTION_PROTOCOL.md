# GreenIntel v1.2 field-data collection protocol

Date: 2026-10-15. Branch: `feature/v1.2-field-model`.
Phase 1: design and templates only. No images collected/downloaded, training run,
dataset directories created, or production model/application changes authorized.
This document refines the earlier field-model plan; targets below are collection
budgets, not accuracy guarantees or deployment approval.

## 1. Purpose and collection priority

Build two separate datasets: four-class maize disease classification and a
three-class maize-leaf input gate. The goal is dependable performance on real farm
images, including challenging supported leaves and unsupported inputs. The gate
must not decide which disease is present.

Collection priority, based on the user's observed behavior and development needs:
1. Northern Leaf Blight field diversity.
2. Gray Leaf Spot field diversity.
3. Healthy real-field diversity.
4. Common Rust field diversity.

This order is not a quantified ranking of field errors. We do not yet have a formal
labeled external field evaluation set. Historical PlantVillage metrics and the
images.jpg regression are not measurements of external field accuracy. Establish
an adjudicated failure log; known development failures cannot become a blind test.

## 2. Disease classes and eligibility

Explicit class order: `Blight`, `Common Rust`, `Gray Leaf Spot`, `Healthy`.
Display/collection name Northern Leaf Blight maps only to internal `Blight`, as
documented by the original PlantVillage source folder in `maize_common.py`.
Never use Blight as a catch-all for other blights or damage.

An eligible disease image has a real maize leaf with an identifiable target,
enough visible detail to support a reviewed label, traceable provenance and rights.
Capture labels must not be guessed from model predictions. The examples below are
photographic scenarios, not a visual diagnostic key. Expert review must distinguish
the disease; familiar-looking lesions alone do not establish pathogen identity.

| Class | Valid close-up example | Valid medium-distance example | Exclude from this class |
| --- | --- | --- | --- |
| Northern Leaf Blight (Blight) | Expert-supported target maize leaf with visible affected and surrounding tissue | Same supported condition on a clearly identifiable target leaf with farm context | Other/unspecified blight, unsupported disease, ambiguous damage, mixed infection without a single defensible label |
| Common Rust | Reviewed target leaf showing enough detail to support Common Rust | Target leaf remains large/sharp enough for reviewer agreement despite surrounding crop | Other rust, unconfirmed spots, dirt mistaken for symptoms, mixed/uncertain disease |
| Gray Leaf Spot | Reviewed target leaf with adequate detail and surrounding tissue for Gray Leaf Spot labeling | Clearly identifiable affected leaf with real crop background | Other leaf spots, ambiguous Blight/GLS cases, insect/nutrient damage mislabeled as disease |
| Healthy | Reviewed field leaf with no disease signs under the protocol, including benign variation | Identifiable healthy target leaf in a real plant/canopy | Unfamiliar inputs, unsupported disease, unexplained stress/discoloration, poor visibility, or uncertainty treated as Healthy |

For EACH disease class, deliberately collect:

- Close views of the target leaf and medium views with the target still identifiable;
  distant whole-field views with no labelable target go to review/challenge inventory.
- Single-leaf views and multiple-leaf views where one target is unambiguous. Record
  target coordinates/description. Mixed labels across visible leaves require review;
  do not attach a confident single-image label arbitrarily.
- Real backgrounds: canopy, soil, hands holding the leaf, neighboring crops and farm
  materials. Avoid class-specific backgrounds or always using a particular hand/device.
- Sun, shade, overcast, backlighting and natural shadows, retaining labelable detail.
  Unreadable glare, darkness or blur is not a training positive just for diversity.
- Several phone/camera models, operators, orientations and angles; record them.
- Early/mild, moderate and severe symptoms, plus partially damaged leaves where the
  disease remains supportable. Record severity independently from disease certainty.
  Do not infer mild disease from uncertain evidence or severe disease from any damage.
- Several farms, plants, growth stages, seasons/capture dates and cultivars where known.
  Avoid collecting all examples of a class on one farm or with one phone.

Healthy sampling must include dusty leaves, natural discoloration, old leaves,
shadows, different angles and minor non-disease damage, but only when reviewers
support the non-disease interpretation. Record each condition. Unexplained yellowing,
senescence versus disease ambiguity, suspected nutrient stress and unfamiliar lesions
remain REVIEW_NEEDED. Healthy is an image-limited reviewed label, not a guarantee of
plant health. Its severity is `none`; do not invent mild/moderate/severe Healthy cases.

Severity values: `early_mild`, `moderate`, `severe`, `none`, `unknown`.
Before labeling, experts should agree on class-specific severity examples and a
written rubric; record `severity_rubric_version`. Until then use `unknown`, not
unsupported numerical lesion thresholds. Aim for substantial early/mild coverage
instead of collecting only obvious severe cases.

## 3. Separate maize-leaf gate dataset

Explicit order: `Maize Leaf`, `Other Plant`, `Non-Plant`. Record disease labels
separately if known; a gate-positive maize leaf can have an unsupported disease.
Gate acceptance is not evidence that the four-class disease model can diagnose it.

| Gate class | Required coverage | Boundary handling |
| --- | --- | --- |
| Maize Leaf | Close maize leaf, field maize leaf, multiple maize leaves, young/mature/old leaves, healthy and diseased leaves, different backgrounds and lighting | A real recognizable maize leaf must be the intended target; unresolved tiny/occluded/mixed subjects need review |
| Other Plant | Tomato, sorghum, wheat, grass, beans and other crop leaves; diverse growth stages, close and medium views | Include hard lookalikes; record species if supported, otherwise unknown. Proposed non-leaf plant material subgroup includes maize stems/cobs without a target leaf; obtain reviewer approval of this boundary |
| Non-Plant | Soil, hands, tools, walls, sky, clothing, paper and random objects as the actual subject | A hand holding a target maize leaf remains Maize Leaf. Soil behind an identifiable leaf is background, not the label |

Printed leaves, screenshots and screen photographs are proposed `Non-Plant`
presentation negatives, flagged with capture_type. Link them to the original-image
duplicate group, even if assigned a different gate label. Review this boundary
before collection. Ambiguous mixed scenes are REVIEW_NEEDED, not forced negatives.
Collect natural hard negatives, not only easily separated studio objects. Track
subtypes so thousands of soil pictures cannot substitute for diverse negative classes.

## 4. Collection tiers

Targets below are accepted ORIGINAL FIELD images per class, with at most one
counted image per independent subject/group for these budgets. Additional views
can be useful but do not count toward the independent-sample target and stay grouped.
PlantVillage images and augmentations do not count toward these field targets.
Plants define plant groups; objects/scenes and capture sessions define negative groups.

| Tier | Per disease class | Per gate class | Suggested development / locked field-test groups per class |
| --- | ---: | ---: | --- |
| Minimum experiment | 300 (1,200 disease total) | 300 (900 gate total) | 240 development / 60 locked |
| Stronger target | 1,000 (4,000 disease total) | 1,000 (3,000 gate total) | 800 development / 200 locked |
| Long-term target | 3,000 (12,000 disease total) | 3,000 (9,000 gate total) | 2,400 development / 600 locked |

These totals count task memberships, not necessarily distinct images across tasks:
a maize image may belong to both tasks with the SAME global split assignment.
Minimum is for an exploratory experiment only, not replacement of the stable model;
it does not satisfy earlier proposed release sample floors. Stronger/long-term tiers
still require uncertainty estimates, subgroup coverage and human acceptance review.
More photos of one leaf do not create evidence about new farms or cameras.

Aim for at least three development and two independent external farms/sources at
minimum, five and three at the stronger tier, and ten and five plus independently
collected seasons at long term. These are coverage goals, not guarantees. Each class
needs multiple sources; if group isolation makes a split infeasible, collect more
sources instead of splitting the same farm to hit a percentage. Gate negatives need
independent object/scene/source sessions too. Track diversity quotas by class and
avoid confounding class with phone, region, background or source.

## 5. Label status and human review

| label_confidence | Definition | Training/evaluation eligibility |
| --- | --- | --- |
| CONFIRMED | Qualified reviewer supports the label and records diagnostic basis; corroboration/adjudication recorded when needed. Expert-confirmed is not automatically laboratory-confirmed | Eligible after quality/rights checks. Final locked disease test requires expert review and adjudication of disagreement |
| HIGH_CONFIDENCE | Traceable trusted published annotation or strong consistent review evidence, but less direct diagnostic confirmation | Provisional development eligibility after review; keep status visible and report separately. Not automatically final-test truth |
| REVIEW_NEEDED | Uncertain label, conflicting reviewers, suspected mixed disease, multiple diseases, unclear target, missing provenance/rights or labelable quality in doubt | Quarantine; no automatic training/validation/test assignment |
| REJECTED | Unusable quality, irrecoverable provenance/rights problem, or outside defined task scope after review | Exclude from curated learning/evaluation; retain audit record where lawful |

A trusted source is not a substitute for image-level annotation and usage rights.
Record exact publication/dataset revision, original annotation and verification basis.
Two independent reviewers should label disease candidates without seeing model
predictions; a qualified adjudicator resolves disagreement. Final-test labeling must
be independent of candidate outputs. Use diagnostic_basis such as expert_visual,
documented_source_annotation or laboratory_supported only when actually supported.

For mixed/multiple diseases, record candidate_labels and mixed_symptoms, leave class
blank while unresolved and retain a separate challenge inventory. Do not force a
four-class label or call it Healthy. A poor image that prevents labeling is rejected
for disease supervision; it may enter a separately reviewed quality challenge.
Gate and disease eligibility are independent but share provenance/split groups.
Record who changed a label, why, and the annotation version; never overwrite history
without an audit trail. Keep prior model predictions in a separate failure log, not
as ground truth. Expert availability, permissions and rubric agreement are collection
prerequisites, not assumptions already satisfied.

## 6. Metadata CSV schema

Template: `docs/templates/v1_2_image_metadata.csv`, headers only. One row represents
an image-task membership; `(image_id, task)` is unique. Reuse image_id for the same
original in both tasks and enforce the same global split. Use CSV quoting for commas
and UTF-8. Represent unknowns explicitly; do not invent identities or coordinates.

| Columns | Rules |
| --- | --- |
| image_id, filename, task, class | Stable opaque ID; relative path; task disease/maize_gate; class uses the exact internal names above, blank if unresolved |
| original_source, source_id, source_url_or_reference, source_revision | Source description and canonical provenance root ID; URLs/citations do not confer permission |
| license, rights_reference, consent_status | Exact license/permission evidence; unknown or refused rights blocks admission |
| country_or_region, farm_id, field_or_controlled | Coarse location, pseudonymous farm ID; field/controlled/unknown; do not publish personal/exact-location records |
| capture_type, capture_date, session_id, video_id, sequence_id | Capture type e.g. close_up/medium/video_frame/screenshot; ISO date; original session/video/sequence identities where applicable |
| device_id, camera_model, operator_id | Pseudonymous identifiers where relevant; unknown recorded, not fabricated |
| plant_id_or_group_id, leaf_id, subject_group_id, target_leaf_reference | Plant/leaf and object/scene grouping; target description or coordinates for multiple leaves |
| severity, severity_rubric_version, growth_stage, cultivar, lighting, background, damage_type | Coverage/label context; unknown permitted; Healthy severity none |
| label_confidence, expert_reviewed, diagnostic_basis, reviewer_ids, reviewed_at, annotation_version, adjudication_notes | Status enum above; expert_reviewed true/false/unknown; evidence, review and change history |
| candidate_labels, mixed_symptoms, quality_status, exclusion_reason | Pipe-separated candidate labels if unresolved; mixed true/false/unknown; quality acceptable/review/rejected |
| file_sha256, decoded_pixel_sha256, perceptual_hash, hash_method_version | Future computed identifiers, method/version and orientation/decoding contract; no invented hashes |
| near_duplicate_group_id, parent_image_id, global_split_group_id | Duplicate/derived ancestry and unioned cross-task group identity |
| split, split_manifest_version, ingested_at, notes | unassigned/train/val/field_test; immutable release version and ISO timestamp; structured decisions in notes |

Raw sensitive metadata belongs in access-controlled local storage, not Git. Version
the blank schema and sanitized data dictionaries/manifests separately; obtain privacy
review before publishing metadata even without images.

## 7. Duplicate and near-duplicate procedure (future work only)

1. Preserve original bytes and provenance. Compute SHA-256; identical files share
   an exact duplicate ID and one canonical training representative.
2. Decode with documented EXIF/RGB handling and hash dimensions plus pixels to catch
   metadata-only differences. Record method/library versions, not just hash strings.
3. Compute a versioned perceptual hash to flag resized/recompressed copies. Calibrate
   similarity thresholds on reviewed examples rather than choosing an untested cutoff.
4. Review flagged pairs/contact sheets and source histories for crops, screenshots,
   near-identical bursts and video frames. Whole-image perceptual hashing can miss
   crops/screenshots; future crop-aware checks and manual review must supplement it.
5. Record keep/exclude decisions and canonical parent IDs. Related but genuinely
   distinct views can be retained in the SAME split, never counted as independent
   plants. Screenshots and their originals retain linked groups across gate labels.
6. Audit against legacy PlantVillage train/validation/test manifests and every new
   source, across BOTH tasks. Resolve uncertain duplication before split freezing.

No hashes, expensive processing pipeline or image transformation is implemented in
this phase. File hashes alone cannot prove absence of near-duplicate leakage.

## 8. Leakage prevention and split policy

Create one global grouping registry for both datasets. Union records sharing any
original source/provenance root, farm, plant, leaf, session, video, sequence,
near-duplicate group or derivative parent. Every connected group gets exactly one
split. Follow transitive relationships; a renamed file or alternate download URL
does not create independence. No task may train on a group held out by the other.

For web/public datasets, canonical source_id identifies the original collection,
not its mirror or download site. Hold that source together. If source identity or
plant/session grouping is missing, use a conservative whole-source group; do not
claim independent evaluation based on unknown provenance. This may yield large
components: acquire additional independent sources, never weaken grouping silently.

Random image-level splitting can place different crops, consecutive frames or photos
of the same plant/background in train and test. The model can recognize that shared
context, making apparent accuracy higher than performance on a new farm.

Proposed allocations: reserve about 20% independent groups for locked field_test,
then about 80/20 of remaining groups for train/val (roughly 64/16/20 overall).
Prioritize source separation, class coverage and independent sample counts over
exact percentages. Training-only augmentation/oversampling occurs AFTER splitting.
Learn sampling weights, normalization and calibration on development data only.

- TRAIN: approved development groups; weights/head/fine-tuning may later learn here.
- VALIDATION: independent development sources; future model, hyperparameter,
  calibration and threshold selection only. No training examples or augmentations.
- LOCKED FIELD TEST: exclusively real-field target captures and realistic independent
  gate negatives, from held-out farms/sources/campaigns. No PlantVillage/studio
  positives or synthetic augmentation. Maintain reviewed labels, frozen image and
  manifest hashes, custodian access and a documented version.

Freeze the candidate shortlist, hyperparameters and evaluation script on validation
before test access. Evaluate that predeclared shortlist once on the SAME locked
test version; do not adapt candidates based on its results. No training, threshold
selection, calibration, model selection or sample replacement based on test errors.
If results inform another development cycle, preserve that test for historical
comparison and collect a new independently locked cohort for final confirmation.
Necessary annotation corrections require a documented new test version and rerunning
all compared candidates; never silently change the set to improve a score.

## 9. PlantVillage and augmentation role

Retain PlantVillage as a useful controlled-domain reference and supplemental
training source; do not present it as field evidence. Preserve its legacy split
manifests and old model reports. Use only eligible historical training images as
supplemental candidate training inputs; keep legacy evaluation images out of it.
Under strict new source grouping, PlantVillage remains one supplemental TRAIN-only
source for the new field split; its historical held-out benchmark is separate and
must be identified as a controlled, previously inspected benchmark.

For later approved experiments, compare field-only training against a field-majority
mixture. Proposed starting sampler: at least two reviewed field samples for every
one controlled sample, balanced within training classes/groups where feasible.
Cap per-source/per-plant contribution; tune the mixture using grouped field
validation, never locked field_test. If field data are insufficient, collect more
rather than replacing field diversity with many augmented PlantVillage copies.

Future realistic TRAIN-only augmentation: moderate pose/crop changes preserving
target and lesions, mild brightness/contrast/shadow variation and plausible camera
compression/blur. Have reviewers inspect examples. Do not synthesize disease signs,
erase diagnostic regions, apply extreme color changes or change labels. Augmented
descendants retain parent/group IDs and do not count as new independent images.

## 10. Per-image admission checklist

- [ ] Intended task and subject are identified; maize leaf visible for disease or
      Maize Leaf positives (correct negative subject for gate negatives).
- [ ] Target leaf is identifiable in close/medium or multiple-leaf images.
- [ ] Disease label and confidence status are supported; uncertainty is quarantined.
- [ ] Mixed symptoms and quality limitations recorded; no unknown-to-Healthy fallback.
- [ ] Original source, provenance root ID and original annotation are recorded.
- [ ] License/permission and applicable consent are recorded and compatible.
- [ ] Privacy checked; identifying metadata is handled appropriately.
- [ ] Severity/rubric, damage, lighting, background and capture/device context recorded.
- [ ] Farm/plant/object group, session, video/sequence and parent IDs recorded as applicable.
- [ ] Future exact/pixel/perceptual duplicate checks and manual near-duplicate review complete.
- [ ] Reviewer/expert/adjudication records and annotation version recorded.
- [ ] Global cross-task split group assigned; no leakage risk left unresolved.
- [ ] Locked test access/version rules respected; no test-derived tuning decision.

Uncompleted checks block movement from raw to reviewed/split-ready; the checklist
is not a claim that collection or processing has already occurred.

## 11. Proposed local layout (not created)

```text
data_v1_2/
  disease/
    raw/
    reviewed/
    train/
    val/
    field_test/
  maize_gate/
    raw/
    reviewed/
    train/
    val/
    field_test/
  metadata/
```

raw contains immutable acquired originals, including pending review; reviewed
contains eligible canonical items or manifest references. train/val/field_test
are frozen split materializations/references, not independent re-ingestions of the
same image. Their class folders use explicit mappings, not alphabetical inference.
metadata holds actual provenance, annotation history, duplicate decisions, global
group registry, split manifests and access records. Rejected/review-needed items
remain outside learning splits with status recorded; do not create fake image rows.

Git protection added: `/data_v1_2/` ignores the root local data tree, including its
real metadata. The intentionally versioned blank template stays under docs/templates;
documentation is not ignored. Later sanitized reproducibility manifests should be
placed outside the ignored tree only after privacy/license review. No data folders
or image contents are created in this phase.

## 12. Exact next action

Review this protocol and blank schema with a maize-disease reviewer/extension
worker and prospective collectors. Agree on diagnostic evidence, gate boundary
cases, severity rubric, permissions and independent source/site allocations.
Then request approval for a small collection/labeling pilot prioritizing Northern
Leaf Blight and Gray Leaf Spot, reserving independent test sources in advance.
Do not download, collect or train until that next phase is explicitly authorized.
