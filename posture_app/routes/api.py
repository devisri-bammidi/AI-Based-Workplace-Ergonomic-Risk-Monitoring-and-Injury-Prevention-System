from __future__ import annotations

import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path

from flask import Blueprint, jsonify, request, session

from posture_app.auth import api_login_required
from posture_app.ml.pipeline import get_ranked_model_candidates
from posture_app.ml.posture_angles import (
    extract_posture_angles_from_image,
    generate_angle_extraction_visual,
)
from posture_app.services.analysis import analyze_file
from posture_app.services.baseline_workflow import (
    build_baseline_plan,
    estimate_risk_from_posture_logs,
    verify_work_type,
)
from posture_app.services.dashboard import build_admin_summary
from posture_app.services.notification_planner import (
    build_shift_hourly_preview,
    compose_position_notification,
    is_inside_shift,
    load_hourly_message_templates,
    normalize_hourly_templates,
    save_hourly_message_templates,
)
from posture_app.services.notifications import send_desktop_notification
from posture_app.services.department_posture_minutes import (
    sync_department_posture_minutes_from_excel,
)
from posture_app.services.files import file_size_kb_label, is_allowed, store_uploaded_file
from posture_app.services.posture_monitoring import (
    assess_posture,
    detect_posture_label,
    extract_metrics,
)
from posture_app.services.repository import (
    build_guidance_for_context,
    build_records_view,
    create_posture_guidance_rule,
    close_monitoring_session,
    continuous_duration_for_posture,
    create_analysis_result,
    create_baseline_assessment,
    create_break_notification_log,
    create_monitoring_session,
    create_posture_notification,
    create_posture_duration_log,
    create_posture_sample,
    create_upload,
    elapsed_seconds,
    get_active_session_for_user,
    get_latest_sample_for_session,
    get_monitoring_session,
    get_last_break_notification,
    get_last_scheduled_notification,
    get_latest_posture_duration_log,
    get_latest_baseline_assessment,
    get_employee_shift_setting,
    list_recent_posture_duration_logs,
    list_scheduled_notifications_for_user,
    get_user_posture_preferences,
    get_user_by_username,
    list_dataset_work_types,
    list_all_departments,
    list_notifications_for_session,
    list_recent_issues_for_user,
    summarize_posture_duration,
    summarize_session,
    upsert_employee_shift_setting,
    upsert_user_department,
    upsert_user_posture_preferences,
    build_department_employee_report,
    create_scheduled_notification_log,
    list_department_posture_departments,
    list_department_posture_minutes,
    list_department_posture_types,
    get_department_posture_minutes,
    list_guidance_pain_keywords,
    list_guidance_posture_types,
    list_posture_guidance_rules,
    upsert_department_posture_minutes,
    build_department_posture_analytics,
)
from posture_app.state import HOURLY_NOTIFICATION_MESSAGES_PATH, UPLOAD_DIR, BASE_DIR
from posture_app.services.reference_angles import (
    calculate_reference_from_images,
    calculate_incorrect_profile_from_images,
    save_posture_images,
    store_image_measurements,
    upsert_reference_row,
)

api_bp = Blueprint("api", __name__)
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
DEFAULT_DEPARTMENTS = [
    "General",
    "Engineering",
    "HR",
    "Finance",
    "Operations",
    "Design",
    "QA",
    "Support",
    "Sales",
    "Admin",
    "Data",
]
WORK_TYPE_PLACEHOLDER_RE = re.compile(r"^(worktype[_\-\s]*\d+|seed work type\s*\d+)$", re.IGNORECASE)


