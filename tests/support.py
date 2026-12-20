"""Perkakas uji: basis data tiruan (mirip Mongo) dan klien Flask yang sudah login.

Semua tes berjalan tanpa MongoDB sungguhan. Modul ini mengganti `col` di setiap
modul yang memakainya dengan `FakeDB`, sehingga tidak ada satu pun kueri yang
menyentuh database asli.

Catatan: `core.db` ikut di-patch. Shim `db.py` hanya mengimpor ulang nama pada
saat impor, jadi tanpa ini `db.col` akan kembali menunjuk koleksi asli.
"""
import importlib
import os
import re
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("MONGO_URI", "mongodb://127.0.0.1:27017/test")

from bson import ObjectId

import app as app_module
from models.user import User

# Modul yang menyimpan referensi `col` sendiri (`from db import col`).
COL_MODULES = (
    "app",
    "db",
    "core.db",
    "models.user",
    "models.attendance",
    "routes.auth",
    "routes.home",
    "routes.master",
    "routes.participants",
    "routes.payments",
    "routes.documents",
    "routes.notifications",
    "routes.reviews",
    "routes.reports",
    "routes.materials",
    "routes.attendance",
)

_MISSING = object()


def oid(value):
    return value if isinstance(value, ObjectId) else ObjectId(str(value))


def _sort_key(value):
    """None selalu di belakang, nilai lain dibandingkan apa adanya."""
    return (value is None, value)


class Cursor(list):
    """Cursor tiruan: sort, skip, dan limit yang cukup untuk kueri aplikasi."""

    def sort(self, keys, direction=1):
        keys = keys if isinstance(keys, list) else [(keys, direction)]
        for field, order in reversed(list(keys)):
            self[:] = sorted(self, key=lambda item: _sort_key(item.get(field)),
                             reverse=order < 0)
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

    # -- baca ---------------------------------------------------------------
    def find(self, query=None, projection=None):
        query = query or {}
        rows = [dict(record) for record in self.records if self._matches(record, query)]
        if projection:
            rows = [self._project(row, projection) for row in rows]
        return Cursor(rows)

    def find_one(self, query=None, projection=None):
        return next(iter(self.find(query, projection)), None)

    def count_documents(self, query=None):
        return sum(1 for record in self.records if self._matches(record, query or {}))

    def distinct(self, field, query=None):
        values = []
        for record in self.find(query or {}):
            value = record.get(field)
            if value not in values:
                values.append(value)
        return values

    # -- tulis --------------------------------------------------------------
    def insert_one(self, document):
        record = dict(document)
        record.setdefault("_id", ObjectId())
        self.records.append(record)
        return SimpleNamespace(inserted_id=record["_id"])

    def insert_many(self, documents):
        return SimpleNamespace(inserted_ids=[self.insert_one(document).inserted_id
                                            for document in documents])

    def update_one(self, query, update, upsert=False):
        record = next((item for item in self.records if self._matches(item, query)), None)
        if record is None:
            if not upsert:
                return SimpleNamespace(matched_count=0, modified_count=0, upserted_id=None)
            record = {key: value for key, value in query.items()
                      if not isinstance(value, dict)}
            record.setdefault("_id", ObjectId())
            record.update(update.get("$setOnInsert", {}))
            record.update(update.get("$set", {}))
            self.records.append(record)
            return SimpleNamespace(matched_count=0, modified_count=0,
                                   upserted_id=record["_id"])
        self._apply_update(record, update)
        return SimpleNamespace(matched_count=1, modified_count=1, upserted_id=None)

    def update_many(self, query, update, upsert=False):
        matched = [item for item in self.records if self._matches(item, query)]
        if not matched and upsert:
            return self.update_one(query, update, upsert=True)
        for record in matched:
            self._apply_update(record, update)
        return SimpleNamespace(matched_count=len(matched), modified_count=len(matched),
                               upserted_id=None)

    def _apply_update(self, record, update):
        for operator, fields in update.items():
            if operator == "$set":
                record.update(fields)
            elif operator == "$setOnInsert":
                continue
            elif operator == "$unset":
                for field in fields:
                    record.pop(field, None)
            elif operator == "$inc":
                for field, amount in fields.items():
                    record[field] = record.get(field, 0) + amount
            elif operator == "$push":
                for field, value in fields.items():
                    record.setdefault(field, []).append(value)
            elif operator == "$addToSet":
                for field, value in fields.items():
                    record.setdefault(field, [])
                    if value not in record[field]:
                        record[field].append(value)
            else:
                raise AssertionError(f"Operator update belum didukung: {operator}")

    def replace_one(self, query, document):
        for index, record in enumerate(self.records):
            if self._matches(record, query):
                self.records[index] = dict(document)
                return SimpleNamespace(matched_count=1, modified_count=1)
        return SimpleNamespace(matched_count=0, modified_count=0)

    def delete_one(self, query):
        for index, record in enumerate(self.records):
            if self._matches(record, query):
                del self.records[index]
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    def delete_many(self, query):
        keep = [record for record in self.records if not self._matches(record, query)]
        deleted = len(self.records) - len(keep)
        self.records = keep
        return SimpleNamespace(deleted_count=deleted)

    # -- pencocokan kueri ---------------------------------------------------
    @classmethod
    def _matches(cls, record, query):
        for key, expected in query.items():
            if key == "$or":
                if not any(cls._matches(record, part) for part in expected):
                    return False
                continue
            value = record.get(key)
            if isinstance(expected, dict):
                if not cls._matches_operators(value, expected):
                    return False
            elif isinstance(value, list):
                if expected not in value:
                    return False
            elif value != expected:
                return False
        return True

    @staticmethod
    def _matches_operators(value, expected):
        options = expected.get("$options", "")
        for operator, operand in expected.items():
            if operator == "$options":
                continue
            if operator == "$in":
                if value not in operand:
                    return False
            elif operator == "$nin":
                if value in operand:
                    return False
            elif operator == "$ne":
                if value == operand:
                    return False
            elif operator == "$regex":
                flags = re.IGNORECASE if "i" in options else 0
                if not re.search(operand, str(value or ""), flags):
                    return False
            elif operator == "$exists":
                if (value is not None) != bool(operand):
                    return False
            elif operator in ("$gte", "$lte", "$gt", "$lt"):
                if value is None:
                    return False
                if operator == "$gte" and not value >= operand:
                    return False
                if operator == "$lte" and not value <= operand:
                    return False
                if operator == "$gt" and not value > operand:
                    return False
                if operator == "$lt" and not value < operand:
                    return False
            else:
                raise AssertionError(f"Operator kueri belum didukung: {operator}")
        return True

    @staticmethod
    def _project(record, projection):
        include = {key for key, value in projection.items() if value and key != "_id"}
        if include:
            projected = {key: value for key, value in record.items() if key in include}
            if projection.get("_id", 1) and "_id" in record:
                projected.setdefault("_id", record["_id"])
            return projected
        drop = {key for key, value in projection.items() if not value}
        return {key: value for key, value in record.items() if key not in drop}


