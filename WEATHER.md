# Live weather update — implementation and validation

Date: 2026-10-07. This report supplements the historical VALIDATION.md and GRADCAM.md.

## Inspection and preserved behavior
Before edits, all 31 project files were read/checked against the preceding Grad-CAM
ZIP, including parsing the complete structured training reports and checking the
Keras archive CRC/configuration. All were identical to the previously inspected
project. Virtual environments, bytecode and the previous delivery ZIP are not source.

`model_metadata.json` maps class index 0 to the PlantVillage folder
`Corn_(maize)___Northern_Leaf_Blight`. `MODEL_CARD.md` identifies it as Northern Leaf
Blight; `_disease_guidance()` names Northern corn leaf blight / Exserohilum turcicum.
The weather engine therefore assesses Northern Corn Leaf Blight, not Southern Leaf
Blight or an unspecified blight.

The model, metadata, class order, preprocessing, prediction/confidence calculation,
Grad-CAM module and rendering, recommendations, city list, weather section position,
WhatsApp links and unrelated pages remain intact. No training was run.

## Changed files
- `app.py`: removes OpenWeather/sample fallback and the old generic fungal/drought/
  No immediate risk logic; delegates the existing weather area to the new renderer.
  Disease results and Grad-CAM are produced before optional weather processing.
- `weather_service.py` (new): selected-coordinate Open-Meteo request, bounded
  connection/read timeouts, response units/shape/time validation and explicit missing
  values. It does not import TensorFlow or modify model results.
- `weather_risk.py` (new): standalone disease-specific hourly screen and Healthy
  environmental summary. No model weights, image probabilities or disease diagnosis
  are inferred from weather.
- `weather_ui.py` (new): 10-minute coordinate-based cache, live conditions/source/
  timestamps, three compact forecast periods, reasons/weather values, clear proxy
  and validation limitations, isolated failure handling.
- `tests/test_weather.py` and `tests/weather_fixtures.py` (new): deterministic test
  cases; fixtures are used ONLY by tests, never by the production weather section.
- `tests/test_gradcam.py`: existing integration test also checks weather failure
  while real prediction and Grad-CAM succeed; weather is patched for offline tests.
- `README.md`: weather source, rules, references, limits and Somali instructions.
- `.streamlit/secrets.toml.example`: removes the obsolete weather key example;
  optional Gemini key remains. No real secret file is touched.
- `WEATHER.md` (this file): implementation and validation record.

No additional dependencies: requests and Streamlit already exist in requirements.txt.

## API/time/data contract
Endpoint: https://api.open-meteo.com/v1/forecast . Request coordinates come exclusively
from the selected REGIONS entry. No device geolocation, geocoding ambiguity or weather
API secret is involved. `timezone=auto`, `timeformat=unixtime`, Celsius and millimeters
are requested explicitly. Five forecast calendar days ensure at least 72 future full
hours are normally available even late in the day.

The requested variables are temperature_2m, relative_humidity_2m, precipitation and
hourly precipitation_probability. Current T/RH/precipitation are also requested.
Current values are modeled conditions; they are not called station observations.
Their precipitation interval (normally 900 seconds) is displayed from the API.
Hourly precipitation is the total in the preceding hour; each stored row's timestamp
ends that interval. Temperature/RH are endpoint values, approximated as representative
of that interval. This temporal approximation is explicitly disclosed.

The assessment starts at the next whole UTC hour (or the present hour if exactly on
it) and ends 72 hours later. The seven configured cities use Africa/Mogadishu/UTC+3.
API local offset is used for display; no host/device timezone is used. Panels are
rolling full 24-hour periods, not falsely labeled Today/Tomorrow when Today is partial.
Runs can cross local midnight and panel boundaries. The first window has no earlier
observed leaf-wetness history. No unknown past wet period is fabricated.

