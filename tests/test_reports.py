import os
import re
import unittest
from datetime import date, timedelta
from io import BytesIO
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

import app as app_module
import routes.master as master
import routes.notifications as notifications
import routes.participants as participants
import routes.reports as reports
import routes.home as home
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

    def insert_one(self, record):
        self.records.append(record)

    def delete_one(self, query):
        record = self.find_one(query)
        if record:
            self.records.remove(record)

    def delete_many(self, query):
        for record in list(self.find(query)):
            self.records.remove(record)

    def count_documents(self, query=None):
        return len(self.find(query))

    @staticmethod
    def _matches(record, query):
        for key, expected in query.items():
            if key == "$or":
                if not any(Collection._matches(record, condition) for condition in expected):
                    return False
                continue
            value = record.get(key)
            if isinstance(expected, dict):
                if "$regex" in expected:
                    flags = re.IGNORECASE if expected.get("$options") == "i" else 0
                    if not re.search(expected["$regex"], str(value or ""), flags):
                        return False
                if "$in" in expected and value not in expected["$in"]:
                    return False
                if "$gte" in expected and value < expected["$gte"]:
                    return False
                if "$lte" in expected and value > expected["$lte"]:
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
        self.assertIn(b"Faculty of Science and Technology", response.data)
        self.assertIn(b"Search event title", response.data)
        self.assertIn(b"events found.", response.data)
        for key in (b"events_page_title", b"events_filter_title",
                    b"events_search", b"events_result_count", b"events_no_results"):
            self.assertNotIn(key, response.data)

    def test_issued_certificates_mark_event_complete_and_remove_it_from_upcoming(self):
        registration = self.collections["registrations"].records[0]
        self.event.update({"tanggal": "2027-01-01", "jenis": "seminar"})
        self.collections["events"].records.append(self.event)
        self.collections["certificates"] = Collection([
            {"registration_id": registration["_id"]},
        ])
        with patch.object(home, "col", self.col):
            upcoming = home._upcoming("2026-12-01")

        overview = reports.admin_overview("2026-12-01")

        self.assertEqual(upcoming, [])
        self.assertEqual(overview["rows"][0]["state"], "selesai")

    def test_participant_hides_their_certified_event_before_others_receive_certificates(self):
        registration = self.collections["registrations"].records[0]
        other_registration = {
            "_id": ObjectId(), "event_id": self.event_id, "user_id": ObjectId(),
            "status": "diterima",
        }
        self.event.update({"tanggal": "2027-01-01", "jenis": "seminar"})
        self.collections["events"].records.append(self.event)
        self.collections["registrations"].records.append(other_registration)
        self.collections["certificates"] = Collection([
            {"registration_id": registration["_id"]},
        ])
        with patch.object(home, "col", self.col):
            self.assertEqual(len(home._upcoming("2026-12-01")), 1)
            self.assertEqual(home._upcoming("2026-12-01", registration["user_id"]), [])
            self.assertEqual(len(home._upcoming("2026-12-01", other_registration["user_id"])), 1)

    def test_my_registrations_hides_past_and_certified_events(self):
        past_event_id, current_event_id, certified_event_id = ObjectId(), ObjectId(), ObjectId()
        past_registration_id, current_registration_id, certified_registration_id = (
            ObjectId(), ObjectId(), ObjectId())
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        self.collections["events"] = Collection([
            {"_id": past_event_id, "judul": "Seminar Lama", "tanggal": yesterday,
             "jenis": "seminar", "biaya": 0},
            {"_id": current_event_id, "judul": "Seminar Mendatang", "tanggal": tomorrow,
             "jenis": "seminar", "biaya": 0},
            {"_id": certified_event_id, "judul": "Seminar Bersertifikat", "tanggal": tomorrow,
             "jenis": "seminar", "biaya": 0},
            {"_id": ObjectId(), "judul": "Makalah Hari Ini", "tanggal": date.today().isoformat(),
             "jenis": "konferensi", "biaya": 0},
        ])
        self.collections["registrations"] = Collection([
            {"_id": past_registration_id, "event_id": past_event_id, "user_id": self.user_id,
             "status": "diterima", "tanggal_daftar": "2026-12-01"},
            {"_id": current_registration_id, "event_id": current_event_id, "user_id": self.user_id,
             "status": "diterima", "tanggal_daftar": "2026-12-02"},
            {"_id": ObjectId(), "event_id": self.collections["events"].records[-1]["_id"], "user_id": self.user_id,
             "status": "diterima", "tanggal_daftar": "2026-12-04"},
        ])
        self.collections["certificates"] = Collection([
            {"registration_id": certified_registration_id},
        ])
        participant = User({
            "_id": self.user_id, "nama": "Peserta Uji", "email": "peserta@example.test",
            "password_hash": "not-needed", "role": "peserta",
        })
        with self.client.session_transaction() as session:
            session["_user_id"] = str(self.user_id)
        with patch.object(app_module, "get_user_by_id", return_value=participant), \
                patch.object(participants, "col", self.col):
            response = self.client.get("/my-registrations")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Seminar Mendatang", response.data)
        self.assertIn(b"Makalah Hari Ini", response.data)
        self.assertIn(b'action="/registrations/' + str(self.collections["registrations"].records[-1]["_id"]).encode() + b'/paper"', response.data)
        self.assertNotIn(b"Seminar Lama", response.data)
        self.assertNotIn(b"Seminar Bersertifikat", response.data)
        self.assertNotIn(b'class="primary-nav"', response.data)
        self.assertNotIn(b'class="site-brand"', response.data)

    def test_event_delete_notifies_registrants_and_preserves_their_records(self):
        self.collections["events"].records.append(self.event)
        self.collections["registrations"].records.append({
            "_id": ObjectId(), "event_id": self.event_id, "user_id": self.user_id,
            "status": "diterima", "tanggal_daftar": "2026-01-03",
        })
        self.collections["notifications"] = Collection()
        with patch.object(notifications, "col", self.col), \
                patch.object(master, "delete_event_poster"):
            response = self.client.post(f"/admin/events/{self.event_id}/delete")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.collections["events"].records, [])
        self.assertEqual(len(self.collections["registrations"].records), 2)
        self.assertEqual(len(self.collections["notifications"].records), 1)
        cancellation = self.collections["notifications"].records[0]
        self.assertEqual(cancellation["kind"], "event_cancelled")
        self.assertEqual(cancellation["reference_id"], self.event_id)

    def test_user_list_searches_and_sorts_only_participants(self):
        self.collections["users"] = Collection([
            {"_id": ObjectId(), "role": "peserta", "nama": "Adit",
             "nim_nip": "A-1", "email": "adit@example.test", "no_telp": "0811",
             "institusi": "Study Center"},
            {"_id": ObjectId(), "role": "peserta", "nama": "Berta",
             "nim_nip": "B-1", "email": "berta@example.test", "no_telp": "0812",
             "institusi": "Study Center"},
            {"_id": ObjectId(), "role": "peserta", "nama": "Zahra",
             "nim_nip": "Z-1", "email": "zahra@example.test", "no_telp": "0813",
             "institusi": "Other Campus"},
            {"_id": self.admin_id, "role": "admin", "nama": "Admin",
             "nim_nip": "-", "email": "admin@example.test", "no_telp": "-",
             "institusi": "-"},
        ])
        with patch.object(participants, "col", self.col):
            response = self.client.get(
                "/admin/participants?q=study&sort_by=nama&sort_order=desc"
            )

        self.assertEqual(response.status_code, 200)
        self.assertLess(response.data.index(b"Berta"), response.data.index(b"Adit"))
        self.assertNotIn(b"Zahra", response.data)
        self.assertNotIn(b"admin@example.test", response.data)
        self.assertIn(b'class="btn--danger participant-delete__button"', response.data)
        self.assertIn(b'<svg viewBox="0 0 24 24"', response.data)
        self.assertNotIn(b'class="primary-nav"', response.data)
        self.assertNotIn(b'class="site-brand"', response.data)
        self.assertIn(b'class="notification-menu"', response.data)

    def test_guest_auth_pages_use_top_navigation_without_sidebar(self):
        with self.client.session_transaction() as session:
            session.clear()

        for path in ("/login", "/register"):
            with self.subTest(path=path):
                response = self.client.get(path)

                self.assertEqual(response.status_code, 200)
                self.assertIn(b'class="primary-nav"', response.data)
                self.assertIn(b'Fakultas Sains dan Teknologi', response.data)
                self.assertIn(b'href="/events"', response.data)
                self.assertNotIn(b'<aside class="sidebar"', response.data)
                self.assertIn(b'class="auth-card"', response.data)
