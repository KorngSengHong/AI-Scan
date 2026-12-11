import json
import os
import numpy as np
import tensorflow as tf
from PIL import Image

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(PROJECT_DIR, "models", "cat_coffee_model.keras")
LABELS_PATH = os.path.join(PROJECT_DIR, "models", "labels.json")

_model = None
_labels = None

def load_model():
    global _model, _labels
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                f"Trained model not found at {MODEL_PATH}. "
                "Add dataset images and run train.py."
            )
        _model = tf.keras.models.load_model(MODEL_PATH)
        if not os.path.exists(LABELS_PATH):
            raise FileNotFoundError(
                f"Model labels not found at {LABELS_PATH}. Run train.py again."
            )
        with open(LABELS_PATH, encoding="utf-8") as f:
            _labels = json.load(f)
    return _model, _labels

def predict_image(image_path):
    model, labels = load_model()
    image = Image.open(image_path).convert("RGB").resize((128, 128))
    array = np.asarray(image, dtype=np.float32)
    probabilities = model.predict(np.expand_dims(array, axis=0), verbose=0)[0]
    index = int(np.argmax(probabilities))
    return labels[index], float(probabilities[index])
