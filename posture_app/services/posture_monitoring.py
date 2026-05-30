from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


BASE_RISK_BY_POSTURE = {
    "Correct Sitting": 22,
    "Bent Neck": 56,
    "Slouched Sitting": 72,
    "Uneven Shoulders": 48,
    "Wrist Strain Posture": 52,
    "Hip Shift Standing": 50,
    "Bent Knees Standing": 58,
    "Ankle Misalignment": 46,
}


@dataclass
class PostureAssessment:
    posture_label: str
    issue_text: str
    correction_text: str
    risk_score: int
    risk_level: str
    recommended_break_minutes: int
    recommended_posture_check_seconds: int
    notification_message: str | None
    notification_severity: str | None


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def extract_metrics(payload: dict[str, Any], fallback: dict[str, float] | None = None) -> dict[str, float]:
    base = fallback or {}
    return {
        "neck_angle": _safe_float(payload.get("neck_angle"), _safe_float(base.get("neck_angle"), 0.0)),
        "back_angle": _safe_float(payload.get("back_angle"), _safe_float(base.get("back_angle"), 0.0)),
        "shoulder_tilt": _safe_float(
            payload.get("shoulder_tilt"), _safe_float(base.get("shoulder_tilt"), 0.0)
        ),
        "wrist_extension": _safe_float(
            payload.get("wrist_extension"), _safe_float(base.get("wrist_extension"), 0.0)
        ),
        "hip_tilt": _safe_float(payload.get("hip_tilt"), _safe_float(base.get("hip_tilt"), 0.0)),
        "knee_flexion": _safe_float(
            payload.get("knee_flexion"), _safe_float(base.get("knee_flexion"), 0.0)
        ),
        "ankle_deviation": _safe_float(
            payload.get("ankle_deviation"), _safe_float(base.get("ankle_deviation"), 0.0)
        ),
    }


def detect_posture_label(
    *,
    baseline_metrics: dict[str, float],
    current_metrics: dict[str, float],
    explicit_label: str | None,
) -> str:
    if explicit_label and explicit_label.strip():
        return explicit_label.strip()

    neck_delta = abs(current_metrics["neck_angle"] - baseline_metrics.get("neck_angle", 0.0))
    back_delta = abs(current_metrics["back_angle"] - baseline_metrics.get("back_angle", 0.0))
    shoulder_delta = abs(
        current_metrics["shoulder_tilt"] - baseline_metrics.get("shoulder_tilt", 0.0)
    )
    wrist_delta = abs(
        current_metrics["wrist_extension"] - baseline_metrics.get("wrist_extension", 0.0)
    )
    hip_delta = abs(current_metrics["hip_tilt"] - baseline_metrics.get("hip_tilt", 0.0))
    knee_delta = abs(current_metrics["knee_flexion"] - baseline_metrics.get("knee_flexion", 0.0))
    ankle_delta = abs(
        current_metrics["ankle_deviation"] - baseline_metrics.get("ankle_deviation", 0.0)
    )

    if back_delta >= 16:
        return "Slouched Sitting"
    if neck_delta >= 14:
        return "Bent Neck"
    if shoulder_delta >= 10:
        return "Uneven Shoulders"
    if wrist_delta >= 14:
        return "Wrist Strain Posture"
    if knee_delta >= 15:
        return "Bent Knees Standing"
    if hip_delta >= 10:
        return "Hip Shift Standing"
    if ankle_delta >= 12:
        return "Ankle Misalignment"
    return "Correct Sitting"


def _issue_and_correction(posture_label: str) -> tuple[str, str]:
    mappings = {
        "Correct Sitting": (
            "Neutral alignment maintained.",
            "Keep monitor at eye level and feet flat on the floor.",
        ),
        "Bent Neck": (
            "Forward-head posture may increase neck and upper trapezius strain.",
            "Raise monitor to eye level and keep ears aligned over shoulders.",
        ),
        "Slouched Sitting": (
            "Rounded spine posture may contribute to lower-back and shoulder pain.",
            "Sit back into lumbar support and gently extend the thoracic spine.",
        ),
        "Uneven Shoulders": (
            "Asymmetric shoulder loading may cause unilateral neck/shoulder discomfort.",
            "Center keyboard/mouse position and keep elbows close to the torso.",
        ),
        "Wrist Strain Posture": (
            "Extended wrist posture may increase forearm and wrist tendon stress.",
            "Keep wrists neutral and lower keyboard/mouse height if needed.",
        ),
        "Hip Shift Standing": (
            "Asymmetric hip loading may contribute to lower-back and pelvic discomfort.",
            "Stand with weight distributed evenly and keep pelvis level.",
        ),
        "Bent Knees Standing": (
            "Prolonged bent-knee stance may increase quadriceps and knee joint load.",
            "Maintain near-neutral knees and alternate stance periodically.",
        ),
        "Ankle Misalignment": (
            "Ankle/foot misalignment may increase strain up the kinetic chain.",
            "Keep feet parallel, shoulder-width apart, and avoid inward/outward collapse.",
        ),
    }
    return mappings.get(
        posture_label,
        ("Unknown posture variance detected.", "Return to neutral seated posture and re-check setup."),
    )


