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
from translations import translate, HOME_HERO, ABOUT_TEXT, GUIDANCE
APP_DIR = Path(__file__).resolve().parent


def t(text, **values):
    return translate(text, st.session_state.get("language", "English"), **values)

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
    if st.session_state.get('inference_version') == 'v1.2e':
        from inference import HIERARCHICAL_FILES
        paths = [APP_DIR / 'models/v1_2e' / name for name in HIERARCHICAL_FILES]
    else:
        paths = [APP_DIR / 'maize_disease_detection_model.keras', APP_DIR / 'model_metadata.json']
    return tuple((p.name, p.stat().st_mtime_ns, p.stat().st_size,
                  hashlib.sha256(p.read_bytes()).hexdigest())
                 for p in paths if p.is_file())

@st.cache_resource(show_spinner=False)
def get_model(signature):
    return load_artifacts(APP_DIR)


@st.cache_resource(show_spinner=False)
def get_hierarchical_models(signature):
    from inference import load_hierarchical_artifacts
    return load_hierarchical_artifacts(APP_DIR / 'models/v1_2e')


@st.cache_resource(show_spinner=False)
def get_hierarchical_gradcam(signature, stage):
    from gradcam import GradCAM
    first, second, _, _ = get_hierarchical_models(signature)
    return GradCAM(first, class_count=2, binary_sigmoid=True) if stage == 1 else GradCAM(second, class_count=3)

def model_prediction(image_like):
    model, _ = get_model(artifact_signature())
    return predict_probabilities(model, image_like)

@st.cache_resource(show_spinner=False)
def get_gradcam(signature):
    from gradcam import GradCAM
    model, _ = get_model(signature)
    return GradCAM(model)


def result_identity(image_identity):
    """Bind session output to its source, artifacts and exact acceptance policy."""
    policy = APP_DIR / "prediction_policy.json"
    policy_identity = hashlib.sha256(policy.read_bytes()).hexdigest() if policy.is_file() else None
    return (image_identity, artifact_signature(), policy_identity, tuple(CLASS_NAMES),
            st.session_state.get('inference_version', 'stable'))


def render_attention_map(image_like, result_index):
    st.markdown(t("### Where the AI Focused"))
    st.caption(t("Technical explanation: Grad-CAM"))
    st.caption(t("Highlighted regions show where the model focused most when making this prediction."))
    st.caption(t("Grad-CAM is an explainability aid, not proof that highlighted pixels "
               "are biologically diseased tissue. It is not a disease segmentation map."))
    try:
        saved = st.session_state["accepted_result"]
        if saved.get('hierarchical'):
            st.caption(t('Grad-CAM explains Stage 1 Healthy evidence.' if saved['hierarchical']['attention_stage'] == 1
                         else 'Grad-CAM explains the Stage 2 specialist only, not the Stage 1 routing decision.'))
        if "attention" not in saved:
            # Cache failures too: language changes must never rerun Grad-CAM.
            saved["attention"] = None
            with st.spinner(t("Generating attention map...")):
                if saved.get('hierarchical'):
                    route = saved['hierarchical']
                    saved['attention'] = get_hierarchical_gradcam(artifact_signature(), route['attention_stage']).generate(image_like, route['attention_index'])
                else:
                    saved["attention"] = get_gradcam(artifact_signature()).generate(image_like, result_index)
        attention = saved["attention"]
        if attention is None:
            raise RuntimeError("Attention unavailable")
        original_col, overlay_col = st.columns(2)
        with original_col:
            st.image(attention.original, caption=t("Original image"), use_container_width=True)
        with overlay_col:
            st.image(attention.overlay, caption=t("Attention for {disease}", disease=t(CLASS_NAMES[result_index])),
                     use_container_width=True)
        st.caption(t("Yellow to red: increasing relative positive attention. "
                   "Unhighlighted areas retain their original appearance."))
        if not attention.has_positive_signal:
            st.info(t("No positive Grad-CAM signal was found for this prediction; "
                    "the overlay is unchanged. This does not establish leaf health."))
    except Exception:
        st.info(t("The attention map could not be generated for this image. "
                "Your prediction and recommendations are still available."))


