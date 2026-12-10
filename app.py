import os
from datetime import date

from flask import Flask, flash, g, redirect, render_template, session, url_for
from flask_login import LoginManager, current_user
from bson import ObjectId
from db import col

from i18n import display_label, get_lang, translate
from timeutil import to_local
from models.user import get_user_by_id
from routes import auth, home, master, participants, payments, documents, notifications, reviews, reports, materials, attendance
from routes.notifications import attach_targets, localize_notification

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Versi aset dari mtime berkas frontend (CSS + template), agar browser memuat
# tampilan terbaru setelah diubah tanpa perlu hard refresh.
CSS_PATH = os.path.join(BASE_DIR, "static", "css", "style.css")
JS_PATH = os.path.join(BASE_DIR, "static", "js", "app.js")
_TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

def _asset_version():
    newest = 0.0
    for path in (CSS_PATH, JS_PATH, os.path.join(_TEMPLATE_DIR, "base.html")):
        if os.path.exists(path):
            newest = max(newest, os.path.getmtime(path))
    return str(int(newest)) if newest else "1"

ASSET_VERSION = _asset_version()

NAMA_BULAN = {
    "id": ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
           "September", "Oktober", "November", "Desember"),
    "en": ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"),
}


def format_tanggal_panjang(value, lang="id"):
    """Ubah tanggal tersimpan (YYYY-MM-DD) menjadi bentuk yang enak dibaca."""
    if not value:
        return "-"
    parts = str(value)[:10].split("-")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return str(value)
    tahun, bulan, hari = (int(part) for part in parts)
    if not 1 <= bulan <= 12:
        return str(value)
    return f"{hari} {NAMA_BULAN.get(lang, NAMA_BULAN['id'])[bulan - 1]} {tahun}"


login_manager = LoginManager()
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)


@login_manager.unauthorized_handler
def unauthorized():
    flash(translate("msg_login_required", get_lang(session)), "error")
    return redirect(url_for(login_manager.login_view))


def create_app():
    app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"), static_folder=os.path.join(BASE_DIR, "static"))
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-ganti-saat-deploy")
    app.config["MAX_CONTENT_LENGTH"] = 11 * 1024 * 1024  # 10 MB per uploaded file plus multipart overhead
    # Suntingan template langsung terpakai tanpa restart server (flask run tanpa --debug).
    app.config["TEMPLATES_AUTO_RELOAD"] = True

    login_manager.init_app(app)
    login_manager.login_message_category = "error"

    @app.context_processor
    def inject_i18n():
        lang = get_lang(session)
        recent_notifications = []
        if current_user.is_authenticated and not getattr(g, "rendering_http_error", False):
            user_notifications = col("notifications").find(
                {"user_id": ObjectId(current_user.id)}
            ).sort("tanggal", -1).limit(5)
            recent_notifications = attach_targets([
                localize_notification(item, lang) for item in user_notifications
            ], current_user.is_admin)
        unread_notifications = 0 if getattr(g, "rendering_http_error", False) else (
            col("notifications").count_documents({"user_id": ObjectId(current_user.id), "dibaca": False})
            if current_user.is_authenticated else 0
        )
        return {
            "lang": lang,
            "asset_version": ASSET_VERSION,
            "t": lambda key, **kw: translate(key, lang, **kw),
            "display_label": lambda value: display_label(value, lang),
            "tanggal_panjang": lambda value: format_tanggal_panjang(value, lang),
            "today": date.today().isoformat(),
            "unread_notifications": unread_notifications,
            "recent_notifications": recent_notifications,
        }

    @app.template_filter("waktu")
    def format_waktu(value, fmt="%Y-%m-%d %H:%M"):
        """Format datetime dengan aman (tahan nilai None/string).

        Nilai tersimpan adalah UTC; tampilkan dalam waktu lokal admin.
        """
        if not value:
            return "-"
        if hasattr(value, "strftime"):
            return to_local(value).strftime(fmt)
        return str(value)

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(405)
    @app.errorhandler(413)
    @app.errorhandler(500)
    def localized_http_error(error):
        g.rendering_http_error = True
        code = error.code
        lang = get_lang(session)
        return render_template(
            "errors/http.html",
            title=translate("error_title", lang, status=code),
            message=translate(f"http_{code}", lang),
        ), code

    app.register_blueprint(home.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(master.bp)
    app.register_blueprint(participants.bp)
    app.register_blueprint(payments.bp)
    app.register_blueprint(documents.bp)
    app.register_blueprint(notifications.bp)
    app.register_blueprint(reviews.bp)
    app.register_blueprint(reports.bp)
    app.register_blueprint(materials.bp)
    app.register_blueprint(attendance.bp)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
