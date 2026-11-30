from functools import wraps

from flask import abort, flash, redirect, url_for
from flask_login import current_user, login_required

from i18n import get_lang, translate

__all__ = ["login_required", "role_required"]


def role_required(role):
    """Hanya izinkan user dengan role tertentu. Dipakai setelah @login_required."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role != role:
                from flask import session

                flash(translate("msg_forbidden", get_lang(session)), "error")
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
