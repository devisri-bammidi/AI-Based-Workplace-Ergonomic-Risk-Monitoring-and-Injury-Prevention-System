from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from posture_app.db import get_connection, now_timestamp
from posture_app.state import BASE_DIR

DEFAULT_DEPARTMENT_POSTURE_MINUTES: dict[str, int] = {
    "No Posture": 30,
    "Correct Sitting": 30,
    "Bent Neck": 20,
    "Slouched Sitting": 18,
    "Uneven Shoulders": 16,
    "Wrist Strain Posture": 15,
}


def seed_default_users() -> None:
    created_at = now_timestamp()
    defaults = [
        ("employee", generate_password_hash("demo123"), "employee", "General", created_at),
        ("admin", generate_password_hash("demo123"), "admin", "Management", created_at),
    ]
    with get_connection() as connection:
        for row in defaults:
            connection.execute(
                """
                INSERT OR IGNORE INTO users (username, password_hash, role, department, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                row,
            )


def get_user_by_username(username: str) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, username, password_hash, role, department, last_login_at, created_at
            FROM users
            WHERE username = ?
            """,
            (username,),
        ).fetchone()
    if row is None:
        return None
    return dict(row)


def verify_user_credentials(username: str, password: str, role: str) -> bool:
    user = get_user_by_username(username)
    if user is None:
        return False
    if user["role"] != role:
        return False
    return check_password_hash(user["password_hash"], password)


def create_user_account(
    *,
    username: str,
    password: str,
    role: str,
    department: str | None = None,
) -> tuple[bool, str]:
    uname = (username or "").strip()
    pwd = (password or "").strip()
    role_value = (role or "").strip().lower()
    if not uname:
        return False, "Username is required."
    if len(uname) < 3:
        return False, "Username must be at least 3 characters."
    if not pwd:
        return False, "Password is required."
    if len(pwd) < 4:
        return False, "Password must be at least 4 characters."
    if role_value not in {"employee", "admin"}:
        return False, "Invalid role."

    dept = (department or "").strip()
    if role_value == "employee":
        dept = dept or "General"
    else:
        dept = dept or "Management"

    with get_connection() as connection:
        existing = connection.execute(
            "SELECT id FROM users WHERE lower(username) = lower(?)",
            (uname,),
        ).fetchone()
        if existing is not None:
            return False, "Username already exists."
        connection.execute(
            """
            INSERT INTO users (username, password_hash, role, department, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (uname, generate_password_hash(pwd), role_value, dept, now_timestamp()),
        )
    return True, "Account created successfully."


def mark_user_login(username: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET last_login_at = ? WHERE username = ?",
            (now_timestamp(), username),
        )


def upsert_user_department(username: str, department: str | None) -> None:
    dept = (department or "").strip() or "General"
    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET department = ? WHERE username = ?",
            (dept, username),
        )


def create_upload(
    *,
    user_id: int,
    original_name: str,
    stored_name: str,
    size_bytes: int,
    mime_type: str | None,
) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO uploads (user_id, original_name, stored_name, size_bytes, mime_type, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, original_name, stored_name, size_bytes, mime_type, now_timestamp()),
        )
        return int(cursor.lastrowid)


def create_analysis_result(upload_id: int, result: dict[str, Any]) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO analysis_results (
                upload_id, posture, risk_level, risk_score, model_name, model_version,
                recommendations_json, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                upload_id,
                result["posture"],
                result["risk_level"],
                int(result["risk_score"]),
                result["model_name"],
                result["model_version"],
                json.dumps(result["recommendations"]),
                result["status"],
                now_timestamp(),
            ),
        )
        return int(cursor.lastrowid)


def build_records_view(limit: int = 100) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                analysis_results.id AS id,
                users.username AS employee_id,
                analysis_results.posture AS posture,
                analysis_results.risk_level AS risk_level,
                analysis_results.risk_score AS risk_score,
                uploads.stored_name AS file_name,
                uploads.uploaded_at AS uploaded_at
            FROM analysis_results
            INNER JOIN uploads ON uploads.id = analysis_results.upload_id
            INNER JOIN users ON users.id = uploads.user_id
            ORDER BY analysis_results.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    records: list[dict[str, Any]] = []
    for row in rows:
        record = dict(row)
        record["risk_score_label"] = f"{record['risk_score']}%"
        record["employee_id"] = str(record["employee_id"]).upper()
        records.append(record)
    return records


def seed_demo_records_if_empty(seed_rows: list[dict[str, Any]]) -> None:
    with get_connection() as connection:
        count_row = connection.execute(
            "SELECT COUNT(*) AS count_value FROM analysis_results"
        ).fetchone()
        if count_row is None or int(count_row["count_value"]) > 0:
            return

    employee = get_user_by_username("employee")
    if employee is None:
        return

    for row in seed_rows:
        upload_id = create_upload(
            user_id=int(employee["id"]),
            original_name=row["file_name"],
            stored_name=row["file_name"],
            size_bytes=1024,
            mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        create_analysis_result(
            upload_id,
            {
                "posture": row["posture"],
                "risk_level": row["risk_level"],
                "risk_score": row["risk_score"],
                "model_name": "RandomForestClassifier",
                "model_version": "v0-demo",
                "recommendations": ["Demo seed record."],
                "status": "Seeded demo data",
            },
        )


def create_monitoring_session(
    *,
    user_id: int,
    baseline_posture: str,
    baseline_metrics: dict[str, float],
) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO monitoring_sessions (
                user_id, baseline_posture, baseline_metrics_json, started_at, status
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                baseline_posture,
                json.dumps(baseline_metrics),
                now_timestamp(),
                "ACTIVE",
            ),
        )
        return int(cursor.lastrowid)


def get_active_session_for_user(user_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, user_id, baseline_posture, baseline_metrics_json, started_at, ended_at, status
            FROM monitoring_sessions
            WHERE user_id = ? AND status = 'ACTIVE'
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["baseline_metrics"] = json.loads(data.pop("baseline_metrics_json"))
    return data


def get_monitoring_session(session_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, user_id, baseline_posture, baseline_metrics_json, started_at, ended_at, status
            FROM monitoring_sessions
            WHERE id = ?
            """,
            (session_id,),
        ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["baseline_metrics"] = json.loads(data.pop("baseline_metrics_json"))
    return data


def close_monitoring_session(session_id: int) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            UPDATE monitoring_sessions
            SET status = 'COMPLETED', ended_at = ?
            WHERE id = ? AND status = 'ACTIVE'
            """,
            (now_timestamp(), session_id),
        )


def get_latest_sample_for_session(session_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, session_id, captured_at, posture_label, metrics_json, duration_seconds,
                   risk_score, risk_level, issue_text
            FROM posture_samples
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (session_id,),
        ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["metrics"] = json.loads(data.pop("metrics_json"))
    return data


def create_posture_sample(
    *,
    session_id: int,
    posture_label: str,
    metrics: dict[str, float],
    duration_seconds: int,
    risk_score: int,
    risk_level: str,
    issue_text: str,
    captured_at: str | None = None,
) -> int:
    timestamp = captured_at or now_timestamp()
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO posture_samples (
                session_id, captured_at, posture_label, metrics_json, duration_seconds,
                risk_score, risk_level, issue_text
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                timestamp,
                posture_label,
                json.dumps(metrics),
                int(duration_seconds),
                int(risk_score),
                risk_level,
                issue_text,
            ),
        )
        return int(cursor.lastrowid)


def create_posture_notification(
    *,
    session_id: int,
    sample_id: int,
    message: str,
    severity: str,
) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO posture_notifications (session_id, sample_id, message, severity, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, sample_id, message, severity, now_timestamp()),
        )
        return int(cursor.lastrowid)


def list_notifications_for_session(session_id: int, limit: int = 20) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, sample_id, message, severity, created_at
            FROM posture_notifications
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def summarize_session(session_id: int) -> dict[str, Any]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT posture_label, duration_seconds, risk_score, risk_level
            FROM posture_samples
            WHERE session_id = ?
            ORDER BY id ASC
            """,
            (session_id,),
        ).fetchall()

    posture_seconds: dict[str, int] = {}
    total_seconds = 0
    weighted_score_sum = 0.0
    risk_counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    for row in rows:
        label = str(row["posture_label"])
        seconds = int(row["duration_seconds"])
        score = int(row["risk_score"])
        risk_level = str(row["risk_level"])
        posture_seconds[label] = posture_seconds.get(label, 0) + seconds
        total_seconds += seconds
        weighted_score_sum += float(score) * max(seconds, 1)
        if risk_level in risk_counts:
            risk_counts[risk_level] += 1

    avg_risk = 0
    if total_seconds > 0:
        avg_risk = round(weighted_score_sum / total_seconds)
    elif rows:
        avg_risk = round(sum(int(row["risk_score"]) for row in rows) / len(rows))

    top_posture = "N/A"
    if posture_seconds:
        top_posture = max(posture_seconds, key=posture_seconds.get)

    return {
        "sample_count": len(rows),
        "total_seconds": total_seconds,
        "total_minutes": round(total_seconds / 60, 1),
        "posture_seconds": posture_seconds,
        "top_posture": top_posture,
        "average_risk_score": int(avg_risk),
        "average_risk_label": f"{int(avg_risk)}%",
        "risk_level_counts": risk_counts,
    }


