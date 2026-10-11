# GreenIntel v1.0

### AI-Powered Maize Disease Screening and Agricultural Decision Support

**GreenIntel** is an AI-powered agricultural technology project designed to help farmers identify potential maize leaf diseases earlier using computer vision and deep learning.

The system is designed with **smallholder maize farmers, Somali and East African farming communities, agricultural extension workers, farmer cooperatives, and people working in digital agriculture** in mind.

GreenIntel combines image-based disease screening, explainable AI, practical disease guidance, and weather-aware disease-risk information to support more informed crop-health decisions.

> **GreenIntel provides AI-based screening and decision support. It is not a replacement for professional agricultural diagnosis.**

---

## Why GreenIntel?

Maize diseases can be difficult to identify early, particularly in communities where timely access to agricultural expertise may be limited.

A farmer may notice unusual spots, discoloration, or damage on a maize leaf but may not immediately know what the problem is or what action to consider next.

GreenIntel explores how accessible AI tools can help bridge that gap.

The goal is simple:

**Take a maize leaf photo → receive an AI screening result → understand the result → see practical guidance → understand relevant weather conditions.**

GreenIntel is built around the idea that artificial intelligence should not only be technically powerful, but also **practical, understandable, and accessible to the farming communities that may benefit from it most.**

---

## Who GreenIntel Is For

GreenIntel is designed with the following users in mind:

- **Smallholder maize farmers**
- **Somali and East African farming communities**
- **Agricultural extension workers**
- **Farmer cooperatives**
- **Students and researchers working in digital agriculture**

The primary focus is the farmer experience, while the project also maintains technical transparency for researchers, developers, and agricultural professionals.

---

# What GreenIntel Can Do

## 1. AI-Based Maize Disease Screening

GreenIntel uses a trained **MobileNetV2 convolutional neural network with ImageNet transfer learning** to classify maize leaf images into four currently supported conditions:

- **Blight**
- **Common Rust**
- **Gray Leaf Spot**
- **Healthy**

The model receives RGB maize leaf images resized to **256 × 256 pixels**.

---

## GreenIntel in Action

### Farmer-Focused Home

![GreenIntel Home](docs/screenshots/greenintel-home.png)

### Check a Maize Leaf

![Maize Screening](docs/screenshots/maize-screening.png)

### Explainable AI with Grad-CAM

![Grad-CAM Explanation](docs/screenshots/gradcam-explanation.png)

### Weather-Aware Disease Risk

![Weather and Disease Risk](docs/screenshots/weather-risk.png)

## 2. Explainable AI with Grad-CAM

GreenIntel does not only display a prediction.

For accepted predictions, it generates a **Grad-CAM attention map** showing the image regions that contributed most strongly to the model's decision.

This makes the model easier to inspect and understand.

> Grad-CAM is an explainability tool. Highlighted regions are **not proof that those pixels contain diseased biological tissue**, and the heatmap is not a disease-segmentation map.

For implementation details, see [GRADCAM.md](GRADCAM.md).

---

## 3. Practical Disease Guidance

After a supported disease is predicted, GreenIntel provides disease-specific guidance intended to help users understand possible next steps.

The application also includes a **Disease Guide** covering the four supported conditions.

The guidance is decision support rather than a substitute for advice from an agricultural professional.

---

## 4. Live Weather and Disease-Risk Context

GreenIntel integrates live and forecast weather information using **Open-Meteo**.

The system currently provides:

- current modeled temperature
- relative humidity
- precipitation
- precipitation probability
- a 72-hour weather forecast
- weather-favorability screening for supported maize diseases

Forecast information is divided into:

- **Next 24 hours**
- **24–48 hours**
- **48–72 hours**

The weather component is separate from the image classifier.

For example, an image may currently be classified as **Healthy** while upcoming weather conditions may still be favorable for disease development.

> Weather-favorability labels are transparent screening heuristics. They are not validated outbreak forecasts.

