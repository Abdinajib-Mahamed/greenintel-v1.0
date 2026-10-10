# GreenIntel v1.0 UI verification

UI-only refresh, 2026-10-09. Source: current project folder only; no web search,
older versions, retraining, new models, frameworks or dependencies.

## Changed files
- app.py: refreshed Home/About/Contact, coherent lightweight CSS, four-page navigation,
  Home CTA, neutral prediction/score cards, removal of prototype chat and unverified contacts.
- .streamlit/config.toml: light neutral theme with green accents.
- README.md: introduction and current application pages aligned with the interface.
- tests/test_ui.py: navigation, lazy work, cached loading and 99.84% display fixture.
- tests/test_prediction_policy.py, tests/test_gradcam.py: only presentation assertions
  updated for metric cards and removed WhatsApp links; behavioral checks retained.
- UI_VALIDATION.md: this report.

## Focused checks
- Streamlit server startup succeeded; Home inspected in the local browser at a narrow viewport.
- UI tests: 2 passed.
- Existing prediction-policy/safety tests: 5 passed (upload/camera confirmation,
  corrupt/small/dark/blurred images, uncertainty, accepted outputs, confirmation reset).
- Existing exported-model Grad-CAM tests: 7 passed, including actual four-class maps,
  exact probability equality, unchanged weights, and downstream UI failure handling.
- Existing weather tests: 21 passed (API contract fixtures, cache, risk rules and UI).
- Total: 35 tests passed.
- Home/About/Contact do not load the model, infer, generate Grad-CAM or fetch weather.
  Repeated navigation to Disease Detection loads the model once in the cache test.
- AST comparison confirmed artifact_signature, get_model, model_prediction, get_gradcam,
  render_attention_map and _disease_guidance are unchanged.
- SHA-256 comparisons confirmed inference.py, maize_common.py, prediction_policy.py,
  prediction_policy.json, gradcam.py, weather_service.py, weather_risk.py, weather_ui.py,
  model_metadata.json, model binary and requirements.txt are byte-for-byte unchanged.
- Model SHA-256: 45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80.

## Verification limits
The known Gray Leaf Spot leaf image is not present in this project (only training
chart PNGs are included), so its approximately 99.84% real-image inference could
not be rerun. A clearly identified synthetic probability fixture verifies the
Gray Leaf Spot / 99.84% display. Real exported-model tests verify unchanged output
probabilities on deterministic engineering images, not disease accuracy.
Weather checks use deterministic API fixtures; no live Open-Meteo call was made.
No new field-accuracy, timing or memory benchmark is claimed.

AI Chat was removed because the inherited Gemini integration was not validated for
v1.0 and depended on an optional external API with a canned offline fallback.
Unverified hard-coded WhatsApp contacts and the non-sending contact form were removed.
Existing dependency pins were preserved to avoid unrelated environment changes.

## Final visual polish — 2026-10-09
Supersedes the earlier light-theme description. The final theme uses forest charcoal
(#101c19), layered green surfaces (#192b24), muted emerald (#91c9a5), and soft neutral
text (#e4eee7). Only app.py styling/navigation display formatting, .streamlit/config.toml,
the displayed-option assertion in tests/test_ui.py, and this report changed.

CSS adds a 28-second transform-only hero light movement, 500–600 ms entrance effects,
220 ms card/workflow hovers, and a short metric reveal. Reduced-motion CSS disables
all custom animation and hover movement. No JavaScript, remote assets or dependencies
were added. Native controls retain their keyboard behavior and focus indication.
Navigation displays plain names; existing internal routing values are unchanged.

Six focused tests passed: UI (2), confirmation/quality flow (2), and weather UI (2).
All application function ASTs match the pre-polish version exactly, preserving content,
caching, confirmation, prediction calculations, Grad-CAM rendering and recommendations.
Checksums confirm model, metadata, inference/preprocessing, prediction policy, Grad-CAM,
all weather modules and requirements.txt are unchanged. Model probabilities are therefore
unaffected by this presentation-only diff; no new real-image accuracy claim is made.

Browser checks: Home and loaded Disease Detection controls inspected at desktop width;
Home at 520 px wraps to one card column with document width exactly 520 px (no horizontal
overflow). Card hover computed transform is -4 px with a 0.22 s transition. Reduced-motion
stylesheet presence verified; OS-level reduced-motion emulation was not performed.
Model reuse and absence of expensive work on informational pages passed the UI test.
No live weather API call was needed for this pass; weather rendering used existing fixtures.

## Farmer-first content and navigation — 2026-10-10
Navigation is now Home, Check a Maize Leaf, Disease Guide, About GreenIntel.
Home leads with the farming problem, primary smallholder users, Somali/East African
communities, benefits and a clear starting action. Technical transparency remains
in About, including the documented benchmark and field-validation limitations.
Disease Guide directly reuses unchanged _disease_guidance for all four classes.
No new disease facts, treatments, backend features or API calls were added.
Contact is a compact section at the bottom of About; the only contact email added
is Abdinajib406@gmail.com. The footer points users to About for contact details.

Changed files: app.py, weather_ui.py (one heading only), README.md,
tests/test_ui.py, tests/test_prediction_policy.py, tests/test_gradcam.py,
and this report. Test changes concern navigation/content assertions only.

Verification: 16 focused tests passed across the UI (2), prediction policy (5),
Grad-CAM (7) and weather UI (2) checks. A combined test invocation initially failed
three Grad-CAM UI subcases after earlier mocked-model tests populated Streamlit's
process-wide cache. The entire Grad-CAM suite then passed in a fresh process;
no application changes were made for this test isolation issue.

Source comparison verified that all CSS is byte-for-byte unchanged. Model-loading,
caching, prediction, recommendation and safety-flow ASTs are unchanged after accounting
for only the requested visible headings and the added Grad-CAM technical caption.
weather_ui.py differs only by the Weather & Disease Risk heading.
SHA-256 comparisons confirm the model binary, metadata, inference.py, maize_common.py,
prediction_policy.py/json, gradcam.py, weather_service.py, weather_risk.py,
requirements.txt and theme configuration are unchanged.
Real-model probability equality and all four Grad-CAM classes passed the existing
engineering-image tests; no new field-accuracy claim is made. Informational pages
perform no model loading, inference, Grad-CAM or weather requests; cached loading
is reused across navigation. Weather UI tests use fixtures, not live API calls.
