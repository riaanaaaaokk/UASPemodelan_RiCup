import os
import unittest
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

import app as app_module
import routes.attendance as attendance_routes
import routes.master as master
from bson import ObjectId
import models.attendance as attendance_model
from models.user import User


class Cursor(list):
    def sort(self, keys, direction=1):
        keys = keys if isinstance(keys, list) else [(keys, direction)]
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
            records = [
                {key: value for key, value in record.items() if key in fields or key == "_id"}
                for record in records
            ]
        return Cursor(records)

    def find_one(self, query=None):
        return next(iter(self.find(query)), None)

    def count_documents(self, query=None):
        return len(self.find(query))

    def update_one(self, query, update, upsert=False):
        if self.find_one(query) is None and upsert:
            self.records.append({"_id": ObjectId(), **update["$setOnInsert"]})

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


class AttendanceRouteTests(unittest.TestCase):
    def setUp(self):
        self.admin_id = ObjectId()
        self.registration_id = ObjectId()
        self.event_id = ObjectId()
        self.user_id = ObjectId()
        self.collections = {
            "attendance": Collection(),
            "events": Collection([{"_id": self.event_id, "judul": "Seminar Uji"}]),
            "notifications": Collection(),
            "registrations": Collection([{
                "_id": self.registration_id,
                "event_id": self.event_id,
                "user_id": self.user_id,
                "status": "diterima",
                "tanggal_daftar": "2026-01-02",
            }]),
            "users": Collection([
                {"_id": self.admin_id, "nama": "Admin", "email": "admin@example.test"},
                {"_id": self.user_id, "nama": "Peserta Uji", "email": "peserta@example.test"},
            ]),
        }
        self.patches = [
            patch.object(attendance_routes, "col", self.col),
            patch.object(attendance_routes, "required_record", self.required_record),
            patch.object(attendance_model, "col", self.col),
            patch.object(master, "col", self.col),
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
        return self.collections.setdefault(name, Collection())

    def required_record(self, name, record_id):
        from routes.master import oid

        record = self.col(name).find_one({"_id": oid(record_id)})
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

    def test_admin_can_view_attendance_and_check_in_accepted_registration(self):
        response = self.client.get("/admin/attendance")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Seminar Uji", response.data)
        self.assertIn(b"Peserta Uji", response.data)
        self.assertIn(b"Belum check-in", response.data)

        response = self.client.post(
            f"/admin/attendance/{self.registration_id}",
            data={"page": "1"},
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Check-in berhasil dicatat.", response.data)
        self.assertIn(b"Sudah hadir", response.data)
        self.assertEqual(len(self.collections["attendance"].records), 1)

        response = self.client.post(
            f"/admin/attendance/{self.registration_id}",
            data={"page": "1"},
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Check-in sudah tercatat sebelumnya.", response.data)
        self.assertEqual(len(self.collections["attendance"].records), 1)


if __name__ == "__main__":
    unittest.main()
