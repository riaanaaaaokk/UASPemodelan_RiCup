from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from i18n import get_lang, translate
from models.user import create_participant, get_user_by_email
from routes.notifications import remind_tomorrow

bp = Blueprint("auth", __name__)


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("home.index"))

    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not nama or not email or not password:
            flash(_t("msg_field_required"), "error")
        elif get_user_by_email(email):
            flash(_t("msg_email_taken"), "error")
        else:
            create_participant(
                nama,
                email,
                generate_password_hash(password),
                request.form.get("nim_nip", "").strip(),
                request.form.get("no_telp", "").strip(),
                request.form.get("institusi", "").strip(),
            )
            flash(_t("msg_register_ok"), "success")
            return redirect(url_for("auth.login"))

    return render_template("auth/auth.html", mode="register")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_user_by_email(email)

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            if user.role == "peserta":
                remind_tomorrow(user.id)
            flash(_t("msg_login_ok", nama=user.nama), "success")
            return redirect(url_for("home.index"))
        flash(_t("msg_login_fail"), "error")

    return render_template("auth/auth.html", mode="login")


@bp.route("/logout")
def logout():
    logout_user()
    flash(_t("msg_logout_ok"), "success")
    return redirect(url_for("home.index"))


@bp.route("/lang/<code>")
def set_lang(code):
    if code in ("id", "en"):
        session["lang"] = code
    return redirect(request.referrer or url_for("home.index"))
