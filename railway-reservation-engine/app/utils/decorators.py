"""Route decorators for authentication and role-based access control."""

import functools

from flask import abort, flash, redirect, session, url_for


def login_required(f):
    """Redirect unauthenticated requests to the login page.

    Checks for ``session['user_id']``. If absent, flashes an info message and
    redirects to ``/auth/login``. Preserves the wrapped function's metadata
    via :func:`functools.wraps`.
    """

    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login_page"))
        return f(*args, **kwargs)

    return decorated


def admin_required(f):
    """Restrict access to admin users only.

    Checks for ``session['role'] == 'admin'``. If the session is missing or
    the role is not ``'admin'``, flashes an error message and aborts with a
    403 response (which redirects to the login page via the error handler, or
    can be caught by a custom 403 handler).

    Preserves the wrapped function's metadata via :func:`functools.wraps`.
    """

    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login_page"))
        if session.get("role") != "admin":
            flash("You do not have permission to access this page.", "danger")
            abort(403)
        return f(*args, **kwargs)

    return decorated