def _clean_work_types(values: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in values:
        item = str(raw or "").strip()
        if not item:
            continue
        if WORK_TYPE_PLACEHOLDER_RE.match(item):
            continue
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(item)
    return cleaned


def _safe_file_token(text: str) -> str:
    token = re.sub(r"[^a-zA-Z0-9_\-]+", "_", str(text or "").strip())
    return token.strip("_") or "employee"


def _session_user():
    session_username = str(session.get("username", "")).strip()
    return get_user_by_username(session_username)


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def _safe_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalize_hhmm(value: str | None, default: str) -> str:
    raw = str(value or "").strip()
    if ":" not in raw:
        return default
    left, right = raw.split(":", 1)
    try:
        hour = int(left)
        minute = int(right)
    except ValueError:
        return default
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        return default
    return f"{hour:02d}:{minute:02d}"


def _attach_weekly_risk(rows: list[dict]) -> list[dict]:
    enriched: list[dict] = []
    for row in rows:
        item = dict(row)
        user_id = int(item.get("user_id") or 0)
        weekly_summary = summarize_posture_duration(user_id, days=7) if user_id > 0 else {"total_minutes": 0, "posture_minutes": {}}
        weekly_risk = estimate_risk_from_posture_logs(dict(weekly_summary.get("posture_minutes") or {}))
        item["weekly_total_minutes"] = int(weekly_summary.get("total_minutes") or 0)
        item["weekly_risk_score"] = int(weekly_risk.get("risk_score") or 0)
        item["weekly_risk_level"] = str(weekly_risk.get("risk_level") or "LOW")
        item["weekly_posture_minutes"] = dict(weekly_summary.get("posture_minutes") or {})
        enriched.append(item)
    return enriched


def _shift_duration_minutes(shift_start_time: str, shift_end_time: str) -> int:
    start = _normalize_hhmm(shift_start_time, "09:00")
    end = _normalize_hhmm(shift_end_time, "17:00")
    sh, sm = [int(x) for x in start.split(":")]
    eh, em = [int(x) for x in end.split(":")]
    start_mins = sh * 60 + sm
    end_mins = eh * 60 + em
    duration = end_mins - start_mins
    if duration <= 0:
        duration += 24 * 60
    return duration


def _effective_break_interval_minutes(
    *,
    department: str,
    posture_type: str,
    prefs: dict | None,
) -> int:
    info = _effective_break_interval_info(
        department=department,
        posture_type=posture_type,
        prefs=prefs,
    )
    return int(info["minutes"])


def _effective_break_interval_info(
    *,
    department: str,
    posture_type: str,
    prefs: dict | None,
) -> dict:
    base_interval = int((prefs or {}).get("break_interval_minutes") or 30)
    if bool((prefs or {}).get("is_break_interval_overridden")):
        return {
            "minutes": max(1, base_interval),
            "source_code": "admin_override",
            "source_text": "Admin override on employee preference",
            "posture_key": str(posture_type or "No Posture"),
        }
    dept_minutes = get_department_posture_minutes(department, posture_type)
    if dept_minutes is not None:
        return {
            "minutes": max(1, int(dept_minutes)),
            "source_code": "department_posture",
            "source_text": "Department + posture rule",
            "posture_key": str(posture_type or "No Posture"),
        }
    if str(posture_type or "").strip().lower() != "no posture":
        fallback = get_department_posture_minutes(department, "No Posture")
        if fallback is not None:
            return {
                "minutes": max(1, int(fallback)),
                "source_code": "department_default",
                "source_text": "Department default (No Posture) rule",
                "posture_key": "No Posture",
            }
    return {
        "minutes": max(1, base_interval),
        "source_code": "user_preference",
        "source_text": "Employee preference",
        "posture_key": str(posture_type or "No Posture"),
    }


def _parse_ts_loose(value: str | None) -> datetime | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(str(value), fmt)
        except ValueError:
            continue
    return None


def _build_daily_schedule_status(
    *,
    date_label: str,
    shift_start_time: str,
    shift_end_time: str,
    break_interval_minutes: int,
    sent_logs: list[dict],
    last_login_at: str | None,
) -> dict:
    base_date = datetime.strptime(date_label, "%Y-%m-%d")
    start_h, start_m = [int(x) for x in _normalize_hhmm(shift_start_time, "09:00").split(":")]
    end_h, end_m = [int(x) for x in _normalize_hhmm(shift_end_time, "17:00").split(":")]
    shift_start_dt = base_date.replace(hour=start_h, minute=start_m, second=0, microsecond=0)
    shift_end_dt = base_date.replace(hour=end_h, minute=end_m, second=0, microsecond=0)
    if shift_end_dt <= shift_start_dt:
        shift_end_dt = shift_end_dt + timedelta(days=1)

    interval = max(1, int(break_interval_minutes))
    shift_minutes = int((shift_end_dt - shift_start_dt).total_seconds() // 60)
    expected_count = max(1, int(math.ceil(shift_minutes / interval)))

    sent_times: list[datetime] = []
    for row in sent_logs:
        ts = _parse_ts_loose(str(row.get("sent_at") or ""))
        if ts is not None:
            sent_times.append(ts)
    sent_times.sort()
    used = [False] * len(sent_times)

    now = datetime.now()
    login_ts = _parse_ts_loose(last_login_at)
    login_today = bool(login_ts and login_ts.strftime("%Y-%m-%d") == date_label)
    schedule_slots: list[dict] = []

    for idx in range(expected_count):
        planned = shift_start_dt + timedelta(minutes=idx * interval)
        status = "PENDING"
        left_minutes = int((planned - now).total_seconds() // 60)
        nearest_idx = None
        nearest_delta = None
        for s_idx, sent_ts in enumerate(sent_times):
            if used[s_idx]:
                continue
            delta = abs((sent_ts - planned).total_seconds())
            if delta <= max(interval * 60, 60):
                if nearest_delta is None or delta < nearest_delta:
                    nearest_delta = delta
                    nearest_idx = s_idx
        if nearest_idx is not None:
            used[nearest_idx] = True
            status = "SENT"
            left_minutes = 0
        else:
            if planned <= now:
                status = "MISSED" if login_today else "NOT_LOGGED"
                left_minutes = 0
            else:
                status = "PENDING" if login_today else "NOT_LOGGED"
                left_minutes = max(left_minutes, 0)

        schedule_slots.append(
            {
                "slot_index": idx + 1,
                "planned_at": planned.strftime("%Y-%m-%d %H:%M:%S"),
                "planned_time": planned.strftime("%I:%M %p"),
                "status": status,
                "time_left_minutes": left_minutes,
            }
        )

    summary = {
        "expected": expected_count,
        "sent": sum(1 for s in schedule_slots if s["status"] == "SENT"),
        "pending": sum(1 for s in schedule_slots if s["status"] == "PENDING"),
        "missed": sum(1 for s in schedule_slots if s["status"] == "MISSED"),
        "not_logged": sum(1 for s in schedule_slots if s["status"] == "NOT_LOGGED"),
    }
    return {"slots": schedule_slots, "summary": summary, "login_today": login_today}


@api_bp.post("/upload")
@api_login_required("employee")
def upload():
    incoming = request.files.get("file")
    if incoming is None:
        return jsonify({"ok": False, "error": "No file was provided."}), 400

    original_name = incoming.filename or ""
    if not original_name.strip():
        return jsonify({"ok": False, "error": "Empty filename."}), 400
    if not is_allowed(original_name):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Unsupported file type. Use csv/xlsx/xls/json/txt.",
                }
            ),
            400,
        )

    stored_name, stored_path = store_uploaded_file(incoming)
    result = analyze_file(stored_path)
    size_kb, size_label = file_size_kb_label(stored_path)
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    upload_id = create_upload(
        user_id=int(user["id"]),
        original_name=original_name,
        stored_name=stored_name,
        size_bytes=int(stored_path.stat().st_size),
        mime_type=incoming.mimetype,
    )
    create_analysis_result(upload_id, result)

    latest = build_records_view(limit=1)
    uploaded_at = latest[0]["uploaded_at"] if latest else ""

    return (
        jsonify(
            {
                "ok": True,
                "file_name": stored_name,
                "file_size_kb": size_kb,
                "file_size_label": size_label,
                "uploaded_at": uploaded_at,
                "result": result,
            }
        ),
        200,
    )


@api_bp.get("/api/admin/summary")
@api_login_required("admin")
def admin_summary():
    records = build_records_view(limit=500)
    record_summary = build_admin_summary(records)

    employee_rows = build_department_employee_report()
    total_employees = len(employee_rows)
    high_count = sum(1 for row in employee_rows if str(row.get("posture_risk_level") or "").upper() == "HIGH")
    medium_count = sum(1 for row in employee_rows if str(row.get("posture_risk_level") or "").upper() == "MEDIUM")
    low_count = max(0, total_employees - high_count - medium_count)
    high_pct = round((high_count / total_employees) * 100, 1) if total_employees else 0.0
    medium_pct = round((medium_count / total_employees) * 100, 1) if total_employees else 0.0
    low_pct = round((low_count / total_employees) * 100, 1) if total_employees else 0.0

    posture_totals: dict[str, int] = {}
    for row in employee_rows:
        posture = str(row.get("latest_posture") or "No Posture").strip() or "No Posture"
        posture_totals[posture] = posture_totals.get(posture, 0) + 1
    top_posture = max(posture_totals, key=posture_totals.get) if posture_totals else "N/A"

    payload = dict(record_summary)
    payload["total_records"] = total_employees
    payload["high_risk_pct"] = high_pct
    payload["medium_risk_pct"] = medium_pct
    payload["low_risk_pct"] = low_pct
    payload["high_risk_pct_label"] = f"{high_count} ({high_pct}%)"
    payload["medium_risk_pct_label"] = f"{medium_count} ({medium_pct}%)"
    payload["low_risk_pct_label"] = f"{low_count} ({low_pct}%)"
    payload["top_posture_issue"] = top_posture
    payload["employee_count"] = total_employees
    payload["high_risk_count"] = high_count
    payload["medium_risk_count"] = medium_count
    payload["low_risk_count"] = low_count
    return jsonify({"ok": True, "data": payload})