For methodology and limitations, see [WEATHER.md](WEATHER.md).

---

## 5. Safer Image Analysis

GreenIntel v1.0 includes basic input safeguards before disease analysis.

The system:

- requires the user to confirm that the image contains a maize leaf
- blocks unreadable or corrupted files
- blocks extremely small images
- checks for extremely dark images
- checks for images with extremely little sharp detail

These checks evaluate **image quality only**.

GreenIntel v1.0 does not yet contain a validated automatic maize-versus-non-maize recognition model.

A dedicated crop-validation model is planned as future work.

---

# How GreenIntel Works

```text
Upload or capture a maize leaf image
                │
                ▼
Confirm the image contains maize
                │
                ▼
Basic image-quality checks
                │
                ▼
MobileNetV2 disease classifier
                │
                ▼
AI screening result + model score
                │
                ▼
Grad-CAM explainability
                │
                ▼
Disease-specific guidance
                │
                ▼
Live weather information
                │
                ▼
72-hour disease-favorability screening
```

---

# Current Application Navigation

GreenIntel v1.0 currently includes:

### Home

Explains the agricultural problem, intended users, benefits, and how to start.

### Check a Maize Leaf

The main analysis workflow:

- upload or camera image
- maize confirmation
- image-quality checks
- AI screening
- model score
- Grad-CAM
- disease guidance
- weather context

### Disease Guide

Provides farmer-readable information for the four currently supported conditions.

### About GreenIntel

Explains the mission, technology, evaluation, limitations, and future development of the project.

---

# Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| AI framework | TensorFlow / Keras |
| Disease model | MobileNetV2 |
| Learning approach | ImageNet transfer learning |
| Application framework | Streamlit |
| Explainable AI | Grad-CAM |
| Image processing | Pillow / NumPy |
| Weather data | Open-Meteo |
| Evaluation | scikit-learn |
| Model input | 256 × 256 RGB |

---

# Model Development

## Dataset

The disease classifier was trained using maize leaf images from the **PlantVillage** dataset.

The project uses the original unaugmented maize image classes corresponding to:

- Blight
- Common Rust
- Gray Leaf Spot
- Healthy

Exact duplicate detection was performed before dataset splitting using file-level and decoded-image checks.

---

## Data Split

The deduplicated dataset was split deterministically by class into approximately:

- **70% training**
- **15% validation**
- **15% test**

with a fixed random seed for reproducibility.

Augmentation was applied only to the training data.

---

## Transfer Learning

GreenIntel uses **MobileNetV2**, which is itself a convolutional neural network architecture.

Instead of training a CNN entirely from scratch, the project uses an ImageNet-pretrained MobileNetV2 backbone and adapts it to maize disease classification.

The training workflow included:

- pretrained ImageNet weights
- frozen feature-extraction stage
- later fine-tuning
- training-only image augmentation
- class weighting
- dropout
- early stopping
- learning-rate reduction
- checkpointing based on validation performance

---

# Evaluation

The final held-out PlantVillage test set contained **578 images**.

The model produced approximately:

**96.2% held-out test accuracy**

This result represents performance on the project's PlantVillage image-level test split.

It **must not be interpreted as validated field accuracy**.

PlantVillage images differ from real farm images in factors such as:

- backgrounds
- lighting
- occlusion
- camera quality
- mixed infections
- environmental conditions
- unseen diseases

The repository includes evaluation artifacts such as:

- confusion matrix
- per-image test predictions
- test metrics
- learning curves
- split manifests
- duplicate-removal reports
- model summary
- training history

See the [`training_reports/`](training_reports/) directory.

---

## Important Confidence Limitation

Softmax confidence should not be interpreted as diagnostic certainty.

During held-out testing, some incorrect predictions still received very high model scores.

Because correct and incorrect prediction scores overlap, GreenIntel v1.0 does **not** enable an arbitrary confidence-based rejection threshold by default.

