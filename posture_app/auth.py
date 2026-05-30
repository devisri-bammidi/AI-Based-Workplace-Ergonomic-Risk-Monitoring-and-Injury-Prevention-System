from __future__ import annotations

from functools import wraps

from flask import jsonify, redirect, session, url_for


def login_required(role: str):
    def wrapper(func):
        @wraps(func)
        def decorated(*args, **kwargs):
            if session.get("user_role") != role:
                return redirect(url_for("web.role_login", role=role))
            return func(*args, **kwargs)

        return decorated

    return wrapper


def api_login_required(role: str):
    def wrapper(func):
        @wraps(func)
        def decorated(*args, **kwargs):
            if session.get("user_role") != role:
                return jsonify({"ok": False, "error": "Please log in first."}), 401
            return func(*args, **kwargs)

        return decorated

    return wrapper