@api_bp.get("/api/admin/alerts")
@api_login_required("admin")
def admin_alerts():
    data = build_admin_summary(build_records_view(limit=500))
    return jsonify({"ok": True, "alerts": data["alerts"]})


@api_bp.get("/api/models/recommendation")
@api_login_required("admin")
def model_recommendation():
    ranked = get_ranked_model_candidates()
    return jsonify(
        {
            "ok": True,
            "recommended": ranked[0] if ranked else None,
            "candidates": ranked,
        }
    )


@api_bp.get("/api/work-types")
@api_login_required("employee")
def work_types():
    values = _clean_work_types(list_dataset_work_types())
    if not values:
        values = ["Desk Coding", "Data Entry", "Design Work", "Meeting Work"]
    return jsonify({"ok": True, "work_types": values})


@api_bp.get("/api/employee/departments")
@api_login_required("employee")
def employee_departments():
    departments = set(list_all_departments())
    departments.update(DEFAULT_DEPARTMENTS)
    return jsonify({"ok": True, "departments": sorted(departments)})


@api_bp.get("/api/employee/posture-options")
@api_login_required("employee")
def employee_posture_options():
    options: set[str] = set()
    # Common posture-log labels.
    options.update(
        {
            "Correct Sitting",
            "Bent Neck",
            "Slouched Sitting",
            "Uneven Shoulders",
            "Wrist Strain Posture",
            "Hip Shift Standing",
            "Bent Knees Standing",
            "Ankle Misalignment",
        }
    )
    # Dynamic sources from DB and configured guidance/minutes.
    options.update(str(p or "").strip() for p in list_department_posture_types())
    options.update(str(p or "").strip() for p in list_guidance_posture_types())
    values = sorted(v for v in options if v)
    return jsonify({"ok": True, "posture_options": values})


@api_bp.post("/api/employee/baseline-assessment")
@api_login_required("employee")
def baseline_assessment():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    incoming = request.files.get("baseline_image")
    if incoming is None:
        return jsonify({"ok": False, "error": "Baseline image is required."}), 400
    original_name = incoming.filename or ""
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return jsonify({"ok": False, "error": "Use image files: jpg/jpeg/png/bmp/webp."}), 400

    declared_work_type = str(request.form.get("work_type") or "").strip()
    if not declared_work_type:
        return jsonify({"ok": False, "error": "Work type is required."}), 400
    history_text = str(request.form.get("history_text") or "").strip()
    department = str(request.form.get("department") or "").strip()
    work_hours = _safe_float(request.form.get("work_hours_per_day"), 8.0)
    shift_start_time = _normalize_hhmm(request.form.get("shift_start_time"), "09:00")
    shift_end_time = _normalize_hhmm(request.form.get("shift_end_time"), "17:00")

    stored_name, stored_path = store_uploaded_file(incoming)
    previous_issues = list_recent_issues_for_user(int(user["id"]), limit=30)
    angle_result = extract_posture_angles_from_image(stored_path)
    if not angle_result.get("ok"):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": str(angle_result.get("error") or "Could not extract posture angles."),
                }
            ),
            422,
        )
    posture_angles = dict(angle_result.get("angles") or {})
    known_types = list_dataset_work_types()
    verified_work_type, is_match = verify_work_type(
        declared_work_type=declared_work_type,
        image_path=stored_path,
        available_work_types=known_types,
        posture_angles=posture_angles,
    )
    plan = build_baseline_plan(
        declared_work_type=declared_work_type,
        verified_work_type=verified_work_type,
        is_match=is_match,
        history_text=history_text,
        work_hours_per_day=work_hours,
        previous_issue_count=len(previous_issues),
        posture_angles=posture_angles,
    )

    assessment_id = create_baseline_assessment(
        user_id=int(user["id"]),
        baseline_image_name=stored_name,
        declared_work_type=declared_work_type,
        verified_work_type=verified_work_type,
        is_work_type_match=is_match,
        history_text=history_text,
        posture_risk_score=int(plan["risk_score"]),
        posture_risk_level=str(plan["risk_level"]),
        posture_angles=posture_angles,
        reference_comparison=dict(plan.get("reference_comparison") or {}),
        mistakes=list(plan["mistakes"]),
        guidance=list(plan["guidance"]),
        intervals=dict(plan["intervals"]),
    )
    upsert_user_posture_preferences(
        user_id=int(user["id"]),
        declared_work_type=declared_work_type,
        verified_work_type=verified_work_type,
        history_text=history_text,
        work_hours_per_day=work_hours,
        break_interval_minutes=int(plan["intervals"]["break_interval_minutes"]),
        is_break_interval_overridden=False,
        posture_check_interval_minutes=int(plan["intervals"]["posture_check_interval_minutes"]),
    )
    upsert_employee_shift_setting(
        user_id=int(user["id"]),
        shift_start_time=shift_start_time,
        shift_end_time=shift_end_time,
    )
    if department:
        upsert_user_department(str(user.get("username") or ""), department)
    return jsonify(
        {
            "ok": True,
            "assessment_id": assessment_id,
            "baseline_image": stored_name,
            "declared_work_type": declared_work_type,
            "verified_work_type": verified_work_type,
            "work_type_match": is_match,
            "risk_score": plan["risk_score"],
            "risk_level": plan["risk_level"],
            "reference_comparison": plan.get("reference_comparison"),
            "rule_based_risk_score": plan.get("rule_based_risk_score"),
            "posture_angles": posture_angles,
            "mistakes": plan["mistakes"],
            "guidance": plan["guidance"],
            "intervals": plan["intervals"],
            "department": department or user.get("department") or "General",
            "shift_settings": {"shift_start_time": shift_start_time, "shift_end_time": shift_end_time},
        }
    )


@api_bp.post("/api/employee/shift-settings")
@api_login_required("employee")
def update_shift_settings():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    payload = request.get_json(silent=True) or {}
    shift_start_time = _normalize_hhmm(payload.get("shift_start_time"), "09:00")
    shift_end_time = _normalize_hhmm(payload.get("shift_end_time"), "17:00")
    upsert_employee_shift_setting(
        user_id=int(user["id"]),
        shift_start_time=shift_start_time,
        shift_end_time=shift_end_time,
    )
    return jsonify(
        {
            "ok": True,
            "shift_settings": {"shift_start_time": shift_start_time, "shift_end_time": shift_end_time},
        }
    )


@api_bp.post("/api/employee/posture-log")
@api_login_required("employee")
def posture_log():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    payload = request.get_json(silent=True) or {}
    posture_type = str(payload.get("posture_type") or "").strip()
    duration_minutes = _safe_int(payload.get("duration_minutes"), 0)
    note = payload.get("note")
    if not posture_type:
        return jsonify({"ok": False, "error": "posture_type is required."}), 400
    if duration_minutes <= 0:
        return jsonify({"ok": False, "error": "duration_minutes must be > 0."}), 400

    log_id = create_posture_duration_log(
        user_id=int(user["id"]),
        posture_type=posture_type,
        duration_minutes=duration_minutes,
        note=str(note).strip() if note else None,
    )
    summary = summarize_posture_duration(int(user["id"]), days=7)
    risk = estimate_risk_from_posture_logs(summary["posture_minutes"])
    return jsonify({"ok": True, "log_id": log_id, "weekly_summary": summary, "weekly_risk": risk})


