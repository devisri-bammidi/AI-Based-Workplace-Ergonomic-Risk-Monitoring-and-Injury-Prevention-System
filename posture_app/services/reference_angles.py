from __future__ import annotations

import statistics
from pathlib import Path
from typing import Any

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from posture_app.db import get_connection, now_timestamp
from posture_app.ml.posture_angles import extract_posture_angles_from_image
from posture_app.state import BASE_DIR


DATASET_DIR = BASE_DIR / "dataset"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _category_defaults(category: str) -> dict[str, float]:
    c = category.lower()
    if c == "standing":
        return {
            "neck": 8.0,
            "back": 6.0,
            "shoulder": 2.0,
            "wrist": 12.0,
            "hip": 3.0,
            "knee": 6.0,
            "ankle": 8.0,
        }
    if c == "bending":
        return {
            "neck": 28.0,
            "back": 35.0,
            "shoulder": 6.0,
            "wrist": 20.0,
            "hip": 12.0,
            "knee": 18.0,
            "ankle": 16.0,
        }
    if c == "squat":
        return {
            "neck": 18.0,
            "back": 25.0,
            "shoulder": 5.0,
            "wrist": 18.0,
            "hip": 8.0,
            "knee": 35.0,
            "ankle": 22.0,
        }
    if c == "kneeling":
        return {
            "neck": 16.0,
            "back": 20.0,
            "shoulder": 4.0,
            "wrist": 16.0,
            "hip": 8.0,
            "knee": 28.0,
            "ankle": 18.0,
        }
    if c == "reaching":
        return {
            "neck": 20.0,
            "back": 18.0,
            "shoulder": 12.0,
            "wrist": 22.0,
            "hip": 5.0,
            "knee": 8.0,
            "ankle": 10.0,
        }
    return {
        "neck": 10.0,
        "back": 8.0,
        "shoulder": 3.0,
        "wrist": 15.0,
        "hip": 3.0,
        "knee": 8.0,
        "ankle": 10.0,
    }


def _infer_category(work_type: str) -> str:
    t = work_type.lower()
    if "stand" in t:
        return "Standing"
    if "bend" in t:
        return "Bending"
    if "squat" in t:
        return "Squat"
    if "kneel" in t:
        return "Kneeling"
    if "reach" in t or "overhead" in t:
        return "Reaching"
    return "Sitting"


def _median(values: list[float], default: float) -> float:
    if not values:
        return default
    return float(round(statistics.median(values), 2))


def _tol(values: list[float], default: float) -> float:
    if not values:
        return default
    if len(values) == 1:
        return default
    sd = statistics.pstdev(values)
    return float(round(max(default, sd * 1.5), 2))


def save_posture_images(work_type: str, posture_label: str, images: list[FileStorage]) -> list[Path]:
    label = posture_label.strip().lower()
    if label not in {"correct", "incorrect"}:
        label = "correct"
    target = DATASET_DIR / work_type / label
    target.mkdir(parents=True, exist_ok=True)
    stored: list[Path] = []
    for image in images:
        name = secure_filename(image.filename or "")
        if not name:
            continue
        ext = Path(name).suffix.lower()
        if ext not in IMAGE_EXTENSIONS:
            continue
        final_path = target / name
        image.save(final_path)
        stored.append(final_path)
    return stored


def save_correct_images(work_type: str, images: list[FileStorage]) -> list[Path]:
    return save_posture_images(work_type, "correct", images)