class FakeDB:
    """Pengganti `db.col`: callable yang mengembalikan koleksi tiruan."""

    def __init__(self, collections=None):
        self.collections = {
            name: Collection(records) if not isinstance(records, Collection) else records
            for name, records in (collections or {}).items()
        }

    def __call__(self, name):
        return self.collections.setdefault(name, Collection())

    def __getitem__(self, name):
        return self(name)


class Harness:
    """Pasang FakeDB + klien Flask untuk satu tes."""

    def __init__(self, collections=None):
        self.db = FakeDB(collections)
        self.patches = []
        for name in COL_MODULES:
            module = importlib.import_module(name)
            if hasattr(module, "col"):
                self.patches.append(patch.object(module, "col", self.db))
        self.patches.append(patch.object(app_module, "get_user_by_id", self.get_user_by_id))
        app_module.app.config.update(TESTING=True, SECRET_KEY="test-secret")
        for active_patch in self.patches:
            active_patch.start()

    def stop(self):
        for active_patch in reversed(self.patches):
            active_patch.stop()

    def get_user_by_id(self, user_id):
        record = self.db("users").find_one({"_id": oid(user_id)}) if user_id else None
        return User(record) if record else None

    def client(self, user=None, lang=None):
        client = app_module.app.test_client()
        if user is not None:
            with client.session_transaction() as session:
                session["_user_id"] = str(user["_id"])
                session["_fresh"] = True
                if lang:
                    session["lang"] = lang
        return client

    def record(self, collection, record_id):
        return self.db(collection).find_one({"_id": oid(record_id)})


