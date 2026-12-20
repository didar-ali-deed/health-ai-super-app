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
    """Block the known-invalid audio inference path until valid features exist."""
    raise NotImplementedError(
        "Parkinson's audio inference is disabled: the model expects biomedical "
        "voice measurements that are not extracted from uploaded audio."
    )
