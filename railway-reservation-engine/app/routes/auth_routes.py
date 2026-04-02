"""Auth blueprint: login, register, logout."""

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.services.auth_service import AuthService

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

@auth_bp.get("/login")
def login_page():
    return render_template("auth/login.html")


@auth_bp.post("/login")
def login_submit():
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    user = AuthService.login_user(email, password)
    if user is None:
        flash("Invalid email or password. Please try again.", "danger")
        return render_template("auth/login.html"), 401

    session["user_id"] = user["user_id"]
    session["role"] = user["role"]
    session["full_name"] = user["full_name"]

    flash(f"Welcome back, {user['full_name']}!", "success")
    return redirect(url_for("user.home"))


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------

@auth_bp.get("/register")
def register_page():
    return render_template("auth/register.html")


@auth_bp.post("/register")
def register_submit():
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")

    try:
        AuthService.register_user(full_name, email, phone, password)
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("auth.login_page"))
    except ValueError as exc:
        flash(str(exc), "danger")
        return render_template("auth/register.html"), 400


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login_page"))
