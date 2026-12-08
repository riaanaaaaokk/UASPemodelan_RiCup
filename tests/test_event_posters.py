import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from flask import request
from PIL import Image
import app as app_module
import routes.master as master


class EventPosterTests(unittest.TestCase):
    def png_bytes(self):
        image = Image.new("RGB", (4, 3), "navy")
        stream = BytesIO()
        image.save(stream, format="PNG")
        return stream.getvalue()

    def test_poster_is_validated_and_saved_using_its_detected_format(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(master, "EVENT_POSTER_DIR", Path(directory)):
                with app_module.app.test_request_context(
                    "/admin/events/new",
                    method="POST",
                    data={"poster": (BytesIO(self.png_bytes()), "poster.png")},
                    content_type="multipart/form-data",
                ):
                    filename = master.event_poster_from_form()
                    request.close()

                with Image.open(Path(directory) / filename) as saved:
                    self.assertEqual(saved.format, "PNG")
                    self.assertEqual(saved.size, (4, 3))

    def test_missing_poster_preserves_existing_image(self):
        with app_module.app.test_request_context("/admin/events/1/edit", method="POST"):
            self.assertEqual(master.event_poster_from_form("existing.webp"), "existing.webp")
            request.close()

    def test_fake_or_oversized_poster_is_rejected(self):
        with app_module.app.test_request_context(
            "/admin/events/new",
            method="POST",
            data={"poster": (BytesIO(b"not an image"), "poster.png")},
            content_type="multipart/form-data",
        ):
            try:
                # Poster tidak valid ditolak dengan pesan di form, bukan halaman error 400.
                with self.assertRaises(master.PosterTidakValid) as error:
                    master.event_poster_from_form()
                self.assertIn("poster", str(error.exception).lower())
            finally:
                for uploaded in request.files.values():
                    uploaded.close()
                request.close()

        with patch.object(master, "MAX_EVENT_POSTER", 4):
            with app_module.app.test_request_context(
                "/admin/events/new",
                method="POST",
                data={"poster": (BytesIO(b"12345"), "poster.png")},
                content_type="multipart/form-data",
            ):
                try:
                    with self.assertRaises(master.PosterTidakValid) as error:
                        master.event_poster_from_form()
                    self.assertIn("5 MB", str(error.exception))
                finally:
                    for uploaded in request.files.values():
                        uploaded.close()
                    request.close()


if __name__ == "__main__":
    unittest.main()
