from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
HOURLY_NOTIFICATION_MESSAGES_PATH = BASE_DIR / "data" / "hourly_notification_messages.json"
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json", ".txt"}

SEED_RECORDS: list[dict[str, str | int]] = [
    {
        "posture": "Slouched Sitting",
        "risk_level": "HIGH",
        "risk_score": 84,
        "file_name": "demo_shift_a.xlsx",
    },
    {
        "posture": "Bent Neck",
        "risk_level": "MEDIUM",
        "risk_score": 61,
        "file_name": "demo_shift_b.xlsx",
    },
    {
        "posture": "Correct Sitting",
        "risk_level": "LOW",
        "risk_score": 32,
        "file_name": "demo_shift_c.xlsx",
    },
]
