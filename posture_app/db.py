from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator


BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "data"
DB_PATH = DB_DIR / "app.db"


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    DB_DIR.mkdir(exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db() -> None:
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('employee', 'admin')),
                department TEXT NOT NULL DEFAULT 'General',
                last_login_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                original_name TEXT NOT NULL,
                stored_name TEXT NOT NULL UNIQUE,
                size_bytes INTEGER NOT NULL,
                mime_type TEXT,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS analysis_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                upload_id INTEGER NOT NULL UNIQUE,
                posture TEXT NOT NULL,
                risk_level TEXT NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
                risk_score INTEGER NOT NULL,
                model_name TEXT NOT NULL,
                model_version TEXT NOT NULL,
                recommendations_json TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (upload_id) REFERENCES uploads(id)
            );

            CREATE TABLE IF NOT EXISTS monitoring_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                baseline_posture TEXT NOT NULL,
                baseline_metrics_json TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'COMPLETED')),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS posture_samples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                captured_at TEXT NOT NULL,
                posture_label TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL,
                risk_score INTEGER NOT NULL,
                risk_level TEXT NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
                issue_text TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES monitoring_sessions(id)
            );

            CREATE TABLE IF NOT EXISTS posture_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                sample_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL CHECK (severity IN ('INFO', 'WARNING', 'CRITICAL')),
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES monitoring_sessions(id),
                FOREIGN KEY (sample_id) REFERENCES posture_samples(id)
            );

            CREATE TABLE IF NOT EXISTS user_posture_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                declared_work_type TEXT NOT NULL,
                verified_work_type TEXT NOT NULL,
                history_text TEXT NOT NULL,
                work_hours_per_day REAL NOT NULL DEFAULT 8,
                break_interval_minutes INTEGER NOT NULL,
                is_break_interval_overridden INTEGER NOT NULL DEFAULT 0,
                posture_check_interval_minutes INTEGER NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS baseline_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                baseline_image_name TEXT NOT NULL,
                declared_work_type TEXT NOT NULL,
                verified_work_type TEXT NOT NULL,
                is_work_type_match INTEGER NOT NULL,
                history_text TEXT NOT NULL,
                posture_risk_score INTEGER NOT NULL,
                posture_risk_level TEXT NOT NULL CHECK (posture_risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
                posture_angles_json TEXT NOT NULL DEFAULT '{}',
                reference_comparison_json TEXT NOT NULL DEFAULT '{}',
                mistakes_json TEXT NOT NULL,
                guidance_json TEXT NOT NULL,
                intervals_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS posture_duration_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                posture_type TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL,
                logged_at TEXT NOT NULL,
                note TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS break_notification_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                due_at TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('PENDING', 'SENT', 'ACK')),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS employee_shift_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                shift_start_time TEXT NOT NULL,
                shift_end_time TEXT NOT NULL,
                timezone_label TEXT NOT NULL DEFAULT 'local',
                is_active INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS scheduled_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                posture_type TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL,
                shift_hour TEXT NOT NULL,
                template_message TEXT NOT NULL,
                final_message TEXT NOT NULL,
                scheduled_for TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('SCHEDULED', 'SENT', 'SKIPPED', 'ACK')),
                source TEXT NOT NULL DEFAULT 'AUTO',
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS work_type_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_type TEXT NOT NULL UNIQUE,
                department TEXT,
                category TEXT NOT NULL,
                ref_neck_angle_deg REAL NOT NULL,
                ref_back_angle_deg REAL NOT NULL,
                ref_shoulder_tilt_deg REAL NOT NULL,
                ref_wrist_extension_deg REAL NOT NULL,
                ref_hip_tilt_deg REAL NOT NULL DEFAULT 0,
                ref_knee_flexion_deg REAL NOT NULL DEFAULT 0,
                ref_ankle_deviation_deg REAL NOT NULL DEFAULT 0,
                tol_neck_deg REAL NOT NULL,
                tol_back_deg REAL NOT NULL,
                tol_shoulder_deg REAL NOT NULL,
                tol_wrist_deg REAL NOT NULL,
                tol_hip_deg REAL NOT NULL DEFAULT 4,
                tol_knee_deg REAL NOT NULL DEFAULT 8,
                tol_ankle_deg REAL NOT NULL DEFAULT 10,
                risk_low_score INTEGER NOT NULL,
                risk_medium_score INTEGER NOT NULL,
                risk_high_score INTEGER NOT NULL,
                recommended_break_minutes INTEGER NOT NULL,
                incorrect_neck_angle_deg REAL,
                incorrect_back_angle_deg REAL,
                incorrect_shoulder_tilt_deg REAL,
                incorrect_wrist_extension_deg REAL,
                incorrect_hip_tilt_deg REAL,
                incorrect_knee_flexion_deg REAL,
                incorrect_ankle_deviation_deg REAL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS work_type_image_samples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_type TEXT NOT NULL,
                posture_label TEXT NOT NULL CHECK (posture_label IN ('correct', 'incorrect')),
                image_name TEXT NOT NULL,
                image_path TEXT NOT NULL,
                neck_angle REAL,
                back_angle REAL,
                shoulder_tilt REAL,
                wrist_extension REAL,
                hip_tilt REAL,
                knee_flexion REAL,
                ankle_deviation REAL,
                extraction_status TEXT NOT NULL CHECK (extraction_status IN ('OK', 'FAILED')),
                error_text TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS department_posture_minutes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department TEXT NOT NULL,
                posture TEXT NOT NULL,
                minutes INTEGER NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(department, posture)
            );

            CREATE TABLE IF NOT EXISTS posture_guidance_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                posture_type TEXT,
                risk_level TEXT CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
                pain_keyword TEXT,
                do_text TEXT NOT NULL,
                dont_text TEXT NOT NULL,
                priority INTEGER NOT NULL DEFAULT 100,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            """
        )
        _ensure_user_columns(connection)
        _ensure_user_posture_preference_columns(connection)
        _ensure_baseline_assessment_columns(connection)
        _ensure_work_type_profile_columns(connection)
        _ensure_work_type_image_sample_columns(connection)


def _ensure_user_columns(connection: sqlite3.Connection) -> None:
    columns = {
        str(row["name"]): row for row in connection.execute("PRAGMA table_info(users)").fetchall()
    }
    if "department" not in columns:
        connection.execute("ALTER TABLE users ADD COLUMN department TEXT NOT NULL DEFAULT 'General'")
    if "last_login_at" not in columns:
        connection.execute("ALTER TABLE users ADD COLUMN last_login_at TEXT")


def _ensure_user_posture_preference_columns(connection: sqlite3.Connection) -> None:
    tables = {
        str(row["name"])
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "user_posture_preferences" not in tables:
        return

    columns = {
        str(row["name"])
        for row in connection.execute(
            "PRAGMA table_info(user_posture_preferences)"
        ).fetchall()
    }
    if "work_hours_per_day" not in columns:
        connection.execute(
            "ALTER TABLE user_posture_preferences ADD COLUMN work_hours_per_day REAL NOT NULL DEFAULT 8"
        )
    if "is_break_interval_overridden" not in columns:
        connection.execute(
            "ALTER TABLE user_posture_preferences ADD COLUMN is_break_interval_overridden INTEGER NOT NULL DEFAULT 0"
        )


def _ensure_baseline_assessment_columns(connection: sqlite3.Connection) -> None:
    tables = {
        str(row["name"])
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "baseline_assessments" not in tables:
        return

    columns = {
        str(row["name"])
        for row in connection.execute(
            "PRAGMA table_info(baseline_assessments)"
        ).fetchall()
    }
    if "posture_angles_json" not in columns:
        connection.execute(
            "ALTER TABLE baseline_assessments ADD COLUMN posture_angles_json TEXT NOT NULL DEFAULT '{}'"
        )
    if "reference_comparison_json" not in columns:
        connection.execute(
            "ALTER TABLE baseline_assessments ADD COLUMN reference_comparison_json TEXT NOT NULL DEFAULT '{}'"
        )


def _ensure_work_type_profile_columns(connection: sqlite3.Connection) -> None:
    tables = {
        str(row["name"])
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "work_type_profiles" not in tables:
        return

    columns = {
        str(row["name"])
        for row in connection.execute(
            "PRAGMA table_info(work_type_profiles)"
        ).fetchall()
    }
    if "ref_hip_tilt_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN ref_hip_tilt_deg REAL NOT NULL DEFAULT 0")
    if "ref_knee_flexion_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN ref_knee_flexion_deg REAL NOT NULL DEFAULT 0")
    if "ref_ankle_deviation_deg" not in columns:
        connection.execute(
            "ALTER TABLE work_type_profiles ADD COLUMN ref_ankle_deviation_deg REAL NOT NULL DEFAULT 0"
        )
    if "tol_hip_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN tol_hip_deg REAL NOT NULL DEFAULT 4")
    if "tol_knee_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN tol_knee_deg REAL NOT NULL DEFAULT 8")
    if "tol_ankle_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN tol_ankle_deg REAL NOT NULL DEFAULT 10")
    if "incorrect_hip_tilt_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN incorrect_hip_tilt_deg REAL")
    if "incorrect_knee_flexion_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN incorrect_knee_flexion_deg REAL")
    if "incorrect_ankle_deviation_deg" not in columns:
        connection.execute("ALTER TABLE work_type_profiles ADD COLUMN incorrect_ankle_deviation_deg REAL")


def _ensure_work_type_image_sample_columns(connection: sqlite3.Connection) -> None:
    tables = {
        str(row["name"])
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if "work_type_image_samples" not in tables:
        return

    columns = {
        str(row["name"])
        for row in connection.execute(
            "PRAGMA table_info(work_type_image_samples)"
        ).fetchall()
    }
    if "hip_tilt" not in columns:
        connection.execute("ALTER TABLE work_type_image_samples ADD COLUMN hip_tilt REAL")
    if "knee_flexion" not in columns:
        connection.execute("ALTER TABLE work_type_image_samples ADD COLUMN knee_flexion REAL")
    if "ankle_deviation" not in columns:
        connection.execute("ALTER TABLE work_type_image_samples ADD COLUMN ankle_deviation REAL")


def now_timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
