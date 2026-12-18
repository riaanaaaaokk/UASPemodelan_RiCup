import os
from io import BytesIO
import re
import unittest

from openpyxl import Workbook


os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017/test")

from app import app
from flask import session
from i18n import (
    DEFAULT_LANG,
    LITERAL_TRANSLATIONS,
    STATUS_TRANSLATIONS,
    TEXTS,
    translate,
)
from routes.notifications import localize_notification
from routes.documents import pdf_bytes
from routes.master import read_rundown


class TranslationTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, SECRET_KEY="test-secret")

    def test_language_catalogs_have_matching_keys(self):
        self.assertEqual(set(TEXTS["id"]), set(TEXTS["en"]))

    def test_templates_compile_and_static_translation_keys_exist(self):
        with app.app_context():
            templates = app.jinja_env.list_templates()
            for name in templates:
                app.jinja_env.get_template(name)
                source = app.jinja_env.loader.get_source(app.jinja_env, name)[0]
                for key in re.findall(r"\bt\('([^']+)'\)", source):
                    self.assertTrue(
                        key in TEXTS["en"] or key in LITERAL_TRANSLATIONS or key in STATUS_TRANSLATIONS,
                        f"Missing English translation for {key!r} in {name}",
                    )

    def test_default_and_translated_status_labels(self):
        self.assertEqual(DEFAULT_LANG, "id")
        self.assertEqual(translate("diterima", "id"), "diterima")
        self.assertEqual(translate("diterima", "en"), STATUS_TRANSLATIONS["diterima"])
        self.assertEqual(translate("events_found", "en", count=3), "3 events found.")
        self.assertEqual(
            translate("Lihat kegiatan yang akan datang, daftar dalam beberapa klik, "
                      "pantau status pendaftaran dan pembayaran, lalu unduh materi dan "
                      "sertifikat di satu tempat.", "en"),
            LITERAL_TRANSLATIONS["Lihat kegiatan yang akan datang, daftar dalam beberapa klik, "
                                  "pantau status pendaftaran dan pembayaran, lalu unduh materi dan "
                                  "sertifikat di satu tempat."],
        )

    def test_login_page_and_existing_language_switcher(self):
        client = app.test_client()
        response = client.get("/login")
        self.assertIn("Masuk".encode(), response.data)
        self.assertIn('lang="id"'.encode(), response.data)

        response = client.get("/lang/en", headers={"Referer": "/login"}, follow_redirects=True)
        self.assertIn("Log in".encode(), response.data)
        response = client.get("/register")
        self.assertIn("Register Participant Account".encode(), response.data)
        self.assertIn("Full name".encode(), response.data)
        self.assertIn('lang="en"'.encode(), response.data)

        response = client.get("/lang/id", headers={"Referer": "/login"}, follow_redirects=True)
        self.assertIn("Masuk".encode(), response.data)
        self.assertIn('lang="id"'.encode(), response.data)

    def test_error_page_uses_selected_language(self):
        client = app.test_client()
        response = client.get("/missing-page")
        self.assertIn("Halaman tidak ditemukan.".encode(), response.data)
        client.get("/lang/en", headers={"Referer": "/login"})
        response = client.get("/missing-page")
        self.assertIn("Page not found.".encode(), response.data)

    def test_system_notification_is_localized_without_translating_event_name(self):
        item = {
            "judul": "Pengingat kegiatan",
            "pesan": "Kegiatan Seminar {AI} berlangsung besok.",
            "kind": "reminder",
        }
        translated = localize_notification(item, "en")
        self.assertEqual(translated["display_title"], "Event reminder")
        self.assertEqual(translated["display_message"], "Event Seminar {AI} takes place tomorrow.")
        self.assertEqual(item["pesan"], "Kegiatan Seminar {AI} berlangsung besok.")

    def test_rundown_import_errors_use_explicit_language(self):
        workbook = Workbook()
        workbook.active.append(["wrong column"])
        stream = BytesIO()
        workbook.save(stream)
        content = stream.getvalue()

        _, errors_id = read_rundown(BytesIO(content), {}, "id")
        _, errors_en = read_rundown(BytesIO(content), {}, "en")

        self.assertTrue(errors_id[0].startswith("Kolom tidak ditemukan:"))
        self.assertTrue(errors_en[0].startswith("Missing columns:"))

    def test_certificate_pdf_generation_uses_selected_language(self):
        registration = {}
        event = {"judul": "User event", "tanggal": "2026-01-01"}
        user = {"nama": "User name"}
        with app.test_request_context("/certificate", base_url="http://localhost"):
            session["lang"] = "id"
            indonesian_pdf = pdf_bytes(registration, event, user, "CERT-1", "verify-code", lang="id")
            session["lang"] = "en"
            english_pdf = pdf_bytes(registration, event, user, "CERT-1", "verify-code", lang="en")
        self.assertTrue(indonesian_pdf.startswith(b"%PDF-"))
        self.assertTrue(english_pdf.startswith(b"%PDF-"))
        self.assertNotEqual(indonesian_pdf, english_pdf)


if __name__ == "__main__":
    unittest.main()
