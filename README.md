# AI Scan

A beginner-friendly CNN project that scans photos and classifies them into **cat** or **coffee**.

## Requirements
- Windows 10/11
- Python 3.12 recommended for TensorFlow and ONNX conversion compatibility
- VS Code
- SQLite prediction history is included and works without installing a database server.

## Setup (PowerShell)
```powershell
cd C:\path\to\ai-scan
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Dataset
Add images to these folders. Use different images for training and testing.

```text
dataset/
  train/
    cat/
    coffee/
  test/
    cat/
    coffee/
```

Suggested starter target: 200-500 training images and 50-100 test images per class. Keep the categories balanced where possible.

## Train
```powershell
pip install -r requirements-train.txt
python train.py
```
The training script creates `models/cat_coffee_model.keras`, the deployable
`models/cat_coffee_model.onnx`, and `models/labels.json`.
It also saves per-epoch and test-set metrics to `models/training_history.json`.
The local web page displays dataset counts, sample training images, and the latest saved metrics.

## Run the web app
```powershell
python app.py
```
Open http://127.0.0.1:5000
Allow camera access, capture up to 10 photos, then select **AI Scan Photos** to classify them as cat or coffee. The 8 MB upload limit applies to the whole batch.

## Deploy to Vercel
Connect this repository to Vercel and use the repository root as the project root (the folder containing `app.py`, `api/index.py`, and `requirements.txt`). The included `vercel.json` routes requests to the Flask app.

Vercel's filesystem is temporary and only `/tmp` is writable. The app stores uploads and SQLite prediction history under `/tmp/ai-scan` when running there, so those files are not durable across deployments or instances. Set `AI_SCAN_DATA_DIR` to change the runtime data directory.

The deployed app uses ONNX Runtime for inference; TensorFlow and the ONNX converter are needed only to train or export a model locally. The ONNX model and labels are included in this repository.

## Notes
- This model only predicts cat or coffee. Other image types will still be assigned one of those classes, so only use cat/coffee test images.
- Confidence is a model score, not a guarantee.
- Prediction history is saved locally in `predictions.db` using SQLite.