def calculate_reference_from_images(image_paths: list[Path], category: str) -> dict[str, Any]:
    necks: list[float] = []
    backs: list[float] = []
    shoulders: list[float] = []
    wrists: list[float] = []
    hips: list[float] = []
    knees: list[float] = []
    ankles: list[float] = []
    processed = 0
    failed = 0
    errors: list[str] = []
    for path in image_paths:
        result = extract_posture_angles_from_image(path)
        if not result.get("ok"):
            failed += 1
            err = str(result.get("error") or "Unknown extraction error")
            errors.append(f"{path.name}: {err}")
            continue
        angles = dict(result.get("angles") or {})
        necks.append(_safe_float(angles.get("neck_angle"), 0.0))
        backs.append(_safe_float(angles.get("back_angle"), 0.0))
        shoulders.append(_safe_float(angles.get("shoulder_tilt"), 0.0))
        wrists.append(_safe_float(angles.get("wrist_extension"), 0.0))
        hips.append(_safe_float(angles.get("hip_tilt"), 0.0))
        knees.append(_safe_float(angles.get("knee_flexion"), 0.0))
        ankles.append(_safe_float(angles.get("ankle_deviation"), 0.0))
        processed += 1

    defaults = _category_defaults(category)
    return {
        "processed_count": processed,
        "failed_count": failed,
        "errors": errors[:10],
        "ref_neck_angle_deg": _median(necks, defaults["neck"]),
        "ref_back_angle_deg": _median(backs, defaults["back"]),
        "ref_shoulder_tilt_deg": _median(shoulders, defaults["shoulder"]),
        "ref_wrist_extension_deg": _median(wrists, defaults["wrist"]),
        "ref_hip_tilt_deg": _median(hips, defaults["hip"]),
        "ref_knee_flexion_deg": _median(knees, defaults["knee"]),
        "ref_ankle_deviation_deg": _median(ankles, defaults["ankle"]),
        "tol_neck_deg": _tol(necks, 6.0),
        "tol_back_deg": _tol(backs, 6.0),
        "tol_shoulder_deg": _tol(shoulders, 4.0),
        "tol_wrist_deg": _tol(wrists, 10.0),
        "tol_hip_deg": _tol(hips, 4.0),
        "tol_knee_deg": _tol(knees, 8.0),
        "tol_ankle_deg": _tol(ankles, 10.0),
    }


def calculate_incorrect_profile_from_images(image_paths: list[Path]) -> dict[str, Any]:
    necks: list[float] = []
    backs: list[float] = []
    shoulders: list[float] = []
    wrists: list[float] = []
    hips: list[float] = []
    knees: list[float] = []
    ankles: list[float] = []
    processed = 0
    failed = 0
    errors: list[str] = []
    for path in image_paths:
        result = extract_posture_angles_from_image(path)
        if not result.get("ok"):
            failed += 1
            err = str(result.get("error") or "Unknown extraction error")
            errors.append(f"{path.name}: {err}")
            continue
        angles = dict(result.get("angles") or {})
        necks.append(_safe_float(angles.get("neck_angle"), 0.0))
        backs.append(_safe_float(angles.get("back_angle"), 0.0))
        shoulders.append(_safe_float(angles.get("shoulder_tilt"), 0.0))
        wrists.append(_safe_float(angles.get("wrist_extension"), 0.0))
        hips.append(_safe_float(angles.get("hip_tilt"), 0.0))
        knees.append(_safe_float(angles.get("knee_flexion"), 0.0))
        ankles.append(_safe_float(angles.get("ankle_deviation"), 0.0))
        processed += 1

    return {
        "processed_count": processed,
        "failed_count": failed,
        "errors": errors[:10],
        "incorrect_neck_angle_deg": _median(necks, 0.0),
        "incorrect_back_angle_deg": _median(backs, 0.0),
        "incorrect_shoulder_tilt_deg": _median(shoulders, 0.0),
        "incorrect_wrist_extension_deg": _median(wrists, 0.0),
        "incorrect_hip_tilt_deg": _median(hips, 0.0),
        "incorrect_knee_flexion_deg": _median(knees, 0.0),
        "incorrect_ankle_deviation_deg": _median(ankles, 0.0),
    }


def store_image_measurements(work_type: str, posture_label: str, image_paths: list[Path]) -> dict[str, int]:
    ok_count = 0
    failed_count = 0
    for path in image_paths:
        result = extract_posture_angles_from_image(path)
        ok = bool(result.get("ok"))
        angles = dict(result.get("angles") or {})
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO work_type_image_samples (
                    work_type, posture_label, image_name, image_path,
                    neck_angle, back_angle, shoulder_tilt, wrist_extension,
                    hip_tilt, knee_flexion, ankle_deviation,
                    extraction_status, error_text, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    work_type,
                    posture_label,
                    path.name,
                    str(path),
                    _safe_float(angles.get("neck_angle"), 0.0) if ok else None,
                    _safe_float(angles.get("back_angle"), 0.0) if ok else None,
                    _safe_float(angles.get("shoulder_tilt"), 0.0) if ok else None,
                    _safe_float(angles.get("wrist_extension"), 0.0) if ok else None,
                    _safe_float(angles.get("hip_tilt"), 0.0) if ok else None,
                    _safe_float(angles.get("knee_flexion"), 0.0) if ok else None,
                    _safe_float(angles.get("ankle_deviation"), 0.0) if ok else None,
                    "OK" if ok else "FAILED",
                    None if ok else str(result.get("error") or "Extraction failed"),
                    now_timestamp(),
                ),
            )
        if ok:
            ok_count += 1
        else:
            failed_count += 1
    return {"ok_count": ok_count, "failed_count": failed_count}