def demo_data():
    """Data contoh: satu kegiatan berantrean, satu selesai, satu tanpa bukti."""
    from datetime import datetime

    ids = {name: ObjectId() for name in (
        "admin", "peserta1", "peserta2", "peserta3",
        "kategori_seminar", "kategori_konferensi",
        "event_queue", "event_done", "event_empty",
        "reg1", "reg2", "reg3", "reg4", "reg5", "reg6", "peserta4",
        "pay1", "pay2", "pay3", "pay4", "attendance1",
    )}

    users = [
        {"_id": ids["admin"], "nama": "Admin FST", "email": "admin@example.test",
         "password_hash": "x", "role": "admin", "nim_nip": "1978", "no_telp": "",
         "institusi": "FST"},
        {"_id": ids["peserta1"], "nama": "Bagas Nugroho", "email": "bagas@example.test",
         "password_hash": "x", "role": "peserta", "nim_nip": "2026001", "no_telp": "",
         "institusi": "Universitas Andalas"},
        {"_id": ids["peserta2"], "nama": "Ayu Prameswari", "email": "ayu@example.test",
         "password_hash": "x", "role": "peserta", "nim_nip": "2026002", "no_telp": "",
         "institusi": "Universitas Andalas"},
        {"_id": ids["peserta3"], "nama": "Citra Halimah", "email": "citra@example.test",
         "password_hash": "x", "role": "peserta", "nim_nip": "2026003", "no_telp": "",
         "institusi": "Universitas Andalas"},
        # Belum punya pendaftaran: dipakai tes alur "Daftar kegiatan".
        {"_id": ids["peserta4"], "nama": "Dewi Lestari", "email": "dewi@example.test",
         "password_hash": "x", "role": "peserta", "nim_nip": "2026004", "no_telp": "",
         "institusi": "Universitas Andalas"},
    ]

    categories = [
        {"_id": ids["kategori_seminar"], "nama": "Seminar Nasional", "jenis": "seminar"},
        {"_id": ids["kategori_konferensi"], "nama": "Konferensi", "jenis": "konferensi"},
    ]

    events = [
        {"_id": ids["event_queue"], "judul": "Seminar Antrean", "tema": "Tema",
         "deskripsi": "Kegiatan contoh.", "jenis": "seminar",
         "kategori_id": ids["kategori_seminar"], "tanggal": "2026-12-22",
         "waktu_mulai": "09:00", "waktu_selesai": "12:00",
         "lokasi": "Aula FST", "biaya": 75000, "kuota": 50},
        {"_id": ids["event_done"], "judul": "Konferensi Selesai", "tema": "Tema",
         "deskripsi": "Kegiatan contoh.", "jenis": "konferensi",
         "kategori_id": ids["kategori_konferensi"], "tanggal": "2026-12-20",
         "waktu_mulai": "08:30", "waktu_selesai": "16:00",
         "lokasi": "Gedung Serbaguna", "biaya": 150000, "kuota": 100},
        {"_id": ids["event_empty"], "judul": "Webinar Tanpa Bukti", "tema": "Tema",
         "deskripsi": "Kegiatan contoh.", "jenis": "webinar", "kategori_id": None,
         "tanggal": "2026-12-09", "waktu_mulai": "13:00", "waktu_selesai": "15:00",
         "lokasi": "https://meet.example.test", "biaya": 0, "kuota": 0},
    ]

    registrations = [
        {"_id": ids["reg1"], "event_id": ids["event_queue"], "user_id": ids["peserta1"],
         "status": "diterima", "tanggal_daftar": datetime(2026, 12, 1, 8, 0)},
        {"_id": ids["reg2"], "event_id": ids["event_queue"], "user_id": ids["peserta2"],
         "status": "diterima", "tanggal_daftar": datetime(2026, 12, 2, 8, 0)},
        {"_id": ids["reg3"], "event_id": ids["event_queue"], "user_id": ids["peserta3"],
         "status": "diterima", "tanggal_daftar": datetime(2026, 12, 3, 8, 0)},
        {"_id": ids["reg4"], "event_id": ids["event_done"], "user_id": ids["peserta1"],
         "status": "diterima", "tanggal_daftar": datetime(2026, 12, 4, 8, 0)},
        {"_id": ids["reg5"], "event_id": ids["event_empty"], "user_id": ids["peserta2"],
         "status": "diterima", "tanggal_daftar": datetime(2026, 12, 5, 8, 0)},
        {"_id": ids["reg6"], "event_id": ids["event_done"], "user_id": ids["peserta3"],
         "status": "menunggu", "tanggal_daftar": datetime(2026, 12, 6, 8, 0)},
    ]

    payments = [
        {"_id": ids["pay1"], "registration_id": ids["reg1"], "status": "menunggu",
         "tanggal_upload": datetime(2026, 12, 8, 12, 0), "bukti_file_id": ObjectId()},
        {"_id": ids["pay2"], "registration_id": ids["reg2"], "status": "menunggu",
         "tanggal_upload": datetime(2026, 12, 8, 11, 0), "bukti_file_id": ObjectId()},
        {"_id": ids["pay3"], "registration_id": ids["reg3"], "status": "diterima",
         "tanggal_upload": datetime(2026, 12, 8, 10, 0), "bukti_file_id": ObjectId()},
        {"_id": ids["pay4"], "registration_id": ids["reg4"], "status": "diterima",
         "tanggal_upload": datetime(2026, 12, 8, 9, 0), "bukti_file_id": ObjectId()},
    ]

    attendance = [
        {"_id": ids["attendance1"], "registration_id": ids["reg4"],
         "checked_in_at": datetime(2026, 12, 20, 7, 33), "checked_in_by": ids["admin"]},
    ]

    collections = {
        "users": users,
        "categories": categories,
        "events": events,
        "registrations": registrations,
        "payments": payments,
        "attendance": attendance,
    }
    return collections, ids
