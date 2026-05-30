from __future__ import annotations

from datetime import datetime
from pathlib import Path

from posture_app.services.reference_angles import list_reference_rows


def _normalize_token(text: str) -> str:
    return "".join(ch.lower() for ch in text if ch.isalnum())


def verify_work_type(
    *,
    declared_work_type: str,
    image_path: Path,
    available_work_types: list[str],
    posture_angles: dict[str, float] | None = None,
) -> tuple[str, bool]:
    declared = declared_work_type.strip()
    if not available_work_types:
        return declared or "General Desk Work", True

    filename_token = _normalize_token(image_path.stem)
    normalized_types = [(item, _normalize_token(item)) for item in available_work_types]

    for original, token in normalized_types:
        if token and token in filename_token:
            return original, original.lower() == declared.lower()

    # Fallback to declared type if it exists in configured dataset folders.
    for original, _token in normalized_types:
        if original.lower() == declared.lower():
            return original, True

    # If image geometry indicates a clear posture category, prefer work types in that category.
    inferred_category = _infer_category_from_angles(posture_angles)
    if inferred_category is not None:
        category_matches = [
            original
            for original, _token in normalized_types
            if _infer_category_from_work_type(original).lower() == inferred_category.lower()
        ]
        if category_matches:
            return category_matches[0], False

    return available_work_types[0], False


def _history_factor(history_text: str) -> int:
    t = history_text.lower()
    factor = 0
    if "neck" in t:
        factor += 8
    if "back" in t or "spine" in t:
        factor += 10
    if "wrist" in t or "carpal" in t:
        factor += 7
    if "shoulder" in t:
        factor += 6
    if "pain" in t:
        factor += 4
    return factor


def _work_hour_factor(work_hours: float, now_hour: int) -> int:
    f = 0
    if work_hours >= 9:
        f += 12
    elif work_hours >= 7:
        f += 8
    elif work_hours >= 5:
        f += 4
    if 14 <= now_hour <= 19:
        f += 5
    return f


def _risk_level(score: int) -> str:
    if score >= 75:
        return "HIGH"
    if score >= 45:
        return "MEDIUM"
    return "LOW"


def _safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _load_reference_rows() -> list[dict[str, float | str]]:
    rows = list_reference_rows()
    output: list[dict[str, float | str]] = []
    for row in rows:
        output.append(
            {
                "posture_name": str(row.get("posture_name") or "").strip(),
                "category": str(row.get("category") or "General").strip(),
                "ref_neck_angle_deg": _safe_float(row.get("ref_neck_angle_deg"), 10.0),
                "ref_back_angle_deg": _safe_float(row.get("ref_back_angle_deg"), 8.0),
                "ref_shoulder_tilt_deg": _safe_float(row.get("ref_shoulder_tilt_deg"), 3.0),
                "ref_wrist_extension_deg": _safe_float(row.get("ref_wrist_extension_deg"), 15.0),
                "ref_hip_tilt_deg": _safe_float(row.get("ref_hip_tilt_deg"), 3.0),
                "ref_knee_flexion_deg": _safe_float(row.get("ref_knee_flexion_deg"), 8.0),
                "ref_ankle_deviation_deg": _safe_float(row.get("ref_ankle_deviation_deg"), 10.0),
                "tol_neck_deg": max(_safe_float(row.get("tol_neck_deg"), 6.0), 1.0),
                "tol_back_deg": max(_safe_float(row.get("tol_back_deg"), 6.0), 1.0),
                "tol_shoulder_deg": max(_safe_float(row.get("tol_shoulder_deg"), 4.0), 1.0),
                "tol_wrist_deg": max(_safe_float(row.get("tol_wrist_deg"), 10.0), 1.0),
                "tol_hip_deg": max(_safe_float(row.get("tol_hip_deg"), 4.0), 1.0),
                "tol_knee_deg": max(_safe_float(row.get("tol_knee_deg"), 8.0), 1.0),
                "tol_ankle_deg": max(_safe_float(row.get("tol_ankle_deg"), 10.0), 1.0),
                "risk_low_score": _safe_float(row.get("risk_low_score"), 30.0),
                "risk_medium_score": _safe_float(row.get("risk_medium_score"), 65.0),
                "risk_high_score": _safe_float(row.get("risk_high_score"), 92.0),
                "recommended_break_minutes": _safe_float(row.get("recommended_break_minutes"), 30.0),
            }
        )
    return output


