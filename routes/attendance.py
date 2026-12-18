"""Halaman admin untuk memantau dan mencatat check-in peserta."""
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from bson import ObjectId
from db import col
from i18n import get_lang, translate
from middleware import role_required
from models.attendance import get_attendance, mark_attendance
from routes.master import required_record

bp = Blueprint("attendance", __name__)


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


def admin(view):
    return login_required(role_required("admin")(view))


@bp.get("/admin/attendance")
@admin
def index():
    """Kehadiran dikelompokkan per kegiatan.

    Tiap kegiatan menampilkan 5 pendaftar terbaru, bisa diperluas sampai 10,
    sisanya lewat pagination per kegiatan (`?page_<event_id>=N`).
    """
    preview = 5
    per_page = 10

    events = list(col("events").find({}, {"judul": 1, "tanggal": 1, "jenis": 1, "poster": 1}).sort(
        [("tanggal", -1), ("_id", -1)]))
    present_by_event = _present_by_event()

    groups = []
    for event in events:
        criteria = {"event_id": event["_id"], "status": "diterima"}
        total = col("registrations").count_documents(criteria)
        pages = max(1, (total + per_page - 1) // per_page)
        try:
            page = int(request.args.get(f"page_{event['_id']}", "1"))
        except ValueError:
            abort(400)
        if page < 1 or page > pages:
            page = 1
        items = list(col("registrations").find(criteria)
                     .sort([("tanggal_daftar", -1), ("_id", -1)])
                     .skip((page - 1) * per_page).limit(per_page))
        groups.append({"event": event, "rows": items, "page": page, "pages": pages,
                       "total": total, "preview": preview,
                       "waiting": max(0, total - present_by_event.get(event["_id"], 0))})

    # Kegiatan yang masih punya peserta belum check-in tampil lebih dulu.
    groups.sort(key=lambda group: group["waiting"], reverse=True)

    rows = [item for group in groups for item in group["rows"]]
    return render_template(
        "attendance/index.html",
        groups=groups,
        users={user["_id"]: user for user in col("users").find(
            {"_id": {"$in": [row["user_id"] for row in rows]}}, {"nama": 1, "email": 1})},
        attendance_by_registration={record["registration_id"]: record for record in col("attendance").find(
            {"registration_id": {"$in": [row["_id"] for row in rows]}})},
    )


def _present_by_event():
    """Jumlah peserta hadir per kegiatan."""
    registration_event = {
        registration["_id"]: registration.get("event_id")
        for registration in col("registrations").find({})
    }
    counts = {}
    for record in col("attendance").find({}):
        event_id = registration_event.get(record.get("registration_id"))
        if event_id is not None:
            counts[event_id] = counts.get(event_id, 0) + 1
    return counts


@bp.post("/admin/attendance/<registration_id>")
@admin
def check_in(registration_id):
    registration = required_record("registrations", registration_id)
    back = request.form.get("back", "").strip()

    def kembali():
        return redirect(back) if back.startswith("/admin/attendance") else redirect(url_for("attendance.index"))

    if registration.get("status") != "diterima":
        flash(_t("msg_attendance_not_accepted"), "error")
        return kembali()

    already_checked_in = get_attendance(registration["_id"]) is not None
    try:
        mark_attendance(registration["_id"], ObjectId(current_user.id))
    except ValueError:
        flash(_t("msg_registration_not_eligible"), "error")
        return kembali()
    flash(
        _t("msg_checkin_exists") if already_checked_in else _t("msg_checkin_saved"),
        "success",
    )
    # Kembali ke panel kegiatan yang sedang dibuka.
    return kembali()
