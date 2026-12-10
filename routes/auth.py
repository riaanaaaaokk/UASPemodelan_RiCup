import os
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from i18n import get_lang, translate
from models.user import create_participant, get_user_by_email
from db import col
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


def _send_reset_email(user, reset_url):
    """Send a reset link when SMTP is configured; otherwise return it for local development."""
    host = os.environ.get("MAIL_SERVER")
    if not host:
        current_app.logger.info("Password reset link for %s: %s", user.email, reset_url)
        return False

    message = EmailMessage()
    message["Subject"] = _t("reset_email_subject")
    message["From"] = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@localhost")
    message["To"] = user.email
    message.set_content(_t("reset_email_body", url=reset_url))
    with smtplib.SMTP(host, int(os.environ.get("MAIL_PORT", "587")), timeout=10) as smtp:
        if os.environ.get("MAIL_USE_TLS", "true").lower() in ("1", "true", "yes"):
            smtp.starttls()
        username = os.environ.get("MAIL_USERNAME")
        if username:
            smtp.login(username, os.environ.get("MAIL_PASSWORD", ""))
        smtp.send_message(message)
    return True


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = get_user_by_email(email) if email else None
        # Same response whether the address exists or not, to avoid revealing accounts.
        if user:
            serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")
            token = serializer.dumps({"email": user.email, "nonce": secrets.token_urlsafe(8)})
            col("users").update_one({"email": user.email}, {"$set": {
                "password_reset_token": token,
                "password_reset_expires": datetime.now(timezone.utc) + timedelta(minutes=30),
            }})
            reset_url = url_for("auth.reset_password", token=token, _external=True)
            try:
                delivered = _send_reset_email(user, reset_url)
            except (OSError, smtplib.SMTPException):
                current_app.logger.exception("Could not send password reset email")
                delivered = True
                if current_app.debug:
                    flash(_t("reset_mail_failed"), "error")
            if not delivered and current_app.debug:
                flash(_t("reset_dev_link", url=reset_url), "info")
        flash(_t("reset_request_sent"), "success")
        return redirect(url_for("auth.forgot_password"))
    return render_template("auth/forgot_password.html")


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")
    try:
        payload = serializer.loads(token, max_age=1800)
    except (BadSignature, SignatureExpired):
        flash(_t("reset_link_invalid"), "error")
        return redirect(url_for("auth.forgot_password"))

    user = get_user_by_email(payload.get("email", ""))
    user_doc = col("users").find_one({"email": payload.get("email", "")}) if user else None
    if not user_doc or not secrets.compare_digest(user_doc.get("password_reset_token", ""), token):
        flash(_t("reset_link_invalid"), "error")
        return redirect(url_for("auth.forgot_password"))
    if user_doc.get("password_reset_expires") and user_doc["password_reset_expires"] < datetime.now(timezone.utc):
        flash(_t("reset_link_invalid"), "error")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirmation = request.form.get("password_confirmation", "")
        if len(password) < 8:
            flash(_t("reset_password_short"), "error")
        elif password != confirmation:
            flash(_t("reset_password_mismatch"), "error")
        else:
            col("users").update_one({"email": user.email}, {"$set": {
                "password_hash": generate_password_hash(password),
            }, "$unset": {"password_reset_token": "", "password_reset_expires": ""}})
            flash(_t("reset_password_done"), "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html")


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