def elapsed_seconds(previous_timestamp: str | None, current_timestamp: str | None) -> int:
    if not previous_timestamp or not current_timestamp:
        return 0
    try:
        prev = datetime.strptime(previous_timestamp, "%Y-%m-%d %H:%M:%S")
        curr = datetime.strptime(current_timestamp, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return 0
    delta = int((curr - prev).total_seconds())
    if delta < 0:
        return 0
    return delta


def continuous_duration_for_posture(session_id: int, posture_label: str, limit: int = 50) -> int:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT posture_label, duration_seconds
            FROM posture_samples
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()

    total = 0
    for row in rows:
        if str(row["posture_label"]) != posture_label:
            break
        total += int(row["duration_seconds"])
    return total


def count_recent_high_risk_samples_for_user(user_id: int, days: int = 14) -> int:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT COUNT(*) AS c
            FROM posture_samples ps
            INNER JOIN monitoring_sessions ms ON ms.id = ps.session_id
            WHERE ms.user_id = ?
              AND ps.risk_level = 'HIGH'
              AND datetime(ps.captured_at) >= datetime('now', ?)
            """,
            (user_id, f"-{int(days)} days"),
        ).fetchone()
    if row is None:
        return 0
    return int(row["c"])


def list_recent_issues_for_user(user_id: int, limit: int = 10) -> list[str]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT ps.issue_text
            FROM posture_samples ps
            INNER JOIN monitoring_sessions ms ON ms.id = ps.session_id
            WHERE ms.user_id = ?
            ORDER BY ps.id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [str(row["issue_text"]) for row in rows]


def upsert_user_posture_preferences(
    *,
    user_id: int,
    declared_work_type: str,
    verified_work_type: str,
    history_text: str,
    work_hours_per_day: float,
    break_interval_minutes: int,
    is_break_interval_overridden: bool = False,
    posture_check_interval_minutes: int,
) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_posture_preferences (
                user_id, declared_work_type, verified_work_type, history_text,
                work_hours_per_day, break_interval_minutes, is_break_interval_overridden,
                posture_check_interval_minutes, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                declared_work_type = excluded.declared_work_type,
                verified_work_type = excluded.verified_work_type,
                history_text = excluded.history_text,
                work_hours_per_day = excluded.work_hours_per_day,
                break_interval_minutes = excluded.break_interval_minutes,
                is_break_interval_overridden = excluded.is_break_interval_overridden,
                posture_check_interval_minutes = excluded.posture_check_interval_minutes,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                declared_work_type,
                verified_work_type,
                history_text,
                float(work_hours_per_day),
                int(break_interval_minutes),
                1 if is_break_interval_overridden else 0,
                int(posture_check_interval_minutes),
                now_timestamp(),
            ),
        )


def get_user_posture_preferences(user_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT user_id, declared_work_type, verified_work_type, history_text, work_hours_per_day,
                   break_interval_minutes, is_break_interval_overridden,
                   posture_check_interval_minutes, updated_at
            FROM user_posture_preferences
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["is_break_interval_overridden"] = bool(data.get("is_break_interval_overridden"))
    return data


def create_baseline_assessment(
    *,
    user_id: int,
    baseline_image_name: str,
    declared_work_type: str,
    verified_work_type: str,
    is_work_type_match: bool,
    history_text: str,
    posture_risk_score: int,
    posture_risk_level: str,
    posture_angles: dict[str, Any],
    reference_comparison: dict[str, Any],
    mistakes: list[str],
    guidance: list[str],
    intervals: dict[str, int],
) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO baseline_assessments (
                user_id, baseline_image_name, declared_work_type, verified_work_type,
                is_work_type_match, history_text, posture_risk_score, posture_risk_level,
                posture_angles_json, reference_comparison_json,
                mistakes_json, guidance_json, intervals_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                baseline_image_name,
                declared_work_type,
                verified_work_type,
                1 if is_work_type_match else 0,
                history_text,
                int(posture_risk_score),
                posture_risk_level,
                json.dumps(posture_angles),
                json.dumps(reference_comparison),
                json.dumps(mistakes),
                json.dumps(guidance),
                json.dumps(intervals),
                now_timestamp(),
            ),
        )
        return int(cursor.lastrowid)


def get_latest_baseline_assessment(user_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, user_id, baseline_image_name, declared_work_type, verified_work_type,
                   is_work_type_match, history_text, posture_risk_score, posture_risk_level,
                   posture_angles_json, reference_comparison_json,
                   mistakes_json, guidance_json, intervals_json, created_at
            FROM baseline_assessments
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["is_work_type_match"] = bool(data["is_work_type_match"])
    data["posture_angles"] = json.loads(data.pop("posture_angles_json"))
    data["reference_comparison"] = json.loads(data.pop("reference_comparison_json"))
    data["mistakes"] = json.loads(data.pop("mistakes_json"))
    data["guidance"] = json.loads(data.pop("guidance_json"))
    data["intervals"] = json.loads(data.pop("intervals_json"))
    return data


def create_posture_duration_log(
    *,
    user_id: int,
    posture_type: str,
    duration_minutes: int,
    note: str | None = None,
) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO posture_duration_logs (user_id, posture_type, duration_minutes, logged_at, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, posture_type, int(duration_minutes), now_timestamp(), note),
        )
        return int(cursor.lastrowid)


def summarize_posture_duration(user_id: int, days: int = 7) -> dict[str, Any]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT posture_type, duration_minutes
            FROM posture_duration_logs
            WHERE user_id = ?
              AND datetime(logged_at) >= datetime('now', ?)
            """,
            (user_id, f"-{int(days)} days"),
        ).fetchall()
    totals: dict[str, int] = {}
    total_minutes = 0
    for row in rows:
        posture = str(row["posture_type"])
        mins = int(row["duration_minutes"])
        totals[posture] = totals.get(posture, 0) + mins
        total_minutes += mins
    return {"total_minutes": total_minutes, "posture_minutes": totals}


