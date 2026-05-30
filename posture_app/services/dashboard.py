from __future__ import annotations

from typing import Any


def build_admin_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(records)
    if total == 0:
        return {
            "total_records": 0,
            "high_risk_pct": 0.0,
            "medium_risk_pct": 0.0,
            "low_risk_pct": 0.0,
            "high_risk_pct_label": "0.0%",
            "medium_risk_pct_label": "0.0%",
            "low_risk_pct_label": "0.0%",
            "top_posture_issue": "N/A",
            "records": [],
            "alerts": [],
        }

    high = sum(1 for row in records if row["risk_level"] == "HIGH")
    medium = sum(1 for row in records if row["risk_level"] == "MEDIUM")
    low = sum(1 for row in records if row["risk_level"] == "LOW")

    posture_counts: dict[str, int] = {}
    for row in records:
        posture = row["posture"]
        posture_counts[posture] = posture_counts.get(posture, 0) + 1

    top_posture = max(posture_counts, key=posture_counts.get)
    latest_first = sorted(records, key=lambda row: row["id"], reverse=True)

    alerts = []
    for row in latest_first:
        if row["risk_level"] != "HIGH":
            continue
        alerts.append(
            {
                "alert_id": f"risk-{row['id']}",
                "title": "High Ergonomic Risk Detected",
                "message": f"{row['employee_id']} - {row['posture']} ({row['risk_score_label']})",
                "created_at": row["uploaded_at"],
            }
        )
        if len(alerts) >= 10:
            break

    high_pct = round((high / total) * 100, 1)
    medium_pct = round((medium / total) * 100, 1)
    low_pct = round((low / total) * 100, 1)

    return {
        "total_records": total,
        "high_risk_pct": high_pct,
        "medium_risk_pct": medium_pct,
        "low_risk_pct": low_pct,
        "high_risk_pct_label": f"{high_pct}%",
        "medium_risk_pct_label": f"{medium_pct}%",
        "low_risk_pct_label": f"{low_pct}%",
        "top_posture_issue": top_posture,
        "records": latest_first[:20],
        "alerts": alerts,
    }