Strictly increasing, hour-aligned timestamps and matching units/array lengths are
required. Invalid numbers, RH outside 0–100, non-finite values and missing fields
stay unknown. Technical sanity bounds are -100..70°C and 0..1000 mm/hour; these only
reject implausible API values and are not disease thresholds. Missing timestamps
become explicit unknown slots, never zero rainfall. A response with fewer than 24
future timestamps or no usable weather values is unavailable. Missing required values
within an assessment window produce Risk uncertain; partial forecasts can therefore
show uncertainty in later panels. Probability is optional and never drives wetness.
If only some probabilities exist, the displayed maximum is labeled partial data.

Current conditions more than two hours old or more than 15 minutes in the future are
not displayed as current; a usable hourly forecast can still be shown. Successful
fetches are cached for 600 seconds, at most 32 coordinate entries. Exceptions are not
cached as fabricated forecasts. A defensive UI age check rejects retrievals older
than 15 minutes or over a minute in the future. These are data-freshness policies,
not agronomic thresholds. A failed request displays Live weather unavailable and
Risk uncertain, with no retained static/sample substitute. Custom has no coordinates
and asks the user to select a configured city.

## Source evidence and explicit implementation heuristics
References verified on 2026-10-07:
1. [CPN — Gray Leaf Spot of Corn](https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn):
   warm weather in the 80s°F, RH >90% for 12+ hours favors development.
