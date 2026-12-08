import os
import unittest
from io import BytesIO
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

import app as app_module
import routes.documents as documents
from bson import ObjectId
from models.user import User


def sample_pdf(label=b"uploaded"):
    """PDF minimal yang valid agar lolos validasi PdfReader."""
    from reportlab.pdfgen import canvas
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 72, label.decode())
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


class Collection:
    def __init__(self, records=()):
        self.records = list(records)

    def find_one(self, query):
        return next(
            (record for record in self.records
             if all(record.get(key) == value for key, value in query.items())),
            None,
        )

    def replace_one(self, query, replacement, upsert=False):
        existing = self.find_one(query)
        if existing:
            existing.clear()
            existing.update(replacement)
        elif upsert:
            self.records.append({"_id": ObjectId(), **replacement})


class FakeFiles:
    def __init__(self):
        self.uploads = []

    def put(self, content, content_type, filename=None):
        self.uploads.append((content, content_type))
        return ObjectId()


class DocumentCertificateRouteTests(unittest.TestCase):
    def setUp(self):
        self.admin_id = ObjectId()
        self.registration_id = ObjectId()
        self.event_id = ObjectId()
        self.user_id = ObjectId()
        self.collections = {
            "attendance": Collection(),
            "certificates": Collection(),
            "pending_certificates": Collection(),
            "registrations": Collection([{
                "_id": self.registration_id,
                "event_id": self.event_id,
                "user_id": self.user_id,
                "status": "diterima",
            }]),
        }
        self.files = FakeFiles()
        self.client = app_module.app.test_client()
        self.patches = [
            patch.object(documents, "col", self.col),
            patch.object(documents, "required_record", self.required_record),
            patch.object(documents, "files", self.files),
            patch.object(documents, "pdf_bytes", side_effect=lambda *a, **k: sample_pdf(b"generated")),
            patch.object(app_module, "col", self.col),
            patch.object(app_module, "get_user_by_id", self.get_user_by_id),
        ]
        for active_patch in self.patches:
            active_patch.start()
        app_module.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        with self.client.session_transaction() as session:
            session["_user_id"] = str(self.admin_id)
            session["_fresh"] = True

    def tearDown(self):
        for active_patch in reversed(self.patches):
            active_patch.stop()

    def col(self, name):
        return self.collections.setdefault(name, Collection())

    def required_record(self, name, record_id):
        records = {
            "registrations": self.collections["registrations"],
            "events": Collection([{"_id": self.event_id, "judul": "Seminar Uji"}]),
            "users": Collection([{"_id": self.user_id, "nama": "Peserta Uji"}]),
        }
        record = records[name].find_one({"_id": ObjectId(record_id)})
        if record is None:
            raise AssertionError(f"Unexpected missing record: {name}")
        return record

    def get_user_by_id(self, user_id):
        if str(self.admin_id) == str(user_id):
            return User({
                "_id": self.admin_id,
                "nama": "Admin",
                "email": "admin@example.test",
                "password_hash": "not-needed",
                "role": "admin",
            })
        return None

    def issue_generated_certificate(self):
        return self.client.post(
            f"/admin/registrations/{self.registration_id}/certificate",
        )

    def upload_certificate(self):
        return self.client.post(
            f"/admin/registrations/{self.registration_id}/certificate/upload",
            data={"sertifikat": (BytesIO(sample_pdf()), "certificate.pdf")},
            content_type="multipart/form-data",
        )

    def test_issue_and_upload_require_persisted_attendance_before_writing(self):
        for issue in (self.issue_generated_certificate, self.upload_certificate):
            with self.subTest(issue=issue.__name__):
                response = issue()

                # Syarat belum terpenuhi -> pesan di halaman, bukan error 400.
                self.assertEqual(response.status_code, 302)
                self.assertEqual(self.collections["certificates"].records, [])
                self.assertEqual(self.files.uploads, [])

    def test_accepted_checked_in_registration_can_receive_generated_certificate(self):
        self.collections["attendance"].records.append({
            "_id": ObjectId(),
            "registration_id": self.registration_id,
        })

        response = self.issue_generated_certificate()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(self.collections["certificates"].records), 1)
        self.assertEqual(len(self.files.uploads), 1)
        self.assertTrue(self.files.uploads[0][0].startswith(b"%PDF-"))
        self.assertEqual(self.files.uploads[0][1], "application/pdf")

    def test_upload_certificate_requires_accepted_checked_in_registration(self):
        self.collections["attendance"].records.append({
            "_id": ObjectId(),
            "registration_id": self.registration_id,
        })

        response = self.upload_certificate()

        self.assertEqual(response.status_code, 302)
        # Unggahan admin hanya menjadikan sertifikat "tertunda" (pending);
        # penerbitan final tetap lewat langkah konfirmasi terpisah.
        self.assertEqual(len(self.collections["pending_certificates"].records), 1)
        self.assertEqual(len(self.collections["certificates"].records), 0)
        self.assertEqual(len(self.files.uploads), 1)
        self.assertTrue(self.files.uploads[0][0].startswith(b"%PDF-"))
        self.assertEqual(self.files.uploads[0][1], "application/pdf")

    def test_non_accepted_registration_cannot_receive_certificate(self):
        for status in ("menunggu", "ditolak"):
            with self.subTest(status=status):
                self.collections["registrations"].records[0]["status"] = status
                self.collections["attendance"].records.append({
                    "_id": ObjectId(),
                    "registration_id": self.registration_id,
                })

                for issue in (self.issue_generated_certificate, self.upload_certificate):
                    with self.subTest(issue=issue.__name__):
                        response = issue()

                        self.assertEqual(response.status_code, 302)
                        self.assertEqual(self.collections["certificates"].records, [])
                        self.assertEqual(self.files.uploads, [])

                self.collections["attendance"].records.clear()


if __name__ == "__main__":
    unittest.main()
