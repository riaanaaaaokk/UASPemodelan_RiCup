"""Halaman admin untuk memantau dan mencatat check-in peserta."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from bson import ObjectId
from db import col
from middleware import role_required
from models.attendance import get_attendance, mark_attendance
from routes.master import required_record

bp = Blueprint("attendance", __name__)


def admin(view):
    return login_required(role_required("admin")(view))


@bp.get("/admin/attendance")
@admin
def index():
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        abort(400)
    if page < 1:
        abort(400)

    criteria = {"status": "diterima"}
    total = col("registrations").count_documents(criteria)
    registrations = list(
        col("registrations").find(criteria)
        .sort([("tanggal_daftar", -1), ("_id", -1)])
        .skip((page - 1) * 10)
        .limit(10)
    )
    registration_ids = [registration["_id"] for registration in registrations]
    users = {
        user["_id"]: user
        for user in col("users").find(
            {"_id": {"$in": [registration["user_id"] for registration in registrations]}},
            {"nama": 1, "email": 1},
        )
    }
    events = {
        event["_id"]: event
        for event in col("events").find(
            {"_id": {"$in": [registration["event_id"] for registration in registrations]}},
            {"judul": 1},
        )
    }
    attendance_by_registration = {
        record["registration_id"]: record
        for record in col("attendance").find({"registration_id": {"$in": registration_ids}})
    }
    return render_template(
        "attendance/index.html",
        items=registrations,
        users=users,
        events=events,
        attendance_by_registration=attendance_by_registration,
        page=page,
        pages=(total + 9) // 10,
    )


@bp.post("/admin/attendance/<registration_id>")
@admin
def check_in(registration_id):
    try:
        page = int(request.form.get("page", "1"))
    except ValueError:
        abort(400)
    if page < 1:
        abort(400)

    registration = required_record("registrations", registration_id)
    if registration.get("status") != "diterima":
        abort(400)

    already_checked_in = get_attendance(registration["_id"]) is not None
    try:
        mark_attendance(registration["_id"], ObjectId(current_user.id))
    except ValueError:
        abort(400)
    flash(
        "Check-in sudah tercatat sebelumnya." if already_checked_in else "Check-in berhasil dicatat.",
        "success",
    )
    return redirect(url_for("attendance.index", page=page))
