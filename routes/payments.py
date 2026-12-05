"""Bukti pembayaran foto, disimpan privat di MongoDB GridFS."""
from datetime import datetime
from io import BytesIO

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, session, url_for
from flask_login import current_user, login_required
from gridfs import GridFS, NoFile
from PIL import Image, UnidentifiedImageError

from db import col, database
from i18n import get_lang, translate
from middleware import role_required
from routes.master import required_record

bp = Blueprint("payments", __name__)
files = GridFS(database, collection="payment_files")
MAX_PHOTO = 5 * 1024 * 1024


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


def owner_or_admin(payment):
    registration = required_record("registrations", str(payment["registration_id"]))
    if not current_user.is_admin and registration["user_id"] != ObjectId(current_user.id):
        abort(403)
    return registration


@bp.post("/registrations/<registration_id>/payment")
@login_required
def upload(registration_id):
    if current_user.role != "peserta":
        abort(403)
    registration = required_record("registrations", registration_id)
    if registration["user_id"] != ObjectId(current_user.id):
        abort(403)
    event = required_record("events", str(registration["event_id"]))
    if event.get("biaya", 0) <= 0 or registration["status"] == "ditolak":
        abort(400)
    old = col("payments").find_one({"registration_id": registration["_id"]})
    if old and old["status"] == "diterima":
        abort(400)
    photo = request.files.get("bukti")
    if not photo or not photo.filename:
        abort(400)
    content = photo.stream.read(MAX_PHOTO + 1)
    if len(content) > MAX_PHOTO:
        abort(413)
    if content.startswith(b"\xff\xd8\xff") and photo.filename.lower().endswith((".jpg", ".jpeg")):
        mime = "image/jpeg"
    elif content.startswith(b"\x89PNG\r\n\x1a\n") and photo.filename.lower().endswith(".png"):
        mime = "image/png"
    else:
        abort(400)
    try:
        with Image.open(BytesIO(content)) as image:
            if image.format != ("PNG" if mime == "image/png" else "JPEG"):
                abort(400)
            image.verify()
    except (UnidentifiedImageError, OSError):
        abort(400)
    file_id = files.put(content, content_type=mime)
    try:
        col("payments").update_one({"registration_id": registration["_id"]}, {"$set": {
            "bukti_file_id": file_id, "status": "menunggu", "tanggal_upload": datetime.now(),
            "verified_by": None, "verified_at": None}}, upsert=True)
    except Exception:
        files.delete(file_id)
        raise
    if old and old.get("bukti_file_id"):
        files.delete(old["bukti_file_id"])
    flash(_t("msg_payment_upload_success"), "success")
    return redirect(url_for("participants.mine"))


@bp.get("/payments/<payment_id>/photo")
@login_required
def photo(payment_id):
    payment = required_record("payments", payment_id)
    owner_or_admin(payment)
    try:
        photo_file = files.get(payment["bukti_file_id"])
    except (NoFile, KeyError):
        abort(404)
    return send_file(BytesIO(photo_file.read()), mimetype=photo_file.content_type,
                     download_name="bukti-pembayaran" + (".png" if photo_file.content_type == "image/png" else ".jpg"))


@bp.get("/admin/payments")
@login_required
@role_required("admin")
def payment_list():
    items = list(col("payments").find().sort("tanggal_upload", -1))
    registrations = {r["_id"]: r for r in col("registrations").find({"_id": {"$in": [p["registration_id"] for p in items]}})}
    users = {u["_id"]: u for u in col("users").find({"_id": {"$in": [r["user_id"] for r in registrations.values()]}}, {"nama": 1})}
    events = {e["_id"]: e for e in col("events").find({"_id": {"$in": [r["event_id"] for r in registrations.values()]}}, {"judul": 1})}
    return render_template("payments/list.html", items=items, registrations=registrations, users=users, events=events)


@bp.post("/admin/payments/<payment_id>/verify")
@login_required
@role_required("admin")
def verify(payment_id):
    payment = required_record("payments", payment_id)
    status = request.form.get("status")
    if status not in ("diterima", "ditolak"):
        abort(400)
    col("payments").update_one({"_id": payment["_id"]}, {"$set": {
        "status": status, "verified_by": ObjectId(current_user.id), "verified_at": datetime.now()}})
    flash(_t("msg_payment_updated"), "success")
    return redirect(url_for("payments.payment_list"))
