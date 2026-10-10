# GreenIntel v1.0 focused validation

This release replaces automatic maize validation with explicit user confirmation,
technical image-quality checks and configurable prediction abstention. No training,
new classifier, new classes or weather changes were made.

## Files
- Changed: `app.py`, `inference.py`, `README.md`, `tests/test_gradcam.py`.
- Added: `prediction_policy.py`, `prediction_policy.json`,
  `tests/test_prediction_policy.py`, `V1_VALIDATION.md`.
- Removed obsolete automatic validation: `maize_validator.py`, `VALIDATOR.md`,
  `tests/test_validator.py`, `tests/run_real_world_validator.py`.

The inference change only exposes the existing validated four-probability vector.
The original `predict_image` API still calculates the same argmax and percentage.
The app applies policy before rendering any disease result or attention map.

## Rules and evidence
See the README's v1.0 section for exact grayscale, resolution, Laplacian and
probability rules, probability distribution summaries and calibration limitations.
The shipped probability threshold is null: confidence-based abstention is disabled.
Every quality-passing, confirmed image receives the original prediction and Grad-CAM,
clearly labeled as a model prediction / research prototype, not diagnostic certainty.
The tests' 0.8 and 0.95 boundaries are synthetic fixtures, not suggested thresholds.

## Preservation
Original and final disease-model SHA-256:
`45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80`

Untouched Grad-CAM source SHA-256:
`e684faf5b4fb4d8928725ab1bf3832cec0925c5ac50ea1d57f9e9bb3f9546d0c`

Untouched shared preprocessing source SHA-256:
`aba94be229f4e905973bbde4aafa6d327890378e512b36c25aa97513cad534c75`

Class order remains Blight, Common Rust, Gray Leaf Spot, Healthy. The architecture,
weights, model metadata, RGB preprocessing, normalization and input dimensions
remain unchanged. Accepted-image Grad-CAM uses the existing algorithm.

## Focused results
18 tests passed, with no failures:
- `test_prediction_policy.py`: 5 tests, including 14 upload/camera scenario
  combinations (unconfirmed, corrupt, small, dark, blurred, uncertain, accepted),
  new-image confirmation reset, default-disabled abstention, configured threshold
  boundaries, original probability/percentage behavior and the model checksum.
- `test_contract.py`: 6 existing preprocessing/artifact/output contract tests.
- `test_gradcam.py`: 7 actual-exported-model and Streamlit integration tests,
  rerun after switching the shipped policy to default-disabled abstention.

Actual-model checks used TensorFlow 2.19.1, Keras 3.9.2, NumPy 1.26.4,
Pillow 11.1.0 and Streamlit 1.44.1 on Python 3.12. They verify all four Grad-CAM
classes, finite normalized maps, matching bytes/PIL behavior, unchanged raw
probabilities, unchanged rounded predictions, unchanged model variables/trainable
flags/checksum, zero/disconnected-gradient handling and retained downstream UI
on Grad-CAM/weather failures. Weather responses were mocked; weather code was
not edited or live-tested. Expected framework warnings did not fail the tests.

Default acceptance was exercised without mocking the policy in the actual-model
Streamlit checks. Model probabilities were also compared directly to the original
forward pass. These are regression checks, not new measurements of model accuracy.

## Limits and inherited issues
Engineering images and mocked camera/upload inputs exercise control flow, not
real-world diagnostic accuracy. A physical camera/browser permission prompt is
not covered. Quality heuristics can miss poor images or reject flat images.
Confirmation cannot detect other plants, objects or unsupported disease. Softmax
can confidently misclassify such inputs; representative calibration and field
evaluation remain necessary.

The inherited AI Chat page and existing Somali text were preserved; no chatbot,
language mode or voice feature was added. The inherited contact placeholders,
legacy Gemini model identifier and README references to a notebook absent from
this export were left outside this task's scope. Historical reports remain as
supplied and are not evidence for the new v1.0 policy.

Future work: a dedicated lightweight CNN / transfer-learning validator for Maize
leaf, Other plant and Non-plant, out-of-distribution detection, confidence
calibration and a larger field-image evaluation dataset. No validator accuracy
has been measured or claimed for this release.
