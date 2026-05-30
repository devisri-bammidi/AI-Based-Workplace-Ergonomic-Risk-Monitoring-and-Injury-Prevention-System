from __future__ import annotations

import os

from flask import Flask, session

from posture_app.db import init_db
from posture_app.routes.api import api_bp
from posture_app.routes.web import web_bp
from posture_app.services.repository import (
    seed_bulk_demo_data_if_needed,
    seed_default_users,
    seed_demo_records_if_empty,
    seed_department_posture_minutes_if_empty,
    seed_posture_guidance_rules_if_empty,
)
from posture_app.state import UPLOAD_DIR
from posture_app.state import SEED_RECORDS


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "demo-secret-key-change-me")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB
    UPLOAD_DIR.mkdir(exist_ok=True)
    init_db()
    seed_default_users()
    seed_demo_records_if_empty(SEED_RECORDS)
    seed_department_posture_minutes_if_empty(min_rows=50)
    enable_bulk_seed = str(os.getenv("ENABLE_BULK_DEMO_SEED", "0")).strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    if enable_bulk_seed:
        seed_bulk_demo_data_if_needed(target_rows=50)
    seed_posture_guidance_rules_if_empty()

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    @app.context_processor
    def inject_logged_in_user() -> dict[str, str | None]:
        return {
            "current_username": session.get("username"),
            "current_user_role": session.get("user_role"),
        }

    return app
