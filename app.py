import os

from flask import Flask, session
from flask_login import LoginManager, current_user
from bson import ObjectId
from db import col

from i18n import get_lang, translate
from models.user import get_user_by_id
from routes import auth, home, master, participants, payments, documents, notifications, reviews, reports, materials

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

login_manager = LoginManager()
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)


def create_app():
    app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"), static_folder=os.path.join(BASE_DIR, "static"))
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-ganti-saat-deploy")
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

    login_manager.init_app(app)
    login_manager.login_message_category = "error"

    @app.context_processor
    def inject_i18n():
        lang = get_lang(session)
        return {
            "lang": lang,
            "t": lambda key, **kw: translate(key, lang, **kw),
            "unread_notifications": col("notifications").count_documents({"user_id": ObjectId(current_user.id), "dibaca": False}) if current_user.is_authenticated else 0,
        }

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
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