@api_bp.get("/api/employee/dashboard-plan")
@api_login_required("employee")
def employee_dashboard_plan():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    prefs = get_user_posture_preferences(int(user["id"]))
    latest = get_latest_baseline_assessment(int(user["id"]))
    summary = summarize_posture_duration(int(user["id"]), days=7)
    risk = estimate_risk_from_posture_logs(summary["posture_minutes"])
    shift = get_employee_shift_setting(int(user["id"]))
    return jsonify(
        {
            "ok": True,
            "department": user.get("department") or "General",
            "preferences": prefs,
            "latest_assessment": latest,
            "weekly_posture_log": summary,
            "weekly_risk": risk,
            "shift_settings": shift,
        }
    )


@api_bp.get("/api/employee/interval-info")
@api_login_required("employee")
def employee_interval_info():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    user_id = int(user["id"])
    prefs = get_user_posture_preferences(user_id)
    shift = get_employee_shift_setting(user_id) or {
        "shift_start_time": "09:00",
        "shift_end_time": "17:00",
        "is_active": True,
    }
    latest = get_latest_baseline_assessment(user_id)

    latest_posture = get_latest_posture_duration_log(user_id)
    posture_for_interval = str((latest_posture or {}).get("posture_type") or "No Posture")
    break_interval_info = _effective_break_interval_info(
        department=str(user.get("department") or "General"),
        posture_type=posture_for_interval,
        prefs=prefs,
    )
    break_interval = int(break_interval_info["minutes"])
    posture_check_minutes = int(
        (prefs or {}).get("posture_check_interval_minutes")
        or (latest or {}).get("intervals", {}).get("posture_check_interval_minutes")
        or 20
    )
    posture_check_source = (
        "Employee preference"
        if (prefs or {}).get("posture_check_interval_minutes") is not None
        else ("Latest baseline assessment" if (latest or {}).get("intervals") else "System default")
    )
    shift_start_time = str(shift.get("shift_start_time") or "09:00")
    shift_end_time = str(shift.get("shift_end_time") or "17:00")
    shift_minutes = _shift_duration_minutes(shift_start_time, shift_end_time)
    all_scheduled = list_scheduled_notifications_for_user(user_id, limit=300)
    today_label = datetime.now().strftime("%Y-%m-%d")
    today_logs = [row for row in all_scheduled if str(row.get("sent_at") or "").startswith(today_label)]
    schedule = _build_daily_schedule_status(
        date_label=today_label,
        shift_start_time=shift_start_time,
        shift_end_time=shift_end_time,
        break_interval_minutes=break_interval,
        sent_logs=today_logs,
        last_login_at=str(user.get("last_login_at") or ""),
    )
    expected_notifications_today = int(schedule["summary"]["expected"])
    completed_today = int(schedule["summary"]["sent"])
    incomplete_today = int(schedule["summary"]["pending"] + schedule["summary"]["missed"] + schedule["summary"]["not_logged"])

    context_posture = str(
        (latest_posture or {}).get("posture_type")
        or (latest or {}).get("verified_work_type")
        or "Correct Sitting"
    )
    context_risk = str((latest or {}).get("posture_risk_level") or "MEDIUM").upper()
    context_history = str((prefs or {}).get("history_text") or (latest or {}).get("history_text") or "").strip()

    guidance_bundle = build_guidance_for_context(
        posture_type=context_posture,
        risk_level=context_risk,
        history_text=context_history,
        limit_each=6,
    )

    do_items = [str(x).strip() for x in guidance_bundle.get("do", []) if str(x).strip()]
    dont_items = [str(x).strip() for x in guidance_bundle.get("dont", []) if str(x).strip()]

    if latest is not None:
        guidance = [str(x) for x in (latest.get("guidance") or []) if str(x).strip()]
        mistakes = [str(x) for x in (latest.get("mistakes") or []) if str(x).strip()]
        if not do_items and guidance:
            do_items = guidance[:6]
        if not dont_items and mistakes:
            dont_items = mistakes[:6]

    return jsonify(
        {
            "ok": True,
            "date": today_label,
            "department": str(user.get("department") or "General"),
            "posture_for_interval": posture_for_interval,
            "shift": {"start": shift_start_time, "end": shift_end_time, "duration_minutes": shift_minutes},
            "break_interval_minutes": break_interval,
            "break_interval_source_code": str(break_interval_info["source_code"]),
            "break_interval_source_text": str(break_interval_info["source_text"]),
            "break_interval_source_posture": str(break_interval_info["posture_key"]),
            "posture_check_interval_minutes": posture_check_minutes,
            "posture_check_source_text": posture_check_source,
            "expected_notifications_today": expected_notifications_today,
            "completed_notifications_today": completed_today,
            "incomplete_notifications_today": incomplete_today,
            "schedule_summary": schedule["summary"],
            "schedule_slots": schedule["slots"],
            "login_today": bool(schedule["login_today"]),
            "today_notifications": today_logs[:15],
            "posture_do": do_items,
            "posture_dont": dont_items,
            "guidance_context": {
                "posture_type": context_posture,
                "risk_level": context_risk,
                "history_text": context_history,
            },
        }
    )


