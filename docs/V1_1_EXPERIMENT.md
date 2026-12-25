# GreenIntel v1.1 experiment — Phase 1

> Phase 1 is preserved below as its implementation record. Phase 2 adds optional
> experimental speech; see the Phase 2 section at the end. Statements that speech
> is absent describe Phase 1, not the current Phase 2 branch.

> Current behavior: see **Latency optimization and disease-only voice** below.
> Earlier Phase 2 weather narration and per-request worker descriptions are historical;
> weather is now visual-only, and speech uses a persistent isolated worker.

> The 2026-10-14 farmer-wording update supersedes the earlier narration examples.
> Exact current messages and pending human review are in `FARMER_LANGUAGE_REVIEW.md`.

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

## Phase 2 — optional Somali speech

Branch: `feature/somali-voice-tts`. Neither `main` nor `backup/v1.1-phase1` is modified
or merged. No classifier, preprocessing, policy, Grad-CAM, weather-risk, existing
test, README, training-report or model-artifact changes are part of Phase 2.

### License and source

Backend: [Meta facebook/mms-tts-som](https://huggingface.co/facebook/mms-tts-som),
pinned revision `8ddd841a6b4303b2bf778ea8ce93ea2ef349d182`.
The model declares **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)**.
This backend is **experimental, non-commercial only and not approved for commercial
GreenIntel deployment**. The model license does not become commercial permission
through this integration. Retain Meta attribution and the downloaded model card;
the weights are not modified or committed. The UI also discloses the experimental
non-commercial restriction beside the voice feature.

### Separate optional environment

```text
.venv/                         Existing TensorFlow application; untouched
.tts-venv/                     Separate Python 3.12 CPU speech environment (ignored)
.tts-models/mms-tts-som/
  8ddd841a6b4303b2bf778ea8ce93ea2ef349d182/
    model.safetensors          One weights file; no duplicate pytorch_model.bin
    config.json
    tokenizer_config.json
    special_tokens_map.json
    vocab.json
    README.md                  Source model card / attribution
    manifest.json              Source, revision, license, sizes and asset SHA-256s
.tts-benchmark/                Local benchmark WAV/results (ignored)
```

Direct dependencies are pinned in `requirements-tts.txt`: CPU PyTorch 2.6.0+cpu,
Transformers 4.49.0, safetensors 0.5.3, NumPy 1.26.4 and psutil 7.0.0. No speech
packages are installed into `.venv`. Explicit setup, separate from normal runtime:

```powershell
.\.venv\Scripts\python.exe scripts/setup_tts.py --accept-noncommercial
.\.venv\Scripts\python.exe scripts/benchmark_tts.py
```

