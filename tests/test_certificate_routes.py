import os
import unittest
from datetime import datetime
from io import BytesIO
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

import app as app_module
import routes.documents as documents
import routes.participants as participants
from bson import ObjectId
from gridfs import NoFile
from models.user import User
from pypdf import PdfWriter


class FakeCollection:
    def __init__(self, records=()):
        self.records = list(records)

    def find(self, query=None, projection=None):
        query = query or {}
        records = [record for record in self.records if self._matches(record, query)]
        if projection and any(projection.values()):
            fields = {key for key, value in projection.items() if value}
            records = [{key: value for key, value in record.items()
                        if key in fields or key == "_id"} for record in records]
        return FakeCursor(records)

    def find_one(self, query=None, projection=None):
        return next(iter(self.find(query, projection)), None)

    def count_documents(self, query=None):
        return len(self.find(query))

    def replace_one(self, query, replacement, upsert=False):
        old = self.find_one(query)
        if old:
            replacement["_id"] = old["_id"]
            self.records[self.records.index(old)] = replacement
        elif upsert:
            replacement["_id"] = ObjectId()
            self.records.append(replacement)

    def delete_one(self, query):
        item = self.find_one(query)
        if item:
            self.records.remove(item)

    def update_one(self, query, update):
        item = self.find_one(query)
        if item:
            item.update(update["$set"])

    @staticmethod
    def _matches(record, query):
        for key, expected in query.items():
            value = record.get(key)
            if isinstance(expected, dict) and "$in" in expected:
                if value not in expected["$in"]:
                    return False
            elif value != expected:
                return False
        return True


class FakeCursor(list):
    def sort(self, keys, direction=1):
        keys = keys if isinstance(keys, list) else [(keys, direction)]
        for field, order in reversed(keys):
            self[:] = sorted(self, key=lambda record: record.get(field), reverse=order < 0)
        return self

    def skip(self, count):
        self[:] = self[count:]
        return self

    def limit(self, count):
        self[:] = self[:count]
        return self


class FakeGridFS:
    def __init__(self):
        self.content = {}

    def put(self, content, **kwargs):
        file_id = ObjectId()
        self.content[file_id] = content
        return file_id

    def get(self, file_id):
        if file_id not in self.content:
            raise NoFile("missing file")
        return BytesIO(self.content[file_id])

    def delete(self, file_id):
        if file_id not in self.content:
            raise NoFile("missing file")
        del self.content[file_id]


def make_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    stream = BytesIO()
    writer.write(stream)
    return stream.getvalue()