2. [CPN — Northern Corn Leaf Blight](https://cropprotectionnetwork.org/encyclopedia/northern-corn-leaf-blight-of-corn):
   64–81°F and extended leaf wetness exceeding six hours favor development.
3. [UMN Extension — Common Rust](https://extension.umn.edu/agriculture/crop-production/corn/common-rust-on-corn):
   60–76°F, RH >95%, dew and about six hours of leaf wetness favor development;
   temperatures above 80°F suppress it.
4. [Open-Meteo API documentation](https://open-meteo.com/en/docs): variable units,
   timestamps and preceding-hour precipitation semantics.
5. [Open-Meteo terms](https://open-meteo.com/en/terms): free non-commercial API;
   forecast data attribution under CC BY 4.0 is shown in the UI.

Implementation choices, not claims of validated epidemiological thresholds:
- Temperature bands use exact Fahrenheit-to-Celsius conversions. GLS's phrase
  '80s°F' becomes 80 inclusive to 90 exclusive; its endpoints are not biological
  hard boundaries. NCLB uses the cited 64–81°F, approximately 17.8–27.2°C.
- All temperature/moisture conditions must coincide in consecutive hourly samples.
  NCLB >6 hours becomes seven samples; rust uses six; GLS uses at least twelve.
  Endpoint samples cannot establish actual continuous hourly canopy conditions.
- NCLB wetness proxy: forecast precipitation >0 mm OR RH >95%. Any reported positive
  precipitation counts, with no fabricated rainfall-amount threshold. The >95% RH
  cutoff is a near-saturation screening heuristic, not an NCLB-specific validated
  threshold. Rain amount does not establish measured wetness duration.
- Rust uses temperature plus RH >95% as an unmeasured dew/moisture proxy. Rain at low
  RH does not substitute for the source's high-RH condition. A hot hour breaks the
  favorable sequence but does not cancel a separate cool, moist sequence.
- GLS uses the source's high-RH condition directly; no wetness sensor is implied.
- High means a sequence meets the source-based duration. Moderate means concurrent
  favorable samples exist but no sequence meets it. Low means none match. Moderate
  has no invented fractional-duration threshold or numeric probability. The labels
  themselves are a qualitative, unvalidated display convention.
- Missing required T/RH, or precipitation for NCLB, makes the window uncertain.
  GLS/rust do not require precipitation, since it does not enter their rule.
- For later panels, a consecutive forecast sequence from the preceding panel can
  continue into the assessed one; a sequence wholly before the panel does not count.
  Unknown/gapped earlier context breaks continuity. Reasons can report runs longer
  than 24 hours because they include continuing earlier forecast hours.
- Healthy is never equated with low weather pressure. It triggers all three disease
  screens. A known High dominates the summary; otherwise any uncertain disease
  makes the summary uncertain; otherwise the highest remaining level is used.
  Individual disease results and uncertainty remain visible.

This is an evidence-informed heuristic, NOT a validated outbreak/infection forecast,
and does not diagnose current disease, justify a treatment threshold, or validate
lesions. Low only means that these specific favorable conditions were not matched.
No field-validated infection probabilities, leaf wetness, inoculum, growth stage,
susceptible cultivar, residue/tillage, irrigation or canopy microclimate are modeled.

## Verification performed
Environment: desktop bundled Python 3.12.14 with existing .venv312 installed packages
(TensorFlow 2.19.1, Keras 3.9.2, Streamlit 1.44.1). The local venv launcher references
an unavailable Python install, so the bundled interpreter was used without changing
project dependencies.

`python -m unittest discover -s tests -v`: **34 tests passed in 64.560 seconds**.
- All original contract/model/Grad-CAM checks passed using the actual trained model.
  Four-class gradients, unchanged predictions and unchanged model variables verified.
- Low/Moderate/High for each disease; exact durations; strict RH/temperature
  boundaries; separated episodes not summed; hot-day/cool-night rust behavior;
  rain probability not treated as wetness; cross-window sequences; Healthy aggregation.
- Missing/null/NaN/out-of-range fields, missing timestamps, malformed units/shapes,
  duplicate/unsorted timestamps, stale forecast/current data and optional probability.
- Correct requested city coordinates, no key, 72 slots, full-hour/local-time periods,
  network/HTTP/JSON failures, cache reuse and separation by city.
- Streamlit AppTest: Healthy can show High environmental pressure; all three periods
  and diseases appear, with proxy/diagnostic limitations. API failure, stale data and
  Custom show unavailable/uncertain without exceptions.
- Full app integration: real image prediction + Grad-CAM with available test weather;
  Grad-CAM failure with weather working; and weather failure with real Grad-CAM
  working. Recommendations and WhatsApp remained visible in all cases.
- Project Python syntax parsed; preserved function ASTs and original file SHA-256
  hashes compared; ZIP CRC and every packaged file's bytes verified.

A real HTTPS request for the app's Hargeisa coordinates succeeded on 2026-10-07,
returning current modeled conditions and 72 forecast slots in Africa/Mogadishu.
No weather snapshots are bundled as production fallbacks. The sandbox initially
blocked network access; the permitted external-network check succeeded. Automated
tests deliberately use marked fixtures so they remain deterministic and work offline.

No retraining, field validation, disease-localization validation, physical camera
check, browser screenshot review or live Gemini test was performed. Other cities'
HTTP responses were not individually live-tested. Existing AppTest bare-mode,
Streamlit image-width and TensorFlow deprecation warnings did not fail the tests.

Model SHA-256 remains:
`45ddf8cd0bbe859a88ee11e5ce4d0385c11b342e5ba2e8fe6122ecc6e2ae9e80`.

## Next steps (Somali)
1. Fur ZIP-ka cusub; PowerShell ku fur galka `maize_trained_project`.
2. Haddii deegaanka Python uusan diyaarsanayn, raac amarrada README. Dependency cusub
   laguma darin. Model-ka iyo metadata waa ku jiraan; dib ha u tababarin.
3. Orod `.\.venv\Scripts\python.exe -m streamlit run app.py`.
4. Fur Disease Detection, dooro magaalada, soo geli sawir, kadib guji Predict.
5. Hoos ka eeg cimilada cusub iyo saddexda muddo saadaaleed. Fur faahfaahinta si aad
   u aragto cudurka la qiimeeyay, sababta iyo heerkulka/qoyaanka/roobka.
6. API key looma baahna. Internet haddii uu go'o, fariinta Live weather unavailable
   ayaa muuqanaysa; saadaasha sawirka iyo Grad-CAM ma beddelmayaan.
7. Heerka cimiladu wuxuu tilmaamayaa xaalado cudur u roon oo keliya; ma xaqiijinayo
   cudur jira ama cudur hubaal mustaqbalka dhici doona.