def create_break_notification_log(user_id: int, due_at: str, message: str, status: str = "SENT") -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO break_notification_logs (user_id, due_at, sent_at, message, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, due_at, now_timestamp(), message, status),
        )
        return int(cursor.lastrowid)


def create_scheduled_notification_log(
    *,
    user_id: int,
    posture_type: str,
    duration_minutes: int,
    shift_hour: str,
    template_message: str,
    final_message: str,
    scheduled_for: str,
    status: str = "SENT",
    source: str = "AUTO",
) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO scheduled_notifications (
                user_id, posture_type, duration_minutes, shift_hour,
                template_message, final_message, scheduled_for, sent_at,
                status, source, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                posture_type,
                int(duration_minutes),
                shift_hour,
                template_message,
                final_message,
                scheduled_for,
                now_timestamp(),
                status,
                source,
                now_timestamp(),
            ),
        )
        return int(cursor.lastrowid)


def get_last_break_notification(user_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, user_id, due_at, sent_at, message, status
            FROM break_notification_logs
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    return dict(row)


def list_scheduled_notifications_for_user(user_id: int, limit: int = 30) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id, user_id, posture_type, duration_minutes, shift_hour, template_message,
                final_message, scheduled_for, sent_at, status, source, created_at
            FROM scheduled_notifications
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, int(limit)),
        ).fetchall()
    return [dict(row) for row in rows]


def get_last_scheduled_notification(user_id: int) -> dict[str, Any] | None:
    rows = list_scheduled_notifications_for_user(user_id, limit=1)
    if not rows:
        return None
    return rows[0]


def upsert_employee_shift_setting(
    *,
    user_id: int,
    shift_start_time: str,
    shift_end_time: str,
    timezone_label: str = "local",
    is_active: bool = True,
) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO employee_shift_settings (
                user_id, shift_start_time, shift_end_time, timezone_label, is_active, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                shift_start_time = excluded.shift_start_time,
                shift_end_time = excluded.shift_end_time,
                timezone_label = excluded.timezone_label,
                is_active = excluded.is_active,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                shift_start_time,
                shift_end_time,
                timezone_label,
                1 if is_active else 0,
                now_timestamp(),
            ),
        )


def get_employee_shift_setting(user_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT user_id, shift_start_time, shift_end_time, timezone_label, is_active, updated_at
            FROM employee_shift_settings
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["is_active"] = bool(data.get("is_active"))
    return data


def get_latest_posture_duration_log(user_id: int) -> dict[str, Any] | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, user_id, posture_type, duration_minutes, logged_at, note
            FROM posture_duration_logs
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    return dict(row)


def list_recent_posture_duration_logs(user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, user_id, posture_type, duration_minutes, logged_at, note
            FROM posture_duration_logs
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, int(limit)),
        ).fetchall()
    return [dict(row) for row in rows]


def list_dataset_work_types() -> list[str]:
    names: set[str] = set()
    dataset_dir = BASE_DIR / "dataset"
    if dataset_dir.exists():
        folders = [p.name for p in dataset_dir.iterdir() if p.is_dir() and p.name.lower() != "references"]
        names.update(folders)
    with get_connection() as connection:
        rows = connection.execute("SELECT work_type FROM work_type_profiles ORDER BY work_type ASC").fetchall()
    names.update(str(row["work_type"]) for row in rows if row["work_type"])
    return sorted(names)


def list_all_departments() -> list[str]:
    names: set[str] = set()
    with get_connection() as connection:
        user_rows = connection.execute(
            "SELECT DISTINCT department FROM users WHERE department IS NOT NULL AND trim(department) <> ''"
        ).fetchall()
        profile_rows = connection.execute(
            "SELECT DISTINCT department FROM work_type_profiles WHERE department IS NOT NULL AND trim(department) <> ''"
        ).fetchall()
        minute_rows = connection.execute(
            "SELECT DISTINCT department FROM department_posture_minutes WHERE department IS NOT NULL AND trim(department) <> ''"
        ).fetchall()
    names.update(str(row["department"]).strip() for row in user_rows if row["department"])
    names.update(str(row["department"]).strip() for row in profile_rows if row["department"])
    names.update(str(row["department"]).strip() for row in minute_rows if row["department"])
    return sorted(name for name in names if name)


