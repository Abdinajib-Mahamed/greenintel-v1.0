# Existing project inspection
All eight uploaded files were read before changes:
- app.py (24,832 bytes)
- requirements.txt (106 bytes)
- .streamlit/secrets.toml (placeholder Gemini key, no model settings)
- 0.5, 1.24, 10.0, 2.31 (empty files)
- 1.32 (801 bytes of Streamlit CLI help, not source code)

The original interface includes Home, About, Disease Detection, Contact and AI Chat,
image upload/camera, region selection, weather and WhatsApp links, and Somali guidance.
These interface sections remain in the updated application.

No .h5/.keras weights, training code, dataset, or evaluation results were included.
get_model() looked for a relative maize_disease_detection_model.h5. If absent or
unloadable, _MockModel returned [0.1, 0.2, 0.2, 0.5] for every image.
This explains the repeated Healthy 50% result. That prediction fallback is removed.

Original inference converted to RGB, resized to 256 x 256, and passed raw pixel values.
Class labels were Blight, Common Rust, Gray Leaf Spot, Healthy. These were code
assumptions, not verifiable properties of an absent trained model. There was no
metadata or demonstrated normalization contract.

New contract: shared Pillow EXIF correction, RGB conversion and bilinear stretch to
256 x 256, float32 [0,255]; named Rescaling(1/127.5, offset=-1) INSIDE the model;
four softmax outputs in the requested order. Metadata, file SHA-256, model
shapes, normalization layer and activation are checked before enabling prediction.
Loading errors disable Predict; inference errors show no disease result. Cache keys
include artifact timestamps and sizes, so replacing the pair triggers reloading.

Other existing limitations: weather is labeled sample data without a key; offline
chat is rule-based; Gemini service/model availability is unverified; contacts include
placeholders; the contact form has no delivery backend. These features are preserved
and their status is explicit. Old unverified dataset counts/high-accuracy claims
were replaced. Empty accidental CLI-output files are omitted from the clean package.

The original OneDrive project could be read, but Windows rejected file creation even
outside the sandbox. The completed project is supplied as a separate directory/ZIP;
the original files were not overwritten.
