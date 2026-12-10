"""Tes integrasi terhadap MongoDB Atlas sungguhan (opt-in).

Tujuan: memastikan dokumen yang dibuat **langsung lewat pymongo** (bukan tiruan)
dapat dibaca aplikasi, dan aksi aplikasi benar-benar menulis ke MongoDB + GridFS,
termasuk kendala index unik yang hanya ada di server sungguhan.

Cara jalan:
    RICUP_LIVE_DB=1 .venv\\Scripts\\python.exe -m unittest tests.test_mongodb_live -v

Seluruh tes memakai database sementara `<MONGO_DB>_livetest` yang dibuat dan
dihapus otomatis. Database kerja tidak pernah disentuh.
"""
import os
import unittest
from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from bson import ObjectId
from gridfs import GridFS
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

import app as app_module
import db as db_module
import routes.documents as documents_routes
import routes.materials as materials_routes
import routes.payments as payments_routes
from init_db import COLLECTIONS

LIVE_ENABLED = os.environ.get("RICUP_LIVE_DB") == "1"


def png_bytes():
    from PIL import Image

    stream = BytesIO()
    Image.new("RGB", (16, 16), (37, 99, 235)).save(stream, format="PNG")
    return stream.getvalue()


def pdf_bytes():
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    stream = BytesIO()
    writer.write(stream)
    return stream.getvalue()


