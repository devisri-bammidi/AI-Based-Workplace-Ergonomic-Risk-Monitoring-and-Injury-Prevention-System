from __future__ import annotations

from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from posture_app.services.repository import upsert_department_posture_minutes


def _normalize_header(value: Any) -> str:
    text = str(value or "").strip().lower()
    return "".join(ch for ch in text if ch.isalnum())


def load_department_posture_minutes_rows(excel_path: Path) -> list[dict[str, Any]]:
    wb = load_workbook(filename=str(excel_path), data_only=True, read_only=True)
    try:
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()

    if not rows:
        return []

    headers = [_normalize_header(h) for h in rows[0]]
    mapping: dict[str, int] = {}
    for idx, h in enumerate(headers):
        if h in {"department", "dept"}:
            mapping["department"] = idx
        elif h in {"posture", "posturetype", "posturelabel"}:
            mapping["posture"] = idx
        elif h in {"minutes", "minute", "durationminutes"}:
            mapping["minutes"] = idx

    required = {"department", "posture", "minutes"}
    if set(mapping.keys()) != required:
        raise ValueError("Excel must contain headers: department, posture, minutes")

    output: list[dict[str, Any]] = []
    for row in rows[1:]:
        if row is None:
            continue
        department = str(row[mapping["department"]] or "").strip()
        posture = str(row[mapping["posture"]] or "").strip()
        minutes_raw = row[mapping["minutes"]]
        if not department or not posture:
            continue
        try:
            minutes = int(float(minutes_raw))
        except (TypeError, ValueError):
            continue
        if minutes <= 0:
            continue
        output.append({"department": department, "posture": posture, "minutes": minutes})
    return output


def sync_department_posture_minutes_from_excel(
    *,
    excel_path: Path,
    allow_insert: bool = True,
) -> dict[str, Any]:
    rows = load_department_posture_minutes_rows(excel_path)
    updated = 0
    inserted = 0
    skipped = 0
    for row in rows:
        result = upsert_department_posture_minutes(
            department=str(row["department"]),
            posture=str(row["posture"]),
            minutes=int(row["minutes"]),
            allow_insert=allow_insert,
        )
        if result.get("updated"):
            updated += 1
        elif result.get("inserted"):
            inserted += 1
        else:
            skipped += 1

    return {
        "total_rows": len(rows),
        "updated": updated,
        "inserted": inserted,
        "skipped": skipped,
    }
