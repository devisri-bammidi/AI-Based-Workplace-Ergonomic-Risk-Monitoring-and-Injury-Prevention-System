from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


DEFAULT_TEMPLATES = {
    f"{hour:02d}": [
        f"{datetime(2000, 1, 1, hour, 0).strftime('%I:%M %p')}: posture check window is active.",
        "Keep shoulders relaxed, neck neutral, and feet grounded.",
    ]
    for hour in range(24)
}


def _safe_time_label(value: datetime | None = None) -> str:
    now = value or datetime.now()
    return now.strftime("%I:%M %p")


def _parse_hhmm(value: str) -> tuple[int, int]:
    raw = (value or "").strip()
    if ":" not in raw:
        return 9, 0
    left, right = raw.split(":", 1)
    try:
        hour = int(left)
        minute = int(right)
    except ValueError:
        return 9, 0
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        return 9, 0
    return hour, minute


def _as_dt(now: datetime, hhmm: str) -> datetime:
    hour, minute = _parse_hhmm(hhmm)
    return now.replace(hour=hour, minute=minute, second=0, microsecond=0)


def _select_template(
    templates: dict[str, list[str]],
    hour: int,
    seed: int = 0,
    *,
    randomize: bool = True,
) -> str:
    key = f"{hour:02d}"
    candidates = list(templates.get(key) or [])
    if not candidates:
        candidates = list(DEFAULT_TEMPLATES[key])
    if not candidates:
        return "Posture reminder is active."
    if randomize:
        return str(random.choice(candidates))
    index = abs(seed) % len(candidates)
    return str(candidates[index])


def load_hourly_message_templates(file_path: Path) -> dict[str, list[str]]:
    if not file_path.exists():
        return dict(DEFAULT_TEMPLATES)
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8"))
    except Exception:
        return dict(DEFAULT_TEMPLATES)
    return normalize_hourly_templates(raw, strict=False)


def normalize_hourly_templates(raw: Any, *, strict: bool = True) -> dict[str, list[str]]:
    if not isinstance(raw, dict):
        if strict:
            raise ValueError("JSON root must be an object with hour keys '00'..'23'.")
        return dict(DEFAULT_TEMPLATES)

    output: dict[str, list[str]] = {}
    for hour in range(24):
        key = f"{hour:02d}"
        values = raw.get(key)
        if not isinstance(values, list):
            if strict:
                raise ValueError(f"Hour key '{key}' must be a JSON array of message strings.")
            output[key] = list(DEFAULT_TEMPLATES[key])
            continue
        cleaned = [str(v).strip() for v in values if str(v).strip()]
        if not cleaned:
            if strict:
                raise ValueError(f"Hour key '{key}' must contain at least one non-empty message.")
            output[key] = list(DEFAULT_TEMPLATES[key])
            continue
        output[key] = cleaned
    return output


def save_hourly_message_templates(file_path: Path, templates: dict[str, list[str]]) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(templates, ensure_ascii=True, indent=2), encoding="utf-8")


def is_inside_shift(*, now: datetime, shift_start_time: str, shift_end_time: str) -> bool:
    start = _as_dt(now, shift_start_time)
    end = _as_dt(now, shift_end_time)
    if end <= start:
        if now >= start:
            return True
        return now < (end + timedelta(days=1))
    return start <= now < end


def build_due_time(*, now: datetime, shift_start_time: str, interval_minutes: int) -> datetime:
    interval = max(5, int(interval_minutes))
    shift_start = _as_dt(now, shift_start_time)
    if now < shift_start:
        return shift_start

    elapsed = int((now - shift_start).total_seconds() // 60)
    next_tick = ((elapsed // interval) + 1) * interval
    return shift_start + timedelta(minutes=next_tick)


def compose_position_notification(
    *,
    now: datetime,
    user_seed: int,
    shift_start_time: str,
    shift_end_time: str,
    posture_type: str,
    posture_duration_minutes: int,
    interval_minutes: int,
    templates: dict[str, list[str]],
) -> dict[str, Any]:
    hour = now.hour
    template = _select_template(templates, hour, seed=user_seed + posture_duration_minutes)
    due_at = build_due_time(now=now, shift_start_time=shift_start_time, interval_minutes=interval_minutes)
    time_label = _safe_time_label(now)
    duration = max(1, int(posture_duration_minutes))
    in_shift = is_inside_shift(now=now, shift_start_time=shift_start_time, shift_end_time=shift_end_time)
    message = (
        f"{template} This is {time_label}. You have been in {posture_type} for {duration} mins. "
        f"Scheduled interval is {int(interval_minutes)} mins, please take a break now."
    )
    return {
        "hour_key": f"{hour:02d}",
        "template_message": template,
        "final_message": message,
        "due_at": due_at.strftime("%Y-%m-%d %H:%M:%S"),
        "inside_shift": in_shift,
    }


def build_shift_hourly_preview(
    *,
    now: datetime,
    user_seed: int,
    shift_start_time: str,
    shift_end_time: str,
    posture_type: str,
    interval_minutes: int,
    templates: dict[str, list[str]],
) -> list[dict[str, str]]:
    preview: list[dict[str, str]] = []
    start = _as_dt(now, shift_start_time)
    end = _as_dt(now, shift_end_time)
    if end <= start:
        end = end + timedelta(days=1)

    cursor = start
    while cursor < end and len(preview) < 24:
        hour_key = f"{cursor.hour:02d}"
        template = _select_template(
            templates,
            cursor.hour,
            seed=user_seed + cursor.hour,
            randomize=False,
        )
        preview.append(
            {
                "shift_hour": hour_key,
                "template_message": template,
                "preview_message": (
                    f"{template} During {hour_key}:00 hour, if {posture_type} reaches "
                    f"{int(interval_minutes)} mins, employee should take a break."
                ),
            }
        )
        cursor = cursor + timedelta(hours=1)

    return preview
