import sqlite3
import os
import tempfile
from datetime import datetime

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("AI_SCAN_DATA_DIR") or (
    os.path.join(tempfile.gettempdir(), "ai-scan")
    if os.environ.get("VERCEL")
    else PROJECT_DIR
)
DB_NAME = os.path.join(DATA_DIR, "predictions.db")

def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                predicted_class TEXT NOT NULL,
                confidence REAL NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')

def save_prediction(filename, predicted_class, confidence):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            "INSERT INTO predictions (filename, predicted_class, confidence, created_at) VALUES (?, ?, ?, ?)",
            (filename, predicted_class, confidence, datetime.now().isoformat(timespec="seconds"))
        )

def get_predictions(limit=100):
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(row) for row in rows]
