"""Framework-independent model inference for the FastAPI web UI."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"


@lru_cache(maxsize=1)
def load_diabetes_assets():
    return (
        joblib.load(MODEL_DIR / "diabetes_model.pkl"),
        joblib.load(MODEL_DIR / "scaler.pkl"),
    )


@lru_cache(maxsize=1)
def load_pneumonia_model():
    import tensorflow as tf

    return tf.keras.models.load_model(MODEL_DIR / "pneumonia_model.keras")


@lru_cache(maxsize=1)
def load_parkinsons_assets():
    import tensorflow as tf

    return (
        tf.keras.models.load_model(MODEL_DIR / "parkinsons_model.keras"),
        joblib.load(MODEL_DIR / "parkinsons_scaler.pkl"),
    )


def predict_diabetes(values: dict) -> tuple[str, float, int]:
    model, scaler = load_diabetes_assets()
    feature_order = [
        "Age", "BMI", "HighBP", "HighChol", "CholCheck", "Smoker", "Stroke",
        "HeartDiseaseorAttack", "PhysActivity", "Fruits", "Veggies",
        "HvyAlcoholConsump", "AnyHealthcare", "NoDocbcCost", "GenHlth",
        "MentHlth", "PhysHlth", "DiffWalk", "Sex", "Education", "Income",
    ]
    frame = pd.DataFrame([values])[feature_order]
    scaled = scaler.transform(frame)
    prediction = int(model.predict(scaled)[0])
    probability = float(model.predict_proba(scaled)[0][1] * 100)
    outcome = "High Diabetes Risk" if prediction else "No Diabetes Risk"
    confidence = probability if prediction else 100 - probability
    return outcome, confidence, prediction


def predict_pneumonia(image_bytes: bytes) -> tuple[str, float]:
    from PIL import Image

    model = load_pneumonia_model()
    image = Image.open(BytesIO(image_bytes)).convert("RGB").resize((150, 150))
    array = np.expand_dims(np.asarray(image, dtype=np.float32) / 255.0, axis=0)
    probability = float(model.predict(array, verbose=0)[0][0] * 100)
    outcome = "Pneumonia Detected" if probability > 50 else "No Pneumonia Detected"
    confidence = probability if probability > 50 else 100 - probability
    return outcome, confidence


def predict_parkinsons(audio_bytes: bytes) -> tuple[str, float]:
    import librosa

    model, scaler = load_parkinsons_assets()
    y, sr = librosa.load(BytesIO(audio_bytes), sr=None)
    if len(y) < sr * 5:
        raise ValueError("Audio must be at least 5 seconds long.")

    rms = librosa.feature.rms(y=y).mean()
    zcr = librosa.feature.zero_crossing_rate(y).mean()
    flatness = librosa.feature.spectral_flatness(y=y).mean()
    features = {
        "MDVP:Fo(Hz)": librosa.feature.spectral_centroid(y=y, sr=sr).mean(),
        "MDVP:Fhi(Hz)": librosa.feature.spectral_bandwidth(y=y, sr=sr).mean(),
        "MDVP:Flo(Hz)": librosa.feature.spectral_rolloff(y=y, sr=sr).mean(),
        "MDVP:Jitter(%)": zcr,
        "MDVP:Jitter(Abs)": abs(zcr),
        "MDVP:RAP": zcr / 2,
        "MDVP:PPQ": zcr / 3,
        "Jitter:DDP": zcr * 3,
        "MDVP:Shimmer": rms,
        "MDVP:Shimmer(dB)": 20 * np.log10(max(rms, 1e-12)),
        "Shimmer:APQ3": rms / 3,
        "Shimmer:APQ5": rms / 5,
        "MDVP:APQ": rms / 2,
        "Shimmer:DDA": rms * 3,
        "NHR": flatness,
        "HNR": rms / max(flatness, 1e-12),
        "RPDE": 0.0,
        "DFA": 0.0,
        "spread1": 0.0,
        "spread2": 0.0,
        "D2": 0.0,
        "PPE": 0.0,
    }
    frame = pd.DataFrame([features])
    prediction = float(model.predict(scaler.transform(frame), verbose=0)[0][0])
    probability = prediction * 100
    outcome = "Parkinson’s Signals Detected" if prediction > 0.5 else "No Parkinson’s Signals Detected"
    confidence = probability if prediction > 0.5 else 100 - probability
    return outcome, confidence
