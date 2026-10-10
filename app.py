# app.py
# -*- coding: utf-8 -*-

import hashlib
import numpy as np
import streamlit as st

# Load TensorFlow lazily only when trained artifacts exist
from pathlib import Path
from inference import load_artifacts, predict_probabilities
from prediction_policy import check_quality, accepts_prediction, QUALITY_MESSAGE, UNCERTAINTY_MESSAGE
from maize_common import CLASS_NAMES
APP_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------------
# Page config (must be first Streamlit call)
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="GreenIntel | Maize Disease Screening",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------
# Constants & Theme Colors
# ---------------------------------------------------------------------


REGIONS = [
    {"name": "Hargeisa", "lat": 9.56, "lon": 44.06},
    {"name": "Burao", "lat": 9.52, "lon": 45.54},
    {"name": "Berbera", "lat": 10.44, "lon": 45.01},
    {"name": "Borama", "lat": 9.94, "lon": 43.18},
    {"name": "Laas Caanood", "lat": 8.48, "lon": 47.36},
    {"name": "Ceerigaabo", "lat": 10.62, "lon": 47.37},
    {"name": "Gabiley", "lat": 9.17, "lon": 43.85},
    {"name": "Custom", "lat": None, "lon": None},
]

# ---------------------------------------------------------------------
# Styling (sidebar + responsive cards)
# ---------------------------------------------------------------------
st.markdown("""
<style>
  :root {
    --gi-bg: #101c19; --gi-surface: #192b24; --gi-raised: #20362d;
    --gi-border: #385447; --gi-accent: #91c9a5; --gi-text: #e4eee7;
    --gi-muted: #b4c7bb; --gi-radius: 14px; --gi-shadow: 0 8px 24px #00000018;
  }
  .stApp { background: var(--gi-bg); color: var(--gi-text); }
  [data-testid="stHeader"] { background: #101c19ed; }
  [data-testid="stSidebar"] { background: #14231e; border-right: 1px solid #2c4438; }
  [data-testid="stSidebar"] h1 { font-size: 1.6rem !important; letter-spacing: -.04em; }
  [data-testid="stSidebar"] [data-baseweb="select"] > div { border-color: #598469; background: #20382c; }
  .block-container { max-width: 1180px; padding-top: 2.8rem; padding-bottom: 3rem; }
  h1, h2, h3 { color: #edf4ef; letter-spacing: -.025em; line-height: 1.25; }
  h1 { font-size: 2.15rem !important; font-weight: 650; }
  h2 { font-size: 1.55rem !important; margin-top: 1.25rem; }
  h3 { font-size: 1.15rem !important; }
  p, li { line-height: 1.7; }
  [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--gi-muted); line-height: 1.65; }
  a { color: #a5d5b6; text-underline-offset: 3px; }
  hr { border-color: #30493c; }
  .gi-hero {
    position: relative; isolation: isolate; overflow: hidden;
    background: #1b3227; border: 1px solid #45644f; border-radius: 18px;
    padding: clamp(1.4rem, 4vw, 2.7rem); margin-bottom: 1rem;
    box-shadow: var(--gi-shadow);
  }
  .gi-hero::before {
    content: ""; position: absolute; inset: -15%; z-index: -1; pointer-events: none;
    background: radial-gradient(ellipse at 75% 25%, #52795b40, transparent 58%);
    animation: gi-ambient 28s ease-in-out infinite alternate;
  }
  .gi-eyebrow { color: #acd7b8; font-size: .8rem; letter-spacing: .16em; font-weight: 700; }
  .gi-hero h1 { max-width: 850px; line-height: 1.28; margin: .8rem 0 1.1rem; }
  .gi-hero p { max-width: 760px; line-height: 1.8; color: #d0e0d5; }
  .gi-hero .gi-eyebrow { color: #acd7b8; animation: gi-reveal 500ms ease-out both; }
  .gi-hero h1 { animation: gi-reveal 600ms 60ms ease-out both; }
  .gi-hero p:last-child { animation: gi-reveal 600ms 120ms ease-out both; }
  .gi-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; margin: 1rem 0 1.7rem; animation: gi-reveal 600ms ease-out both; }
  .gi-card, [data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"] > div[style*="border"],
  [data-testid="stColumn"]:has([data-testid="stCaptionContainer"]):not(:has([data-testid="stImage"])) {
    background: var(--gi-surface); border: 1px solid var(--gi-border);
    border-radius: var(--gi-radius); box-shadow: var(--gi-shadow);
  }
  .gi-card { padding: 1.45rem; transition: transform 220ms ease, border-color 220ms ease, box-shadow 220ms ease; }
  .gi-card h3 { margin: .15rem 0 .65rem; }
  .gi-card p { color: #c2d3c8; line-height: 1.7; margin-bottom: 0; }
  .gi-card svg { width: 25px; height: 25px; color: var(--gi-accent); margin-bottom: .65rem; }
  .gi-step { display: flex; align-items: baseline; gap: .85rem; padding: 1rem;
    margin-bottom: .55rem; border: 1px solid #304b3c; background: #172820;
    border-radius: 10px; line-height: 1.65;
    transition: transform 220ms ease, border-color 220ms ease, background 220ms ease; }
  .gi-step span { flex-shrink: 0; color: var(--gi-accent); font-weight: 650; font-size: .85rem; font-variant-numeric: tabular-nums; }
  [data-testid="stMetric"] { padding: 1.2rem; animation: gi-reveal 500ms ease-out both; }
  [data-testid="stMetricValue"] { font-size: clamp(1.3rem, 2.3vw, 1.75rem); color: #e4f0e8; }
  [data-testid="stMetricLabel"] { color: var(--gi-muted); }
  [data-testid="stColumn"]:has([data-testid="stCaptionContainer"]):not(:has([data-testid="stImage"])) { padding: 1.05rem; }
  [data-testid="stExpander"] details { background: #172820; border-color: var(--gi-border); border-radius: var(--gi-radius); }
  [data-testid="stExpander"] summary { padding: .85rem 1rem; }
  [data-testid="stFileUploaderDropzone"], [data-testid="stCameraInput"] { background: var(--gi-surface); border-radius: var(--gi-radius); }
  [data-testid="stFileUploaderDropzone"] { border: 1px dashed #60846d; }
  [data-baseweb="select"] > div, [data-baseweb="input"] { border-color: var(--gi-border); }
  [data-baseweb="select"] > div { transition: border-color 200ms ease; }
  [data-baseweb="select"] > div:hover { border-color: var(--gi-accent); }
  [data-testid="stAlert"] { border-radius: 12px; }
  button[kind="primary"], button[kind="secondary"] {
    border-radius: 10px; padding: .6rem 1rem;
    transition: transform 200ms ease, background-color 200ms ease, border-color 200ms ease, box-shadow 200ms ease;
  }
  button[kind="primary"] { background: #91c9a5; border: 1px solid #a3d5b4; color: #102419;
    font-weight: 650; box-shadow: 0 4px 14px #00000024; animation: gi-reveal 600ms 160ms ease-out backwards; }
  button[kind="primary"] p { color: #102419; }
  button[kind="secondary"] { background: #20362d; color: var(--gi-text); border-color: #52735e; }
  button:focus-visible, a:focus-visible, summary:focus-visible { outline: 2px solid #bae4c8; outline-offset: 4px; }
  @media (hover: hover) and (pointer: fine) {
    .gi-card:hover { transform: translateY(-4px); border-color: #7aae8b; box-shadow: 0 12px 26px #00000030; }
    .gi-step:hover { transform: translateY(-2px); border-color: #729c7e; background: #20382b; }
    button[kind="primary"]:hover:not(:disabled) { background: #acd9bb; border-color: #c0e6cc; transform: translateY(-2px); box-shadow: 0 7px 18px #00000030; }
    button[kind="secondary"]:hover:not(:disabled) { border-color: #91c9a5; background: #2a4535; }
    [data-testid="stExpander"] summary:hover { color: #b6dfc3; }
  }
  @keyframes gi-ambient { from { transform: translate3d(-2%, 0, 0); } to { transform: translate3d(3%, 2%, 0); } }
  @keyframes gi-reveal { from { opacity: 0; transform: translateY(7px); } to { opacity: 1; transform: translateY(0); } }
  @media (max-width: 640px) {
    .gi-grid { grid-template-columns: 1fr; }
    h1 { font-size: 1.75rem !important; }
    .block-container { padding-top: 2rem; }
    .gi-card { padding: 1.2rem; }
  }
  @media (prefers-reduced-motion: reduce) {
    .gi-hero::before, .gi-hero .gi-eyebrow, .gi-hero h1, .gi-hero p:last-child,
    .gi-grid, [data-testid="stMetric"], button[kind="primary"] { animation: none !important; }
    .gi-card, .gi-step, button, [data-baseweb="select"] > div { transition: none !important; }
    .gi-card:hover, .gi-step:hover, button:hover { transform: none !important; }
  }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------
def artifact_signature():
    # Invalidate cache when the model/metadata pair changes.
    return tuple((p.name, p.stat().st_mtime_ns, p.stat().st_size)
                 for p in (APP_DIR / "maize_disease_detection_model.keras",
                           APP_DIR / "model_metadata.json") if p.is_file())

@st.cache_resource(show_spinner=False)
def get_model(signature):
    return load_artifacts(APP_DIR)

def model_prediction(image_like):
    model, _ = get_model(artifact_signature())
    return predict_probabilities(model, image_like)

@st.cache_resource(show_spinner=False)
def get_gradcam(signature):
    from gradcam import GradCAM
    model, _ = get_model(signature)
    return GradCAM(model)


def render_attention_map(image_like, result_index):
    st.markdown("### Where the AI Focused")
    st.caption("Technical explanation: Grad-CAM")
    st.caption("Highlighted regions show where the model focused most when making this prediction.")
    st.caption("Grad-CAM is an explainability aid, not proof that highlighted pixels "
               "are biologically diseased tissue. It is not a disease segmentation map.")
    try:
        with st.spinner("Generating attention map..."):
            attention = get_gradcam(artifact_signature()).generate(image_like, result_index)
        original_col, overlay_col = st.columns(2)
        with original_col:
            st.image(attention.original, caption="Original image", use_container_width=True)
        with overlay_col:
            st.image(attention.overlay, caption=f"Attention for {CLASS_NAMES[result_index]}",
                     use_container_width=True)
        st.caption("Yellow to red: increasing relative positive attention. "
                   "Unhighlighted areas retain their original appearance.")
        if not attention.has_positive_signal:
            st.info("No positive Grad-CAM signal was found for this prediction; "
                    "the overlay is unchanged. This does not establish leaf health.")
    except Exception:
        st.info("The attention map could not be generated for this image. "
                "Your prediction and recommendations are still available.")


st.sidebar.title("GreenIntel")
st.sidebar.caption("v1.0 · Maize screening & decision support")
st.sidebar.markdown("<hr>", unsafe_allow_html=True)

PAGE = st.sidebar.selectbox(
    "Navigate",
    ["Home", "Check a Maize Leaf", "Disease Guide", "About GreenIntel"],
    index=0,
    key="navigation",
)

# ---------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------
def open_detection():
    st.session_state["navigation"] = "Check a Maize Leaf"


def render_home():
    st.markdown("""
<div class="gi-hero">
<p class="gi-eyebrow">GREENINTEL · V1.0</p>
<h1>AI-powered maize disease screening<br>and decision support for farmers.</h1>
<p>Take or upload a maize leaf photo to receive an AI-based screening result,
practical guidance, and weather-related disease context.</p>
</div>
""", unsafe_allow_html=True)
    st.button("Check a Maize Leaf", on_click=open_detection, type="primary")
    st.caption("GreenIntel provides AI-based screening and decision support. It does not replace professional agricultural diagnosis.")
    st.caption("Designed for farmers, agricultural extension workers, cooperatives, and digital agriculture communities.")
    st.subheader("The problem")
    st.write("Maize diseases can be difficult to identify early, especially where timely access to agricultural expertise is limited. Delayed identification may make it harder for farmers to decide what action to take.")
    st.subheader("Who GreenIntel is for")
    st.markdown("- **Smallholder maize farmers** — our primary users.\n- Somali and East African farming communities.\n- Agricultural extension workers.\n- Farmer cooperatives.\n- Students and researchers working in digital agriculture.")
    st.subheader("What GreenIntel helps with")
    features = [
        ("Identify Possible Leaf Problems", "Upload or capture a maize leaf image and receive an AI-based screening result.", '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 8h8v8H8zM9 1v3m6-3v3M9 20v3m6-3v3M1 9h3m-3 6h3m16-6h3m-3 6h3"/>'),
        ("Understand the Result", "See a simple explanation of the prediction and where the AI focused.", '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'),
        ("Know What You Can Do", "Receive disease-specific guidance to support your next decision.", '<path d="M7 17a4 4 0 1 1 0-8 6 6 0 0 1 11-1 4.5 4.5 0 0 1 0 9H7zM8 20v2m5-2v2m5-2v2"/>'),
        ("Understand Weather Risk", "See whether upcoming weather conditions may favor supported maize diseases.", '<path d="M12 2l8 3v6c0 5-4 9-8 11-4-2-8-6-8-11V5zM8 12l3 3 5-6"/>'),
    ]
    cards = "".join(f'<article class="gi-card"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">{icon}</svg><h3>{title}</h3><p>{body}</p></article>' for title, body, icon in features)
    st.markdown(f'<div class="gi-grid">{cards}</div>', unsafe_allow_html=True)
    st.subheader("How GreenIntel works")
    steps = ["Upload or capture a maize leaf image", "Confirm the image contains maize",
             "Basic image-quality checks", "AI screens the maize leaf",
             "See the AI screening result and model score", "See where the AI focused",
             "Read guidance on what you can do", "Check weather and disease risk over the next 72 hours"]
    left, right = st.columns(2)
    for column, offset in ((left, 0), (right, 4)):
        with column:
            st.markdown("".join(f'<div class="gi-step"><span>{i + 1:02d}</span>{steps[i]}</div>' for i in range(offset, offset + 4)), unsafe_allow_html=True)
    st.subheader("Current scope")
    with st.container(border=True):
        st.markdown("**GreenIntel v1.0 supports maize leaf images:** Blight · Common Rust · Gray Leaf Spot · Healthy.")
        st.write("Other crops are not currently supported, and unseen diseases may be misclassified. Model scores are not diagnostic certainty. Results measured on a controlled image dataset may not reflect performance on farm photos.")
        st.caption("GreenIntel v1.0 is research-stage. You confirm that the image contains maize; automatic crop recognition is not yet available.")


def render_about():
    st.title("About GreenIntel")
    st.caption("AI-powered agricultural decision support · Research-stage v1.0")
    st.markdown("""
## Why GreenIntel exists
GreenIntel is an AI-powered agricultural decision-support system designed to help
farmers and agricultural communities screen maize leaf diseases and make more
informed crop-health decisions. It uses computer vision and deep learning to help
identify potential maize leaf problems earlier and support further inspection.

**Smallholder maize farmers are our primary users.** GreenIntel is designed with
Somali and East African farming communities in mind, where timely access to
agricultural expertise and plant-disease support may be limited. It also supports
agricultural extension workers, farmer cooperatives, and students and researchers
working in digital agriculture.

The goal is accessible, understandable, practical screening and guidance for farmer
decision-making. Local-language and voice access are part of the longer-term vision.
Supporting productivity and food security is a motivation, not a measured outcome:
GreenIntel has not demonstrated improvements in farmer income, productivity, food
security, or crop losses. The current implementation remains research-stage v1.0.

## How GreenIntel works
Farmers upload or capture a maize leaf photo and confirm that it contains maize.
Basic image-quality checks run before classification. Results are accompanied by
an attention map, disease-specific guidance, live weather, and a 72-hour screen
for weather conditions that may favor supported diseases.

### The AI System
Built with **Python, TensorFlow/Keras, and Streamlit**, GreenIntel uses **MobileNetV2**, a
convolutional neural network (CNN) architecture, with **ImageNet transfer learning**.
The disease classifier takes **256 × 256 RGB images** and predicts one of four
supported classes: **Blight, Common Rust, Gray Leaf Spot, or Healthy**.
Blight refers to Northern Corn Leaf Blight in this model.

### Training and Evaluation
The disease model was trained using maize images from **PlantVillage**.
The recorded result is **approximately 96.2% accuracy on the held-out PlantVillage test split**.
**This does not represent validated real-world field accuracy.**
The evaluation uses an image-level split; similar leaves and backgrounds may occur
across splits. External field-image evaluation remains necessary.

### Explainability
**Grad-CAM** highlights image regions that influenced the model’s prediction.
It is an explainability aid, **not biological disease segmentation**. Highlighted
pixels are not proof of diseased tissue.

### Weather-Aware Decision Support
**Open-Meteo** supplies current modeled weather and a **72-hour forecast**.
A separate weather module uses transparent, rule-based heuristics for
disease-favorability screening. It does not change the image classifier’s prediction.
Weather-risk labels are **not outbreak forecasts**. Modeled weather is not on-site
measurement, and leaf wetness is not directly measured; moisture proxies are used
where required.

### Current Limitations
- Domain shift between PlantVillage and field images can affect predictions; external field accuracy is not yet fully validated.
- Model confidence may be high even for incorrect predictions.
- Generic pretrained maize validators produced false rejections; there is no validated automatic maize/non-maize gate yet.
- Other crops and unseen diseases are unsupported.
- Field-wide images may behave differently from close-up leaf images.
- Weather values are model estimates; leaf moisture/wetness is approximated where required.

### Future Work — not yet implemented
- Somali/English language support and Somali voice assistance.
- A dedicated CNN validator for **maize leaf / other plant / non-plant**.
- External field-image validation and confidence calibration.
- Out-of-distribution detection and model comparison experiments.
- Additional crops and diseases only after maize is properly validated.
""")
    st.caption("GreenIntel provides AI-based screening and decision support. It does not replace professional agricultural diagnosis.")
    with st.container(border=True):
        st.subheader("Contact GreenIntel")
        st.write("Questions about using GreenIntel, agricultural collaboration, research, or technical development are welcome.")
        st.markdown("**Farmer Support** — Questions about using GreenIntel or understanding an AI screening result.\n\n"
                    "**Agricultural Partnerships** — Collaboration with extension workers, farmer cooperatives, NGOs, and agricultural programs.\n\n"
                    "**Research & Technical Collaboration** — Discussion around AI, digital agriculture, datasets, field validation, and future development.")
        st.markdown("Email: [Abdinajib406@gmail.com](mailto:Abdinajib406@gmail.com)")


def render_disease_guide():
    st.title("Disease Guide")
    st.write("Explore the four supported maize leaf conditions and the guidance already used by GreenIntel.")
    st.caption("Reference guidance only — this page does not analyze an image or provide a diagnosis. The Healthy section describes guidance for that screening result.")
    for disease_name in CLASS_NAMES:
        with st.container(border=True):
            st.subheader(disease_name)
            st.write(_disease_guidance(disease_name))
    st.caption("GreenIntel provides AI-based screening and decision support. It does not replace professional agricultural diagnosis.")


def _disease_guidance(disease_name: str) -> str:
    if disease_name == "Blight":
        return (
            "Xanuunka: **Northern corn leaf blight (Exserohilum turcicum)**.\n\n"
            "**Talo:** Noocyo u adkaysta, wareeg dalagyada, nadiifi qashinka, fungicides (Azoxystrobin/Propiconazole) hore."
        )
    if disease_name == "Common Rust":
        return (
            "Xanuunka: **Common Rust (Puccinia sorghi)**.\n\n"
            "**Talo:** Noocyo u adkaysta, foliar fungicides (mancozeb, pyraclostrobin, azoxystrobin+propiconazole), wareeg dalagyada, nadiifin."
        )
    if disease_name == "Gray Leaf Spot":
        return (
            "Xanuunka: **Gray Leaf Spot (Cercospora zeae-maydis)**.\n\n"
            "**Talo:** Noocyo adkaysi leh, wareeg dalagyada, qari qashinka, fungicides strobilurin/triazole xilli hore."
        )
    return (
        "Model-ku wuxuu saadaaliyey **Healthy**.\n\n"
        "Bixi kormeer joogto ah, NPK dheellitiran, waraabin xigmad leh, wareeg dalagyada, IPM ka hortag cayayaan & cudur."
    )

def render_disease_detection():
    st.title("Check a Maize Leaf")
    st.write("Upload or capture a clear, close-up maize leaf image for AI screening.")
    st.info("GreenIntel v1.0 is designed for maize leaf images only. For best results, "
            "upload a clear, close image of a maize leaf. Other plants, people, objects, "
            "screenshots, and unsupported diseases are outside the supported scope.")
    model_ready = False
    try:
        _, metadata = get_model(artifact_signature())
        model_ready = True
        st.caption("Trained model loaded: " + metadata["architecture"])
    except Exception as exc:
        st.error("The GreenIntel model could not be loaded. Check that the supplied model and matching metadata are available.")
    st.caption("Research prototype: model scores are not diagnostic certainty. "
               "Field images, non-maize images and unseen diseases may be misclassified.")

    tab_upload, tab_camera = st.tabs(["📤 Upload", "📷 Camera"])

    with tab_upload:
        uploaded = st.file_uploader("Choose an Image:", type=["jpg", "jpeg", "png"])
    with tab_camera:
        camera_photo = st.camera_input("Capture a maize leaf image")

    img_for_model = camera_photo or uploaded

    # Region selector (used for weather after prediction)
    st.markdown("---")
    if "region" not in st.session_state:
        st.session_state.region = REGIONS[0]
    names = [r["name"] for r in REGIONS]
    try:
        preset_index = names.index(st.session_state["region"]["name"])
    except Exception:
        preset_index = 0
    selected_name = st.selectbox("Select your city for weather context", names, index=preset_index)
    selected_region = next(r for r in REGIONS if r["name"] == selected_name)
    st.session_state["region"] = selected_region

    if img_for_model is not None:
        image_bytes = img_for_model.getvalue()
        source_kind = "camera" if camera_photo is not None else "upload"
        identity = source_kind + hashlib.sha256(image_bytes).hexdigest()
        if st.session_state.get("confirmation_image") != identity:
            st.session_state["maize_confirmed"] = False
            st.session_state["confirmation_image"] = identity
        confirmed = st.checkbox("I confirm this image contains a maize leaf.", key="maize_confirmed")
        image, quality_failure = check_quality(image_bytes)
        if quality_failure:
            st.error(QUALITY_MESSAGE)
            st.caption(quality_failure)
            return
        st.image(image, caption="Uploaded Image", width=300)
        if not confirmed:
            st.info("Please confirm this image contains a maize leaf before analysis.")
        if st.button("Predict", disabled=not model_ready):
            if not confirmed:
                return
            with st.spinner("Analyzing the image..."):
                try:
                    probabilities = model_prediction(image_bytes)
                    if not accepts_prediction(probabilities, APP_DIR / "prediction_policy.json"):
                        st.warning("Prediction uncertain")
                        st.info(UNCERTAINTY_MESSAGE)
                        return
                    result_index = int(np.argmax(probabilities))
                    confidence_pct = round(float(probabilities[result_index]) * 100, 2)
                    disease_name = CLASS_NAMES[result_index]
                    prediction_col, score_col = st.columns(2)
                    prediction_col.metric("AI Screening Result", disease_name)
                    score_col.metric("Model Score", f"{confidence_pct:.2f}%")
                    st.caption("Model scores are not diagnostic certainty. Confirm findings with a field inspection.")
                    render_attention_map(img_for_model, result_index)
                    st.markdown("### What You Can Do")
                    st.write(_disease_guidance(disease_name))

                except Exception as e:
                    st.error(f"An error occurred during prediction: {e}")
                    return

            # Weather is independent of the image model and optional Grad-CAM.
            from weather_ui import render_weather
            region = st.session_state["region"]
            render_weather(region, disease_name)
    else:
        st.session_state.pop("confirmation_image", None)
        st.session_state.pop("maize_confirmed", None)
        st.info("Upload or capture a maize leaf image to begin.")

# ---------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------
if PAGE == "Home":
    render_home()
elif PAGE == "About GreenIntel":
    render_about()
elif PAGE == "Check a Maize Leaf":
    render_disease_detection()
elif PAGE == "Disease Guide":
    render_disease_guide()


st.divider()
st.caption("GreenIntel v1.0 · Maize screening & decision support for farmers · Contact details in About GreenIntel")
