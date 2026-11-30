"""Notifikasi perubahan status dan pengingat kegiatan H-1."""
from datetime import date, datetime, timedelta

from bson import ObjectId
from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from db import col

bp = Blueprint("notifications", __name__)


def add_notification(user_id, title, message, kind, reference_id=None):
    col("notifications").insert_one({"user_id": ObjectId(user_id), "kind": kind, "pesan": message,
                                      "judul": title, "dibaca": False, "tanggal": datetime.now(),
                                      "reference_id": reference_id})


def remind_tomorrow(user_id):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    registrations = col("registrations").find({"user_id": ObjectId(user_id), "status": "diterima"})
    event_ids = [item["event_id"] for item in registrations]
    for event in col("events").find({"_id": {"$in": event_ids}, "tanggal": tomorrow}):
        if not col("notifications").find_one({"user_id": ObjectId(user_id), "kind": "reminder",
                                               "reference_id": event["_id"]}):
            add_notification(user_id, "Pengingat kegiatan", f"Kegiatan {event['judul']} berlangsung besok.",
                             "reminder", event["_id"])


def notify_registration_status(registration, status):
    event = col("events").find_one({"_id": registration["event_id"]}, {"judul": 1})
    if event:
        add_notification(registration["user_id"], "Status pendaftaran berubah",
                         f"Pendaftaran untuk {event['judul']} sekarang {status}.",
                         "registration_status", registration["_id"])


@bp.get("/notifications")
@login_required
def index():
    remind_tomorrow(current_user.id)
    items = col("notifications").find({"user_id": ObjectId(current_user.id)}).sort("tanggal", -1).limit(50)
    col("notifications").update_many({"user_id": ObjectId(current_user.id), "dibaca": False}, {"$set": {"dibaca": True}})
    return render_template("notifications/list.html", items=items)


@bp.post("/notifications/read-all")
@login_required
def read_all():
    col("notifications").update_many({"user_id": ObjectId(current_user.id), "dibaca": False}, {"$set": {"dibaca": True}})
    return redirect(url_for("notifications.index"))
