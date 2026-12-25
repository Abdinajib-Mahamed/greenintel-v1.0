# Experimental v1.2e hierarchical integration

Stable v1.0 remains the default. On **Check a Maize Leaf**, select
**Experimental v1.2e** to opt in. Missing, corrupt or incompatible candidate
artifacts disable prediction; explicitly select Stable v1.0 to roll back.
No automatic substitution of a different model is performed.

## Architecture and input contract

Existing image-quality checks and manual maize-leaf confirmation run before
inference. The current application does not contain a deployed learned
maize-versus-other-plant gate; manual confirmation cannot reliably exclude
non-maize or unsupported disease images.

Both stages receive the existing EXIF-corrected RGB image, resized by bilinear
stretch to 256 x 256, as raw float32 pixels [0,255]. There is no external
division by 255 or MobileNetV2 normalization. Each exported model contains its
own Rescaling layer, x / 127.5 - 1.

Stage 1 is a one-output sigmoid P(Diseased). The supplied configuration's 0.5
boundary routes lower values to Healthy without calling Stage 2, and higher
values to the specialist. This is a routing boundary, not a newly validated
confidence/abstention threshold. Exactly 0.5 yields Uncertain.

Stage 2 has three softmax outputs in this explicit order:

| Index | Export identifier | Existing downstream identifier | Candidate display |
| --- | --- | --- | --- |
| 0 | Northern_Leaf_Blight | Blight | Blight / Northern Leaf Blight |
| 1 | Common_Rust | Common Rust | Common Rust |
| 2 | Gray_Leaf_Spot | Gray Leaf Spot | Gray Leaf Spot |

Healthy maps to the unchanged downstream Healthy identifier (legacy index 3).
Exact Stage 2 maximum ties yield Uncertain. Invalid probabilities fail closed.
All other candidate results have a Needs confirmation status and are displayed
as possible findings, including Common Rust and Gray Leaf Spot.

Scores retain their stage meaning: Healthy displays 1 - P(Diseased); diseased
results display the specialist's conditional softmax score. The Stage 1
Diseased score is shown separately. Neither is calibrated diagnostic certainty;
no artificial four-class distribution or multiplied confidence is produced.

## Loading and compatibility

`models/v1_2e/integration_metadata.json` pins checksums of the two supplied
models and their routing configuration. Models are loaded in safe mode without
compilation, checked for input/output shapes, normalization and activation,
and cached by artifact identity. Original archives are never overwritten.

The installed Keras rejects the newer exports' Dense
`quantization_config: null` field. The candidate-only loader removes that null
field in a temporary archive, copies every other archive member (including
weight bytes) unchanged, loads it in safe mode, and removes the temporary copy.
Non-null quantization configurations are rejected. No dependency upgrade or
global deserializer change is needed. Stable loading is unchanged.

## Grad-CAM and existing features

Healthy explanations use Stage 1's negative Diseased logit, equivalent to the
Healthy log-odds. Disease explanations use the selected specialist logit in its
three-class order. The UI explicitly states that a specialist heatmap does not
explain the Stage 1 routing decision. Graph reconstruction must match the model
outputs before a heatmap is accepted; failures show unavailable attention.
The legacy four-class calculation remains the default. Zero positive attention
is preserved rather than replaced with invented highlights.

Results, native probability arrays and attention maps are preserved across
English/Somali reruns. Uncertain results also persist. Image/source changes,
revoked confirmation, model selection, artifact identity or legacy policy
identity changes invalidate saved results. Weather continues to use the current
city and existing downstream disease identifier with existing caching and
failure handling; no weather-risk rule is changed.

Existing Somali primary clips, detailed narration, voice cache and TTS worker
remain unchanged. Weather remains excluded from voice. These clips retain their
existing uncertainty wording; they do not narrate the new candidate version or
stage score semantics. Read the on-screen experimental warnings during review.

## Safety and reported evidence

These are internal experimental candidates, not farmer-certified models.
The integration brief reports grouped-holdout accuracy 86.07%, macro F1 0.8061,
Healthy and NLB recall 100%, Common Rust recall 55.56%, and GLS recall 72.22%.
These values are recorded as user-supplied evidence, not independently reproduced
evaluation results. There is no external validation or validated abstention
threshold. Engineering tests establish loading/routing/UI compatibility, not
field diagnostic accuracy. Stage 1 errors can prevent Stage 2 from running.

## Local run and verification

From `C:\GreenIntel_v1_test`:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Run all test modules in separate processes to isolate Streamlit resource caches:

```powershell
Get-ChildItem tests/test_*.py | ForEach-Object {
    & .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p $_.Name
    if ($LASTEXITCODE -ne 0) { throw "Test module failed: $($_.Name)" }
}
```

New coverage includes real candidate loading and all five stage explanation
targets; raw preprocessing; routing and class order; uncertain ties; corrupt or
missing bundles; invalid images/outputs; compatibility-copy weight preservation;
English/Somali result persistence; explicit stable rollback; and unchanged
weights/outputs after Grad-CAM.

### Verification results — 2026-10-22

All 130 tests passed: 119 existing tests plus 11 new hierarchical tests, with
zero remaining failures. Modules ran in isolated processes. An initial candidate
UI failure exposed a translated selector-label issue; it was corrected and the
entire 11-test candidate module passed on rerun. The other modules also passed.

| Test module | Passed |
| --- | ---: |
| collection_pipeline | 14 |
| contract | 6 |
| dataset_audit | 9 |
| farmer_voice | 5 |
| gradcam | 7 |
| hierarchical | 11 |
| offline | 12 |
| pilot_intake | 8 |
| prediction_policy | 5 |
| translation | 4 |
| tts_latency | 13 |
| tts | 13 |
| ui | 2 |
| weather | 21 |

The existing `images.jpg` regression still gives Gray Leaf Spot, 99.84% using
the stable model. Compared with the saved pre-integration baseline, maximum
absolute differences are exactly 0 for probabilities, Grad-CAM heatmap and
overlay pixels. The probability vector remains:

```text
[0.0016036912566050887, 0.000022836589778307825,
 0.9983672499656677, 0.000006178772309795022]
```

Stable model SHA-256 remains
`45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80`.
Both supplied candidate archives and their routing configuration also retain
their recorded checksums. Preprocessing, prediction-policy, weather/risk and
voice source files were not modified. No training, dependency installation,
model replacement, commit or push was performed.
