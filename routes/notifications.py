"""Notifikasi perubahan status dan pengingat kegiatan H-1."""
from datetime import date, datetime, timedelta

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, session, url_for
from flask_login import current_user, login_required

from db import col
from i18n import get_lang, translate
from timeutil import now

bp = Blueprint("notifications", __name__)


def notification_target(item, is_admin):
    """Tentukan halaman tujuan saat notifikasi diklik.

    Admin diarahkan ke halaman verifikasi terkait, peserta ke halaman
    riwayat/pendaftaran miliknya. Mengembalikan None jika tidak ada tujuan.
    """
    kind = item.get("kind")
    if is_admin:
        if kind == "registration":
            return url_for("participants.registrations")
        if kind == "payment":
            return url_for("payments.payment_list")
        if kind in ("reminder", "event_cancelled"):
            reference_id = item.get("reference_id")
            return (url_for("master.event_detail", event_id=reference_id)
                    if reference_id else url_for("master.events"))
        if kind == "registration_status" and item.get("reference_id"):
            return url_for("documents.ticket", registration_id=item["reference_id"])
        return None

    if kind == "registration_status":
        reference_id = item.get("reference_id")
        if reference_id:
            return url_for("documents.ticket", registration_id=reference_id)
        return url_for("participants.mine")
    if kind == "reminder":
        reference_id = item.get("reference_id")
        return (url_for("master.event_detail", event_id=reference_id)
                if reference_id else url_for("participants.mine"))
    if kind == "event_cancelled":
        return url_for("participants.mine")
    return None


def attach_targets(items, is_admin):
    for item in items:
        item["target_url"] = notification_target(item, is_admin)
    return items


def localize_notification(item, lang):
    """Translate recognized generated notifications without changing stored documents."""
    title = item["judul"]
    message = item["pesan"]
    if lang == "en":
        kind = item.get("kind")
        if kind == "reminder":
            prefix, suffix = "Kegiatan ", " berlangsung besok."
            if message.startswith(prefix) and message.endswith(suffix):
                event = message[len(prefix):-len(suffix)]
                title = translate("event_reminder_title", lang)
                message = translate("event_reminder_message", lang, event=event)
        elif kind == "registration":
            prefix, suffix = "Pendaftaran baru untuk ", "."
            if message.startswith(prefix) and message.endswith(suffix):
                event = message[len(prefix):-len(suffix)]
                title = translate("new_registration_title", lang)
                message = translate("new_registration_message", lang, event=event)
        elif kind == "registration_status":
            prefix = "Pendaftaran untuk "
            event_and_status, separator, status = message.rpartition(" sekarang ")
            if message.startswith(prefix) and separator and status.endswith("."):
                event = event_and_status[len(prefix):]
                status = status[:-1]
                title = translate("registration_status_title", lang)
                message = translate("registration_status_message", lang, event=event,
                                    status=translate(status, lang))
        elif kind == "payment":
            prefix, suffix = "Bukti pembayaran untuk ", " menunggu verifikasi."
            if message.startswith(prefix) and message.endswith(suffix):
                event = message[len(prefix):-len(suffix)]
                title = translate("payment_title", lang)
                message = translate("payment_message", lang, event=event)
        elif kind == "event_cancelled":
            prefix, suffix = "Kegiatan ", " dibatalkan."
            if message.startswith(prefix) and message.endswith(suffix):
                event = message[len(prefix):-len(suffix)]
                title = translate("event_cancelled_title", lang)
                message = translate("event_cancelled_message", lang, event=event)
    item["display_title"] = title
    item["display_message"] = message
    return item


def add_notification(user_id, title, message, kind, reference_id=None):
    col("notifications").insert_one({"user_id": ObjectId(user_id), "kind": kind, "pesan": message,
                                      "judul": title, "dibaca": False, "tanggal": now(),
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
    items = [localize_notification(item, get_lang(session)) for item in items]
    attach_targets(items, current_user.is_admin)
    # Membuka daftar tidak lagi menandai semua dibaca; status berubah saat notifikasi diklik.
    return render_template("notifications/list.html", items=items)


@bp.get("/notifications/<notification_id>/open")
@login_required
def open_notification(notification_id):
    """Tandai satu notifikasi dibaca lalu arahkan ke halaman terkait."""
    from bson.errors import InvalidId

    try:
        oid = ObjectId(notification_id)
    except (InvalidId, TypeError):
        abort(404)
    item = col("notifications").find_one({"_id": oid, "user_id": ObjectId(current_user.id)})
    if not item:
        abort(404)
    col("notifications").update_one({"_id": oid}, {"$set": {"dibaca": True}})
    target = notification_target(item, current_user.is_admin)
    if not target:
        flash(translate("msg_notification_no_target", get_lang(session)), "info")
        return redirect(url_for("notifications.index"))
    return redirect(target)


@bp.post("/notifications/read-all")
@login_required
def read_all():
    col("notifications").update_many({"user_id": ObjectId(current_user.id), "dibaca": False}, {"$set": {"dibaca": True}})
    return redirect(url_for("notifications.index"))
