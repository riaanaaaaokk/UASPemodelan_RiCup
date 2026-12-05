import os
import unittest
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from bson import ObjectId

import models.attendance as attendance
from init_db import COLLECTIONS


class FakeCollection:
    def __init__(self, records=()):
        self.records = list(records)

    def find_one(self, query):
        return next(
            (record for record in self.records
             if all(record.get(key) == value for key, value in query.items())),
            None,
        )

    def update_one(self, query, update, upsert=False):
        if self.find_one(query) is None and upsert:
            self.records.append({"_id": ObjectId(), **update["$setOnInsert"]})


class AttendanceTests(unittest.TestCase):
    def setUp(self):
        self.registration_id = ObjectId()
        self.event_id = ObjectId()
        self.user_id = ObjectId()
        self.checker_id = ObjectId()
        self.registrations = FakeCollection([{
            "_id": self.registration_id,
            "event_id": self.event_id,
            "user_id": self.user_id,
            "status": "diterima",
        }])
        self.attendance_records = FakeCollection()
        self.collections = {
            "registrations": self.registrations,
            "attendance": self.attendance_records,
        }
        self.patch = patch.object(attendance, "col", self.col)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def col(self, name):
        return self.collections[name]

    def test_mark_attendance_records_check_in_once_for_accepted_registration(self):
        first = attendance.mark_attendance(self.registration_id, self.checker_id)
        original_time = first["checked_in_at"]
        second = attendance.mark_attendance(str(self.registration_id), ObjectId())

        self.assertEqual(len(self.attendance_records.records), 1)
        self.assertEqual(second["registration_id"], self.registration_id)
        self.assertEqual(second["event_id"], self.event_id)
        self.assertEqual(second["user_id"], self.user_id)
        self.assertEqual(second["checked_in_by"], self.checker_id)
        self.assertEqual(second["checked_in_at"], original_time)
        self.assertIs(attendance.get_attendance(self.registration_id), second)

    def test_mark_attendance_rejects_unaccepted_registration(self):
        self.registrations.records[0]["status"] = "menunggu"

        with self.assertRaisesRegex(ValueError, "pendaftaran yang diterima"):
            attendance.mark_attendance(self.registration_id, self.checker_id)

        self.assertEqual(self.attendance_records.records, [])

    def test_mark_attendance_rejects_unknown_registration(self):
        with self.assertRaisesRegex(LookupError, "tidak ditemukan"):
            attendance.mark_attendance(ObjectId(), self.checker_id)

    def test_attendance_indexes_are_unique_per_registration_and_queryable_by_event(self):
        self.assertEqual(
            COLLECTIONS["attendance"],
            [
                ([("registration_id", 1)], {"unique": True}),
                ([("event_id", 1)], {}),
            ],
        )


if __name__ == "__main__":
    unittest.main()
