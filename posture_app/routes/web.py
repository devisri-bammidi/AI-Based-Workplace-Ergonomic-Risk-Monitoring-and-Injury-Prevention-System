from __future__ import annotations

import os

from flask import Blueprint, redirect, render_template, request, session, url_for

from posture_app.auth import login_required
from posture_app.services.repository import (
    create_user_account,
    mark_user_login,
    verify_user_credentials,
)

web_bp = Blueprint("web", __name__)
VALID_ROLES = {"employee", "admin"}
DEPARTMENT_OPTIONS = [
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


@web_bp.get("/", endpoint="home")
def home():
    return redirect(url_for("web.login"))


@web_bp.get("/login", endpoint="login")
def login():
    return render_template("login.html")


@web_bp.route("/login/<role>", methods=["GET", "POST"], endpoint="role_login")
def role_login(role: str):
    if role not in VALID_ROLES:
        return redirect(url_for("web.login"))

    error = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = (request.form.get("password") or "").strip()
        if verify_user_credentials(username, password, role):
            session["user_role"] = role
            session["username"] = username
            mark_user_login(username)
            if role == "admin":
                return redirect(url_for("web.admin"))
            return redirect(url_for("web.employee_dashboard"))
        error = "Incorrect username or password."

    return render_template("role_login.html", role=role, error=error)


@web_bp.get("/logout", endpoint="logout")
def logout():
    session.clear()
    return redirect(url_for("web.login"))


@web_bp.get("/employee", endpoint="employee_dashboard")
@login_required("employee")
def employee_dashboard():
    return render_template("index.html", username=session.get("username", "employee"))


@web_bp.get("/admin", endpoint="admin")
@login_required("admin")
def admin_dashboard():
    angle_preview_enabled = str(os.getenv("ADMIN_ENABLE_ANGLE_PREVIEW", "0")).strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    return render_template(
        "admin.html",
        username=session.get("username", "admin"),
        angle_preview_enabled=angle_preview_enabled,
    )


@web_bp.route("/register/<role>", methods=["GET", "POST"], endpoint="role_register")
def role_register(role: str):
    if role not in VALID_ROLES:
        return redirect(url_for("web.login"))

    error = None
    message = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = (request.form.get("password") or "").strip()
        confirm_password = (request.form.get("confirm_password") or "").strip()
        department = (request.form.get("department") or "").strip()
        if password != confirm_password:
            error = "Password and confirm password do not match."
        else:
            ok, msg = create_user_account(
                username=username,
                password=password,
                role=role,
                department=department if role == "employee" else "Management",
            )
            if ok:
                message = msg
            else:
                error = msg

    return render_template(
        "role_register.html",
        role=role,
        error=error,
        message=message,
        department_options=DEPARTMENT_OPTIONS,
    )
