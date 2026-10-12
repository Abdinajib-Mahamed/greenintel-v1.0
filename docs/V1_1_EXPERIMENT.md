# GreenIntel v1.1 experiment — Phase 1

Implemented on `feature/somali-voice-offline`. This is a presentation and session-state
experiment on the existing v1.0 classifier. No TTS code, packages, model downloads,
dependency changes, training or new agronomic advice were introduced.

## Files

- Added `translations.py`, `tests/test_translation.py`, `tests/test_offline.py` and this document.
- Modified `app.py` and `weather_ui.py` only.
- README, theme CSS, dependencies, model artifacts, inference, preprocessing,
  prediction policy, Grad-CAM implementation, weather service/rules, training reports,
  historical validation evidence and existing test files remain unchanged.

## Language behavior

English is the default. The sidebar offers English and Soomaali. English source
text acts as the translation key and fallback when a Somali key is missing.
The catalog covers Home, screening instructions, confirmation, results, Grad-CAM
explanation/disclaimers, guidance, weather, warnings and About content.
Previously mixed Somali/English disease guidance now has an English translation
and Somali presentation of the same advice; scientific and chemical names remain.

The model's identifiers remain exactly `Blight`, `Common Rust`, `Gray Leaf Spot`,
`Healthy`, in that order. Somali labels are presentation only. The weather engine
always receives the original identifier. Numeric scores and units are unchanged.
Weather explanations translate the existing reason and its recorded counts; they
do not reassess risk. Unknown future explanations fall back to English.

Streamlit 1.44 includes labels in widget identity. Upload/camera widgets therefore
keep stable internal labels with translated visible headings. Navigation, city
and confirmation values are preserved explicitly across translated-label reruns.
Some built-in Streamlit controls (for example Browse files, drag/drop and camera
permission UI) remain in the framework/browser language. No frontend patching was added.

## Accepted-result lifecycle

Only a result accepted by the existing policy is saved in the current Streamlit
session. It contains an exact copy of the float32 probability vector, original
class index, compatibility identity and the generated Grad-CAM object.
Language switching re-renders this state without calling inference or generating
another attention map. A failed optional attention-map attempt is also remembered;
an explicit new Predict action retries it.

The compatibility identity includes the active upload/camera source, SHA-256 of
image bytes, model/metadata signatures (including content hashes), policy-file
SHA-256 and original class order. The result is discarded when:

- Image bytes or the active camera/upload source change, or the image is removed.
- Maize confirmation is revoked; a new image/source also resets confirmation.
- Model/metadata or policy identity changes, or the model cannot load.
- Image quality fails or a new Predict action starts (including failed/abstained predictions).

Reconfirming alone never restores a discarded result or triggers inference.
State is session-local, not persisted to disk or shared across users. Browser
session loss or server restart loses it. Navigating away may also clear upload
widgets under Streamlit's normal widget lifecycle, requiring upload/confirmation again.

## Weather failure and recovery

There is no generic internet detector. Open-Meteo failure is reported as a weather
service limitation, not proof that all internet access is down. English message:

> Live weather is unavailable. Maize screening still works, but weather-based disease favorability requires a connection to the weather service.

Somali message:

> Xogta cimilada tooska ah lama heli karo. Baaritaanka caleenta galleydu wuu sii shaqaynayaa, laakiin qiimeynta xaaladaha cimilada ee cudurka u roon waxay u baahan tahay isku-xir adeegga cimilada.

Image results, model score, Grad-CAM and guidance render independently of weather.
There is no synthetic weather fallback. Custom city without coordinates retains
its separate explanatory message. The Refresh weather control reruns the weather
display without repeating image prediction or Grad-CAM.

The existing successful-response cache remains at 600 seconds, with its existing
city-coordinate key, retrieval timestamps and freshness validation (900 seconds,
plus the existing future-timestamp guard). Cached valid weather may still be shown
during a connection failure, with its original retrieval time. Refresh respects
this cache; it does not force a new request while valid cached data exist. Failures
are not cached as forecasts. Each render uses the currently selected city and
saved original disease identifier, preventing an old city/class assessment from
being reused. There is no background recovery poll; rerun or Refresh weather retries.

## Verification — 2026-10-12

Tests use the existing `.venv` and unchanged dependencies. Each suite runs in a
separate Python process to isolate Streamlit resource caches used by test mocks:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_contract.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_gradcam.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_prediction_policy.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_ui.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_weather.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_translation.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_offline.py
```

Existing v1.0 suites: contract 6, Grad-CAM 7, policy 5, UI 2, weather 21 — all
41 passed unchanged. New translation tests: 4 passed. New offline/session tests:
12 passed. Final total: **57 passed, 0 failed**. New suites cover localization/default/fallback, stable class
identifiers, language switches, exact probability preservation, image/source/removal,
confirmation and artifact/policy invalidation, weather failure/recovery, current-city
selection, stale weather rejection and optional Grad-CAM failure.

The real local-model offline test blocks HTTP requests, runs the actual classifier
and Grad-CAM through the app, compares their outputs to direct local execution,
and verifies that only weather fails. Synthetic fixtures in other tests are software
test inputs, never user-facing fallback data or evidence of field accuracy.

The separately executed real-image regression used the existing local `images.jpg`
from the prior successful run. Before/after arrays were compared with
`numpy.testing.assert_array_equal`, not a rounded-score comparison:

```text
Class: Gray Leaf Spot
Displayed score: 99.84%
Probabilities in original class order:
[0.0016036912566050887, 0.000022836589778307825,
 0.9983672499656677, 0.000006178772309795022]
Maximum absolute probability difference: 0.0
Maximum absolute Grad-CAM heatmap difference: 0.0
Maximum absolute overlay pixel difference: 0.0
```

Before/after SHA-256 checks:

```text
maize_disease_detection_model.keras
45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80
gradcam.py
e684faf5b4fb4d8928725ab1bf3832cec0925c5ac50ea1d57f9e9bb3f9546d0c
weather_risk.py
1dd5ebbf6998fb18478eceec9bb4f8760c1dec18c2b58f272f5cb472237c7ed9
```

The remaining protected inference/policy/weather-service files and all original
test files were also hash-compared and unchanged. Existing weather tests verify
rule boundaries, sequence durations, missing-data handling and caching. The new
UI checks verify that language changes leave the assessment and internal disease
identifier unchanged. These are regression checks, not new model validation claims.

## Remaining limitations

- Somali translations need review by Somali-speaking farmers and agricultural
  extension workers, especially disease terminology and guidance. No new advice
  or efficacy claims were added.
- Offline screening requires the Streamlit server, installed Python environment
  and trained artifacts to be available locally (or over a reachable LAN).
  A disconnected browser cannot run a remotely hosted Python classifier.
- Camera availability depends on browser permissions and a supported secure context.
- TTS/audio is deliberately absent. No PyTorch, Transformers or speech assets were installed.
- Current v1.0 accuracy, uncertainty and field-validation limitations still apply.
  Network-failure tests simulate service loss; no new live-weather availability or
  field-performance claim is made.