@api_bp.get("/api/employee/break-reminder")
@api_login_required("employee")
def break_reminder():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401
    prefs = get_user_posture_preferences(int(user["id"]))
    if prefs is None:
        return jsonify({"ok": True, "should_notify": False, "message": "Set baseline plan first."})

    latest_posture = get_latest_posture_duration_log(int(user["id"]))
    posture_type = str((latest_posture or {}).get("posture_type") or "No Posture")
    interval = _effective_break_interval_minutes(
        department=str(user.get("department") or "General"),
        posture_type=posture_type,
        prefs=prefs,
    )
    shift = get_employee_shift_setting(int(user["id"])) or {
        "shift_start_time": "09:00",
        "shift_end_time": "17:00",
        "is_active": True,
    }
    shift_start_time = str(shift.get("shift_start_time") or "09:00")
    shift_end_time = str(shift.get("shift_end_time") or "17:00")
    now = datetime.now()
    if not is_inside_shift(now=now, shift_start_time=shift_start_time, shift_end_time=shift_end_time):
        return jsonify(
            {
                "ok": True,
                "should_notify": False,
                "message": f"Outside shift window ({shift_start_time}-{shift_end_time}).",
                "next_check_after_minutes": interval,
                "shift_settings": {"shift_start_time": shift_start_time, "shift_end_time": shift_end_time},
            }
        )

    posture_duration_minutes = interval
    if latest_posture is not None:
        posture_type = str(latest_posture.get("posture_type") or posture_type)
        posture_duration_minutes = max(
            int(latest_posture.get("duration_minutes") or interval),
            int(prefs.get("posture_check_interval_minutes") or 20),
        )

    last = get_last_break_notification(int(user["id"]))
    last_scheduled = get_last_scheduled_notification(int(user["id"]))
    due_at = now
    should_notify = False
    if last is None:
        should_notify = True
    else:
        sent = _parse_ts(str(last.get("sent_at")))
        if sent is None:
            should_notify = True
        else:
            due_at = sent + timedelta(minutes=interval)
            should_notify = now >= due_at

    if last_scheduled is not None:
        scheduled_time = _parse_ts(str(last_scheduled.get("sent_at")))
        if scheduled_time is not None and (now - scheduled_time) < timedelta(minutes=interval):
            should_notify = False

    templates = load_hourly_message_templates(HOURLY_NOTIFICATION_MESSAGES_PATH)
    composed = compose_position_notification(
        now=now,
        user_seed=int(user["id"]),
        shift_start_time=shift_start_time,
        shift_end_time=shift_end_time,
        posture_type=posture_type,
        posture_duration_minutes=posture_duration_minutes,
        interval_minutes=interval,
        templates=templates,
    )
    message = str(composed["final_message"])
    if should_notify:
        due_label = due_at.strftime("%Y-%m-%d %H:%M:%S")
        create_break_notification_log(int(user["id"]), due_label, message, status="SENT")
        create_scheduled_notification_log(
            user_id=int(user["id"]),
            posture_type=posture_type,
            duration_minutes=posture_duration_minutes,
            shift_hour=str(composed["hour_key"]),
            template_message=str(composed["template_message"]),
            final_message=message,
            scheduled_for=str(composed["due_at"]),
            status="SENT",
        )
        send_desktop_notification(
            title=f"AI Posture Break Reminder - {user.get('username', 'employee')}",
            message=message,
            timeout=10,
        )
    return jsonify(
        {
            "ok": True,
            "should_notify": should_notify,
            "message": message,
            "next_check_after_minutes": interval,
            "shift_settings": {"shift_start_time": shift_start_time, "shift_end_time": shift_end_time},
            "posture_type": posture_type,
            "posture_duration_minutes": posture_duration_minutes,
        }
    )


@api_bp.get("/api/admin/departments")
@api_login_required("admin")
def admin_departments():
    departments = set(list_all_departments())
    departments.update(DEFAULT_DEPARTMENTS)
    departments = sorted(departments)
    return jsonify({"ok": True, "departments": departments})


@api_bp.get("/api/admin/employees")
@api_login_required("admin")
def admin_employees():
    department = str(request.args.get("department") or "").strip()
    search = str(request.args.get("search") or "").strip()
    base_rows = build_department_employee_report(
        department if department else None,
        search if search else None,
    )
    rows = _attach_weekly_risk(base_rows)
    return jsonify({"ok": True, "employees": rows})


@api_bp.get("/api/admin/weekly-risk")
@api_login_required("admin")
def admin_weekly_risk():
    department = str(request.args.get("department") or "").strip()
    search = str(request.args.get("search") or "").strip()
    rows = _attach_weekly_risk(
        build_department_employee_report(
            department if department else None,
            search if search else None,
        )
    )

    dept_bucket: dict[str, dict] = {}
    for row in rows:
        dept = str(row.get("department") or "General").strip() or "General"
        bucket = dept_bucket.get(dept)
        if bucket is None:
            bucket = {
                "department": dept,
                "employee_count": 0,
                "weekly_total_minutes": 0,
                "weekly_risk_score_sum": 0,
                "high_count": 0,
                "medium_count": 0,
                "low_count": 0,
            }
            dept_bucket[dept] = bucket
        bucket["employee_count"] += 1
        bucket["weekly_total_minutes"] += int(row.get("weekly_total_minutes") or 0)
        score = int(row.get("weekly_risk_score") or 0)
        bucket["weekly_risk_score_sum"] += score
        level = str(row.get("weekly_risk_level") or "").upper()
        if level == "HIGH":
            bucket["high_count"] += 1
        elif level == "MEDIUM":
            bucket["medium_count"] += 1
        else:
            bucket["low_count"] += 1

    by_department: list[dict] = []
    for value in dept_bucket.values():
        count = int(value["employee_count"] or 0)
        avg_score = round(float(value["weekly_risk_score_sum"] or 0) / count, 1) if count > 0 else 0.0
        level = "HIGH" if avg_score >= 75 else ("MEDIUM" if avg_score >= 45 else "LOW")
        by_department.append(
            {
                "department": value["department"],
                "employee_count": count,
                "weekly_total_minutes": int(value["weekly_total_minutes"] or 0),
                "avg_weekly_risk_score": avg_score,
                "avg_weekly_risk_level": level,
                "high_count": int(value["high_count"] or 0),
                "medium_count": int(value["medium_count"] or 0),
                "low_count": int(value["low_count"] or 0),
            }
        )

    by_department.sort(key=lambda x: (-float(x["avg_weekly_risk_score"]), str(x["department"]).lower()))
    by_employee = sorted(
        rows,
        key=lambda x: (-int(x.get("weekly_risk_score") or 0), str(x.get("username") or "").lower()),
    )
    return jsonify({"ok": True, "by_employee": by_employee, "by_department": by_department})


@api_bp.get("/api/admin/department-posture-minutes")
@api_login_required("admin")
def admin_department_posture_minutes():
    department = str(request.args.get("department") or "").strip()
    rows = list_department_posture_minutes(department if department else None)
    return jsonify({"ok": True, "rows": rows})


@api_bp.get("/api/admin/department-posture-departments")
@api_login_required("admin")
def admin_department_posture_departments():
    departments = list_department_posture_departments()
    return jsonify({"ok": True, "departments": departments})


@api_bp.get("/api/admin/department-posture-types")
@api_login_required("admin")
def admin_department_posture_types():
    postures = list_department_posture_types()
    return jsonify({"ok": True, "postures": postures})


@api_bp.get("/api/admin/department-posture-analytics")
@api_login_required("admin")
def admin_department_posture_analytics():
    department = str(request.args.get("department") or "").strip()
    posture = str(request.args.get("posture") or "").strip()
    payload = build_department_posture_analytics(
        department=department if department else None,
        posture=posture if posture else None,
    )
    return jsonify({"ok": True, "data": payload})


@api_bp.get("/api/admin/guidance-options")
@api_login_required("admin")
def admin_guidance_options():
    return jsonify(
        {
            "ok": True,
            "posture_types": list_guidance_posture_types(),
            "risk_levels": ["LOW", "MEDIUM", "HIGH"],
            "pain_keywords": list_guidance_pain_keywords(),
        }
    )


