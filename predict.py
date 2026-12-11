import json
import os
import numpy as np
import onnxruntime as ort
from PIL import Image

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(PROJECT_DIR, "models", "cat_coffee_model.onnx")
LABELS_PATH = os.path.join(PROJECT_DIR, "models", "labels.json")

_session = None
_labels = None

def load_model():
    global _session, _labels
    if _session is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                f"Trained model not found at {MODEL_PATH}. "
                "Run train.py to generate the ONNX model."
            )
        if not os.path.exists(LABELS_PATH):
            raise FileNotFoundError(
                f"Model labels not found at {LABELS_PATH}. Run train.py again."
            )
        with open(LABELS_PATH, encoding="utf-8") as f:
            _labels = json.load(f)
        _session = ort.InferenceSession(
            MODEL_PATH,
            providers=["CPUExecutionProvider"]
        )
    return _session, _labels

def predict_image(image_path):
    session, labels = load_model()
    image = Image.open(image_path).convert("RGB").resize((128, 128))
    array = np.asarray(image, dtype=np.float32)[np.newaxis, ...]
    input_name = session.get_inputs()[0].name
    probabilities = session.run(None, {input_name: array})[0][0]
    index = int(np.argmax(probabilities))
    return labels[index], float(probabilities[index])