def upsert_department_posture_minutes(
    *,
    department: str,
    posture: str,
    minutes: int,
    allow_insert: bool = True,
) -> dict[str, Any]:
    dept = (department or "").strip()
    if dept.lower() == "general":
        dept = "General"
    pos = (posture or "").strip()
    mins = max(1, int(minutes))
    if not dept:
        raise ValueError("department is required.")
    if not pos:
        raise ValueError("posture is required.")

    with get_connection() as connection:
        existing = connection.execute(
            """
            SELECT id, department, posture, minutes, updated_at
            FROM department_posture_minutes
            WHERE lower(department) = lower(?) AND lower(posture) = lower(?)
            """,
            (dept, pos),
        ).fetchone()
        if existing is None:
            if not allow_insert:
                return {"updated": False, "inserted": False, "department": dept, "posture": pos}
            connection.execute(
                """
                INSERT INTO department_posture_minutes (department, posture, minutes, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (dept, pos, mins, now_timestamp()),
            )
            return {"updated": False, "inserted": True, "department": dept, "posture": pos, "minutes": mins}

        connection.execute(
            """
            UPDATE department_posture_minutes
            SET minutes = ?, updated_at = ?
            WHERE id = ?
            """,
            (mins, now_timestamp(), int(existing["id"])),
        )
        return {"updated": True, "inserted": False, "department": dept, "posture": pos, "minutes": mins}


def list_department_posture_minutes(department: str | None = None) -> list[dict[str, Any]]:
    with get_connection() as connection:
        if department:
            dept_value = str(department).strip()
            if dept_value:
                existing_count_row = connection.execute(
                    """
                    SELECT COUNT(*) AS c
                    FROM department_posture_minutes
                    WHERE lower(department) = lower(?)
                    """,
                    (dept_value,),
                ).fetchone()
                existing_count = int(existing_count_row["c"]) if existing_count_row else 0
                if existing_count == 0:
                    posture_rows = connection.execute(
                        """
                        SELECT DISTINCT posture
                        FROM department_posture_minutes
                        WHERE posture IS NOT NULL AND trim(posture) <> ''
                        ORDER BY posture ASC
                        """
                    ).fetchall()
                    posture_names = [str(row["posture"]).strip() for row in posture_rows if row["posture"]]
                    if not posture_names:
                        posture_names = list(DEFAULT_DEPARTMENT_POSTURE_MINUTES.keys())
                    canonical_dept = "General" if dept_value.lower() == "general" else dept_value
                    for idx, posture_name in enumerate(posture_names):
                        minutes_val = DEFAULT_DEPARTMENT_POSTURE_MINUTES.get(posture_name, 15 + (idx % 6) * 3)
                        connection.execute(
                            """
                            INSERT OR IGNORE INTO department_posture_minutes (
                                department, posture, minutes, updated_at
                            )
                            VALUES (?, ?, ?, ?)
                            """,
                            (canonical_dept, posture_name, int(minutes_val), now_timestamp()),
                        )
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO department_posture_minutes (department, posture, minutes, updated_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (canonical_dept, "No Posture", int(DEFAULT_DEPARTMENT_POSTURE_MINUTES["No Posture"]), now_timestamp()),
                    )
            rows = connection.execute(
                """
                SELECT id, department, posture, minutes, updated_at
                FROM department_posture_minutes
                WHERE lower(department) = lower(?)
                ORDER BY posture ASC
                """,
                (department,),
            ).fetchall()
        else:
            department_rows = connection.execute(
                """
                SELECT DISTINCT department
                FROM department_posture_minutes
                WHERE department IS NOT NULL AND trim(department) <> ''
                """
            ).fetchall()
            for row in department_rows:
                dept_name = str(row["department"] or "").strip()
                if not dept_name:
                    continue
                connection.execute(
                    """
                    INSERT OR IGNORE INTO department_posture_minutes (department, posture, minutes, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (dept_name, "No Posture", int(DEFAULT_DEPARTMENT_POSTURE_MINUTES["No Posture"]), now_timestamp()),
                )
            rows = connection.execute(
                """
                SELECT id, department, posture, minutes, updated_at
                FROM department_posture_minutes
                ORDER BY department ASC, posture ASC
                """
            ).fetchall()
    return [dict(row) for row in rows]


def list_department_posture_departments() -> list[str]:
    # Keep analytics/filter departments aligned with real employee departments too.
    return list_all_departments()


def list_department_posture_types() -> list[str]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT posture
            FROM department_posture_minutes
            ORDER BY posture ASC
            """
        ).fetchall()
    values = [str(row["posture"]) for row in rows if row["posture"]]
    if "No Posture" not in values:
        values.append("No Posture")
    return sorted(set(values), key=lambda x: x.lower())


def get_department_posture_minutes(department: str, posture: str) -> int | None:
    dept = (department or "").strip()
    pos = (posture or "").strip()
    if not dept or not pos:
        return None
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT minutes
            FROM department_posture_minutes
            WHERE lower(department) = lower(?) AND lower(posture) = lower(?)
            LIMIT 1
            """,
            (dept, pos),
        ).fetchone()
    if row is None:
        return None
    try:
        value = int(row["minutes"])
    except (TypeError, ValueError):
        return None
    return max(1, value)