@api_bp.get("/api/admin/guidance-rules")
@api_login_required("admin")
def admin_guidance_rules():
    posture_type = str(request.args.get("posture_type") or "").strip()
    risk_level = str(request.args.get("risk_level") or "").strip().upper()
    pain_keyword = str(request.args.get("pain_keyword") or "").strip().lower()
    rows = list_posture_guidance_rules(
        posture_type=posture_type if posture_type else None,
        risk_level=risk_level if risk_level else None,
        pain_keyword=pain_keyword if pain_keyword else None,
        limit=300,
    )
    return jsonify({"ok": True, "rules": rows})


@api_bp.post("/api/admin/guidance-rules")
@api_login_required("admin")
def admin_guidance_rules_add():
    payload = request.get_json(silent=True) or {}
    posture_type = str(payload.get("posture_type") or "").strip()
    risk_level = str(payload.get("risk_level") or "").strip().upper()
    pain_keyword = str(payload.get("pain_keyword") or "").strip().lower()
    do_text = str(payload.get("do_text") or "").strip()
    dont_text = str(payload.get("dont_text") or "").strip()
    priority = _safe_int(payload.get("priority"), 100)

    try:
        rule_id = create_posture_guidance_rule(
            posture_type=posture_type or None,
            risk_level=risk_level or None,
            pain_keyword=pain_keyword or None,
            do_text=do_text,
            dont_text=dont_text,
            priority=priority,
            is_active=True,
        )
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    return jsonify({"ok": True, "rule_id": rule_id, "message": "Guideline rule added."})


@api_bp.post("/api/admin/department-posture-minutes/update")
@api_login_required("admin")
def admin_department_posture_minutes_update():
    payload = request.get_json(silent=True) or {}
    department = str(payload.get("department") or "").strip()
    posture = str(payload.get("posture") or "").strip()
    minutes = _safe_int(payload.get("minutes"), 0)
    if not department or not posture or minutes <= 0:
        return jsonify({"ok": False, "error": "department, posture and minutes (>0) are required."}), 400
    result = upsert_department_posture_minutes(
        department=department,
        posture=posture,
        minutes=minutes,
        allow_insert=True,
    )
    if not result.get("updated") and not result.get("inserted"):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Could not save department posture minutes.",
                }
            ),
            404,
        )
    return jsonify({"ok": True, "result": result})


@api_bp.post("/api/admin/department-posture-minutes/upload")
@api_login_required("admin")
def admin_department_posture_minutes_upload():
    incoming = request.files.get("minutes_file")
    if incoming is None:
        return jsonify({"ok": False, "error": "minutes_file is required."}), 400
    ext = Path(incoming.filename or "").suffix.lower()
    if ext not in {".xlsx", ".xlsm", ".xltx", ".xltm"}:
        return jsonify({"ok": False, "error": "Upload an .xlsx Excel file."}), 400

    tmp_dir = Path("data")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"tmp_department_minutes_upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    incoming.save(tmp_path)
    try:
        summary = sync_department_posture_minutes_from_excel(
            excel_path=tmp_path,
            allow_insert=True,
        )
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    return jsonify({"ok": True, "summary": summary})


@api_bp.get("/api/admin/employee-details")
@api_login_required("admin")
def admin_employee_details():
    username = str(request.args.get("username") or "").strip()
    if not username:
        return jsonify({"ok": False, "error": "username is required."}), 400

    user = get_user_by_username(username)
    if user is None or str(user.get("role")) != "employee":
        return jsonify({"ok": False, "error": "Employee not found."}), 404

    user_id = int(user["id"])
    prefs = get_user_posture_preferences(user_id)
    latest_assessment = get_latest_baseline_assessment(user_id)
    shift = get_employee_shift_setting(user_id) or {
        "shift_start_time": "09:00",
        "shift_end_time": "17:00",
        "is_active": True,
    }
    posture_logs = list_recent_posture_duration_logs(user_id, limit=10)
    scheduled_logs = list_scheduled_notifications_for_user(user_id, limit=20)
    templates = load_hourly_message_templates(HOURLY_NOTIFICATION_MESSAGES_PATH)
    posture_for_interval = str((posture_logs[0]["posture_type"] if posture_logs else "No Posture"))
    break_interval = _effective_break_interval_minutes(
        department=str(user.get("department") or "General"),
        posture_type=posture_for_interval,
        prefs=prefs,
    )
    preview = build_shift_hourly_preview(
        now=datetime.now(),
        user_seed=user_id,
        shift_start_time=str(shift.get("shift_start_time") or "09:00"),
        shift_end_time=str(shift.get("shift_end_time") or "17:00"),
        posture_type=posture_for_interval,
        interval_minutes=break_interval,
        templates=templates,
    )
    today_label = datetime.now().strftime("%Y-%m-%d")
    todays = [row for row in scheduled_logs if str(row.get("sent_at") or "").startswith(today_label)]
    schedule_status = _build_daily_schedule_status(
        date_label=today_label,
        shift_start_time=str(shift.get("shift_start_time") or "09:00"),
        shift_end_time=str(shift.get("shift_end_time") or "17:00"),
        break_interval_minutes=break_interval,
        sent_logs=todays,
        last_login_at=str(user.get("last_login_at") or ""),
    )

    return jsonify(
        {
            "ok": True,
            "employee": {
                "username": user.get("username"),
                "department": user.get("department"),
                "last_login_at": user.get("last_login_at"),
                "created_at": user.get("created_at"),
            },
            "preferences": prefs,
            "latest_assessment": latest_assessment,
            "shift_settings": shift,
            "recent_posture_logs": posture_logs,
            "scheduled_notifications": scheduled_logs,
            "scheduled_preview": preview,
            "schedule_status_today": schedule_status,
        }
    )


@api_bp.get("/api/admin/employee-angle-image")
@api_login_required("admin")
def admin_employee_angle_image():
    username = str(request.args.get("username") or "").strip()
    if not username:
        return jsonify({"ok": False, "error": "username is required."}), 400

    user = get_user_by_username(username)
    if user is None or str(user.get("role")) != "employee":
        return jsonify({"ok": False, "error": "Employee not found."}), 404

    latest_assessment = get_latest_baseline_assessment(int(user["id"])) or {}
    baseline_image_name = str(latest_assessment.get("baseline_image_name") or "").strip()
    if not baseline_image_name:
        return jsonify({"ok": False, "error": "No baseline image found for this employee."}), 404

    input_path = UPLOAD_DIR / baseline_image_name
    if not input_path.exists():
        return jsonify({"ok": False, "error": "Baseline image file not found on disk."}), 404

    output_dir = BASE_DIR / "static" / "images" / "angle_previews"
    output_dir.mkdir(parents=True, exist_ok=True)
    out_name = f"{_safe_file_token(username)}_{_safe_file_token(Path(baseline_image_name).stem)}_angles.jpg"
    output_path = output_dir / out_name

    result = generate_angle_extraction_visual(image_path=input_path, output_path=output_path)
    if not result.get("ok"):
        return jsonify({"ok": False, "error": str(result.get("error") or "Could not generate angle image.")}), 422

    image_url = f"/static/images/angle_previews/{out_name}?v={int(output_path.stat().st_mtime)}"
    return jsonify(
        {
            "ok": True,
            "username": username,
            "baseline_image_name": baseline_image_name,
            "image_url": image_url,
            "angles": result.get("angles") or {},
        }
    )