def _infer_category_from_work_type(work_type: str) -> str:
    t = work_type.lower()
    if "sit" in t or "desk" in t or "coding" in t or "entry" in t:
        return "Sitting"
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
    return "General"


def _infer_category_from_angles(posture_angles: dict[str, float] | None) -> str | None:
    if not posture_angles:
        return None
    knee_flexion = _safe_float(posture_angles.get("knee_flexion"), 0.0)
    hip_tilt = _safe_float(posture_angles.get("hip_tilt"), 0.0)
    ankle_deviation = _safe_float(posture_angles.get("ankle_deviation"), 0.0)
    back_angle = _safe_float(posture_angles.get("back_angle"), 0.0)

    # Standing posture is usually near-extended knees with lower ankle deviation.
    if knee_flexion <= 25 and ankle_deviation <= 25:
        return "Standing"
    # Sitting posture usually has clearly flexed knees.
    if knee_flexion >= 35:
        return "Sitting"
    # Forward trunk with moderate knee bend can represent bending work.
    if back_angle >= 18 and knee_flexion >= 18:
        return "Bending"
    # Small fallback heuristic.
    if hip_tilt > 12 and knee_flexion < 35:
        return "Standing"
    return None


def _reference_match(
    *,
    posture_angles: dict[str, float],
    declared_work_type: str,
    verified_work_type: str,
) -> dict | None:
    rows = _load_reference_rows()
    if not rows:
        return None

    query = (verified_work_type or declared_work_type).strip().lower()
    direct = [r for r in rows if str(r["posture_name"]).lower() == query]
    candidates = direct
    if not candidates:
        category = _infer_category_from_work_type(verified_work_type or declared_work_type)
        angle_category = _infer_category_from_angles(posture_angles)
        if angle_category:
            category = angle_category
        category_rows = [r for r in rows if str(r["category"]).lower() == category.lower()]
        candidates = category_rows if category_rows else rows

    best = None
    best_score = float("inf")
    best_deltas: dict[str, float] = {}
    for row in candidates:
        d_neck = abs(float(posture_angles.get("neck_angle", 0.0)) - float(row["ref_neck_angle_deg"]))
        d_back = abs(float(posture_angles.get("back_angle", 0.0)) - float(row["ref_back_angle_deg"]))
        d_shoulder = abs(
            float(posture_angles.get("shoulder_tilt", 0.0)) - float(row["ref_shoulder_tilt_deg"])
        )
        d_wrist = abs(
            float(posture_angles.get("wrist_extension", 0.0)) - float(row["ref_wrist_extension_deg"])
        )
        d_hip = abs(float(posture_angles.get("hip_tilt", 0.0)) - float(row["ref_hip_tilt_deg"]))
        d_knee = abs(float(posture_angles.get("knee_flexion", 0.0)) - float(row["ref_knee_flexion_deg"]))
        d_ankle = abs(
            float(posture_angles.get("ankle_deviation", 0.0)) - float(row["ref_ankle_deviation_deg"])
        )
        n_neck = d_neck / float(row["tol_neck_deg"])
        n_back = d_back / float(row["tol_back_deg"])
        n_shoulder = d_shoulder / float(row["tol_shoulder_deg"])
        n_wrist = d_wrist / float(row["tol_wrist_deg"])
        n_hip = d_hip / float(row["tol_hip_deg"])
        n_knee = d_knee / float(row["tol_knee_deg"])
        n_ankle = d_ankle / float(row["tol_ankle_deg"])
        norm_score = (n_neck + n_back + n_shoulder + n_wrist + n_hip + n_knee + n_ankle) / 7.0
        if norm_score < best_score:
            best_score = norm_score
            best = row
            best_deltas = {
                "delta_neck_deg": round(d_neck, 2),
                "delta_back_deg": round(d_back, 2),
                "delta_shoulder_deg": round(d_shoulder, 2),
                "delta_wrist_deg": round(d_wrist, 2),
                "delta_hip_deg": round(d_hip, 2),
                "delta_knee_deg": round(d_knee, 2),
                "delta_ankle_deg": round(d_ankle, 2),
                "norm_neck": round(n_neck, 2),
                "norm_back": round(n_back, 2),
                "norm_shoulder": round(n_shoulder, 2),
                "norm_wrist": round(n_wrist, 2),
                "norm_hip": round(n_hip, 2),
                "norm_knee": round(n_knee, 2),
                "norm_ankle": round(n_ankle, 2),
                "normalized_deviation": round(norm_score, 2),
            }

    if best is None:
        return None
    return {"reference": best, "deltas": best_deltas}