def _risk_level(score: int) -> str:
    if score >= 75:
        return "HIGH"
    if score >= 45:
        return "MEDIUM"
    return "LOW"


def _workload_factor(work_hours: float, now_hour: int) -> int:
    factor = 0
    if work_hours >= 8:
        factor += 8
    elif work_hours >= 6:
        factor += 5
    if 14 <= now_hour <= 18:
        factor += 4
    return factor


def recommend_break_minutes(
    *,
    risk_level: str,
    work_hours_today: float,
    previous_issue_count: int,
    now_hour: int | None = None,
) -> int:
    hour = now_hour if now_hour is not None else datetime.now().hour
    base = {"LOW": 45, "MEDIUM": 30, "HIGH": 20}[risk_level]
    base -= _workload_factor(work_hours_today, hour)
    if previous_issue_count >= 10:
        base -= 6
    elif previous_issue_count >= 5:
        base -= 4
    elif previous_issue_count >= 2:
        base -= 2
    return max(12, min(base, 60))


def assess_posture(
    *,
    posture_label: str,
    duration_same_posture_seconds: int,
    baseline_metrics: dict[str, float],
    current_metrics: dict[str, float],
    work_hours_today: float,
    previous_issue_count: int,
) -> PostureAssessment:
    base_risk = BASE_RISK_BY_POSTURE.get(posture_label, 50)
    neck_delta = abs(current_metrics["neck_angle"] - baseline_metrics.get("neck_angle", 0.0))
    back_delta = abs(current_metrics["back_angle"] - baseline_metrics.get("back_angle", 0.0))
    shoulder_delta = abs(
        current_metrics["shoulder_tilt"] - baseline_metrics.get("shoulder_tilt", 0.0)
    )
    wrist_delta = abs(
        current_metrics["wrist_extension"] - baseline_metrics.get("wrist_extension", 0.0)
    )
    hip_delta = abs(current_metrics["hip_tilt"] - baseline_metrics.get("hip_tilt", 0.0))
    knee_delta = abs(current_metrics["knee_flexion"] - baseline_metrics.get("knee_flexion", 0.0))
    ankle_delta = abs(
        current_metrics["ankle_deviation"] - baseline_metrics.get("ankle_deviation", 0.0)
    )

    deviation_component = min(
        int(neck_delta + back_delta + shoulder_delta + wrist_delta + hip_delta + knee_delta + ankle_delta),
        28,
    )
    duration_component = min(int(duration_same_posture_seconds / 60) * 2, 20)
    history_component = min(previous_issue_count * 2, 15)
    workload_component = _workload_factor(work_hours_today, datetime.now().hour)
    risk_score = max(5, min(base_risk + deviation_component + duration_component + history_component + workload_component, 99))
    risk_level = _risk_level(risk_score)

    issue_text, correction_text = _issue_and_correction(posture_label)
    break_minutes = recommend_break_minutes(
        risk_level=risk_level,
        work_hours_today=work_hours_today,
        previous_issue_count=previous_issue_count,
    )
    check_seconds = 20 if risk_level == "HIGH" else 30 if risk_level == "MEDIUM" else 45

    notification_message = None
    notification_severity = None
    if risk_level == "HIGH":
        notification_message = (
            f"{posture_label}: high ergonomic risk detected. Correct posture now and take a break in {break_minutes} minutes."
        )
        notification_severity = "CRITICAL"
    elif risk_level == "MEDIUM" and duration_same_posture_seconds >= 15 * 60:
        notification_message = (
            f"{posture_label}: prolonged posture detected. Reset posture and take a break in {break_minutes} minutes."
        )
        notification_severity = "WARNING"

    return PostureAssessment(
        posture_label=posture_label,
        issue_text=issue_text,
        correction_text=correction_text,
        risk_score=risk_score,
        risk_level=risk_level,
        recommended_break_minutes=break_minutes,
        recommended_posture_check_seconds=check_seconds,
        notification_message=notification_message,
        notification_severity=notification_severity,
    )