@api_bp.post("/api/admin/employee-update")
@api_login_required("admin")
def admin_employee_update():
    payload = request.get_json(silent=True) or {}
    username = str(payload.get("username") or "").strip()
    if not username:
        return jsonify({"ok": False, "error": "username is required."}), 400

    user = get_user_by_username(username)
    if user is None or str(user.get("role")) != "employee":
        return jsonify({"ok": False, "error": "Employee not found."}), 404

    user_id = int(user["id"])
    existing_prefs = get_user_posture_preferences(user_id) or {}
    latest_assessment = get_latest_baseline_assessment(user_id) or {}
    existing_shift = get_employee_shift_setting(user_id) or {}

    department = (
        str(payload["department"]).strip() if "department" in payload else str(user.get("department") or "General")
    ) or str(user.get("department") or "General")
    declared_work_type = (
        str(payload["declared_work_type"]).strip()
        if "declared_work_type" in payload
        else str(
            existing_prefs.get("declared_work_type")
            or latest_assessment.get("declared_work_type")
            or "Desk Coding"
        ).strip()
    )
    verified_work_type = (
        str(payload["verified_work_type"]).strip()
        if "verified_work_type" in payload
        else str(
            existing_prefs.get("verified_work_type")
            or latest_assessment.get("verified_work_type")
            or declared_work_type
        ).strip()
    )
    history_text = (
        str(payload["history_text"]).strip()
        if "history_text" in payload
        else str(existing_prefs.get("history_text") or latest_assessment.get("history_text") or "").strip()
    )
    work_hours_per_day = (
        _safe_float(payload.get("work_hours_per_day"), float(existing_prefs.get("work_hours_per_day") or 8.0))
        if "work_hours_per_day" in payload
        else float(existing_prefs.get("work_hours_per_day") or 8.0)
    )
    break_interval_minutes = (
        _safe_int(payload.get("break_interval_minutes"), int(existing_prefs.get("break_interval_minutes") or 30))
        if "break_interval_minutes" in payload
        else int(existing_prefs.get("break_interval_minutes") or 30)
    )
    break_override = bool(existing_prefs.get("is_break_interval_overridden"))
    if "break_interval_minutes" in payload:
        break_override = True
    posture_check_interval_minutes = (
        _safe_int(
            payload.get("posture_check_interval_minutes"),
            int(existing_prefs.get("posture_check_interval_minutes") or 20),
        )
        if "posture_check_interval_minutes" in payload
        else int(existing_prefs.get("posture_check_interval_minutes") or 20)
    )
    break_interval_minutes = max(1, break_interval_minutes)
    posture_check_interval_minutes = max(1, posture_check_interval_minutes)

    shift_start_time = _normalize_hhmm(
        payload.get("shift_start_time"),
        str(existing_shift.get("shift_start_time") or "09:00"),
    )
    shift_end_time = _normalize_hhmm(
        payload.get("shift_end_time"),
        str(existing_shift.get("shift_end_time") or "17:00"),
    )

    upsert_user_department(username, department)
    upsert_user_posture_preferences(
        user_id=user_id,
        declared_work_type=declared_work_type,
        verified_work_type=verified_work_type,
        history_text=history_text,
        work_hours_per_day=work_hours_per_day,
        break_interval_minutes=break_interval_minutes,
        is_break_interval_overridden=break_override,
        posture_check_interval_minutes=posture_check_interval_minutes,
    )
    upsert_employee_shift_setting(
        user_id=user_id,
        shift_start_time=shift_start_time,
        shift_end_time=shift_end_time,
    )

    return jsonify(
        {
            "ok": True,
            "message": f"Employee {username} updated.",
            "employee": get_user_by_username(username),
            "preferences": get_user_posture_preferences(user_id),
            "shift_settings": get_employee_shift_setting(user_id),
        }
    )


@api_bp.get("/api/admin/work-types/options")
@api_login_required("admin")
def admin_work_type_options():
    values = _clean_work_types(list_dataset_work_types())
    if not values:
        values = ["Desk Coding", "Data Entry", "Design Work", "Meeting Work"]
    return jsonify({"ok": True, "work_types": values})


@api_bp.post("/api/admin/hourly-messages/upload")
@api_login_required("admin")
def admin_upload_hourly_messages():
    incoming = request.files.get("hourly_messages_file")
    if incoming is None:
        return jsonify({"ok": False, "error": "hourly_messages_file is required."}), 400

    try:
        raw_text = incoming.read().decode("utf-8")
    except Exception:
        return jsonify({"ok": False, "error": "Could not read uploaded file as UTF-8 JSON."}), 400

    try:
        raw = json.loads(raw_text)
    except Exception:
        return jsonify({"ok": False, "error": "Invalid JSON format in uploaded file."}), 400

    try:
        normalized = normalize_hourly_templates(raw, strict=True)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

    save_hourly_message_templates(HOURLY_NOTIFICATION_MESSAGES_PATH, normalized)
    return jsonify(
        {
            "ok": True,
            "message": "Hourly notification templates uploaded successfully.",
            "template_file": str(HOURLY_NOTIFICATION_MESSAGES_PATH),
            "hour_count": 24,
        }
    )