def seed_department_posture_minutes_if_empty(min_rows: int = 50) -> None:
    with get_connection() as connection:
        row = connection.execute(
            "SELECT COUNT(*) AS c FROM department_posture_minutes"
        ).fetchone()
        current = int(row["c"]) if row else 0
        if current >= int(min_rows):
            return

        departments = [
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
        postures = [
            "No Posture",
            "Correct Sitting",
            "Bent Neck",
            "Slouched Sitting",
            "Uneven Shoulders",
            "Wrist Strain Posture",
        ]

        for d_idx, department in enumerate(departments):
            for p_idx, posture in enumerate(postures):
                minutes = 15 + ((d_idx + 1) * (p_idx + 2) * 3) % 75
                connection.execute(
                    """
                    INSERT OR IGNORE INTO department_posture_minutes (
                        department, posture, minutes, updated_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (department, posture, minutes, now_timestamp()),
                )


def build_department_posture_analytics(
    *,
    department: str | None = None,
    posture: str | None = None,
) -> dict[str, Any]:
    dept = (department or "").strip()
    pos = (posture or "").strip()
    with get_connection() as connection:
        where_parts = ["u.role = 'employee'"]
        params: list[Any] = []
        if dept:
            where_parts.append("lower(u.department) = lower(?)")
            params.append(dept)
        where_sql = "WHERE " + " AND ".join(where_parts)

        rows = connection.execute(
            f"""
            SELECT
                u.id AS user_id,
                u.username,
                u.department,
                upp.break_interval_minutes,
                ba.posture_risk_level,
                (
                    SELECT pdl.posture_type
                    FROM posture_duration_logs pdl
                    WHERE pdl.user_id = u.id
                    ORDER BY pdl.id DESC
                    LIMIT 1
                ) AS latest_posture
            FROM users u
            LEFT JOIN user_posture_preferences upp ON upp.user_id = u.id
            LEFT JOIN baseline_assessments ba ON ba.id = (
                SELECT b2.id
                FROM baseline_assessments b2
                WHERE b2.user_id = u.id
                ORDER BY b2.id DESC
                LIMIT 1
            )
            {where_sql}
            ORDER BY u.department ASC, u.username ASC
            """,
            tuple(params),
        ).fetchall()

    all_employee_rows = [dict(row) for row in rows]
    detail_rows: list[dict[str, Any]] = []
    if pos:
        for row in all_employee_rows:
            latest_posture = str(row.get("latest_posture") or "No Posture").strip() or "No Posture"
            if latest_posture.lower() == pos.lower():
                detail_rows.append(row)
    else:
        detail_rows = list(all_employee_rows)

    total_employees = len(detail_rows)
    by_department_totals: dict[str, int] = {}
    by_posture_totals: dict[str, int] = {}
    for row in detail_rows:
        dname = str(row.get("department") or "Unknown")
        pname = str(row.get("latest_posture") or "No Posture").strip() or "No Posture"
        by_department_totals[dname] = by_department_totals.get(dname, 0) + 1
        by_posture_totals[pname] = by_posture_totals.get(pname, 0) + 1

    by_department = [
        {"label": name, "value": count}
        for name, count in sorted(by_department_totals.items(), key=lambda x: (-x[1], x[0].lower()))
    ]
    by_posture = [
        {"label": name, "value": count}
        for name, count in sorted(by_posture_totals.items(), key=lambda x: (-x[1], x[0].lower()))
    ]
    risk_map = {
        "correct sitting": "LOW",
        "bent neck": "HIGH",
        "slouched sitting": "HIGH",
        "uneven shoulders": "MEDIUM",
        "wrist strain posture": "MEDIUM",
    }
    risk_minutes = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    for row in detail_rows:
        posture_name = str(row.get("latest_posture") or "").strip().lower()
        level = str(row.get("posture_risk_level") or "").strip().upper()
        if level not in {"LOW", "MEDIUM", "HIGH"}:
            level = risk_map.get(posture_name, "MEDIUM")
        risk_minutes[level] += 1
    by_risk = [{"label": k, "value": v} for k, v in risk_minutes.items() if v > 0]

    interval_totals: dict[str, int] = {}
    for row in detail_rows:
        dname = str(row.get("department") or "Unknown")
        interval_totals[dname] = interval_totals.get(dname, 0) + int(row.get("break_interval_minutes") or 30)
    interval_by_department = [
        {"label": name, "value": minutes}
        for name, minutes in sorted(interval_totals.items(), key=lambda x: (-x[1], x[0].lower()))
    ]

    return {
        "filters": {"department": dept or None, "posture": pos or None},
        "total_employees": total_employees,
        "branch_count": len(by_department),
        "details": detail_rows,
        "by_department": by_department,
        "by_posture": by_posture,
        "by_risk": by_risk,
        "interval_by_department": interval_by_department,
    }


def _table_count(connection, table_name: str) -> int:
    row = connection.execute(f"SELECT COUNT(*) AS c FROM {table_name}").fetchone()
    return int(row["c"]) if row else 0


def _ts_shift(days_back: int = 0, hours_back: int = 0, minutes_back: int = 0) -> str:
    ts = datetime.now() - timedelta(days=days_back, hours=hours_back, minutes=minutes_back)
    return ts.strftime("%Y-%m-%d %H:%M:%S")


def seed_bulk_demo_data_if_needed(target_rows: int = 50) -> None:
    target = max(1, int(target_rows))
    departments = [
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
    realtime_work_types = [
        "Desk Coding",
        "Data Entry",
        "Customer Support Desk",
        "Call Center Operations",
        "Financial Analysis Desk",
        "UI UX Design Workstation",
        "Video Editing Desk",
        "Medical Transcription Desk",
        "Quality Assurance Desk",
        "Content Writing Desk",
        "Reception Front Desk",
        "Laboratory Microscope Work",
        "Standing Assembly Line",
        "Packaging Line Standing",
        "Warehouse Picking",
        "Retail Cash Counter",
        "CNC Machine Operation",
        "Drill Press Operation",
        "Soldering Workbench",
        "Pharmacy Counter Standing",
        "Bending Material Sorting",
        "Ground Cable Routing",
        "Bending Inspection Task",
        "Housekeeping Floor Cleaning",
        "Gardening Planting Task",
        "Manual Loading Dock",
        "Stock Refill Lower Shelf",
        "Laundry Folding Station",
        "Pipe Fitting Bending",
        "Automotive Underbody Work",
        "Squat Box Picking",
        "Tile Installation Squat",
        "Welding Low Joint Squat",
        "Inventory Lower Rack Scan",
        "Plumbing Floor Joint Repair",
        "Fruit Harvest Squat",
        "Ground Wiring Installation",
        "Mechanic Wheel Nut Work",
        "Low Shelf Restocking Squat",
        "Childcare Floor Activity",
        "Kneeling Electrical Panel Work",
        "Floor Polishing Kneeling",
        "Prayer Hall Maintenance",
        "Pipe Leak Fix Kneeling",
        "Garden Bed Weeding Kneeling",
        "HVAC Duct Overhead Reach",
        "Painter Ceiling Reach",
        "Store Upper Shelf Reach",
        "Hospital Bedside Reach",
        "Window Cleaning Overhead Reach",
    ]
    postures = [
        "Correct Sitting",
        "Bent Neck",
        "Slouched Sitting",
        "Uneven Shoulders",
        "Wrist Strain Posture",
    ]
    risk_by_posture = {
        "Correct Sitting": ("LOW", 26),
        "Bent Neck": ("MEDIUM", 58),
        "Slouched Sitting": ("HIGH", 82),
        "Uneven Shoulders": ("MEDIUM", 53),
        "Wrist Strain Posture": ("MEDIUM", 57),
    }

    def _category_for_work_type(name: str) -> str:
        t = name.lower()
        if "stand" in t or "counter" in t:
            return "Standing"
        if "bend" in t:
            return "Bending"
        if "squat" in t:
            return "Squat"
        if "kneeling" in t or "kneel" in t:
            return "Kneeling"
        if "reach" in t or "overhead" in t or "upper shelf" in t:
            return "Reaching"
        return "Sitting"

    with get_connection() as connection:
        existing_employees = connection.execute(
            "SELECT id, username FROM users WHERE role = 'employee' ORDER BY id ASC"
        ).fetchall()

        # Ensure at least 50 employee users exist and are visible in admin.
        if len(existing_employees) < target:
            for i in range(1, target + 1):
                username = f"employee_{i:03d}"
                department = departments[(i - 1) % len(departments)]
                connection.execute(
                    """
                    INSERT OR IGNORE INTO users (
                        username, password_hash, role, department, last_login_at, created_at
                    )
                    VALUES (?, ?, 'employee', ?, ?, ?)
                    """,
                    (
                        username,
                        generate_password_hash("demo123"),
                        department,
                        _ts_shift(days_back=i % 12, hours_back=i % 23),
                        _ts_shift(days_back=min(i, 30)),
                    ),
                )

        employees = connection.execute(
            "SELECT id, username, department FROM users WHERE role = 'employee' ORDER BY id ASC LIMIT ?",
            (target,),
        ).fetchall()
        employee_ids = [int(row["id"]) for row in employees]
        if not employee_ids:
            return

        # employee_shift_settings (unique per user)
        for idx, user_id in enumerate(employee_ids):
            start_hour = (idx * 2) % 24
            end_hour = (start_hour + 8) % 24
            connection.execute(
                """
                INSERT OR IGNORE INTO employee_shift_settings (
                    user_id, shift_start_time, shift_end_time, timezone_label, is_active, updated_at
                )
                VALUES (?, ?, ?, 'local', 1, ?)
                """,
                (
                    user_id,
                    f"{start_hour:02d}:00",
                    f"{end_hour:02d}:00",
                    _ts_shift(hours_back=idx % 24),
                ),
            )

        # user_posture_preferences (unique per user)
        for idx, user_id in enumerate(employee_ids):
            work_type = realtime_work_types[idx % len(realtime_work_types)]
            break_interval = 20 + (idx % 4) * 5
            posture_interval = 15 + (idx % 3) * 5
            connection.execute(
                """
                INSERT OR IGNORE INTO user_posture_preferences (
                    user_id, declared_work_type, verified_work_type, history_text,
                    break_interval_minutes, posture_check_interval_minutes, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    work_type,
                    work_type,
                    "seeded history: neck and back strain risk",
                    break_interval,
                    posture_interval,
                    _ts_shift(days_back=idx % 7),
                ),
            )

        # Insert realistic work type profiles (50 curated work types).
        for idx, work_type in enumerate(realtime_work_types, start=1):
            category = _category_for_work_type(work_type)
            dept = departments[(idx - 1) % len(departments)]
            connection.execute(
                """
                INSERT OR IGNORE INTO work_type_profiles (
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
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 6, 6, 4, 10, 4, 8, 10, 30, 65, 92, 30, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    work_type,
                    dept,
                    category,
                    8 + (idx % 8),
                    6 + (idx % 7),
                    2 + (idx % 5),
                    12 + (idx % 9),
                    2 + (idx % 5),
                    6 + (idx % 12),
                    8 + (idx % 10),
                    18 + (idx % 9),
                    16 + (idx % 8),
                    7 + (idx % 6),
                    24 + (idx % 11),
                    6 + (idx % 6),
                    15 + (idx % 12),
                    14 + (idx % 10),
                    _ts_shift(days_back=idx % 20),
                ),
            )

        # work_type_image_samples
        image_sample_count = _table_count(connection, "work_type_image_samples")
        if image_sample_count < target:
            for i in range(image_sample_count + 1, target + 1):
                work_type = realtime_work_types[(i - 1) % len(realtime_work_types)]
                posture_label = "correct" if i % 2 == 0 else "incorrect"
                connection.execute(
                    """
                    INSERT INTO work_type_image_samples (
                        work_type, posture_label, image_name, image_path,
                        neck_angle, back_angle, shoulder_tilt, wrist_extension,
                        hip_tilt, knee_flexion, ankle_deviation,
                        extraction_status, error_text, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OK', NULL, ?)
                    """,
                    (
                        work_type,
                        posture_label,
                        f"seed_image_{i:03d}.jpg",
                        str(BASE_DIR / "dataset" / "seed" / f"seed_image_{i:03d}.jpg"),
                        9.0 + (i % 12),
                        7.0 + (i % 11),
                        2.0 + (i % 6),
                        12.0 + (i % 14),
                        2.0 + (i % 5),
                        6.0 + (i % 12),
                        8.0 + (i % 10),
                        _ts_shift(days_back=i % 10),
                    ),
                )

        # uploads
        upload_count = _table_count(connection, "uploads")
        if upload_count < target:
            for i in range(upload_count + 1, target + 1):
                user_id = employee_ids[(i - 1) % len(employee_ids)]
                connection.execute(
                    """
                    INSERT INTO uploads (
                        user_id, original_name, stored_name, size_bytes, mime_type, uploaded_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        f"seed_upload_{i:03d}.xlsx",
                        f"seed_upload_{i:03d}_{user_id}.xlsx",
                        1024 + i * 10,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        _ts_shift(days_back=i % 14, minutes_back=i % 59),
                    ),
                )

        # analysis_results linked to uploads
        missing_results = connection.execute(
            """
            SELECT u.id AS upload_id
            FROM uploads u
            LEFT JOIN analysis_results ar ON ar.upload_id = u.id
            WHERE ar.id IS NULL
            ORDER BY u.id ASC
            LIMIT ?
            """,
            (target,),
        ).fetchall()
        for idx, row in enumerate(missing_results):
            posture = postures[idx % len(postures)]
            risk_level, risk_score = risk_by_posture[posture]
            connection.execute(
                """
                INSERT INTO analysis_results (
                    upload_id, posture, risk_level, risk_score, model_name, model_version,
                    recommendations_json, status, created_at
                )
                VALUES (?, ?, ?, ?, 'RandomForestClassifier', 'seed-v1', ?, 'Seeded', ?)
                """,
                (
                    int(row["upload_id"]),
                    posture,
                    risk_level,
                    risk_score + (idx % 7),
                    json.dumps(["Seeded ergonomic recommendation"]),
                    _ts_shift(days_back=idx % 14),
                ),
            )

        # monitoring_sessions
        session_count = _table_count(connection, "monitoring_sessions")
        if session_count < target:
            for i in range(session_count + 1, target + 1):
                user_id = employee_ids[(i - 1) % len(employee_ids)]
                posture = postures[i % len(postures)]
                status = "COMPLETED" if i % 3 else "ACTIVE"
                ended = _ts_shift(days_back=i % 5, hours_back=i % 6) if status == "COMPLETED" else None
                connection.execute(
                    """
                    INSERT INTO monitoring_sessions (
                        user_id, baseline_posture, baseline_metrics_json, started_at, ended_at, status
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        posture,
                        json.dumps(
                            {
                                "neck_angle": 10 + (i % 8),
                                "back_angle": 9 + (i % 7),
                                "shoulder_tilt": 3 + (i % 4),
                                "wrist_extension": 15 + (i % 10),
                            }
                        ),
                        _ts_shift(days_back=i % 12, hours_back=i % 18),
                        ended,
                        status,
                    ),
                )

        session_rows = connection.execute(
            "SELECT id, user_id FROM monitoring_sessions ORDER BY id ASC"
        ).fetchall()
        session_ids = [int(r["id"]) for r in session_rows]

        # posture_samples
        sample_count = _table_count(connection, "posture_samples")
        if sample_count < target and session_ids:
            for i in range(sample_count + 1, target + 1):
                posture = postures[i % len(postures)]
                risk_level, base_score = risk_by_posture[posture]
                connection.execute(
                    """
                    INSERT INTO posture_samples (
                        session_id, captured_at, posture_label, metrics_json, duration_seconds,
                        risk_score, risk_level, issue_text
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_ids[(i - 1) % len(session_ids)],
                        _ts_shift(days_back=i % 8, minutes_back=i % 55),
                        posture,
                        json.dumps(
                            {
                                "neck_angle": 11 + (i % 10),
                                "back_angle": 9 + (i % 9),
                                "shoulder_tilt": 2 + (i % 6),
                                "wrist_extension": 14 + (i % 12),
                            }
                        ),
                        30 + (i % 5) * 15,
                        base_score + (i % 9),
                        risk_level,
                        f"Seed issue note for {posture}",
                    ),
                )

        # posture_notifications
        notification_count = _table_count(connection, "posture_notifications")
        if notification_count < target:
            missing = connection.execute(
                """
                SELECT ps.id AS sample_id, ps.session_id
                FROM posture_samples ps
                LEFT JOIN posture_notifications pn ON pn.sample_id = ps.id
                WHERE pn.id IS NULL
                ORDER BY ps.id ASC
                LIMIT ?
                """,
                (target,),
            ).fetchall()
            for idx, row in enumerate(missing):
                severity = "CRITICAL" if idx % 4 == 0 else "WARNING" if idx % 3 == 0 else "INFO"
                connection.execute(
                    """
                    INSERT INTO posture_notifications (session_id, sample_id, message, severity, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        int(row["session_id"]),
                        int(row["sample_id"]),
                        "Seed notification: posture attention required.",
                        severity,
                        _ts_shift(minutes_back=idx % 60),
                    ),
                )

        # baseline_assessments
        baseline_count = _table_count(connection, "baseline_assessments")
        if baseline_count < target:
            for i in range(baseline_count + 1, target + 1):
                user_id = employee_ids[(i - 1) % len(employee_ids)]
                posture = postures[i % len(postures)]
                risk_level, risk_score = risk_by_posture[posture]
                connection.execute(
                    """
                    INSERT INTO baseline_assessments (
                        user_id, baseline_image_name, declared_work_type, verified_work_type,
                        is_work_type_match, history_text, posture_risk_score, posture_risk_level,
                        mistakes_json, guidance_json, intervals_json, created_at
                    )
                    VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        f"seed_baseline_{i:03d}.jpg",
                        f"WorkType_{(i % 10) + 1:02d}",
                        f"WorkType_{(i % 10) + 1:02d}",
                        "Seed history text",
                        risk_score + (i % 6),
                        risk_level,
                        json.dumps(["Seed mistake"]),
                        json.dumps(["Seed guidance"]),
                        json.dumps(
                            {
                                "break_interval_minutes": 30,
                                "posture_check_interval_minutes": 20,
                                "micro_stretch_seconds": 60,
                            }
                        ),
                        _ts_shift(days_back=i % 15),
                    ),
                )

        # posture_duration_logs
        duration_count = _table_count(connection, "posture_duration_logs")
        if duration_count < target:
            for i in range(duration_count + 1, target + 1):
                user_id = employee_ids[(i - 1) % len(employee_ids)]
                posture = postures[i % len(postures)]
                connection.execute(
                    """
                    INSERT INTO posture_duration_logs (user_id, posture_type, duration_minutes, logged_at, note)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        posture,
                        15 + (i % 7) * 5,
                        _ts_shift(days_back=i % 7, hours_back=i % 10),
                        "Seed posture duration entry",
                    ),
                )

        # break_notification_logs
        break_count = _table_count(connection, "break_notification_logs")
        if break_count < target:
            for i in range(break_count + 1, target + 1):
                user_id = employee_ids[(i - 1) % len(employee_ids)]
                sent_at = _ts_shift(days_back=i % 3, hours_back=i % 9)
                connection.execute(
                    """
                    INSERT INTO break_notification_logs (user_id, due_at, sent_at, message, status)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        sent_at,
                        sent_at,
                        "Seed break reminder message.",
                        "SENT",
                    ),
                )

        # scheduled_notifications
        scheduled_count = _table_count(connection, "scheduled_notifications")
        if scheduled_count < target:
            for i in range(scheduled_count + 1, target + 1):
                user_id = employee_ids[(i - 1) % len(employee_ids)]
                posture = postures[i % len(postures)]
                sent_at = _ts_shift(days_back=i % 2, minutes_back=i % 120)
                connection.execute(
                    """
                    INSERT INTO scheduled_notifications (
                        user_id, posture_type, duration_minutes, shift_hour, template_message,
                        final_message, scheduled_for, sent_at, status, source, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'SENT', 'SEED', ?)
                    """,
                    (
                        user_id,
                        posture,
                        20 + (i % 5) * 5,
                        f"{(i % 24):02d}",
                        "Seed hourly message template",
                        "Seed final reminder message",
                        sent_at,
                        sent_at,
                        sent_at,
                    ),
                )

        # department_posture_minutes (already unique grid)
        seed_department_posture_minutes_if_empty(min_rows=target)