def _risk_from_reference(match: dict) -> tuple[int, list[str], list[str]]:
    reference = match["reference"]
    deltas = match["deltas"]
    dev = float(deltas["normalized_deviation"])
    low = int(float(reference["risk_low_score"]))
    med = int(float(reference["risk_medium_score"]))
    high = int(float(reference["risk_high_score"]))

    if dev <= 1.0:
        score = round(low + (med - low) * (dev / 1.0) * 0.35)
    elif dev <= 2.0:
        score = round(med + (high - med) * ((dev - 1.0) / 1.0) * 0.55)
    else:
        score = round(high + min((dev - 2.0) * 8.0, 8.0))
    score = min(score, 99)

    mistakes: list[str] = []
    guidance: list[str] = []
    if float(deltas["norm_neck"]) > 1.0:
        mistakes.append(f"Neck deviation vs reference is high ({deltas['delta_neck_deg']} deg).")
        guidance.append("Align ears over shoulders and avoid forward neck translation.")
    if float(deltas["norm_back"]) > 1.0:
        mistakes.append(f"Back deviation vs reference is high ({deltas['delta_back_deg']} deg).")
        guidance.append("Keep spine neutral with lumbar support and avoid slouching.")
    if float(deltas["norm_shoulder"]) > 1.0:
        mistakes.append(
            f"Shoulder-level deviation vs reference is high ({deltas['delta_shoulder_deg']} deg)."
        )
        guidance.append("Keep shoulders level and place keyboard centrally.")
    if float(deltas["norm_wrist"]) > 1.0:
        mistakes.append(f"Wrist deviation vs reference is high ({deltas['delta_wrist_deg']} deg).")
        guidance.append("Maintain neutral wrist angle and reduce keyboard/mouse height.")
    if float(deltas["norm_hip"]) > 1.0:
        mistakes.append(f"Hip tilt deviation vs reference is high ({deltas['delta_hip_deg']} deg).")
        guidance.append("Balance body weight evenly across both legs and level the pelvis.")
    if float(deltas["norm_knee"]) > 1.0:
        mistakes.append(f"Knee flexion deviation vs reference is high ({deltas['delta_knee_deg']} deg).")
        guidance.append("Avoid prolonged bent-knee stance; keep knees softly extended, not locked.")
    if float(deltas["norm_ankle"]) > 1.0:
        mistakes.append(f"Ankle alignment deviation vs reference is high ({deltas['delta_ankle_deg']} deg).")
        guidance.append("Keep feet shoulder-width apart with ankles in neutral alignment.")

    return score, mistakes, guidance