st.sidebar.title("GreenIntel")
st.sidebar.caption(t("v1.0 · Maize screening & decision support"))
st.sidebar.markdown("<hr>", unsafe_allow_html=True)

st.session_state["navigation"] = st.session_state.get("navigation", "Home")
PAGE = st.sidebar.selectbox(
    t("Navigate"),
    ["Home", "Check a Maize Leaf", "Disease Guide", "About GreenIntel"],
    index=0,
    key="navigation",
    format_func=lambda name, language=st.session_state.get("language", "English"): translate(name, language),
)
st.sidebar.selectbox("Language / Luqadda", ["English", "Soomaali"], key="language")

# ---------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------
def open_detection():
    st.session_state["navigation"] = "Check a Maize Leaf"


def render_home():
    st.markdown(t(HOME_HERO), unsafe_allow_html=True)
    st.button(t("Check a Maize Leaf"), on_click=open_detection, type="primary")
    st.caption(t("GreenIntel provides AI-based screening and decision support. It does not replace professional agricultural diagnosis."))
    st.caption(t("Designed for farmers, agricultural extension workers, cooperatives, and digital agriculture communities."))
    st.subheader(t("The problem"))
    st.write(t("Maize diseases can be difficult to identify early, especially where timely access to agricultural expertise is limited. Delayed identification may make it harder for farmers to decide what action to take."))
    st.subheader(t("Who GreenIntel is for"))
    st.markdown(t("- **Smallholder maize farmers** — our primary users.\n- Somali and East African farming communities.\n- Agricultural extension workers.\n- Farmer cooperatives.\n- Students and researchers working in digital agriculture."))
    st.subheader(t("What GreenIntel helps with"))
    features = [
        ("Identify Possible Leaf Problems", "Upload or capture a maize leaf image and receive an AI-based screening result.", '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 8h8v8H8zM9 1v3m6-3v3M9 20v3m6-3v3M1 9h3m-3 6h3m16-6h3m-3 6h3"/>'),
        ("Understand the Result", "See a simple explanation of the prediction and where the AI focused.", '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'),
        ("Know What You Can Do", "Receive disease-specific guidance to support your next decision.", '<path d="M7 17a4 4 0 1 1 0-8 6 6 0 0 1 11-1 4.5 4.5 0 0 1 0 9H7zM8 20v2m5-2v2m5-2v2"/>'),
        ("Understand Weather Risk", "See whether upcoming weather conditions may favor supported maize diseases.", '<path d="M12 2l8 3v6c0 5-4 9-8 11-4-2-8-6-8-11V5zM8 12l3 3 5-6"/>'),
    ]
    cards = "".join(f'<article class="gi-card"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">{icon}</svg><h3>{t(title)}</h3><p>{t(body)}</p></article>' for title, body, icon in features)
    st.markdown(f'<div class="gi-grid">{cards}</div>', unsafe_allow_html=True)
    st.subheader(t("How GreenIntel works"))
    steps = ["Upload or capture a maize leaf image", "Confirm the image contains maize",
             "Basic image-quality checks", "AI screens the maize leaf",
             "See the AI screening result and model score", "See where the AI focused",
             "Read guidance on what you can do", "Check weather and disease risk over the next 72 hours"]
    left, right = st.columns(2)
    for column, offset in ((left, 0), (right, 4)):
        with column:
            st.markdown("".join(f'<div class="gi-step"><span>{i + 1:02d}</span>{t(steps[i])}</div>' for i in range(offset, offset + 4)), unsafe_allow_html=True)
    st.subheader(t("Current scope"))
    with st.container(border=True):
        st.markdown(t("**GreenIntel v1.0 supports maize leaf images:** Blight · Common Rust · Gray Leaf Spot · Healthy."))
        st.write(t("Other crops are not currently supported, and unseen diseases may be misclassified. Model scores are not diagnostic certainty. Results measured on a controlled image dataset may not reflect performance on farm photos."))
        st.caption(t("GreenIntel v1.0 is research-stage. You confirm that the image contains maize; automatic crop recognition is not yet available."))