def seed_posture_guidance_rules_if_empty(min_rows: int = 50) -> None:
    with get_connection() as connection:
        row = connection.execute("SELECT COUNT(*) AS c FROM posture_guidance_rules").fetchone()
        existing = int(row["c"]) if row else 0

        defaults: list[tuple[str | None, str | None, str | None, str, str, int]] = [
            (
                "Correct Sitting",
                "LOW",
                None,
                "Maintain neutral spine, keep ears over shoulders, and continue micro-breaks.",
                "Do not hold static posture for long continuous blocks.",
                20,
            ),
            (
                "Bent Neck",
                "MEDIUM",
                "neck",
                "Raise monitor to eye level and keep chin slightly tucked.",
                "Do not lean neck forward while focusing on screen.",
                10,
            ),
            (
                "Bent Neck",
                "HIGH",
                "neck",
                "Take immediate neck reset break and use back support before resuming.",
                "Do not continue work with forward-head posture beyond interval.",
                5,
            ),
            (
                "Slouched Sitting",
                "MEDIUM",
                "back",
                "Sit deep in chair, engage lumbar support, and place feet flat.",
                "Do not sit at chair edge with rounded lower back.",
                10,
            ),
            (
                "Slouched Sitting",
                "HIGH",
                "back",
                "Stand, stretch thoracic and hip flexors, then reset ergonomic setup.",
                "Do not continue prolonged slouching under high risk.",
                5,
            ),
            (
                "Wrist Strain Posture",
                "MEDIUM",
                "wrist",
                "Keep wrists neutral and reduce keyboard/mouse height.",
                "Do not type with extended wrists or unsupported forearms.",
                8,
            ),
            (
                "Wrist Strain Posture",
                "HIGH",
                "wrist",
                "Pause typing, perform wrist mobility, and resume with neutral wrist angle.",
                "Do not ignore wrist pain signals during repetitive input.",
                4,
            ),
            (
                "Uneven Shoulders",
                "MEDIUM",
                "shoulder",
                "Center keyboard and mouse to avoid asymmetric shoulder loading.",
                "Do not keep one shoulder elevated while using mouse.",
                10,
            ),
            (
                "Uneven Shoulders",
                "HIGH",
                "shoulder",
                "Reset desk alignment and alternate arm tasks for load balancing.",
                "Do not continue unilateral posture under high discomfort.",
                6,
            ),
            (
                None,
                "HIGH",
                None,
                "Take immediate break, hydrate, and re-check your workstation setup.",
                "Do not postpone correction when high ergonomic risk is detected.",
                30,
            ),
            (
                None,
                "MEDIUM",
                None,
                "Schedule frequent micro-breaks and posture resets during shift.",
                "Do not stay in one posture beyond your planned interval.",
                40,
            ),
            (
                None,
                None,
                "pain",
                "Log pain area and reduce load on affected joints until posture normalizes.",
                "Do not ignore persistent pain; adjust workflow and workstation.",
                15,
            ),
        ]

        if existing == 0:
            for posture_type, risk_level, pain_keyword, do_text, dont_text, priority in defaults:
                connection.execute(
                    """
                    INSERT INTO posture_guidance_rules (
                        posture_type, risk_level, pain_keyword, do_text, dont_text, priority, is_active, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (posture_type, risk_level, pain_keyword, do_text, dont_text, int(priority), now_timestamp()),
                )
            row = connection.execute("SELECT COUNT(*) AS c FROM posture_guidance_rules").fetchone()
            existing = int(row["c"]) if row else 0

        target = max(1, int(min_rows))
        posture_pool = [
            "Correct Sitting",
            "Bent Neck",
            "Slouched Sitting",
            "Wrist Strain Posture",
            "Uneven Shoulders",
            "Forward Head",
            "Rounded Back",
        ]
        risk_pool = ["LOW", "MEDIUM", "HIGH"]
        pain_pool: list[str | None] = [None, "neck", "back", "wrist", "shoulder", "pain", "spine"]
        idx = 0
        while existing < target:
            posture_type = posture_pool[idx % len(posture_pool)]
            risk_level = risk_pool[(idx // len(posture_pool)) % len(risk_pool)]
            pain_keyword = pain_pool[(idx // (len(posture_pool) * len(risk_pool))) % len(pain_pool)]
            do_text = (
                f"{posture_type}: keep ergonomic alignment, follow reset routine, and take a micro-break at "
                f"{15 + (idx % 4) * 5} minute intervals."
            )
            dont_text = (
                f"{posture_type}: avoid prolonged static loading and stop work early if {pain_keyword or 'discomfort'} "
                f"increases with {risk_level.lower()} risk."
            )
            priority = 50 + (idx % 45)
            connection.execute(
                """
                INSERT INTO posture_guidance_rules (
                    posture_type, risk_level, pain_keyword, do_text, dont_text, priority, is_active, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (posture_type, risk_level, pain_keyword, do_text, dont_text, int(priority), now_timestamp()),
            )
            existing += 1
            idx += 1


def list_guidance_posture_types() -> list[str]:
    common = [
        "Correct Sitting",
        "Bent Neck",
        "Slouched Sitting",
        "Wrist Strain Posture",
        "Uneven Shoulders",
    ]
    values = {x for x in common}
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT posture_type AS v
            FROM posture_guidance_rules
            WHERE posture_type IS NOT NULL AND trim(posture_type) <> ''
            ORDER BY posture_type ASC
            """
        ).fetchall()
    for row in rows:
        val = str(row["v"] or "").strip()
        if val:
            values.add(val)
    return sorted(values)


def list_guidance_pain_keywords() -> list[str]:
    common = ["neck", "back", "wrist", "shoulder", "pain", "spine", "carpal"]
    values = {x for x in common}
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT pain_keyword AS v
            FROM posture_guidance_rules
            WHERE pain_keyword IS NOT NULL AND trim(pain_keyword) <> ''
            ORDER BY pain_keyword ASC
            """
        ).fetchall()
    for row in rows:
        val = str(row["v"] or "").strip().lower()
        if val:
            values.add(val)
    return sorted(values)