Setup alone accesses package repositories and the pinned Hugging Face revision.
The app never calls the installer. `tts_service.py` uses only the Python standard
library and invokes `.tts-venv` in a bounded subprocess. `tts_worker.py` alone imports
PyTorch/Transformers, verifies pinned local paths and asset checksums, and loads
with `local_files_only=True`, `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.
Missing environments/assets, dependency/import errors, corrupt output, subprocess
errors and timeouts leave the text result, Grad-CAM, guidance and available weather
visible. Error details are not shown to farmers. Temporary output WAVs are removed
after their bytes are read; successful audio remains only in that user's session.

### Narration and UI

Select Soomaali and use **🔊 Dhageyso Natiijada** near the accepted result. English
mode explains how to select Somali; it does not speak undisplayed translated advice.
`speech_summary.py` concatenates the same localized result label, diagnostic
disclaimer and existing guidance used on screen. Weather rendering returns its
visible city, period labels, favorability levels, period dates and limitation
disclaimer; failures return the visible unavailable message. Custom coordinates
retain their distinct explanatory message. There is no LLM, chatbot, new advice,
second weather assessment or change to the prediction.

Markdown emphasis is removed for speech; advice is never paraphrased. The worker
splits long input into bounded chunks to limit sequence memory. A worker-only random
seed stabilizes VITS sampling and cannot alter TensorFlow's random state.

Audio is stored inside the accepted-result session object. Its key covers image/
artifact/policy identity, class index, exact probability values, language and full
narration text (including guidance and weather). A language change, changed weather
summary/guidance or invalidated result discards old audio. Repeated listening reuses
the same WAV bytes without a new worker, inference or Grad-CAM computation. Each
uncached request starts a fresh worker, so model loading costs recur on cache misses.

### Verification and limitations

`tests/test_tts.py` exercises exact narration content, missing environments/assets,
wrong revision, subprocess failure/timeout/corrupt audio, offline subprocess flags,
audio reuse, no inference/Grad-CAM calls on listening, language/image/weather
invalidation and safe UI failure. All prior test files remain unchanged. These
software fixtures do not constitute field validation or Somali speech quality review.

The benchmark blocks Python socket connections while loading and synthesizing.
It records model-load time, first and two repeated synthesis timings, narration
duration, worker peak memory where supported and the exact narration. Warm repeats
are measured within the benchmark worker; the app uses session audio reuse instead
of keeping a resident speech worker. The 180-second app timeout is a failure bound,
not a promised latency.

Speech pronunciation, especially scientific names and chemical names, still needs
Somali-speaking farmer/extension-worker review. Audio does not strengthen the
diagnostic certainty of the underlying text. Full offline use still requires a
reachable local Streamlit server; this does not make a disconnected hosted browser
an offline classifier. TTS remains deliberately optional and non-commercial.

### Measured local results — 2026-10-13

Machine: Intel Core i5-8350U @ 1.70 GHz, Windows, Python 3.12.10. Worker uses
four CPU threads. Exact local inference assets total **145,221,329 bytes**
(145.22 MB decimal / approximately 138.49 MiB), excluding model card, manifest
and the separate Python environment. The CPU PyTorch wheel alone was approximately
206.5 MB; environment storage is additional to the model size.

Input: 535 characters of the existing Somali Gray Leaf Spot result, diagnostic
disclaimer, disease guidance and weather-unavailable message, split into two chunks.
These are single-run observations on this machine, not latency guarantees.

| Measurement | Observed |
| --- | ---: |
| Fresh worker startup/imports, checksum verification and model load | 25.49 s |
| First synthesis, after loading | 44.08 s |
| Repeated synthesis 1, same loaded worker | 31.62 s |
| Repeated synthesis 2, same loaded worker | 30.63 s |
| All three syntheses plus process startup/output | 133.61 s |
| Generated narration duration | 43.372 s |
| Approximate peak worker working set | 926.93 MiB |
| Separate uncached request through the app's TTS service | 62.48 s |
| WAV output | 1,387,948 bytes; 16 kHz mono, 16-bit PCM |

The offline benchmark completed with Python socket connections blocked throughout
imports, local loading and all three syntheses. The separate app service also
produced valid audio with its normal offline/local-only settings. No runtime model
download occurred. Output was checked to be nonempty, valid PCM and non-silent;
this does not constitute a native-speaker pronunciation or intelligibility review.

The startup figure is a fresh Python process, not a machine reboot or a flushed
Windows filesystem cache. Peak working set is for the speech worker only, not total
system memory or the TensorFlow server. Warm repeated synthesis is distinct from
the app's byte-cache reuse, which does not synthesize again.

An earlier uncached request **timed out at 180 seconds**. It is retained here as a
limitation rather than omitted: startup and CPU latency can vary substantially.
The completed repeat measured 62.48 seconds. Runtime timeouts now attempt bounded
Windows process-tree termination so a venv launcher cannot leave its child running
indefinitely. Text results remain available on speech failure. The benchmark now
writes completed offline measurements before attempting the separate app request,
so a later timeout cannot erase those measurements.

Local verification artifacts (ignored by Git): `.tts-benchmark/results.json`,
`.tts-benchmark/benchmark.wav`, and `.tts-benchmark/final-verification.json`.

### Final Phase 2 regression verification — 2026-10-13

All suites were run in separate processes using the existing TensorFlow `.venv`,
after the local speech installation and timeout-cleanup changes:

| Unchanged existing suite / new speech suite | Passed | Failed |
| --- | ---: | ---: |
| `test_contract.py` | 6 | 0 |
| `test_gradcam.py` | 7 | 0 |
| `test_prediction_policy.py` | 5 | 0 |
| `test_ui.py` | 2 | 0 |
| `test_weather.py` | 21 | 0 |
| `test_translation.py` | 4 | 0 |
| `test_offline.py` | 12 | 0 |
| `test_tts.py` (new Phase 2 suite) | 13 | 0 |
| **Total** | **70** | **0** |

The core environment's `importlib.util.find_spec` returns `None` for both `torch`
and `transformers`. They exist only in `.tts-venv`, whose `pyvenv.cfg` sets
`include-system-site-packages = false`. Core requirements and protected source/test
files match their pre-Phase-2 SHA-256 hashes.

The real existing `images.jpg` was run again after the complete suite:

- Class: **Gray Leaf Spot**; displayed score: **99.84%**.
- Full probability vector: `[0.0016036912566050887, 0.000022836589778307825, 0.9983672499656677, 0.000006178772309795022]`.
- Exact-array comparison against the recorded baseline: maximum probability difference **0.0**.
- Grad-CAM heatmap maximum difference **0.0**; overlay pixel maximum difference **0.0**.
- Disease-model SHA-256: `45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80` (unchanged).
- `weather_risk.py` and `weather_service.py` hashes are unchanged; all 21 original weather tests passed, alongside the Phase 1 offline tests.
- Main and backup branch references remain respectively `eb21d7000a6e094041d2ebd476b5e216f5cc93f6` and `3c1efbc75de0bb833a4e7816ce32664fb6057e3f`. No merge was performed.

Phase 2 added `speech_summary.py`, `tts_service.py`, `tts_worker.py`,
`requirements-tts.txt`, `scripts/setup_tts.py`, `scripts/benchmark_tts.py` and
`tests/test_tts.py`. It modified only `app.py`, `weather_ui.py`, `translations.py`,
`.gitignore` and this experiment document. README and historical reports were not edited.

## Latency optimization and disease-only voice — 2026-10-13

Weather is visual-only and is never narrated by either Somali voice button.
`build_summary` accepts only a disease identifier: it cannot receive weather values,
favorability, forecasts, timestamps or service-failure text. Weather rendering,
service caching and risk calculations remain unchanged. Weather failure/recovery
does not invalidate disease audio. The obsolete weather-unavailable clip and its
manifest entry were removed; the four approved primary clips were not regenerated.

### Narration and measured latency

Exact Gray Leaf Spot primary narration:

> Baraha cawl ee caleenta. Natiijadu ma aha xaqiijin cudur. Wareeg dalagyada.

Exact Gray Leaf Spot detailed narration:

> Natiijada baaritaanka AI: Baraha cawl ee caleenta (Gray Leaf Spot) Dhibcaha moodeelku ma aha xaqiijin cudur. Ku xaqiiji natiijada kormeer beerta ah. Xanuunka: Baraha cawl ee caleenta (Gray Leaf Spot; Cercospora zeae-maydis). Talo: Noocyo adkaysi leh, wareeg dalagyada, qari qashinka, daawooyinka fangaska ee strobilurin/triazole xilli hore.

Both use only the existing disease labels, uncertainty and guidance catalog. Neither
contains weather. The primary action is an existing guidance excerpt, not new advice.

| Measurement | Previous | Current |
| --- | ---: | ---: |
| Primary audio preparation, actual Streamlit control | 14.23 ms | 13.79 ms |
| Cached preparation, median of five control clicks | 18.29 ms | 12.85 ms |
| Detailed warm synthesis | 38.55 s, including weather | 23.35 s, disease-only |
| Detailed audio duration | 43.372 s, including weather | 28.332 s, disease-only |
| Primary Gray Leaf Spot audio duration | 7.542 s | 7.542 s, same bytes |

The new detailed synthesis was measured once after worker initialization, with
socket connections blocked, local assets only, one model load and one synthesis.
Worker resident memory after synthesis was approximately **618.86 MiB**. This is a
point-in-time working set, not peak or total application memory. Preparation timings
execute the actual primary control in Streamlit AppTest; they exclude browser delivery,
audio-device startup and autoplay policy. Background warmup is mocked in this control
benchmark to isolate clip preparation. Millisecond differences reflect run variability.

Prior completed measurements retained without rerunning expensive work: persistent
worker startup **19.03 s**, short dynamic synthesis **7.02 s**, resident working set
after short plus old detailed requests **824.80 MiB**, cold local clip read **106.93 ms**,
warm clip-read median **4.49 ms**. Before optimization, startup was 25.49 s, first
synthesis 44.08 s, repeated synthesis about 30–32 s and an uncached app request 62.48 s.
Primary local playback now avoids synthesis and model startup entirely.

Existing clip durations were read and their manifest hashes checked:

| Local clip | Seconds |
| --- | ---: |
| Blight | 6.742 |
| Common Rust | 6.326 |
| Gray Leaf Spot | 7.542 |
| Healthy | 7.494 |
| Standard uncertainty (separate reusable clip) | 3.814 |

### Worker, cache and isolation

The standard-library adapter keeps one serialized child worker per configured runtime
in each app process. It loads the same approved Meta MMS model once and reuses it.
The primary button runs in a Streamlit fragment, reads its pre-generated local clip
and schedules optional background worker warmup without waiting for it. The secondary
button uses dynamic disease-only narration. Missing speech assets or worker failure
leave prediction, guidance, Grad-CAM and visual weather available. Crashes/timeouts
discard the failed process; a later request starts a new one.

Each session's audio key includes exact text, language, accepted-result identity,
class index, probabilities and pinned model revision. Identical repeated requests
reuse audio bytes without synthesis. Changed disease selects its corresponding clip;
image/source/model/policy incompatibility or revoked confirmation clears the accepted
result and its audio. English selection clears Somali session audio. Weather is absent
from the key. Local common clips remain reusable across sessions; dynamic audio caching
is session-local and does not survive a browser session/server restart. Previously
cached weather-containing detailed text has a different key and is discarded.

Voice remains `facebook/mms-tts-som`, revision
`8ddd841a6b4303b2bf778ea8ce93ea2ef349d182`, **CC BY-NC 4.0**, experimental non-commercial
use only. Voice weights SHA-256 remains
`1cdd22aa91cf5de6bdcac5e289a56722467ce1cc82985e47f413f886cf9fd52c`.
Seed 42, four CPU threads, 300-character chunking, 0.15-second chunk pauses and
16 kHz mono PCM settings remain unchanged. No model replacement, quantization,
speed alteration, runtime download or dependency installation was performed in this pass.

### Final verification

Each group ran separately in the existing TensorFlow `.venv`:

| Test group | Passed | Failed |
| --- | ---: | ---: |
| test_contract.py | 6 | 0 |
| test_gradcam.py | 7 | 0 |
| test_prediction_policy.py | 5 | 0 |
| test_ui.py | 2 | 0 |
| test_weather.py | 21 | 0 |
| test_translation.py | 4 | 0 |
| test_offline.py | 12 | 0 |
| test_tts.py | 13 | 0 |
| test_tts_latency.py | 13 | 0 |
| **Total** | **83** | **0** |

Coverage includes both disease-only summaries, weather failure/recovery preserving
voice while visual weather updates, primary clip reuse without TTS installed,
changed-disease audio selection, cache identity, no repeated inference/Grad-CAM,
optional speech failure and actual lightweight IPC crash/timeout recovery.
All original v1.0 and Phase 1 test files remain byte-identical. Only speech tests changed.

Separately reran the actual `C:\Users\hp\Downloads\images.jpg` against the recorded
Phase 1 arrays: **Gray Leaf Spot, 99.84%**, probabilities
`[0.0016036912566050887, 0.000022836589778307825, 0.9983672499656677, 0.000006178772309795022]`.
Exact array equality passed: probability, Grad-CAM heatmap and overlay maximum
differences are all **0.0**. Disease model SHA-256 remains
`45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80`.
Protected preprocessing/inference, model metadata, prediction policy, Grad-CAM,
weather service and weather-risk files match their pre-optimization hashes.
`weather_risk.py` SHA-256 remains
`1dd5ebbf6998fb18478eceec9bb4f8760c1dec18c2b58f272f5cb472237c7ed9`;
`weather_service.py` remains
`77cc73385ff9c96370e084d1f9c3af6ac53c544014a6f1493fedd11f675a427a`.
All 21 original weather tests passed; no live-weather availability claim is made.

Core `.venv` still reports no `torch` or `transformers`; `.tts-venv` retains
`include-system-site-packages = false`. README and core requirements hashes match.
`main` remains `eb21d7000a6e094041d2ebd476b5e216f5cc93f6`;
`backup/v1.1-phase1` remains `3c1efbc75de0bb833a4e7816ce32664fb6057e3f`.
No commit or merge was performed.

### Exact file scope and remaining limitations

The latency implementation modified `app.py`, `speech_summary.py`, `tts_service.py`,
`tts_worker.py`, `translations.py` and this document; added `tts_clips.py`,
`scripts/prepare_tts_clips.py`, `scripts/benchmark_tts_latency.py`,
`tests/test_tts_latency.py` and the local clip directory.

This final disease-only continuation changed exactly: `app.py`, `speech_summary.py`,
`scripts/benchmark_tts.py`, `scripts/benchmark_tts_latency.py`, `tests/test_tts.py`,
`tests/test_tts_latency.py`, this document, and
`assets/somali-voice/8ddd841a6b4303b2bf778ea8ce93ea2ef349d182/manifest.json`.
It removed only that directory's `weather-unavailable.wav`; other WAV bytes remain
unchanged. Earlier Phase 2 changes to `.gitignore`, `weather_ui.py`, setup scripts and
speech requirements were retained, not redone. Ignored local verification outputs
are `.tts-benchmark/disease-only-results.json`, `disease-only.wav`,
`latency-integrity.json`, `latency-regression.json` and `verify_regression.py`.

Dynamic detailed speech still takes seconds; first use may also wait for cold worker
startup if warmup has not finished. The persistent worker consumes memory while idle,
and concurrent dynamic requests are serialized. Primary local clips work even without
the optional speech runtime. Real browser playback timing/autoplay was not measured.
Approved voice settings and primary waveforms are preserved; the new detailed text
has not received a fresh native-speaker listening review. Licensing remains
non-commercial. A remotely hosted Streamlit app still requires a connection to its
server; local offline inference/audio is not an offline mobile app.

## Farmer-language wording update — 2026-10-14

Implemented the user's exact four primary and four detailed messages in
`speech_summary.py`. This catalog is separate from the unchanged technical UI
translations. Disease messages use “calaamado u eg”; old technical diagnostic
disclaimers, scores, pathogen names and chemical names are absent from both voice
modes. Weather remains visual-only. Human terminology validation is still pending;
`FARMER_LANGUAGE_REVIEW.md` contains the exact texts, review table and limitations.

Only the four changed primary clips were synthesized, using the same pinned MMS
revision, settings and isolated environment. One model load served four syntheses.
The old uncertainty WAV was not regenerated or deleted, but is no longer included
in the active manifest or narration catalog and cannot be selected by common-clip
lookup. No detailed synthesis benchmark was repeated.

| Primary clip | New duration |
| --- | ---: |
| Blight / Northern Leaf Blight | 8.678 s |
| Common Rust | 7.334 s |
| Gray Leaf Spot | 8.358 s |
| Healthy | 7.894 s |

Actual Streamlit control preparation measured **22.58 ms** initially and **20.45 ms**
for the median cached click, versus 13.79/12.85 ms in the previous run. These are
local AppTest preparation timings, not browser/audio-device startup measurements;
background warmup is mocked by the existing benchmark. No latency architecture or
voice settings changed, and these single-run differences are not an attribution
of performance change to wording.

All test groups ran separately: contract 6, Grad-CAM 7, policy 5, UI 2, weather 21,
translation 4, offline 12, TTS 13, latency 13 and farmer-voice 5: **88 passed, 0 failed**.
The completed TTS suite explicitly confirmed no torch or transformers in the core
TensorFlow environment. A redundant standalone environment check was not executed
because automatic approval review reached its usage limit; it adds no verification
claim beyond the successful test. One earlier test-command approval timed out and
was successfully retried.

The separate real `C:\Users\hp\Downloads\images.jpg` run completed successfully:
**Gray Leaf Spot, 99.84%**. Probability vector, Grad-CAM heatmap and overlay matched
the recorded Phase 1 arrays exactly, each maximum difference **0.0**. Model SHA-256
remains `45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80`.
Pre-update hashes confirmed unchanged app/session logic, translations/English,
TTS worker/service, preprocessing/inference, policy, Grad-CAM, model, weather UI,
weather service, weather-risk rules and README. Original v1.0/Phase 1 tests and
main/backup branch references also match their earlier baselines.

Files changed in this wording update: `speech_summary.py`, `tests/test_tts.py`,
`tests/test_tts_latency.py`, this document, and the pinned voice directory's
`manifest.json`, `blight.wav`, `common-rust.wav`, `gray-leaf-spot.wav`, `healthy.wav`.
Added `tests/test_farmer_voice.py` and `docs/FARMER_LANGUAGE_REVIEW.md`.
Ignored local measurements are `.tts-benchmark/wording-before.json`,
`.tts-benchmark/wording-latency.json` and the refreshed `latency-regression.json`.
No commit, merge, dependency installation or README modification was performed.

Remaining limitations: wording is provisional until farmer/agronomist review;
English disease names need pronunciation/comprehension review, and the Healthy
message needs review for possible interpretation as a guarantee. The Gray Leaf
Spot spoken cleanup action differs from the unchanged technical UI's bury-residue
wording and is explicitly flagged for review. New detailed audio duration and
latency were not measured. Existing dynamic-synthesis delays, persistent memory,
browser playback constraints and CC BY-NC 4.0 non-commercial limitations remain.
