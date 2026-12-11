import base64
import os
import uuid
import json
from flask import Flask, abort, flash, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename
from database import DATA_DIR, init_db, save_prediction, get_predictions
from predict import predict_image

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(PROJECT_DIR, "dataset")
CLASS_NAMES = ("cat", "coffee")
DATASET_SPLITS = ("train", "test")
SUPPORTED_IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".webp"}
TRAIN_GALLERY_LIMIT = 4
MAX_BATCH_FILES = 10
TRAINING_HISTORY_PATH = os.path.join(PROJECT_DIR, "models", "training_history.json")

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-development-key")
app.config["UPLOAD_FOLDER"] = os.path.join(DATA_DIR, "uploads")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
init_db()

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_dataset_summary():
    summary = []
    gallery = []
    for split in DATASET_SPLITS:
        for class_name in CLASS_NAMES:
            class_dir = os.path.join(DATASET_DIR, split, class_name)
            filenames = []
            if os.path.isdir(class_dir):
                filenames = sorted(
                    filename
                    for filename in os.listdir(class_dir)
                    if os.path.isfile(os.path.join(class_dir, filename))
                    and os.path.splitext(filename)[1].lower()
                    in SUPPORTED_IMAGE_EXTENSIONS
                )

            summary.append({
                "split": split,
                "class_name": class_name,
                "count": len(filenames)
            })
            if split == "train":
                gallery.extend({
                    "class_name": class_name,
                    "filename": filename
                } for filename in filenames[:TRAIN_GALLERY_LIMIT])
    return summary, gallery


def get_training_metrics():
    if not os.path.isfile(TRAINING_HISTORY_PATH):
        return None
    with open(TRAINING_HISTORY_PATH, encoding="utf-8") as f:
        return json.load(f)


@app.route("/", methods=["GET", "POST"])
def index():
    results = []
    if request.method == "POST":
        files = request.files.getlist("images")
        if not files:
            legacy_file = request.files.get("image")
            files = [legacy_file] if legacy_file else []
        files = [file for file in files if file and file.filename]

        if not files:
            flash("Please choose at least one photo.")
        elif len(files) > MAX_BATCH_FILES:
            flash(f"Please choose no more than {MAX_BATCH_FILES} photos at a time.")
        else:
            for file in files:
                original = secure_filename(file.filename)
                if not allowed_file(original):
                    flash(f"Unsupported photo type: {file.filename}. Use JPG, PNG, or WEBP.")
                    continue

                ext = original.rsplit(".", 1)[1].lower()
                filename = f"{uuid.uuid4().hex}.{ext}"
                path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                file.save(path)
                try:
                    label, confidence = predict_image(path)
                    with open(path, "rb") as image_file:
                        image_data = base64.b64encode(image_file.read()).decode("ascii")
                    image_type = {
                        "jpg": "image/jpeg",
                        "jpeg": "image/jpeg",
                        "png": "image/png",
                        "webp": "image/webp"
                    }[ext]
                    save_prediction(filename, label, confidence)
                    results.append({
                        "filename": original,
                        "label": label.title(),
                        "confidence": round(confidence * 100, 2),
                        "image_data_url": f"data:{image_type};base64,{image_data}"
                    })
                except FileNotFoundError as exc:
                    if os.path.exists(path):
                        os.remove(path)
                    flash(str(exc))
                    break
                except Exception as exc:
                    if os.path.exists(path):
                        os.remove(path)
                    flash(f"Could not scan {original}: {exc}")
    dataset_summary, training_gallery = get_dataset_summary()
    return render_template(
        "index.html",
        results=results,
        dataset_summary=dataset_summary,
        training_gallery=training_gallery,
        training_metrics=get_training_metrics()
    )


@app.route("/uploads/<path:filename>")
def uploaded_image(filename):
    if not allowed_file(filename):
        abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/dataset-image/<split>/<class_name>/<path:filename>")
def dataset_image(split, class_name, filename):
    if split not in DATASET_SPLITS or class_name not in CLASS_NAMES:
        abort(404)
    if os.path.splitext(filename)[1].lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        abort(404)
    directory = os.path.join(DATASET_DIR, split, class_name)
    return send_from_directory(directory, filename)

@app.route("/history")
def history():
    predictions = get_predictions()
    for prediction in predictions:
        filename = prediction["filename"]
        image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        if allowed_file(filename) and os.path.isfile(image_path):
            prediction["image_url"] = url_for("uploaded_image", filename=filename)
    return render_template("history.html", predictions=predictions)

if __name__ == "__main__":
    app.run(debug=True)