@api_bp.post("/api/admin/work-types")
@api_login_required("admin")
def admin_create_work_type():
    work_type = str(request.form.get("work_type") or "").strip()
    category = str(request.form.get("category") or "").strip()
    department = str(request.form.get("department") or "").strip()
    if not work_type:
        return jsonify({"ok": False, "error": "work_type is required."}), 400

    correct_images = request.files.getlist("correct_images")
    incorrect_images = request.files.getlist("incorrect_images")
    if not correct_images:
        return jsonify({"ok": False, "error": "At least one correct image is required."}), 400

    risk_low = _safe_int(request.form.get("risk_low_score"), 30)
    risk_medium = _safe_int(request.form.get("risk_medium_score"), 65)
    risk_high = _safe_int(request.form.get("risk_high_score"), 92)
    break_minutes = _safe_int(request.form.get("recommended_break_minutes"), 30)

    stored_correct = save_posture_images(work_type, "correct", correct_images)
    stored_incorrect = save_posture_images(work_type, "incorrect", incorrect_images)
    if not stored_correct:
        return jsonify({"ok": False, "error": "No valid image files were uploaded."}), 400

    calculated = calculate_reference_from_images(stored_correct, category or "Sitting")
    if int(calculated["processed_count"]) == 0:
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Could not extract posture angles from uploaded images.",
                    "failed_count": calculated["failed_count"],
                    "errors": calculated["errors"],
                }
            ),
            422,
        )
    incorrect_calculated = calculate_incorrect_profile_from_images(stored_incorrect)
    correct_store_counts = store_image_measurements(work_type, "correct", stored_correct)
    incorrect_store_counts = store_image_measurements(work_type, "incorrect", stored_incorrect)

    saved = upsert_reference_row(
        work_type=work_type,
        category=category or None,
        department=department or None,
        risk_low_score=risk_low,
        risk_medium_score=risk_medium,
        risk_high_score=risk_high,
        recommended_break_minutes=break_minutes,
        calculated=calculated,
        incorrect_calculated=incorrect_calculated,
    )

    return jsonify(
        {
            "ok": True,
            "saved": saved,
            "processed_count": calculated["processed_count"],
            "failed_count": calculated["failed_count"],
            "errors": calculated["errors"],
            "incorrect_profile": incorrect_calculated,
            "stored_correct_images": len(stored_correct),
            "stored_incorrect_images": len(stored_incorrect),
            "db_log_counts": {
                "correct_ok": correct_store_counts["ok_count"],
                "correct_failed": correct_store_counts["failed_count"],
                "incorrect_ok": incorrect_store_counts["ok_count"],
                "incorrect_failed": incorrect_store_counts["failed_count"],
            },
        }
    )


@api_bp.post("/api/monitoring/start")
@api_login_required("employee")
def start_monitoring():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    existing = get_active_session_for_user(int(user["id"]))
    if existing is not None:
        close_monitoring_session(int(existing["id"]))

    payload = request.get_json(silent=True) or {}
    baseline_posture = str(payload.get("baseline_posture") or "Correct Sitting")
    baseline_metrics = extract_metrics(payload, fallback={})

    session_id = create_monitoring_session(
        user_id=int(user["id"]),
        baseline_posture=baseline_posture,
        baseline_metrics=baseline_metrics,
    )
    return jsonify(
        {
            "ok": True,
            "session_id": session_id,
            "baseline_posture": baseline_posture,
            "baseline_metrics": baseline_metrics,
            "message": "Monitoring started. Send posture samples at regular intervals.",
        }
    )


@api_bp.post("/api/monitoring/sample")
@api_login_required("employee")
def monitoring_sample():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    payload = request.get_json(silent=True) or {}
    provided_session_id = payload.get("session_id")
    active = get_active_session_for_user(int(user["id"]))
    if active is None:
        return jsonify({"ok": False, "error": "No active monitoring session. Start a session first."}), 400
    if provided_session_id is not None and int(provided_session_id) != int(active["id"]):
        return jsonify({"ok": False, "error": "Provided session_id is not active for this user."}), 400

    session_id = int(active["id"])
    baseline_metrics = dict(active["baseline_metrics"])
    current_metrics = extract_metrics(payload, fallback=baseline_metrics)
    posture_label = detect_posture_label(
        baseline_metrics=baseline_metrics,
        current_metrics=current_metrics,
        explicit_label=payload.get("posture_label"),
    )

    latest = get_latest_sample_for_session(session_id)
    captured_at = payload.get("captured_at")
    if captured_at is not None:
        captured_at = str(captured_at)
    interval_seconds = int(payload.get("interval_seconds") or 30)
    duration_seconds = max(interval_seconds, 1)
    if latest is not None:
        delta = elapsed_seconds(str(latest["captured_at"]), captured_at)
        if delta > 0:
            duration_seconds = delta

    continuous_seconds = continuous_duration_for_posture(session_id, posture_label) + duration_seconds
    work_hours_today = float(payload.get("work_hours_today") or 8)
    previous_issues = list_recent_issues_for_user(int(user["id"]), limit=20)
    assessment = assess_posture(
        posture_label=posture_label,
        duration_same_posture_seconds=continuous_seconds,
        baseline_metrics=baseline_metrics,
        current_metrics=current_metrics,
        work_hours_today=work_hours_today,
        previous_issue_count=len(previous_issues),
    )

    sample_id = create_posture_sample(
        session_id=session_id,
        posture_label=assessment.posture_label,
        metrics=current_metrics,
        duration_seconds=duration_seconds,
        risk_score=assessment.risk_score,
        risk_level=assessment.risk_level,
        issue_text=assessment.issue_text,
        captured_at=captured_at,
    )
    notification = None
    if assessment.notification_message and assessment.notification_severity:
        notification_id = create_posture_notification(
            session_id=session_id,
            sample_id=sample_id,
            message=assessment.notification_message,
            severity=assessment.notification_severity,
        )
        send_desktop_notification(
            title=f"Posture Risk {assessment.notification_severity}",
            message=assessment.notification_message,
            timeout=10,
        )
        notification = {
            "id": notification_id,
            "message": assessment.notification_message,
            "severity": assessment.notification_severity,
        }

    return jsonify(
        {
            "ok": True,
            "session_id": session_id,
            "sample_id": sample_id,
            "posture": assessment.posture_label,
            "issue": assessment.issue_text,
            "correction": assessment.correction_text,
            "risk_score": assessment.risk_score,
            "risk_level": assessment.risk_level,
            "risk_score_label": f"{assessment.risk_score}%",
            "duration_seconds": duration_seconds,
            "continuous_posture_seconds": continuous_seconds,
            "recommended_break_minutes": assessment.recommended_break_minutes,
            "recommended_posture_check_seconds": assessment.recommended_posture_check_seconds,
            "notification": notification,
        }
    )


@api_bp.post("/api/monitoring/stop")
@api_login_required("employee")
def stop_monitoring():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    active = get_active_session_for_user(int(user["id"]))
    if active is None:
        return jsonify({"ok": False, "error": "No active monitoring session."}), 400

    session_id = int(active["id"])
    close_monitoring_session(session_id)
    summary = summarize_session(session_id)
    notifications = list_notifications_for_session(session_id, limit=20)
    return jsonify(
        {
            "ok": True,
            "session_id": session_id,
            "summary": summary,
            "notifications": notifications,
        }
    )


@api_bp.get("/api/monitoring/summary")
@api_login_required("employee")
def monitoring_summary():
    user = _session_user()
    if user is None:
        return jsonify({"ok": False, "error": "User session is invalid."}), 401

    active = get_active_session_for_user(int(user["id"]))
    if active is None:
        return jsonify({"ok": False, "error": "No active monitoring session."}), 404

    session_id = int(active["id"])
    summary = summarize_session(session_id)
    session_info = get_monitoring_session(session_id)
    notifications = list_notifications_for_session(session_id, limit=10)
    return jsonify(
        {
            "ok": True,
            "session": session_info,
            "summary": summary,
            "notifications": notifications,
        }
    )