def list_posture_guidance_rules(
    posture_type: str | None = None,
    risk_level: str | None = None,
    pain_keyword: str | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    where_parts: list[str] = []
    params: list[Any] = []
    posture = (posture_type or "").strip()
    risk = (risk_level or "").strip().upper()
    pain = (pain_keyword or "").strip().lower()

    if posture:
        where_parts.append("lower(posture_type) = lower(?)")
        params.append(posture)
    if risk:
        where_parts.append("risk_level = ?")
        params.append(risk)
    if pain:
        where_parts.append("lower(COALESCE(pain_keyword, '')) = lower(?)")
        params.append(pain)

    where_sql = ""
    if where_parts:
        where_sql = "WHERE " + " AND ".join(where_parts)

    with get_connection() as connection:
        rows = connection.execute(
            f"""
            SELECT
                id,
                posture_type,
                risk_level,
                pain_keyword,
                do_text,
                dont_text,
                priority,
                is_active,
                created_at
            FROM posture_guidance_rules
            {where_sql}
            ORDER BY priority ASC, id DESC
            LIMIT ?
            """,
            tuple(params + [max(1, int(limit))]),
        ).fetchall()
    return [dict(row) for row in rows]


def create_posture_guidance_rule(
    *,
    posture_type: str | None,
    risk_level: str | None,
    pain_keyword: str | None,
    do_text: str,
    dont_text: str,
    priority: int = 100,
    is_active: bool = True,
) -> int:
    posture = (posture_type or "").strip() or None
    risk = (risk_level or "").strip().upper() or None
    pain = (pain_keyword or "").strip().lower() or None
    do_val = (do_text or "").strip()
    dont_val = (dont_text or "").strip()
    if not do_val:
        raise ValueError("do_text is required.")
    if not dont_val:
        raise ValueError("dont_text is required.")
    if risk is not None and risk not in {"LOW", "MEDIUM", "HIGH"}:
        raise ValueError("risk_level must be LOW, MEDIUM, HIGH, or empty.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO posture_guidance_rules (
                posture_type, risk_level, pain_keyword, do_text, dont_text, priority, is_active, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                posture,
                risk,
                pain,
                do_val,
                dont_val,
                int(priority),
                1 if is_active else 0,
                now_timestamp(),
            ),
        )
        return int(cursor.lastrowid)


