# GreenIntel v1.0 maize disease classification
GreenIntel is an AI-powered agricultural decision-support system designed to help smallholder maize farmers and agricultural communities screen leaf diseases and make informed crop-health decisions. The current v1.0 implementation remains research-stage.
**This completed training export contains model/metadata and measured reports.**
The Colab notebook performs real training and produces the deployable artifacts.

## Sida loo bilaabo (Somali)
Model-ka tababaran wuu ku jiraa mashruucan. **Dib ha u tababarin** si aad Grad-CAM u isticmaasho.
1. Fur ZIP-ka oo gal galka `maize_trained_project`.
2. Hubi in `app.py`, `gradcam.py`, `maize_disease_detection_model.keras` iyo
   `model_metadata.json` ay isku gal ku jiraan.
3. Ku rakib Python 3.11 ama 3.12, kadib PowerShell ku fur galka mashruuca.
   Isticmaal amarrada qaybta hoose si aad app-ka u bilowdo.
4. Fur **Check a Maize Leaf**, soo geli sawir caleen galley ah ama kamaradda isticmaal,
   dooro **I confirm this image contains a maize leaf.**, kadib guji **Predict**.
5. Saadaasha iyo dhibcaha hoostooda waxaad ka heli doontaa **Where the AI Focused** (Grad-CAM).
   Sawirka asalka ah iyo sawirka midabaysan ayaa is barbar muuqanaya.
6. Midabku wuxuu sharxayaa meelaha saamaynta ku yeeshay saadaasha model-ka;
   ma caddaynayo in meelahaas ay dhab ahaan cudur qabaan.
7. Dooro magaaladaada ka hor intaadan gujin **Predict**. Qaybta cimiladu waxay
   Open-Meteo ka keenaysaa xog cusub iyo saadaal saacad-saacad ah oo 72 saac ah;
   API key looma baahna, laakiin internet ayaa loo baahan yahay.
8. **Healthy** waa natiijada sawirka. Cimiladu weli waxay noqon kartaa mid cudur
   u roon mustaqbalka. Low/Moderate/High ma aha xaqiijin cudur.
9. Haddii xogta cimilada la waayo, **Live weather unavailable** ayaa muuqanaysa;
   xog been-abuur ah lama buuxinayo. Custom ma laha coordinates; dooro magaalo liiska ku jirta.
10. Haddii heatmap-ka ama cimiladu fashilmaan, saadaasha sawirka iyo talooyinku way sii shaqaynayaan.

## Grad-CAM update
The existing trained model and class order are unchanged. The attention map uses
`maize_common.prepare_image()` and the final nested MobileNetV2 convolution, `Conv_1`.
No new dependencies are required. See [GRADCAM.md](GRADCAM.md) for implementation,
checks, and limitations. Earlier inspection/validation reports describe prior work.