def upsert_reference_row(
    *,
    work_type: str,
    category: str | None,
    department: str | None,
    risk_low_score: int,
    risk_medium_score: int,
    risk_high_score: int,
    recommended_break_minutes: int,
    calculated: dict[str, Any],
    incorrect_calculated: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cat = (category or "").strip() or _infer_category(work_type)
    dept = (department or "").strip() or None
    incorrect = incorrect_calculated or {}
    with get_connection() as connection:
        existing = connection.execute(
            "SELECT id FROM work_type_profiles WHERE lower(work_type) = lower(?)",
            (work_type,),
        ).fetchone()
        if existing is None:
            connection.execute(
                """
                INSERT INTO work_type_profiles (
                    work_type, department, category,
                    ref_neck_angle_deg, ref_back_angle_deg, ref_shoulder_tilt_deg, ref_wrist_extension_deg,
                    ref_hip_tilt_deg, ref_knee_flexion_deg, ref_ankle_deviation_deg,
                    tol_neck_deg, tol_back_deg, tol_shoulder_deg, tol_wrist_deg,
                    tol_hip_deg, tol_knee_deg, tol_ankle_deg,
                    risk_low_score, risk_medium_score, risk_high_score, recommended_break_minutes,
                    incorrect_neck_angle_deg, incorrect_back_angle_deg, incorrect_shoulder_tilt_deg, incorrect_wrist_extension_deg,
                    incorrect_hip_tilt_deg, incorrect_knee_flexion_deg, incorrect_ankle_deviation_deg,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    work_type,
                    dept,
                    cat,
                    float(calculated["ref_neck_angle_deg"]),
                    float(calculated["ref_back_angle_deg"]),
                    float(calculated["ref_shoulder_tilt_deg"]),
                    float(calculated["ref_wrist_extension_deg"]),
                    float(calculated["ref_hip_tilt_deg"]),
                    float(calculated["ref_knee_flexion_deg"]),
                    float(calculated["ref_ankle_deviation_deg"]),
                    float(calculated["tol_neck_deg"]),
                    float(calculated["tol_back_deg"]),
                    float(calculated["tol_shoulder_deg"]),
                    float(calculated["tol_wrist_deg"]),
                    float(calculated["tol_hip_deg"]),
                    float(calculated["tol_knee_deg"]),
                    float(calculated["tol_ankle_deg"]),
                    _safe_int(risk_low_score, 30),
                    _safe_int(risk_medium_score, 65),
                    _safe_int(risk_high_score, 92),
                    _safe_int(recommended_break_minutes, 30),
                    _safe_float(incorrect.get("incorrect_neck_angle_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_back_angle_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_shoulder_tilt_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_wrist_extension_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_hip_tilt_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_knee_flexion_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_ankle_deviation_deg"), 0.0),
                    now_timestamp(),
                ),
            )
            replaced = False
        else:
            connection.execute(
                """
                UPDATE work_type_profiles
                SET
                    department = ?,
                    category = ?,
                    ref_neck_angle_deg = ?,
                    ref_back_angle_deg = ?,
                    ref_shoulder_tilt_deg = ?,
                    ref_wrist_extension_deg = ?,
                    ref_hip_tilt_deg = ?,
                    ref_knee_flexion_deg = ?,
                    ref_ankle_deviation_deg = ?,
                    tol_neck_deg = ?,
                    tol_back_deg = ?,
                    tol_shoulder_deg = ?,
                    tol_wrist_deg = ?,
                    tol_hip_deg = ?,
                    tol_knee_deg = ?,
                    tol_ankle_deg = ?,
                    risk_low_score = ?,
                    risk_medium_score = ?,
                    risk_high_score = ?,
                    recommended_break_minutes = ?,
                    incorrect_neck_angle_deg = ?,
                    incorrect_back_angle_deg = ?,
                    incorrect_shoulder_tilt_deg = ?,
                    incorrect_wrist_extension_deg = ?,
                    incorrect_hip_tilt_deg = ?,
                    incorrect_knee_flexion_deg = ?,
                    incorrect_ankle_deviation_deg = ?,
                    updated_at = ?
                WHERE lower(work_type) = lower(?)
                """,
                (
                    dept,
                    cat,
                    float(calculated["ref_neck_angle_deg"]),
                    float(calculated["ref_back_angle_deg"]),
                    float(calculated["ref_shoulder_tilt_deg"]),
                    float(calculated["ref_wrist_extension_deg"]),
                    float(calculated["ref_hip_tilt_deg"]),
                    float(calculated["ref_knee_flexion_deg"]),
                    float(calculated["ref_ankle_deviation_deg"]),
                    float(calculated["tol_neck_deg"]),
                    float(calculated["tol_back_deg"]),
                    float(calculated["tol_shoulder_deg"]),
                    float(calculated["tol_wrist_deg"]),
                    float(calculated["tol_hip_deg"]),
                    float(calculated["tol_knee_deg"]),
                    float(calculated["tol_ankle_deg"]),
                    _safe_int(risk_low_score, 30),
                    _safe_int(risk_medium_score, 65),
                    _safe_int(risk_high_score, 92),
                    _safe_int(recommended_break_minutes, 30),
                    _safe_float(incorrect.get("incorrect_neck_angle_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_back_angle_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_shoulder_tilt_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_wrist_extension_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_hip_tilt_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_knee_flexion_deg"), 0.0),
                    _safe_float(incorrect.get("incorrect_ankle_deviation_deg"), 0.0),
                    now_timestamp(),
                    work_type,
                ),
            )
            replaced = True

    return {
        "work_type": work_type,
        "department": dept,
        "category": cat,
        "updated_existing": replaced,
        "reference": {
            "neck_angle": calculated["ref_neck_angle_deg"],
            "back_angle": calculated["ref_back_angle_deg"],
            "shoulder_tilt": calculated["ref_shoulder_tilt_deg"],
            "wrist_extension": calculated["ref_wrist_extension_deg"],
            "hip_tilt": calculated["ref_hip_tilt_deg"],
            "knee_flexion": calculated["ref_knee_flexion_deg"],
            "ankle_deviation": calculated["ref_ankle_deviation_deg"],
        },
        "incorrect_reference": {
            "neck_angle": _safe_float(incorrect.get("incorrect_neck_angle_deg"), 0.0),
            "back_angle": _safe_float(incorrect.get("incorrect_back_angle_deg"), 0.0),
            "shoulder_tilt": _safe_float(incorrect.get("incorrect_shoulder_tilt_deg"), 0.0),
            "wrist_extension": _safe_float(incorrect.get("incorrect_wrist_extension_deg"), 0.0),
            "hip_tilt": _safe_float(incorrect.get("incorrect_hip_tilt_deg"), 0.0),
            "knee_flexion": _safe_float(incorrect.get("incorrect_knee_flexion_deg"), 0.0),
            "ankle_deviation": _safe_float(incorrect.get("incorrect_ankle_deviation_deg"), 0.0),
        },
        "tolerances": {
            "neck": calculated["tol_neck_deg"],
            "back": calculated["tol_back_deg"],
            "shoulder_tilt": calculated["tol_shoulder_deg"],
            "wrist_extension": calculated["tol_wrist_deg"],
            "hip_tilt": calculated["tol_hip_deg"],
            "knee_flexion": calculated["tol_knee_deg"],
            "ankle_deviation": calculated["tol_ankle_deg"],
        },
    }


def list_reference_rows() -> list[dict[str, float | str]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                work_type AS posture_name,
                COALESCE(category, 'General') AS category,
                ref_neck_angle_deg,
                ref_back_angle_deg,
                ref_shoulder_tilt_deg,
                ref_wrist_extension_deg,
                ref_hip_tilt_deg,
                ref_knee_flexion_deg,
                ref_ankle_deviation_deg,
                tol_neck_deg,
                tol_back_deg,
                tol_shoulder_deg,
                tol_wrist_deg,
                tol_hip_deg,
                tol_knee_deg,
                tol_ankle_deg,
                risk_low_score,
                risk_medium_score,
                risk_high_score,
                recommended_break_minutes
            FROM work_type_profiles
            ORDER BY work_type ASC
            """
        ).fetchall()
    output: list[dict[str, float | str]] = []
    for row in rows:
        output.append({k: row[k] for k in row.keys()})
    return output
