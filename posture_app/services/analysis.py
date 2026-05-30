from __future__ import annotations

from pathlib import Path

from posture_app.ml.pipeline import run_model_inference


def analyze_file(file_path: Path) -> dict:
    return run_model_inference(file_path)