@unittest.skipUnless(LIVE_ENABLED, "set RICUP_LIVE_DB=1 untuk tes MongoDB sungguhan")
class LiveMongoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mongo = MongoClient(db_module.MONGO_URI, serverSelectionTimeoutMS=8000)
        try:
            cls.mongo.admin.command("ping")
        except Exception as exc:  # jaringan/cluster tidak tersedia
            raise unittest.SkipTest(f"MongoDB tidak terjangkau: {exc}")

        cls.db_name = f"{db_module.DB_NAME}_livetest"
        if not cls.db_name.endswith("_livetest"):
            raise RuntimeError("Nama database uji tidak aman untuk dihapus otomatis.")
        cls.db = cls.mongo[cls.db_name]
        cls.mongo.drop_database(cls.db_name)

        # Index resmi (termasuk constraint unik) dibuat ulang di DB uji.
        for name, indexes in COLLECTIONS.items():
            for keys, options in indexes:
                cls.db[name].create_index(keys, **options)

        cls.patches = [
            patch.object(db_module, "database", cls.db),
            patch.object(payments_routes, "files", GridFS(cls.db, collection="payment_files")),
            patch.object(documents_routes, "files", GridFS(cls.db, collection="document_files")),
            patch.object(materials_routes, "files", GridFS(cls.db, collection="material_files")),
        ]
        for active_patch in cls.patches:
            active_patch.start()
        app_module.app.config.update(TESTING=True, SECRET_KEY="test-secret")

    @classmethod
    def tearDownClass(cls):
        for active_patch in reversed(cls.patches):
            active_patch.stop()
        cls.mongo.drop_database(cls.db_name)
        cls.mongo.close()
        db_module._client.close()  # klien global dari db.py ikut ditutup

    def setUp(self):
        for name in COLLECTIONS:
            self.db[name].delete_many({})
        for bucket in ("payment_files", "document_files", "material_files"):
            self.db[f"{bucket}.files"].delete_many({})
            self.db[f"{bucket}.chunks"].delete_many({})
        self.seed()

    # -- data dibuat langsung dengan pymongo --------------------------------
    def seed(self):
        self.admin_id = ObjectId()
        self.user_id = ObjectId()
        self.event_id = ObjectId()
        self.registration_id = ObjectId()

        self.db["users"].insert_many([
            {"_id": self.admin_id, "nama": "Admin Live", "email": "admin@live.test",
             "password_hash": "x", "role": "admin", "nim_nip": "", "no_telp": "",
             "institusi": "FST"},
            {"_id": self.user_id, "nama": "Peserta Live", "email": "peserta@live.test",
             "password_hash": "x", "role": "peserta", "nim_nip": "2026009",
             "no_telp": "0812", "institusi": "Universitas Andalas"},
        ])
        self.db["events"].insert_one({
            "_id": self.event_id, "judul": "Seminar Live MongoDB", "tema": "Uji langsung",
            "deskripsi": "Dokumen dibuat lewat pymongo.", "jenis": "seminar",
            "kategori_id": None, "tanggal": "2026-12-22", "waktu_mulai": "09:00",
            "waktu_selesai": "12:00", "lokasi": "Aula FST", "biaya": 75000, "kuota": 50,
            "created_by": self.admin_id, "created_at": datetime(2026, 12, 1, 8, 0),
        })
        self.db["registrations"].insert_one({
            "_id": self.registration_id, "event_id": self.event_id,
            "user_id": self.user_id, "status": "diterima",
            "tanggal_daftar": datetime(2026, 12, 2, 9, 30),
        })

    def add_payment(self, status="menunggu"):
        payment_id = ObjectId()
        self.db["payments"].insert_one({
            "_id": payment_id, "registration_id": self.registration_id, "status": status,
            "tanggal_upload": datetime(2026, 12, 3, 10, 15), "bukti_file_id": ObjectId(),
        })
        return payment_id

    def add_attendance(self):
        self.db["attendance"].insert_one({
            "_id": ObjectId(), "registration_id": self.registration_id,
            "event_id": self.event_id, "user_id": self.user_id,
            "checked_in_at": datetime(2026, 12, 22, 8, 5, tzinfo=timezone.utc),
            "checked_in_by": self.admin_id,
        })

    def assert_utc_now(self, value, pesan="stempel waktu harus UTC"):
        """Nilai tersimpan BSON = UTC tanpa zona; bandingkan dengan UTC sekarang."""
        self.assertIsInstance(value, datetime)
        self.assertIsNone(value.tzinfo)
        selisih = abs((datetime.now(timezone.utc).replace(tzinfo=None) - value).total_seconds())
        self.assertLess(selisih, 300, pesan)

    # -- klien -------------------------------------------------------------
    def client(self, user_id=None, lang=None):
        client = app_module.app.test_client()
        if user_id is not None:
            with client.session_transaction() as session:
                session["_user_id"] = str(user_id)
                session["_fresh"] = True
                if lang:
                    session["lang"] = lang
        return client

    # -- 1. data langsung terbaca aplikasi ---------------------------------
    def test_direct_inserts_are_readable_by_admin_pages(self):
        self.add_payment()
        admin = self.client(self.admin_id)

        payments_page = admin.get("/admin/payments")
        self.assertEqual(payments_page.status_code, 200)
        body = payments_page.get_data(as_text=True)
        self.assertIn("Seminar Live MongoDB", body)
        self.assertIn("1 perlu verifikasi", body)

        attendance_page = admin.get("/admin/attendance")
        self.assertEqual(attendance_page.status_code, 200)
        self.assertIn("1 belum check-in", attendance_page.get_data(as_text=True))

        registrations_page = admin.get("/admin/registrations")
        self.assertEqual(registrations_page.status_code, 200)
        self.assertIn("Peserta Live", registrations_page.get_data(as_text=True))

    # -- 2. aksi admin menulis ke MongoDB ----------------------------------
    def test_verifying_payment_updates_the_real_document(self):
        payment_id = self.add_payment()
        response = self.client(self.admin_id).post(
            f"/admin/payments/{payment_id}/verify",
            data={"status": "diterima", "back": "/admin/payments"},
        )
        self.assertEqual(response.status_code, 302)

        stored = self.db["payments"].find_one({"_id": payment_id})
        self.assertEqual(stored["status"], "diterima")
        self.assertEqual(stored["verified_by"], self.admin_id)
        self.assert_utc_now(stored["verified_at"], "verified_at harus UTC")

    def test_check_in_writes_utc_timestamp_once(self):
        admin = self.client(self.admin_id)
        for _ in range(2):
            response = admin.post(f"/admin/attendance/{self.registration_id}",
                                  data={"back": "/admin/attendance"})
            self.assertEqual(response.status_code, 302)

        records = list(self.db["attendance"].find({"registration_id": self.registration_id}))
        self.assertEqual(len(records), 1, "index unik attendance.registration_id harus menahan duplikat")
        record = records[0]
        self.assertEqual(record["event_id"], self.event_id)
        self.assertEqual(record["user_id"], self.user_id)
        # BSON menyimpan UTC tanpa zona: pymongo mengembalikan datetime naive (UTC).
        self.assert_utc_now(record["checked_in_at"], "checked_in_at harus UTC")

    # -- 3. GridFS: bukti bayar -------------------------------------------
    def test_payment_proof_upload_and_download_roundtrip(self):
        participant = self.client(self.user_id)
        content = png_bytes()
        response = participant.post(
            f"/registrations/{self.registration_id}/payment",
            data={"bukti": (BytesIO(content), "bukti.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)

        payment = self.db["payments"].find_one({"registration_id": self.registration_id})
        self.assertEqual(payment["status"], "menunggu")
        self.assert_utc_now(payment["tanggal_upload"], "tanggal_upload harus UTC")
        self.assertIsInstance(payment["bukti_file_id"], ObjectId)
        self.assertEqual(GridFS(self.db, collection="payment_files").get(
            payment["bukti_file_id"]).read(), content)

        # Unggah ulang mengganti berkas lama, bukan menumpuk.
        old_file_id = payment["bukti_file_id"]
        participant.post(
            f"/registrations/{self.registration_id}/payment",
            data={"bukti": (BytesIO(png_bytes()), "bukti2.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(self.db["payment_files.files"].count_documents(
            {"_id": old_file_id}), 0)

        photo = self.client(self.admin_id).get(f"/payments/{payment['_id']}/photo")
        self.assertEqual(photo.status_code, 200)
        self.assertEqual(photo.headers["Content-Type"], "image/png")
        self.assertTrue(photo.get_data().startswith(b"\x89PNG"))

    def test_payment_upload_rejects_non_image(self):
        response = self.client(self.user_id).post(
            f"/registrations/{self.registration_id}/payment",
            data={"bukti": (BytesIO(b"bukan gambar"), "bukti.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.db["payments"].find_one(
            {"registration_id": self.registration_id}))

    # -- 4. GridFS: sertifikat --------------------------------------------
    def test_certificate_issue_generates_pdf_and_public_verification(self):
        self.add_attendance()
        admin = self.client(self.admin_id)
        response = admin.post(f"/admin/registrations/{self.registration_id}/certificate",
                              data={"back": "/admin/registrations"})
        self.assertEqual(response.status_code, 302)

        certificate = self.db["certificates"].find_one(
            {"registration_id": self.registration_id})
        self.assertIsNotNone(certificate)
        self.assertTrue(certificate["nomor"].startswith("CERT-"))
        self.assertEqual(certificate["sumber"], "dibuat sistem")
        pdf = GridFS(self.db, collection="document_files").get(certificate["file_id"]).read()
        self.assertTrue(pdf.startswith(b"%PDF"))

        # Penerbitan ulang harus mengganti dokumen yang sama (index unik nomor).
        admin.post(f"/admin/registrations/{self.registration_id}/certificate",
                   data={"back": "/admin/registrations"})
        self.assertEqual(self.db["certificates"].count_documents(
            {"registration_id": self.registration_id}), 1)

        verify = self.client().get(f"/verify/{certificate['kode_verifikasi']}")
        self.assertEqual(verify.status_code, 200)
        self.assertIn("Peserta Live", verify.get_data(as_text=True))

        download = admin.get(f"/certificates/{certificate['_id']}/download")
        self.assertEqual(download.status_code, 200)
        self.assertTrue(download.get_data().startswith(b"%PDF"))

    def test_uploaded_certificate_pdf_is_used_when_issued(self):
        self.add_attendance()
        admin = self.client(self.admin_id)
        uploaded = pdf_bytes()
        response = admin.post(
            f"/admin/registrations/{self.registration_id}/certificate/upload",
            data={"sertifikat": (BytesIO(uploaded), "sertifikat.pdf"),
                  "back": "/admin/registrations"},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        staged = self.db["pending_certificates"].find_one(
            {"registration_id": self.registration_id})
        self.assertEqual(staged["nama_file"], "sertifikat.pdf")

        admin.post(f"/admin/registrations/{self.registration_id}/certificate",
                   data={"back": "/admin/registrations"})
        certificate = self.db["certificates"].find_one(
            {"registration_id": self.registration_id})
        self.assertEqual(certificate["sumber"], "unggahan admin")
        self.assertEqual(self.db["pending_certificates"].count_documents(
            {"registration_id": self.registration_id}), 0)
        self.assertEqual(GridFS(self.db, collection="document_files").get(
            certificate["file_id"]).read(), uploaded)

    def test_certificate_requires_check_in(self):
        response = self.client(self.admin_id).post(
            f"/admin/registrations/{self.registration_id}/certificate",
            data={"back": "/admin/registrations"}, follow_redirects=True)
        self.assertIn("Sertifikat belum bisa diterbitkan", response.get_data(as_text=True))
        self.assertIsNone(self.db["certificates"].find_one(
            {"registration_id": self.registration_id}))

    # -- 5. GridFS: makalah & materi --------------------------------------
    def test_paper_upload_and_download_roundtrip(self):
        participant = self.client(self.user_id)
        content = pdf_bytes()
        response = participant.post(
            f"/registrations/{self.registration_id}/paper",
            data={"judul": "Makalah Uji Langsung", "makalah": (BytesIO(content), "makalah.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)

        paper = self.db["papers"].find_one({"registration_id": self.registration_id})
        self.assertEqual(paper["judul"], "Makalah Uji Langsung")
        download = participant.get(f"/papers/{paper['_id']}/download")
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.get_data(), content)

    def test_material_upload_and_download_roundtrip(self):
        speaker_id = ObjectId()
        self.db["speakers"].insert_one({"_id": speaker_id, "nama": "Narasumber Live",
                                        "institusi": "FST", "jabatan": "Dosen"})
        self.db["event_speakers"].insert_one({
            "_id": ObjectId(), "event_id": self.event_id, "speaker_id": speaker_id,
            "peran": "narasumber"})

        admin = self.client(self.admin_id)
        content = pdf_bytes()
        response = admin.post(
            f"/admin/events/{self.event_id}/materials",
            data={"speaker_id": str(speaker_id), "judul": "Materi Sesi 1",
                  "materi": (BytesIO(content), "materi.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)

        material = self.db["materials"].find_one({"event_id": self.event_id})
        self.assertEqual(material["judul"], "Materi Sesi 1")
        download = admin.get(f"/materials/{material['_id']}/download")
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.get_data(), content)

    # -- 6. Laporan --------------------------------------------------------
    def test_report_export_reflects_mongodb_documents(self):
        from openpyxl import load_workbook

        response = self.client(self.admin_id).get(
            f"/admin/events/{self.event_id}/participants.xlsx")
        self.assertEqual(response.status_code, 200)
        rows = list(load_workbook(BytesIO(response.data), read_only=True).active.values)
        self.assertEqual(rows[0][0], "Nama")
        self.assertEqual(rows[1][0], "Peserta Live")
        self.assertEqual(rows[1][1], "2026009")
        self.assertEqual(rows[1][5], "diterima")

    # -- 7. Constraint yang hanya ada di server sungguhan ------------------
    def test_unique_indexes_reject_duplicate_direct_inserts(self):
        with self.assertRaises(DuplicateKeyError):
            self.db["users"].insert_one({
                "_id": ObjectId(), "nama": "Duplikat", "email": "peserta@live.test",
                "password_hash": "x", "role": "peserta"})

        with self.assertRaises(DuplicateKeyError):
            self.db["registrations"].insert_one({
                "_id": ObjectId(), "event_id": self.event_id, "user_id": self.user_id,
                "status": "menunggu"})

        self.add_attendance()
        with self.assertRaises(DuplicateKeyError):
            self.db["attendance"].insert_one({
                "_id": ObjectId(), "registration_id": self.registration_id,
                "event_id": self.event_id, "user_id": self.user_id,
                "checked_in_at": datetime.now(timezone.utc)})


if __name__ == "__main__":
    unittest.main()