The uncertainty mechanism remains configurable for future calibration using representative external data.

See [V1_VALIDATION.md](V1_VALIDATION.md).

---

# Weather-Aware Decision Support

The weather system uses current and hourly forecast information to screen whether environmental conditions may favor:

- Northern Corn Leaf Blight
- Common Rust
- Gray Leaf Spot

The implementation uses transparent temperature, humidity, rain, and persistence rules.

Important limitations include:

- leaf wetness is not directly measured
- humidity and rainfall can only act as proxies
- irrigation is unknown
- field microclimate is unknown
- pathogen presence is unknown
- crop variety and growth stage are unknown

Therefore, the output should be interpreted as:

**environmental disease favorability**

rather than:

**disease diagnosis or outbreak prediction**

See [WEATHER.md](WEATHER.md) for the complete methodology.

---

# Installation

## Requirements

GreenIntel v1.0 is designed for **Python 3.11 or Python 3.12**.

Python 3.12 is recommended for the current environment.

---

## Windows PowerShell

Clone the repository:

```powershell
git clone https://github.com/Abdinajib-Mahamed/greenintel-v1.0.git
```

Enter the project:

```powershell
cd greenintel-v1.0
```

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Upgrade pip:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run GreenIntel:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local Streamlit URL displayed in the terminal.

---

## Linux / macOS

Create the environment:

```bash
python3.12 -m venv .venv
```

Install dependencies:

```bash
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

Run:

```bash
.venv/bin/python -m streamlit run app.py
```

---

# Using GreenIntel

1. Open **Check a Maize Leaf**.
2. Upload a maize leaf image or use the camera.
3. Select the appropriate supported location for weather context.
4. Confirm:
   **I confirm this image contains a maize leaf.**
5. Select **Predict**.
6. Review the **AI Screening Result**.
7. Review the **Model Score**.
8. View **Where the AI Focused** for the Grad-CAM explanation.
9. Read **What You Can Do**.
10. Review **Weather & Disease Risk**.

For best results, use a clear and close image of a maize leaf.

---

# Project Structure

```text
greenintel-v1.0/
│
├── app.py
├── inference.py
├── gradcam.py
├── maize_common.py
├── weather_service.py
├── weather_risk.py
├── weather_ui.py
│
├── maize_disease_detection_model.keras
├── model_metadata.json
├── prediction_policy.py
├── prediction_policy.json
│
├── train.py
├── requirements.txt
├── requirements-training.txt
│
├── tests/
├── training_reports/
├── .streamlit/
│
├── MODEL_CARD.md
├── GRADCAM.md
├── WEATHER.md
├── V1_VALIDATION.md
├── UI_VALIDATION.md
└── README.md
```

---

# Validation and Testing

GreenIntel includes focused tests covering areas such as:

- preprocessing consistency
- model metadata
- class ordering
- prediction-policy behavior
- Grad-CAM generation
- upload/camera gating
- image-quality checks
- weather logic
- failure behavior

These engineering tests confirm software behavior.

They **do not establish real-world disease-detection accuracy**.

For release-specific validation information, see:

- [V1_VALIDATION.md](V1_VALIDATION.md)
- [UI_VALIDATION.md](UI_VALIDATION.md)
- [MODEL_CARD.md](MODEL_CARD.md)

---

# Current Limitations

GreenIntel v1.0 has important limitations.

### Field Validation

The current reported evaluation is based primarily on PlantVillage imagery.

Real-world field validation is still required.

### Supported Crops

GreenIntel currently supports **maize only**.

### Supported Conditions

Only four classes are currently supported:

- Blight
- Common Rust
- Gray Leaf Spot
- Healthy

### Unsupported Diseases

An unseen maize disease may still be forced into one of the supported classes.

### Non-Maize Images

The current disease classifier is a closed-set classifier.

GreenIntel does not yet contain a validated automatic maize-versus-non-maize detector.

### Confidence

High model scores do not guarantee correctness.

### Weather

Open-Meteo values are modeled weather estimates rather than measurements taken directly inside the user's field.

### Grad-CAM

Grad-CAM visualizes model attention rather than biological disease boundaries.

---

# Future Development

GreenIntel's longer-term development roadmap includes:

### Dedicated Crop Validation

Train a dedicated lightweight validation model for:

```text
Maize leaf
Other plant
Non-plant
```

### External Field Validation

Evaluate the system using:

- real farm images
- different phones
- different backgrounds
- different lighting conditions
- different locations
- different seasons

### Confidence Calibration

Develop a defensible uncertainty policy using an independent representative calibration dataset.

### Out-of-Distribution Detection

Detect images that differ strongly from the model's supported training distribution.

### Somali and English Support

Provide a bilingual interface to make the system more accessible to Somali farming communities while maintaining English accessibility.

### Voice Assistance

Allow farmers to listen to screening results and guidance.

### Additional Crops

Expand to additional crops only after the maize system is more thoroughly validated.

Potential future areas may include crops such as tomato, potato, cassava, rice, or wheat, depending on data quality and local agricultural needs.

---

# Long-Term Vision

GreenIntel's long-term vision is broader than disease classification.

The aim is to explore how accessible AI can support farmers through:

- crop-health screening
- understandable AI explanations
- local-language access
- voice assistance
- practical agricultural guidance
- weather-aware decision support
- future multi-crop intelligence

The project is particularly motivated by the opportunity to make agricultural technology more accessible to **Somali and East African farming communities**, while building technology that can also contribute to broader digital-agriculture research.

> **GreenIntel is more than a disease-detection model. It is a step toward making AI practical, accessible, and meaningful for the farming communities that need it most.**

---

# Documentation

More detailed technical documentation is available in:

- [MODEL_CARD.md](MODEL_CARD.md) — model information and limitations
- [GRADCAM.md](GRADCAM.md) — explainability implementation
- [WEATHER.md](WEATHER.md) — weather-risk methodology
- [V1_VALIDATION.md](V1_VALIDATION.md) — v1.0 validation policy
- [UI_VALIDATION.md](UI_VALIDATION.md) — interface regression checks
- [`training_reports/`](training_reports/) — training and evaluation artifacts

---

# References

### PlantVillage Dataset

PlantVillage Dataset  
https://github.com/spMohanty/PlantVillage-Dataset

### Plant Disease Recognition Using Deep Learning

Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016).  
*Using deep learning for image-based plant disease detection.*  
Frontiers in Plant Science, 7, 1419.  
https://doi.org/10.3389/fpls.2016.01419

### TensorFlow MobileNetV2

https://www.tensorflow.org/api_docs/python/tf/keras/applications/MobileNetV2

### TensorFlow Transfer Learning

https://www.tensorflow.org/tutorials/images/transfer_learning

### Open-Meteo

https://open-meteo.com/

---

# Contact GreenIntel

Questions about using GreenIntel, agricultural collaboration, research, or technical development are welcome.

### Farmer Support

Questions about using GreenIntel or understanding an AI screening result.

### Agricultural Partnerships

Collaboration with agricultural extension workers, farmer cooperatives, NGOs, and agricultural programs.

### Research & Technical Collaboration

Discussion around artificial intelligence, digital agriculture, datasets, field validation, and future development.

**Email:** Abdinajib406@gmail.com

---

# Project Status

**GreenIntel v1.0**

Current focus:

**Maize disease screening + explainable AI + agricultural guidance + weather-aware decision support**

GreenIntel remains under active development and requires additional real-world field evaluation before its predictions should be used as definitive agricultural diagnoses.

---

## Copyright

Copyright © 2026 Abdinajib Mahamed.

No open-source license is currently granted for reuse, redistribution, modification, or commercial use of the source code without permission from the project owner.