def build_guidance_for_context(
    *,
    posture_type: str,
    risk_level: str,
    history_text: str,
    limit_each: int = 6,
) -> dict[str, Any]:
    posture = (posture_type or "").strip().lower()
    risk = (risk_level or "").strip().upper()
    history = (history_text or "").strip().lower()
    pain_tokens = ["neck", "back", "wrist", "shoulder", "pain", "spine", "carpal"]

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT posture_type, risk_level, pain_keyword, do_text, dont_text, priority
            FROM posture_guidance_rules
            WHERE is_active = 1
            ORDER BY priority ASC, id ASC
            """
        ).fetchall()

    scored: list[tuple[int, dict[str, Any]]] = []
    for row in rows:
        item = dict(row)
        row_posture = str(item.get("posture_type") or "").strip().lower()
        row_risk = str(item.get("risk_level") or "").strip().upper()
        row_pain = str(item.get("pain_keyword") or "").strip().lower()

        if row_posture and row_posture != posture:
            continue
        if row_risk and row_risk != risk:
            continue
        if row_pain and row_pain not in history:
            continue

        score = 0
        if row_posture and row_posture == posture:
            score += 4
        if row_risk and row_risk == risk:
            score += 3
        if row_pain and row_pain in history:
            score += 3
        if not row_posture:
            score += 1
        if not row_risk:
            score += 1
        if not row_pain and any(token in history for token in pain_tokens):
            score += 1
        score += max(0, 200 - int(item.get("priority") or 100)) // 50

        scored.append((score, item))

    scored.sort(key=lambda x: (-x[0], int(x[1].get("priority") or 100)))
    do_items: list[str] = []
    dont_items: list[str] = []
    for _score, item in scored:
        do_text = str(item.get("do_text") or "").strip()
        dont_text = str(item.get("dont_text") or "").strip()
        if do_text and do_text not in do_items and len(do_items) < limit_each:
            do_items.append(do_text)
        if dont_text and dont_text not in dont_items and len(dont_items) < limit_each:
            dont_items.append(dont_text)
        if len(do_items) >= limit_each and len(dont_items) >= limit_each:
            break

    if not do_items:
        do_items = [
            "Keep neutral spine and monitor at eye level.",
            "Use planned interval breaks to reset posture.",
        ]
    if not dont_items:
        dont_items = [
            "Do not maintain one posture beyond your interval.",
            "Do not continue work in pain without ergonomic correction.",
        ]

    return {
        "posture_type": posture_type,
        "risk_level": risk_level,
        "history_text": history_text,
        "do": do_items,
        "dont": dont_items,
    }


def build_department_employee_report(
    department: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    with get_connection() as connection:
        params: list[Any] = []
        conditions: list[str] = []
        if department:
            conditions.append("u.department = ?")
            params.append(department)
        if search:
            conditions.append("lower(u.username) LIKE lower(?)")
            params.append(f"%{search}%")
        where_extra = ""
        if conditions:
            where_extra = " AND " + " AND ".join(conditions)
        rows = connection.execute(
            f"""
            SELECT
                u.id AS user_id,
                u.username,
                u.department,
                u.last_login_at,
                upp.declared_work_type,
                upp.verified_work_type,
                upp.work_hours_per_day,
                upp.break_interval_minutes,
                upp.posture_check_interval_minutes,
                ba.posture_risk_level,
                ba.posture_risk_score,
                (
                    SELECT pdl.posture_type
                    FROM posture_duration_logs pdl
                    WHERE pdl.user_id = u.id
                    ORDER BY pdl.id DESC
                    LIMIT 1
                ) AS latest_posture,
                ess.shift_start_time,
                ess.shift_end_time,
                ba.created_at AS baseline_at
            FROM users u
            LEFT JOIN user_posture_preferences upp ON upp.user_id = u.id
            LEFT JOIN employee_shift_settings ess ON ess.user_id = u.id
            LEFT JOIN baseline_assessments ba ON ba.id = (
                SELECT b2.id
                FROM baseline_assessments b2
                WHERE b2.user_id = u.id
                ORDER BY b2.id DESC
                LIMIT 1
            )
            WHERE u.role = 'employee' {where_extra}
            ORDER BY u.department, u.username
            """,
            tuple(params),
        ).fetchall()
    return [dict(row) for row in rows]