def _angle_risk_and_notes(posture_angles: dict[str, float] | None) -> tuple[int, list[str], list[str]]:
    if not posture_angles:
        return 0, [], []

    penalties = 0
    mistakes: list[str] = []
    guidance: list[str] = []

    neck = float(posture_angles.get("neck_angle", 0.0))
    back = float(posture_angles.get("back_angle", 0.0))
    shoulder = float(posture_angles.get("shoulder_tilt", 0.0))
    wrist = float(posture_angles.get("wrist_extension", 0.0))

    if neck > 18:
        penalties += 12
        mistakes.append(f"Neck angle is high ({neck}°): forward head posture.")
        guidance.append("Neck correction: keep ears aligned over shoulders.")
    if back > 16:
        penalties += 14
        mistakes.append(f"Back angle is high ({back}°): trunk slouching detected.")
        guidance.append("Back correction: use lumbar support and sit deep in chair.")
    if shoulder > 8:
        penalties += 8
        mistakes.append(f"Shoulder tilt is high ({shoulder}°): uneven shoulder loading.")
        guidance.append("Shoulder correction: center keyboard and relax shoulders.")
    if wrist > 30:
        penalties += 8
        mistakes.append(f"Wrist extension is high ({wrist}°): wrist strain posture.")
        guidance.append("Wrist correction: keep wrists neutral and lower input device height.")

    return penalties, mistakes, guidance


