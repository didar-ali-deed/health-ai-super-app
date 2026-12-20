---
title: Health AI Super App
sdk: streamlit
sdk_version: 1.45.1
app_file: app.py
pinned: false
---

# Health AI Super App

A multi-condition machine-learning demonstration built with **Python and Streamlit**. The application brings together separate model workflows for diabetes risk classification, Parkinson's-related screening, and pneumonia image classification, with an interface for running sample predictions.

> **Important:** This is an educational and research demonstration, not a clinically validated medical device. Its outputs are not diagnoses and must not be used to make treatment, medication, or emergency-care decisions. Consult a qualified healthcare professional for medical advice.

## Application

[Open the Streamlit demo](https://health-ai-super-app-deed.streamlit.app/)

The repository also includes a FastAPI-based web interface. See the local run instructions below.

## What the project demonstrates

- **Diabetes model:** tabular feature input with an XGBoost classifier.
- **Parkinson's audio experiment:** an experimental upload flow that currently feeds proxy/placeholder values into a model trained on a separate tabular voice-feature dataset. It is not a valid Parkinson's screening implementation; see the limitations below.
- **Pneumonia model:** chest X-ray image classification using a TensorFlow/Keras CNN.
- **Application layer:** Streamlit pages, custom styling, account-related flows, and SQLite-backed application data.
- **Alternative web interface:** FastAPI routes and server-rendered pages that reuse the model and database components.

The diabetes and pneumonia demonstrations use different input types and must be evaluated independently. The Parkinson's upload path has a feature-distribution mismatch and must not be interpreted as a screening result.

## Reported model metrics

The existing project reports the following accuracy figures:

| Task | Model | Accuracy reported in the project |
|---|---|---:|
| Diabetes classification | XGBoost | ~88% |
| Parkinson's tabular training experiment | DNN (Keras) | ~91% reported on dataset features; **not representative of uploaded-audio inference** |
| Pneumonia image classification | CNN (TensorFlow) | ~92% |

These are repository-reported training/evaluation figures, not independent validation. In particular, the Parkinson's accuracy is measured on tabular features from the training dataset. The uploaded-audio code substitutes spectral/energy proxies for several biomedical voice measures and hard-codes other features to zero; its input distribution therefore does not match the training data. That upload path is not a valid Parkinson's screening implementation. Accuracy alone also omits sensitivity, specificity, calibration, subgroup performance, leakage, and external validation.

## Technology stack

- **Language:** Python
- **ML:** XGBoost, TensorFlow, Keras, Librosa, OpenCV
- **Application:** Streamlit and FastAPI
- **Persistence:** SQLite and Joblib
- **Serving:** Uvicorn for the FastAPI application

## Repository structure

```text
health-ai-super-app/
├── app.py
├── layout.py
├── style.css
├── database.py
├── requirements.txt
├── web_requirements.txt
├── web_app.py
├── pages/
│   ├── login.py
│   ├── about.py
│   ├── contact.py
│   ├── diabetes.py
│   ├── pneumonia.py
│   ├── parkinsons.py
│   └── privacy.py
├── diabetes_analysis/
├── speech_analysis/
├── xray_analysis/
├── static/
└── data/
```

Model and data subdirectories contain the task-specific implementation and assets. Dataset files may be excluded from Git; check the repository contents and data instructions before running a model locally.

## Run with Streamlit

### 1. Clone the repository

```bash
git clone https://github.com/didar-ali-deed/health-ai-super-app.git
cd health-ai-super-app
```

### 2. Create a virtual environment and install dependencies

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Start the app

```bash
streamlit run app.py
```

## Run the FastAPI interface

Install the additional web dependencies and start Uvicorn:

```bash
python -m pip install -r requirements.txt -r web_requirements.txt
python -m uvicorn web_app:app --reload
```

Set a strong, persistent `SESSION_SECRET` environment variable before deployment. If omitted, the app generates a random process-local secret and existing sessions will be invalidated after a restart. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

### Optional password-reset email configuration

To enable SMTP delivery for password-reset messages, configure the following environment variables before starting the FastAPI application:

```text
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-address@example.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-address@example.com
APP_BASE_URL=http://127.0.0.1:8000
```

Use an email-provider app password where required. Do not commit credentials or place real secrets in source control. Without SMTP configuration, the local application can run but password-reset email delivery is unavailable.

## Deployment

The Streamlit application is configured for Streamlit Community Cloud. The FastAPI interface can be deployed separately to a compatible ASGI host after configuring its environment variables, persistent storage requirements, and model assets.

## Known limitations and responsible use

- The Parkinson's voice-upload implementation is experimental and technically mismatched: it maps generic Librosa spectral/energy proxies to feature names such as jitter and shimmer, and supplies zero placeholders for several other features. Those are not valid replacements for the biomedical voice measurements used by the training dataset. Do not describe or use this path as Parkinson's detection until the feature extraction is replaced with a validated, training-compatible implementation.
- The reported model accuracies are repository-reported results only. They do not establish clinical performance, and the Parkinson's dataset accuracy does not apply to the current uploaded-audio path.

## Data, validation, and responsible use

Before relying on any model output, verify:

- The source dataset, license, collection method, and patient/population coverage.
- The exact train/validation/test split and whether subjects or institutions overlap across splits.
- Class balance and clinically relevant metrics, including sensitivity and specificity.
- Calibration and external validation on representative data.
- Privacy, consent, security, and retention controls for any real health information.

Do not upload identifiable patient records to an untrusted deployment. The project is not presented as a regulated or clinically certified system.

## License

The repository identifies the project as MIT-licensed. See the `LICENSE` file for the applicable terms.
