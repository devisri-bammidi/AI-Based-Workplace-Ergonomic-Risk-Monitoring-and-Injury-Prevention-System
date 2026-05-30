from __future__ import annotations

from datetime import datetime
from pathlib import Path

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from posture_app.state import ALLOWED_EXTENSIONS, UPLOAD_DIR


def is_allowed(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def store_uploaded_file(incoming: FileStorage) -> tuple[str, Path]:
    safe_name = secure_filename(incoming.filename or "")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    stored_name = f"{timestamp}_{safe_name}"
    stored_path = UPLOAD_DIR / stored_name
    incoming.save(stored_path)
    return stored_name, stored_path


def file_size_kb_label(path: Path) -> tuple[float, str]:
    size_kb = round(path.stat().st_size / 1024, 2)
    return size_kb, f"{size_kb} KB"