def build_baseline_plan(
    *,
    declared_work_type: str,
    verified_work_type: str,
    is_match: bool,
    history_text: str,
    work_hours_per_day: float,
    previous_issue_count: int,
    posture_angles: dict[str, float] | None = None,
) -> dict:
    reference = None
    reference_score = None
    reference_mistakes: list[str] = []
    reference_guidance: list[str] = []
    if posture_angles:
        reference = _reference_match(
            posture_angles=posture_angles,
            declared_work_type=declared_work_type,
            verified_work_type=verified_work_type,
        )
        if reference is not None:
            reference_score, reference_mistakes, reference_guidance = _risk_from_reference(reference)

    angle_penalty, angle_mistakes, angle_guidance = _angle_risk_and_notes(posture_angles)
    mismatch_penalty = 10 if not is_match else 0
    base_rule_risk = min(
        95,
        28
        + mismatch_penalty
        + angle_penalty
        + _history_factor(history_text)
        + _work_hour_factor(work_hours_per_day, datetime.now().hour)
        + min(previous_issue_count * 2, 16),
    )
    risk_score = base_rule_risk
    if reference_score is not None:
        history_workload_extra = min(
            _history_factor(history_text) + _work_hour_factor(work_hours_per_day, datetime.now().hour),
            18,
        )
        risk_score = min(99, int(round(reference_score + history_workload_extra + min(previous_issue_count, 8))))

    risk_level = _risk_level(risk_score)

    mistakes = [
        "Bending neck forward for prolonged screen focus.",
        "Rounded lower back due to no lumbar support.",
        "Shoulders elevated while typing or mouse use.",
    ]
    if "wrist" in history_text.lower():
        mistakes.append("Wrist extension while keyboard is too high.")
    mistakes.extend(reference_mistakes)
    mistakes.extend(angle_mistakes)

    guidance = [
        "Correct posture: ears over shoulders, shoulders relaxed, back supported.",
        "Do not: lean forward from neck or sit at edge of chair for long durations.",
        "Dot-line marker guide: keep ear-shoulder-hip approximately in one vertical line.",
        "Desk rule: elbow angle near 90 degrees and feet fully grounded.",
    ]
    if not is_match:
        guidance.insert(
            0,
            f"Work-type mismatch: image pattern suggests '{verified_work_type}', not '{declared_work_type}'. Re-check work type.",
        )
    guidance.extend(reference_guidance)
    guidance.extend(angle_guidance)
    if posture_angles:
        guidance.append(
            f"Measured angles -> Neck: {posture_angles.get('neck_angle', 0)} deg, Back: {posture_angles.get('back_angle', 0)} deg, Shoulder Tilt: {posture_angles.get('shoulder_tilt', 0)} deg, Wrist: {posture_angles.get('wrist_extension', 0)} deg, Hip Tilt: {posture_angles.get('hip_tilt', 0)} deg, Knee Flexion: {posture_angles.get('knee_flexion', 0)} deg, Ankle Deviation: {posture_angles.get('ankle_deviation', 0)} deg."
        )

    if risk_level == "HIGH":
        break_interval = 20
        posture_check = 15
    elif risk_level == "MEDIUM":
        break_interval = 30
        posture_check = 20
    else:
        break_interval = 45
        posture_check = 30

    # Tighten intervals for pre-existing issues and long work hours.
    if previous_issue_count >= 5:
        break_interval = max(15, break_interval - 5)
        posture_check = max(10, posture_check - 5)
    if work_hours_per_day >= 8:
        break_interval = max(15, break_interval - 5)

    intervals = {
        "break_interval_minutes": break_interval,
        "posture_check_interval_minutes": posture_check,
        "micro_stretch_seconds": 60,
    }

    reference_payload = None
    category_hint = _infer_category_from_work_type(verified_work_type or declared_work_type)
    if reference is not None:
        ref = reference["reference"]
        deltas = reference["deltas"]
        category_hint = str(ref["category"] or category_hint)
        reference_payload = {
            "matched_reference_posture": ref["posture_name"],
            "matched_category": ref["category"],
            "reference_angles": {
                "neck_angle": ref["ref_neck_angle_deg"],
                "back_angle": ref["ref_back_angle_deg"],
                "shoulder_tilt": ref["ref_shoulder_tilt_deg"],
                "wrist_extension": ref["ref_wrist_extension_deg"],
                "hip_tilt": ref["ref_hip_tilt_deg"],
                "knee_flexion": ref["ref_knee_flexion_deg"],
                "ankle_deviation": ref["ref_ankle_deviation_deg"],
            },
            "angle_deltas": {
                "neck": deltas["delta_neck_deg"],
                "back": deltas["delta_back_deg"],
                "shoulder_tilt": deltas["delta_shoulder_deg"],
                "wrist_extension": deltas["delta_wrist_deg"],
                "hip_tilt": deltas["delta_hip_deg"],
                "knee_flexion": deltas["delta_knee_deg"],
                "ankle_deviation": deltas["delta_ankle_deg"],
            },
            "normalized_deviation": deltas["normalized_deviation"],
        }
    else:
        angle_category = _infer_category_from_angles(posture_angles)
        if angle_category:
            category_hint = angle_category

    if category_hint.lower() == "standing":
        mistakes = [
            "Weight shifted unevenly while standing for prolonged time.",
            "Knee posture not maintained near neutral during standing work.",
            "Foot/ankle alignment drift during standing task.",
        ] + mistakes
        guidance = [
            "Standing posture: keep weight balanced on both legs with neutral pelvis.",
            "Do not: lock knees or shift body weight to one side continuously.",
            "Foot rule: keep feet shoulder-width apart and ankles aligned.",
            "Use anti-fatigue breaks and small stance changes at interval reminders.",
        ] + guidance

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "mistakes": mistakes,
        "guidance": guidance,
        "intervals": intervals,
        "reference_comparison": reference_payload,
        "rule_based_risk_score": base_rule_risk,
    }


def estimate_risk_from_posture_logs(posture_minutes: dict[str, int]) -> dict[str, int | str]:
    total = sum(posture_minutes.values())
    if total <= 0:
        return {"risk_score": 0, "risk_level": "LOW"}
    high_minutes = posture_minutes.get("Slouched Sitting", 0) + posture_minutes.get("Bent Neck", 0)
    medium_minutes = posture_minutes.get("Uneven Shoulders", 0) + posture_minutes.get("Wrist Strain Posture", 0)
    score = round(min(99, (high_minutes * 1.2 + medium_minutes * 0.8) * 100 / total))
    if score >= 75:
        level = "HIGH"
    elif score >= 45:
        level = "MEDIUM"
    else:
        level = "LOW"
    return {"risk_score": score, "risk_level": level}
