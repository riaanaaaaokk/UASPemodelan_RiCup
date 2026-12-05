import os
import unittest
from io import BytesIO
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

import app as app_module
import routes.master as master
import routes.reports as reports
from bson import ObjectId
from models.user import User
from openpyxl import load_workbook


class Cursor(list):
    def sort(self, key, direction=1):
        keys = key if isinstance(key, list) else [(key, direction)]
        for field, order in reversed(keys):
            self[:] = sorted(self, key=lambda item: item.get(field), reverse=order < 0)
        return self

    def skip(self, count):
        self[:] = self[count:]
        return self

    def limit(self, count):
        self[:] = self[:count]
        return self


class Collection:
    def __init__(self, records=()):
        self.records = list(records)

    def find(self, query=None, projection=None):
        query = query or {}
        records = [record for record in self.records if self._matches(record, query)]
        if projection and any(value for value in projection.values()):
            fields = {key for key, value in projection.items() if value}
            records = [{key: value for key, value in record.items()
                        if key in fields or key == "_id"} for record in records]
        return Cursor(records)

    def find_one(self, query=None, projection=None):
        return next(iter(self.find(query, projection)), None)

    def count_documents(self, query=None):
        return len(self.find(query))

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


class ReportRouteTests(unittest.TestCase):
    def setUp(self):
        self.event_id = ObjectId()
        self.admin_id = ObjectId()
        self.user_id = ObjectId()
        self.event = {"_id": self.event_id, "judul": "Seminar Uji"}
        self.collections = {
            "categories": Collection(),
            "events": Collection(),
            "notifications": Collection(),
            "registrations": Collection([
                {"_id": ObjectId(), "event_id": self.event_id, "user_id": self.user_id,
                 "status": "diterima", "tanggal_daftar": "2026-01-02"},
            ]),
            "users": Collection([
                {"_id": self.user_id, "nama": "Peserta Uji", "nim_nip": "U-1",
                 "email": "peserta@example.test", "no_telp": "0812", "institusi": "Kampus",
                 "password_hash": "not-needed"},
            ]),
        }
        self.client = app_module.app.test_client()
        self.patches = [
            patch.object(master, "col", self.col),
            patch.object(reports, "col", self.col),
            patch.object(reports, "required_record", self.required_record),
            patch.object(app_module, "col", self.col),
            patch.object(app_module, "get_user_by_id", self.get_user_by_id),
        ]
        for active_patch in self.patches:
            active_patch.start()
        with self.client.session_transaction() as session:
            session["_user_id"] = str(self.admin_id)
            session["_fresh"] = True

    def tearDown(self):
        for active_patch in reversed(self.patches):
            active_patch.stop()

    def col(self, name):
        return self.collections.get(name, Collection())

    def required_record(self, name, record_id):
        if name == "events" and str(self.event_id) == str(record_id):
            return self.event
        raise AssertionError(f"Unexpected record lookup: {name}")

    def get_user_by_id(self, user_id):
        if str(self.admin_id) == str(user_id):
            return User({"_id": self.admin_id, "nama": "Admin", "email": "admin@example.test",
                         "password_hash": "not-needed", "role": "admin"})
        return None

    def test_report_page_renders_registrants(self):
        response = self.client.get(f"/admin/events/{self.event_id}/report")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Seminar Uji", response.data)
        self.assertIn(b"Peserta Uji", response.data)
        self.assertIn(b"U-1", response.data)

    def test_export_contains_registrants(self):
        response = self.client.get(f"/admin/events/{self.event_id}/participants.xlsx")

        self.assertEqual(response.status_code, 200)
        workbook = load_workbook(BytesIO(response.data), read_only=True)
        rows = list(workbook.active.values)
        self.assertEqual(rows[1], ("Peserta Uji", "U-1", "peserta@example.test",
                                   "0812", "Kampus", "diterima"))

    def test_event_list_uses_translated_labels(self):
        with self.client.session_transaction() as session:
            session["lang"] = "en"

        response = self.client.get("/events")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Events", response.data)
        self.assertIn(b"Title", response.data)
        self.assertIn(b"events found.", response.data)
        for key in (b"events_page_title", b"events_filter_title",
                    b"events_search", b"events_result_count", b"events_no_results"):
            self.assertNotIn(key, response.data)