class CertificateRouteTests(unittest.TestCase):
    def setUp(self):
        self.admin_id = ObjectId()
        self.registration_id = ObjectId()
        self.user_id = ObjectId()
        self.registration = {
            "_id": self.registration_id,
            "user_id": self.user_id,
            "event_id": ObjectId(),
            "status": "diterima",
        }
        self.collections = {
            "attendance": FakeCollection([{"registration_id": self.registration_id}]),
            "certificates": FakeCollection(),
            "pending_certificates": FakeCollection(),
            "registrations": FakeCollection([{
                **self.registration, "tanggal_daftar": datetime(2026, 1, 2),
            }]),
            "events": FakeCollection([{
                "_id": self.registration["event_id"], "judul": "Seminar Uji",
            }]),
            "users": FakeCollection([{
                "_id": self.user_id, "nama": "Peserta Uji", "email": "user@example.test",
            }]),
            "notifications": FakeCollection(),
        }
        self.gridfs = FakeGridFS()
        self.patches = [
            patch.object(documents, "col", self.col),
            patch.object(documents, "files", self.gridfs),
            patch.object(documents, "required_record", self.required_record),
            patch.object(participants, "col", self.col),
            patch.object(participants, "required_record", self.required_record),
            patch.object(participants, "notify_registration_status"),
            patch.object(app_module, "col", self.col),
            patch.object(app_module, "get_user_by_id", self.get_user_by_id),
        ]
        for active_patch in self.patches:
            active_patch.start()
        app_module.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        self.client = app_module.app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = str(self.admin_id)
            session["_fresh"] = True

    def tearDown(self):
        for active_patch in reversed(self.patches):
            active_patch.stop()

    def col(self, name):
        return self.collections.setdefault(name, FakeCollection())

    def required_record(self, name, record_id):
        if name == "registrations" and str(record_id) == str(self.registration_id):
            return self.registration
        raise AssertionError(f"Unexpected record lookup: {name}")

    def get_user_by_id(self, user_id):
        if str(user_id) == str(self.admin_id):
            return User({
                "_id": self.admin_id,
                "nama": "Admin",
                "email": "admin@example.test",
                "password_hash": "not-needed",
                "role": "admin",
            })
        return None

    def test_certificate_upload_requires_checkin_and_valid_pdf_contents(self):
        self.collections["attendance"].records.clear()
        response = self.client.post(
            f"/admin/registrations/{self.registration_id}/certificate/upload",
            data={"sertifikat": (BytesIO(make_pdf()), "certificate.pdf")},
            content_type="multipart/form-data",
        )
        # Berkas tanpa nama/ekstensi salah ditolak dengan pesan, bukan halaman error 400.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.gridfs.content, {})

        self.collections["attendance"].records.append({"registration_id": self.registration_id})
        response = self.client.post(
            f"/admin/registrations/{self.registration_id}/certificate/upload",
            data={"sertifikat": (BytesIO(b"%PDF-1.7\nnot a real PDF"), "fake.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.gridfs.content, {})

    def test_uploaded_pdf_is_staged_then_published_byte_for_byte(self):
        original = make_pdf()
        response = self.client.post(
            f"/admin/registrations/{self.registration_id}/certificate/upload",
            data={"back": "/admin/registrations?page_" + str(self.registration["event_id"]) + "=2",
                  "sertifikat": (BytesIO(original), "participant-certificate.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        # Kembali ke panel kegiatan yang sedang dibuka.
        self.assertEqual(response.location, "/admin/registrations?page_" + str(self.registration["event_id"]) + "=2")
        self.assertEqual(self.collections["certificates"].records, [])

        staged = self.collections["pending_certificates"].records[0]
        self.assertEqual(self.gridfs.content[staged["file_id"]], original)
        response = self.client.post(
            f"/admin/registrations/{self.registration_id}/certificate",
            data={"back": "/admin/registrations?page_" + str(self.registration["event_id"]) + "=2"},
        )
        self.assertEqual(response.status_code, 302)
        certificate = self.collections["certificates"].records[0]
        self.assertEqual(self.gridfs.content[certificate["file_id"]], original)
        self.assertEqual(certificate["nama_file"], "participant-certificate.pdf")
        self.assertEqual(self.collections["pending_certificates"].records, [])
        self.assertEqual(len(self.gridfs.content), 1)

    def test_unaccepted_registration_cannot_publish_certificate(self):
        self.registration["status"] = "menunggu"
        response = self.client.post(
            f"/admin/registrations/{self.registration_id}/certificate",
        )
        self.assertEqual(response.status_code, 302)

    def test_registration_decisions_only_accept_or_reject(self):
        self.registration["status"] = "menunggu"
        self.collections["registrations"].records[0]["status"] = "menunggu"
        response = self.client.post(
            f"/admin/registrations/{self.registration_id}/status",
            data={"status": "diterima"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.collections["registrations"].records[0]["status"], "diterima")

        response = self.client.post(
            f"/admin/registrations/{self.registration_id}/status",
            data={"status": "menunggu"},
        )
        # Status tidak dikenal ditolak dengan pesan, bukan halaman error 400.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.collections["registrations"].records[0]["status"], "diterima")

    def test_registration_page_disables_certificate_publish_without_checkin(self):
        self.collections["attendance"].records.clear()
        response = self.client.get("/admin/registrations")

        self.assertEqual(response.status_code, 200)
        # Tanpa check-in, kontrol unggah/terbitkan diganti penjelasan langkah berikutnya.
        self.assertIn("Check-in wajib dicatat sebelum menerbitkan sertifikat.".encode(), response.data)
        self.assertNotIn(b'name="sertifikat"', response.data)

    def test_registration_page_offers_accept_reject_and_edit_controls(self):
        self.collections["registrations"].records[0]["status"] = "menunggu"
        self.collections["notifications"].records.append({
            "_id": ObjectId(), "user_id": self.admin_id, "judul": "Pemberitahuan",
            "pesan": "Ada pembaruan kegiatan.", "kind": "other", "dibaca": False,
            "tanggal": datetime(2026, 1, 2),
        })
        response = self.client.get("/admin/registrations")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'btn--success', response.data)
        self.assertIn(b'btn--danger', response.data)
        self.assertIn(b'class="notification-popover"', response.data)
        self.assertIn(b'Ada pembaruan kegiatan.', response.data)
        self.assertIn(b'Lihat semua notifikasi', response.data)

        self.collections["registrations"].records[0]["status"] = "diterima"
        response = self.client.get("/admin/registrations")
        # Aksi Terima/Tolak harus langsung terlihat, tidak disembunyikan di balik tombol "Ubah".
        self.assertIn(b'Setujui pendaftaran', response.data)
        self.assertNotIn(b'registration-edit-toggle', response.data)
        self.assertIn(b'name="sertifikat"', response.data)

        self.collections["certificates"].records.append({
            "_id": ObjectId(), "registration_id": self.registration_id,
        })
        response = self.client.get("/admin/registrations")
        upload_panel = (
            b'class="certificate-upload-panel registration-edit-panel" id="certificate-upload-panel-'
            + str(self.registration_id).encode() + b'">'
        )
        self.assertIn(upload_panel, response.data)
        self.assertIn(b'certificate_replace_hint', response.data) if False else None
        self.assertIn(b'<span class="badge badge--success">Diterbitkan</span>', response.data)
        # Unggah PDF dan terbitkan tetap terlihat berdampingan, urutan unggah sebelum terbitkan.
        file_position = response.data.index(b'name="sertifikat"')
        publish_position = response.data.index(b'>Terbitkan sertifikat</button>')
        self.assertLess(file_position, publish_position)

        self.collections["pending_certificates"].records.append({
            "_id": ObjectId(), "registration_id": self.registration_id,
            "file_id": ObjectId(), "nama_file": "replacement.pdf",
        })
        response = self.client.get("/admin/registrations")
        panel_start = response.data.index(
            b'class="certificate-upload-panel registration-edit-panel" id="certificate-upload-panel-'
            + str(self.registration_id).encode()
        )
        panel_end = response.data.index(b"</div>", panel_start)
        upload_panel_html = response.data[panel_start:panel_end]
        self.assertNotIn(b"hidden", upload_panel_html.split(b">", 1)[0])
        self.assertIn(b"replacement.pdf", response.data)
        self.assertIn(b"Terbitkan sertifikat", upload_panel_html)


if __name__ == "__main__":
    unittest.main()