def render_about():
    st.title(t("About GreenIntel"))
    st.caption(t("AI-powered agricultural decision support · Research-stage v1.0"))
    st.markdown(t(ABOUT_TEXT))
    st.caption(t("GreenIntel provides AI-based screening and decision support. It does not replace professional agricultural diagnosis."))
    with st.container(border=True):
        st.subheader(t("Contact GreenIntel"))
        st.write(t("Questions about using GreenIntel, agricultural collaboration, research, or technical development are welcome."))
        st.markdown(t("**Farmer Support** — Questions about using GreenIntel or understanding an AI screening result.\n\n"
                    "**Agricultural Partnerships** — Collaboration with extension workers, farmer cooperatives, NGOs, and agricultural programs.\n\n"
                    "**Research & Technical Collaboration** — Discussion around AI, digital agriculture, datasets, field validation, and future development."))
        st.markdown(t("Email: [Abdinajib406@gmail.com](mailto:Abdinajib406@gmail.com)"))


def render_disease_guide():
    st.title(t("Disease Guide"))
    st.write(t("Explore the four supported maize leaf conditions and the guidance already used by GreenIntel."))
    st.caption(t("Reference guidance only — this page does not analyze an image or provide a diagnosis. The Healthy section describes guidance for that screening result."))
    for disease_name in CLASS_NAMES:
        with st.container(border=True):
            st.subheader(t(disease_name))
            st.write(_disease_guidance(disease_name))
    st.caption(t("GreenIntel provides AI-based screening and decision support. It does not replace professional agricultural diagnosis."))


def _disease_guidance(disease_name: str) -> str:
    return t(GUIDANCE[disease_name])


@st.fragment
def render_primary_voice(saved, disease_name):
    """A primary click reruns only this fragment, never weather or inference."""
    from speech_summary import short_summary, audio_key
    from tts_clips import common_clip
    from tts_service import availability, synthesize, warmup
    language = st.session_state.get('language', 'English')
    if language != 'Soomaali':
        saved.pop('primary_voice', None)
        return
    try:
        text = short_summary(disease_name)
        key = audio_key(saved, language, text)
        if saved.get('primary_voice', {}).get('key') != key:
            saved.pop('primary_voice', None)
        clip = common_clip(text, language)
        ready = clip is not None or availability()[0]
        st.caption(text)
        clicked = st.button(t('🔊 Listen to the result'), key='listen_primary', disabled=not ready, type='primary')
        if clicked and not saved.get('primary_voice'):
            if clip is None:
                with st.spinner(t('Preparing Somali audio...')):
                    clip = synthesize(text)
            saved['primary_voice'] = {'key': key, 'audio': clip}
        if saved.get('primary_voice'):
            st.audio(saved['primary_voice']['audio'], format='audio/wav', autoplay=clicked)
        if clicked:
            warmup()  # Background only; never delays the pre-generated audio.
        if not ready:
            st.caption(t('Somali audio is unavailable. The text result still works.'))
    except Exception:
        saved.pop('primary_voice', None)
        st.caption(t('Somali audio is unavailable. The text result still works.'))


def render_voice(saved, disease_name):
    """Optional presentation service; classifier/Grad-CAM never called here."""
    from speech_summary import build_summary, audio_key
    from tts_service import availability, synthesize
    language = st.session_state.get('language', 'English')
    st.caption(t('Experimental Somali voice · CC BY-NC 4.0 · Non-commercial use only.'))
    if language != 'Soomaali':
        saved.pop('voice', None)
        st.caption(t('Select Soomaali to hear the displayed Somali result.'))
        return
    try:
        text = build_summary(disease_name)
        key = audio_key(saved, language, text)
        if saved.get('voice', {}).get('key') != key:
            saved.pop('voice', None)
        ready, _ = availability()
        clicked = st.button(t('🔊 Listen to details'), key='listen_result', disabled=not ready)
        if not ready:
            st.caption(t('Somali audio is unavailable. The text result still works.'))
        if clicked and not saved.get('voice'):
            with st.spinner(t('Preparing Somali audio...')):
                saved['voice'] = {'key': key, 'audio': synthesize(text)}
        if saved.get('voice'):
            st.audio(saved['voice']['audio'], format='audio/wav')
    except Exception:
        # Speech is optional. Do not expose subprocess output or disturb results.
        saved.pop('voice', None)
        st.caption(t('Somali audio is unavailable. The text result still works.'))


