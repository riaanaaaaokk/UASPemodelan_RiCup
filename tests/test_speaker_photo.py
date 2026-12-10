"""Tes form narasumber: unggah foto, hasil potongan browser, dan validasi."""
import base64
import os
import unittest
from io import BytesIO
from pathlib import Path
from uuid import uuid4

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from bson import ObjectId
from PIL import Image

from routes.master import PHOTO_DIR
from tests.support import Harness


def image_bytes(size=(320, 240), fmt="PNG", color=(37, 99, 235)):
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, fmt)
    return buffer.getvalue()


def data_url(payload, mime="image/png"):
    return "data:%s;base64,%s" % (mime, base64.b64encode(payload).decode())


class SpeakerPhotoFormTests(unittest.TestCase):
    def setUp(self):
        self.admin = {"_id": ObjectId(), "nama": "Admin", "email": "admin@example.test",
                      "password_hash": "x", "role": "admin"}
        self.harness = Harness({"users": [self.admin]})
        self.client = self.harness.client(self.admin)
        self.saved = []

    def tearDown(self):
        for name in self.saved:
            (PHOTO_DIR / name).unlink(missing_ok=True)
        self.harness.stop()

    def speakers(self):
        return list(self.harness.db("speakers").find({}))

    def test_form_renders_identity_and_photo_cards(self):
        response = self.client.get("/admin/speakers/new")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Identitas narasumber", body)
        self.assertIn("Foto narasumber", body)
        self.assertIn("data-crop-stage", body)
        self.assertIn("data-crop-avatar", body)
        self.assertIn('name="foto_data"', body)

    def test_uploaded_file_is_saved_as_square_jpeg(self):
        response = self.client.post(
            "/admin/speakers/new",
            data={"nama": "Narasumber Satu", "institusi": "FST", "jabatan": "Dosen",
                  "profil": "Profil singkat.", "foto": (BytesIO(image_bytes((1000, 600))), "foto.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 302)
        speakers = self.speakers()
        self.assertEqual(len(speakers), 1)
        self.saved.append(speakers[0]["foto"])
        self.assertTrue(speakers[0]["foto"].endswith(".jpg"))
        with Image.open(PHOTO_DIR / speakers[0]["foto"]) as saved:
            self.assertEqual(saved.format, "JPEG")
            # Potongan persegi dari sisi terpendek; tidak diperbesar melebihi aslinya.
            self.assertEqual(saved.size, (600, 600))

    def test_cropped_data_url_from_browser_is_used(self):
        response = self.client.post(
            "/admin/speakers/new",
            data={"nama": "Narasumber Dua", "foto_data": data_url(image_bytes((600, 600)))},
        )
        self.assertEqual(response.status_code, 302)
        speakers = self.speakers()
        self.assertEqual(len(speakers), 1)
        self.saved.append(speakers[0]["foto"])
        self.assertTrue((PHOTO_DIR / speakers[0]["foto"]).exists())

    def test_invalid_or_oversized_photo_is_rejected(self):
        with self.subTest("format tidak dikenal"):
            response = self.client.post(
                "/admin/speakers/new",
                data={"nama": "Narasumber Tiga",
                      "foto_data": data_url(b"bukan gambar")},
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("Format berkas tidak sesuai.".encode(), response.data)
            self.assertEqual(self.speakers(), [])

        with self.subTest("melebihi 5 MB"):
            response = self.client.post(
                "/admin/speakers/new",
                data={"nama": "Narasumber Empat", "foto_data": data_url(b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 10))},
            )
            self.assertEqual(response.status_code, 200)
            self.assertIn("Ukuran foto melebihi batas 5 MB.".encode(), response.data)
            self.assertEqual(self.speakers(), [])

    def test_edit_keeps_existing_photo_when_no_new_file(self):
        name = uuid4().hex + ".jpg"
        Image.new("RGB", (800, 800), (10, 20, 30)).save(PHOTO_DIR / name, "JPEG")
        speaker_id = self.harness.db("speakers").insert_one(
            {"nama": "Narasumber Lama", "foto": name, "institusi": "FST", "jabatan": "", "profil": ""}
        ).inserted_id
        self.saved.append(name)
        response = self.client.post(f"/admin/speakers/{speaker_id}/edit",
                                    data={"nama": "Narasumber Baru", "institusi": "FST"})
        self.assertEqual(response.status_code, 302)
        record = self.harness.db("speakers").find_one({"_id": speaker_id})
        self.assertEqual(record["nama"], "Narasumber Baru")
        self.assertEqual(record["foto"], name)


if __name__ == "__main__":
    unittest.main()
