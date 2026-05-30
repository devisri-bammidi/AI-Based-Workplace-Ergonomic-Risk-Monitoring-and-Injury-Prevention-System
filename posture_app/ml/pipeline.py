from __future__ import annotations

from pathlib import Path


MODEL_CANDIDATES: list[dict[str, str | int | float]] = [
    {
        "name": "RandomForestClassifier",
        "best_for": "tabular posture features from CSV/XLSX",
        "latency_score": 8,
        "accuracy_score": 8,
        "interpretability_score": 7,
        "ops_complexity_score": 9,
    },
    {
        "name": "XGBoost",
        "best_for": "tabular posture features with non-linear interactions",
        "latency_score": 7,
        "accuracy_score": 9,
        "interpretability_score": 6,
        "ops_complexity_score": 7,
    },
    {
        "name": "SVM (RBF)",
        "best_for": "small-medium feature sets with clear margins",
        "latency_score": 6,
        "accuracy_score": 7,
        "interpretability_score": 5,
        "ops_complexity_score": 7,
    },
    {
        "name": "LSTM",
        "best_for": "time-series posture streams from sensors/video keypoints",
        "latency_score": 5,
        "accuracy_score": 8,
        "interpretability_score": 4,
        "ops_complexity_score": 4,
    },
]


def _weighted_model_score(candidate: dict[str, str | int | float]) -> float:
    return (
        float(candidate["latency_score"]) * 0.2
        + float(candidate["accuracy_score"]) * 0.4
        + float(candidate["interpretability_score"]) * 0.15
        + float(candidate["ops_complexity_score"]) * 0.25
    )


def get_ranked_model_candidates() -> list[dict[str, str | int | float]]:
    ranked = sorted(MODEL_CANDIDATES, key=_weighted_model_score, reverse=True)
    return [
        {
            **row,
            "weighted_score": round(_weighted_model_score(row), 2),
        }
        for row in ranked
    ]


def run_model_inference(file_path: Path) -> dict:
    """
    Model inference placeholder with a deterministic fallback.
    Replace this with real model loading + inference pipeline.
    """
    ranked_models = get_ranked_model_candidates()
    selected = ranked_models[0]
    fingerprint = len(file_path.name) + int(file_path.stat().st_size)
    risk_levels = ["LOW", "MEDIUM", "HIGH"]
    idx = fingerprint % 3
    risk_level = risk_levels[idx]
    risk_score = [34, 63, 87][idx]
    posture = ["Correct Sitting", "Bent Neck", "Slouched Sitting"][idx]
    recommendations = {
        "LOW": [
            "Maintain current setup and take a 3-minute break every 45 minutes.",
            "Keep shoulders relaxed and wrists neutral while typing.",
        ],
        "MEDIUM": [
            "Raise monitor to eye level and support lower back.",
            "Schedule hourly mobility breaks for neck and upper back.",
        ],
        "HIGH": [
            "Immediate ergonomic correction required: monitor/chair height mismatch.",
            "Perform neck/wrist stretch sequence now and re-check posture in 30 minutes.",
        ],
    }[risk_level]

    return {
        "status": "Inference complete (baseline deterministic pipeline).",
        "posture": posture,
        "risk_level": risk_level,
        "risk_score": risk_score,
        "risk_score_label": f"{risk_score}%",
        "recommendations": recommendations,
        "model_name": str(selected["name"]),
        "model_version": "v1-baseline",
        "candidate_models": ranked_models,
    }