def render_disease_detection():
    st.title(t("Check a Maize Leaf"))
    st.write(t("Upload or capture a clear, close-up maize leaf image for AI screening."))
    st.info(t("GreenIntel v1.0 is designed for maize leaf images only. For best results, "
            "upload a clear, close image of a maize leaf. Other plants, people, objects, "
            "screenshots, and unsupported diseases are outside the supported scope."))
    st.session_state['inference_version'] = st.session_state.get('inference_version', 'stable')
    model_labels = {'stable': t('Stable v1.0'), 'v1.2e': t('Experimental v1.2e')}
    st.selectbox(t('Inference model'), ('stable', 'v1.2e'), key='inference_version',
                 format_func=model_labels.__getitem__)
    experimental = st.session_state['inference_version'] == 'v1.2e'
    if experimental:
        st.warning(t('Experimental internal candidate — not farmer-ready. All results need confirmation.'))
        st.caption(t('Reported internal grouped holdout: accuracy 86.07%, macro F1 0.8061; Healthy/NLB recall 100%, Rust 55.56%, GLS 72.22%. No external validation.'))
    model_ready = False
    try:
        if experimental:
            _, _, _, metadata = get_hierarchical_models(artifact_signature())
        else:
            _, metadata = get_model(artifact_signature())
        model_ready = True
        st.caption(t("Trained model loaded: ") + ('v1.2e (experimental)' if experimental else metadata["architecture"]))
    except Exception as exc:
        st.error(t("The GreenIntel model could not be loaded. Check that the supplied model and matching metadata are available."))
        if experimental:
            st.info(t('Select Stable v1.0 to continue with the existing model. No automatic fallback was performed.'))
    st.caption(t("Research prototype: model scores are not diagnostic certainty. "
               "Field images, non-maize images and unseen diseases may be misclassified."))

    tab_upload, tab_camera = st.tabs([t("📤 Upload"), t("📷 Camera")])

    with tab_upload:
        st.markdown(t("Choose an Image:"))
        uploaded = st.file_uploader("Choose an Image:", label_visibility="collapsed", type=["jpg", "jpeg", "png"], key="leaf_upload")
    with tab_camera:
        st.markdown(t("Capture a maize leaf image"))
        camera_photo = st.camera_input("Capture a maize leaf image", label_visibility="collapsed", key="leaf_camera")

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
    st.session_state["weather_city"] = st.session_state.get("weather_city", names[preset_index])
    selected_name = st.selectbox(t("Select your city for weather context"), names, index=preset_index, key="weather_city")
    selected_region = next(r for r in REGIONS if r["name"] == selected_name)
    st.session_state["region"] = selected_region

    if img_for_model is not None:
        image_bytes = img_for_model.getvalue()
        source_kind = "camera" if camera_photo is not None else "upload"
        identity = source_kind + hashlib.sha256(image_bytes).hexdigest()
        if st.session_state.get("confirmation_image") != identity:
            st.session_state.pop("accepted_result", None)
            st.session_state["maize_confirmed"] = False
            st.session_state["confirmation_image"] = identity
        st.session_state["maize_confirmed"] = st.session_state.get("maize_confirmed", False)
        confirmed = st.checkbox(t("I confirm this image contains a maize leaf."), key="maize_confirmed")
        compatible = result_identity(identity)
        saved = st.session_state.get("accepted_result")
        if not confirmed or not model_ready or (saved and saved["identity"] != compatible):
            st.session_state.pop("accepted_result", None)
        image, quality_failure = check_quality(image_bytes)
        if quality_failure:
            st.session_state.pop("accepted_result", None)
            st.error(t(QUALITY_MESSAGE))
            st.caption(t(quality_failure))
            return
        st.image(image, caption=t("Uploaded Image"), width=300)
        if not confirmed:
            st.info(t("Please confirm this image contains a maize leaf before analysis."))
        if st.button(t("Predict"), disabled=not model_ready):
            st.session_state.pop("accepted_result", None)
            if not confirmed:
                return
            with st.spinner(t("Analyzing the image...")):
                try:
                    route = None
                    if experimental:
                        from inference import predict_hierarchical
                        first, second, config, _ = get_hierarchical_models(artifact_signature())
                        route = predict_hierarchical(first, second, image_bytes, config)
                        probabilities = (route['stage2_probabilities'] if route['stage2_probabilities'] is not None
                                         else route['stage1_probabilities'])
                    else:
                        probabilities = model_prediction(image_bytes)
                    if not experimental and not accepts_prediction(probabilities, APP_DIR / "prediction_policy.json"):
                        st.warning(t("Prediction uncertain"))
                        st.info(t(UNCERTAINTY_MESSAGE))
                        return
                    result_index = route['result_index'] if route else int(np.argmax(probabilities))
                    st.session_state["accepted_result"] = {
                        "identity": compatible,
                        "probabilities": probabilities.copy(),
                        "result_index": result_index,
                    }
                    if route:
                        st.session_state['accepted_result']['hierarchical'] = route

                except Exception as e:
                    st.error(t("An error occurred during prediction: {error}", error=str(e)))
                    return

        saved = st.session_state.get("accepted_result")
        if saved:
            if saved.get('hierarchical', {}).get('status') == 'uncertain':
                st.warning(t('Uncertain — needs confirmation. No unique hierarchical result.'))
                return
            result_index = saved["result_index"]
            disease_name = CLASS_NAMES[result_index]
            route = saved.get('hierarchical')
            confidence_pct = round(float(route['score'] if route else saved["probabilities"][result_index]) * 100, 2)
            prediction_col, score_col = st.columns(2)
            display_name = 'Blight / Northern Leaf Blight' if route and disease_name == 'Blight' else disease_name
            label = t('Possible {disease} — confirmation recommended', disease=t(display_name)) if route else t(disease_name)
            prediction_col.metric(t("AI Screening Result"), label)
            score_label = ('Stage 1 Healthy score' if route['attention_stage'] == 1 else 'Stage 2 conditional disease score') if route else 'Model Score'
            score_col.metric(t(score_label), f"{confidence_pct:.2f}%")
            if route:
                st.info(t('Needs confirmation. Stage scores are not calibrated diagnostic confidence.'))
                st.caption(t('Stage 1 Diseased score: {score}%. Routing uses the supplied 0.5 boundary, not a validated confidence threshold.', score=f"{float(route['stage1_probabilities'][1])*100:.2f}"))
            st.caption(t("Model scores are not diagnostic certainty. Confirm findings with a field inspection."))
            render_primary_voice(saved, disease_name)
            voice_area = st.container()
            render_attention_map(image_bytes, result_index)
            st.markdown(t("### What You Can Do"))
            st.write(_disease_guidance(disease_name))
            # Always render weather for THIS class and the CURRENT city. Existing
            # weather cache/freshness rules remain the only forecast storage.
            from weather_ui import render_weather
            region = st.session_state["region"]
            st.button(t("Refresh weather"), key="refresh_weather")
            render_weather(region, disease_name)
            with voice_area:
                render_voice(saved, disease_name)
    else:
        st.session_state.pop("accepted_result", None)
        st.session_state.pop("confirmation_image", None)
        st.session_state.pop("maize_confirmed", None)
        st.info(t("Upload or capture a maize leaf image to begin."))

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
st.caption(t("GreenIntel v1.0 · Maize screening & decision support for farmers · Contact details in About GreenIntel"))