## Live weather and disease favorability
Weather comes from the [Open-Meteo Forecast API](https://open-meteo.com/en/docs),
using the selected city's existing coordinates, never device geolocation. It needs
no weather API key. Current modeled temperature, RH and precipitation are shown
with their timestamp and precipitation interval. The app requests hourly temperature,
RH, precipitation and precipitation probability, and assesses 72 full forecast hours.
Successful responses are cached per coordinates for 10 minutes; errors show
**Live weather unavailable** and **Risk uncertain**, with no sample fallback.
The existing Custom option has no coordinates and is explicitly unavailable.

The three compact panels are **Next 24 hours**, **24–48 hours**, and **48–72 hours**,
with exact city-local dates/times. They start at the next whole hour, rather than
mislabeling a partial calendar day as 24 hours. Details show each disease, reason,
temperature/RH range, precipitation total and highest available hourly precipitation
probability. That maximum is not the probability of rain over the entire period.

`MODEL_CARD.md`, the metadata source-folder mapping and existing guidance confirm
that **Blight is Northern Corn Leaf Blight**, caused by *Exserohilum turcicum*.
The classifier order remains **Blight, Common Rust, Gray Leaf Spot, Healthy**.
The separate `weather_risk.py` screen uses these source-backed favorable conditions:

| Disease | Temperature | Humidity / moisture screen | Consecutive duration |
|---|---|---|---|
| Northern Corn Leaf Blight | 64–81°F (17.8–27.2°C) | Rain >0 mm OR RH >95%, an unvalidated leaf-moisture proxy | CPN >6 h, implemented as 7 hourly samples |
| Common Rust | 60–76°F (15.6–24.4°C) | RH >95%, used as a dew/moisture proxy; leaf wetness is not measured | 6 hourly samples |
| Gray Leaf Spot | 80s°F, implemented as 80 ≤ °F <90 (26.7 to below 32.2°C) | RH >90% | At least 12 hourly samples |

**Category heuristics:** High means the combined conditions persist for the cited
duration; Moderate means some concurrent favorable samples occur, but the duration
is not met; Low means none match the combined conditions. No arbitrary intermediate
numeric risk score is invented. These categories, hourly continuity and use of
endpoint weather samples for hourly intervals are implementation heuristics, not
published/validated risk categories. Missing required values or hours produce
**Risk uncertain**. Forecast runs can continue across the three panel boundaries.
Common Rust hours above 80°F are described as suppressive; they do not cancel a
separate cool, humid episode. Values outside the cited favorable bands do not prove
that infection is impossible.

**Leaf wetness is NOT measured.** Rain >0 and RH >95% are explicitly documented
proxies; the RH choice for NCLB is a near-saturation engineering heuristic, not a
source-established NCLB threshold. Rainfall does not establish how long a leaf stays
wet; RH does not prove dew. Rain probability is displayed but is never counted as
rain or measured wetness. GLS uses high RH directly. Actual irrigation, canopy
microclimate, pathogen presence, variety, growth stage and residue are unknown.

For **Healthy**, the UI separates **Image prediction: Healthy** from
**Environmental disease pressure** across all three diseases. The summary takes
the highest disease level; if none is High and any disease is uncertain, the summary
is uncertain. This is preventive weather favorability, not evidence of current disease.

This is **not diagnostic certainty or a validated outbreak forecast**. No weather
model was trained or validated against local disease outcomes. Open-Meteo values are
weather-model estimates, not on-site observations. Data are attributed to Open-Meteo
under CC BY 4.0; its free endpoint is intended for non-commercial use under its
[service terms](https://open-meteo.com/en/terms).

Agronomic references (verified 2026-10-07):
- [Crop Protection Network — Gray Leaf Spot](https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn)
- [Crop Protection Network — Northern Corn Leaf Blight](https://cropprotectionnetwork.org/encyclopedia/northern-corn-leaf-blight-of-corn)
- [University of Minnesota Extension — Common Rust](https://extension.umn.edu/agriculture/crop-production/corn/common-rust-on-corn)

See [WEATHER.md](WEATHER.md) for implementation details, validation and limitations.

## v1.0 confirmation, quality and uncertainty
Both upload and camera require **I confirm this image contains a maize leaf.**
before inference. Confirmation resets when image bytes or input source change.
The camera image takes priority if both inputs contain an image, as before.
GreenIntel v1.0 uses explicit user confirmation because generic pretrained
validation approaches have not yet been demonstrated to reliably recognize real
maize-leaf inputs. The automatic validator and its obsolete tests were removed.
Confirmation does not establish species or diagnostic validity.

Quality checks decode the complete image using the existing EXIF/RGB reader.
Unreadable/corrupt files are blocked, as are images with either dimension <64 px.
For the remaining checks, Pillow converts to 8-bit grayscale and downsizes to fit
256 x 256 with bilinear interpolation, preserving aspect ratio and never upscaling.
Mean grayscale <10 (on 0–255) is extremely dark. Variance <2 of the interior
four-neighbor discrete Laplacian (up + down + left + right − 4 × center) is
extremely little sharp detail. An empty interior is also blocked.
These conservative engineering heuristics are not calibrated quality guarantees:
flat content can look blurred, and some bad images can pass. They perform no crop
recognition and do not change the image passed to the disease model.
Failures show the quality message and run neither inference nor Grad-CAM.

**Calibration is still required.** `prediction_policy.json` contains
`min_top_probability: null` by default. In this state confirmed, quality-passing
images receive the original model prediction, score, recommendation and Grad-CAM.
Outputs are labeled as model predictions / a research prototype, not diagnostic
certainty. Quality failures and unconfirmed images are still blocked.
Confidence-based abstention is not enabled by default because held-out errors can still receive very high softmax confidence; external calibration is required.

The configurable abstention mechanism is retained for future calibration.
Set this field to a finite number in [0,1] only after selecting
and evaluating an operating point on a separate representative calibration set.
When configured, accept iff the unrounded maximum of the original four softmax
probabilities is >= that value. Lower scores show **Prediction uncertain** and
the request for a clearer image, without a diagnosis, score, recommendation or
Grad-CAM. Nothing is renormalized or temperature-scaled.
Accepted results retain the original argmax, two-decimal percentage, recommendations
and Grad-CAM implementation. Missing/malformed configuration blocks result display.

Evidence inspected: `training_reports/test_predictions.csv` contains 578 labeled
four-class probability vectors (22 errors). Correct predictions have top scores
0.568105–1.0 (median 0.999300) and margins 0.136347–1.0 (median 0.998817).
Incorrect predictions have top scores 0.499889–0.988582 (median 0.772798) and
margins 0.013049–0.977176 (median 0.548192). Their overlap illustrates why a high
score alone is not a reliability guarantee. Training histories contain aggregate
validation metrics, not per-image calibration predictions. This is an already-used
PlantVillage test set, with no field or unsupported-input examples or selected
acceptable error target. It is insufficient to claim a validated reliability
threshold. No numerical acceptance threshold was inferred from test performance.
High softmax scores can still be wrong or out of scope even after calibration.

Future versions should evaluate a dedicated lightweight CNN / transfer-learning
validator trained specifically on **Maize leaf, Other plant, Non-plant**. Future
research includes this dedicated crop validation CNN, out-of-distribution detection,
confidence calibration and a larger field-image evaluation dataset. No validator
accuracy is claimed and no such model is included in v1.0.

## Install and run (Windows PowerShell)
~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~
Linux/macOS: use python3.12 -m venv .venv, then .venv/bin/python instead.
Python 3.13 is not the target for this pinned environment.
TensorFlow 2.19.1, Keras 3.9.2, NumPy 1.26.4 and Pillow 11.1.0 are shared with Colab.
Native Windows CPU inference is supported; use Colab GPU for training.
Do not rename an old .h5 model to .keras or fabricate metadata for unknown weights.

## Model and reproducibility
- Exact order: **Blight, Common Rust, Gray Leaf Spot, Healthy**.
- Original unaugmented PlantVillage raw/color maize images at immutable revision
  7f7ecc7e1eaca78107e3affe7cb5abd9427e139a. Git sparse checkout downloads maize
  folders. No augmented dataset or PlantDoc images are mixed in.
- Raw-byte SHA-256 and decoded RGB pixel SHA-256 deduplication before splitting.
  Conflicting duplicate labels/corrupt images stop the run for investigation.
- Per-class deterministic split: about 70% training, 15% validation, 15% test, seed 42.
  Rounding and deduplicated counts are recorded. File/pixel overlap is asserted absent.
- Shared Pillow EXIF correction, RGB, bilinear resize/stretch to 256 x 256;
  float32 [0,255]. Rescaling to [-1,+1] is inside the saved model; do not normalize twice.
- ImageNet MobileNetV2 frozen backbone followed by fine-tuning of the last 30 layers,
  frozen BatchNormalization, low fine-tune learning rate. Training-only random
  flip/rotation/zoom/contrast and dropout; class weights computed from training only.
- Early stopping, best checkpoints, LR reduction and CSV histories in both stages.
  Final checkpoint selection uses validation loss, never test performance.
- Test accuracy, per-class precision/recall/F1/support, macro/weighted scores,
  confusion matrix and individual predictions are exported from held-out real images.
- Serialization and the app loader are verified on real validation images.
  Seeds and deterministic TensorFlow ops improve reproducibility; hardware/library
  differences can still affect results. The complete environment is recorded.

## Optional local training
Install Git and use a suitable TensorFlow machine.
~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-training.txt
.\.venv\Scripts\python.exe train.py --output runs/experiment_01
~~~
Use a new output directory per run. Interrupted runs retain checkpoints; automatic
resume is not implemented. Colab files exist only for the runtime lifetime until
downloaded. For long runs, set the output directory on mounted Google Drive.

## Export contents
The source ZIP includes the existing app, shared preprocessing/validation, training
script, self-contained notebook, complete copyable cells, tests and documentation.
Completed training additionally produces:
- maize_disease_detection_model.keras and matching model_metadata.json
- test_metrics.json, test_predictions.csv, confusion_matrix.png
- split_manifest.json, split_counts.json, duplicates_removed.json, class_weights.json
- training_history.json, learning_curves.png, model_summary.txt, environment.txt
- best head/fine-tune checkpoints (retained in the run directory)

The Colab download places model/metadata at the app root and reports under
training_reports/. Checkpoints and source images are excluded to reduce ZIP size.
A SHA-256 match binds metadata to an export; it is not independent proof of training
quality. Publish audit reports and completed notebook outputs alongside your claims.

## Evaluation limits
This is an image-level benchmark, not field validation. Exact duplicates are removed,
but near-duplicates, different views of the same leaf/plant, and shared backgrounds
can cross splits and inflate results. The upstream repository provides leaf-grouping
resources; a future experiment should use verified leaf/plant groups, followed by
farm/location/season-disjoint external testing.
PlantVillage differs from field phone photos: lighting, backgrounds, occlusion, mixed
infections and unseen diseases. Only four classes are supported; even non-maize inputs
can receive confident predictions. Softmax scores are uncalibrated and do not certify
plant health. Do not repeatedly tune on this test set; retain new external data.

## Application pages
Navigation: **Home → Check a Maize Leaf → Disease Guide → About GreenIntel**.
Home explains the farming problem, intended communities, practical benefits and
how to start. Check a Maize Leaf preserves upload, camera, maize confirmation,
quality checks, AI screening result and model score, Grad-CAM, existing guidance,
and Open-Meteo weather context. Disease Guide reuses the existing guidance for
Blight, Common Rust, Gray Leaf Spot and Healthy without running analysis.
About GreenIntel explains the purpose, technical system, evaluation, limitations
and future work. Contact details appear at its bottom: Abdinajib406@gmail.com.
Contact is not a navigation page; there is no sending form or chatbot.

The dark theme, CSS animations and hover effects are unchanged. Model and Grad-CAM
resource caching is preserved. Home, Disease Guide and About GreenIntel do not
load the model, run inference or request weather. No dependencies were added.

## Checks
~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_prediction_policy.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_contract.py -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_gradcam.py -v
~~~
Engineering fixtures test preprocessing, deduplication/splits, missing artifacts,
metadata mismatch and invalid outputs. They are not disease training/evaluation.
See V1_VALIDATION.md for this release's checks and limitations. Older inspection,
validation and Grad-CAM reports describe historical work, not the v1.0 policy.

## Master's/GitHub next steps
After training, attach measured reports, data revision, split manifest, model card,
and screenshots. Explain the constant-output bug and its fail-closed fix.
Compare this baseline with grouped splits and local field data. Report actual run
metrics only. Store model binaries in release assets or suitable large-file storage.

## Primary references
- Dataset/citation: https://github.com/spMohanty/PlantVillage-Dataset
- Mohanty, Hughes & Salathe (2016): https://doi.org/10.3389/fpls.2016.01419
- Preprocessing: https://www.tensorflow.org/api_docs/python/tf/keras/applications/MobileNetV2
- Transfer learning: https://www.tensorflow.org/tutorials/images/transfer_learning

Dataset images are not redistributed here; check upstream terms before redistribution.
