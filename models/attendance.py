"""Pencatatan check-in peserta pada kegiatan."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from db import col
from timeutil import now


def _object_id(value):
    return value if isinstance(value, ObjectId) else ObjectId(value)


def mark_attendance(registration_id, checked_in_by):
    registration_id = _object_id(registration_id)
    checked_in_by = _object_id(checked_in_by)
    registration = col("registrations").find_one({"_id": registration_id})
    if registration is None:
        raise LookupError("Pendaftaran tidak ditemukan.")
    if registration.get("status") != "diterima":
        raise ValueError("Check-in hanya dapat dilakukan untuk pendaftaran yang diterima.")

    attendance = col("attendance")
    record = {
        "registration_id": registration_id,
        "event_id": registration["event_id"],
        "user_id": registration["user_id"],
        "checked_in_at": now(),
        "checked_in_by": checked_in_by,
    }
    try:
        attendance.update_one(
            {"registration_id": registration_id},
            {"$setOnInsert": record},
            upsert=True,
        )
    except DuplicateKeyError:
        existing = attendance.find_one({"registration_id": registration_id})
        if existing is None:
            raise
        return existing

    existing = attendance.find_one({"registration_id": registration_id})
    if existing is None:
        raise RuntimeError("Data check-in gagal disimpan.")
    return existing


def get_attendance(registration_id):
    return col("attendance").find_one({"registration_id": _object_id(registration_id)})
