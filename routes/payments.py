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
from routes.notifications import add_notification
from timeutil import now

bp = Blueprint("payments", __name__)
files = GridFS(database, collection="payment_files")
MAX_PHOTO = 5 * 1024 * 1024


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


def _proof_mime(file_obj):
    """Mime-type bukti bayar: metadata (berkas baru) atau field lama `contentType`."""
    metadata = file_obj.metadata or {}
    mime = metadata.get("content_type") or file_obj._file.get("contentType")
    return mime or "image/jpeg"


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
    if event.get("biaya", 0) <= 0:
        flash(_t("msg_payment_not_needed"), "error")
        return redirect(url_for("participants.mine"))
    if registration["status"] == "ditolak":
        flash(_t("msg_registration_not_eligible"), "error")
        return redirect(url_for("participants.mine"))
    old = col("payments").find_one({"registration_id": registration["_id"]})
    if old and old["status"] == "diterima":
        flash(_t("msg_payment_already_verified"), "error")
        return redirect(url_for("participants.mine"))
    photo = request.files.get("bukti")
    if not photo or not photo.filename:
        flash(_t("msg_upload_required"), "error")
        return redirect(url_for("participants.mine"))
    content = photo.stream.read(MAX_PHOTO + 1)
    if len(content) > MAX_PHOTO:
        flash(_t("msg_upload_too_large"), "error")
        return redirect(url_for("participants.mine"))
    if content.startswith(b"\xff\xd8\xff") and photo.filename.lower().endswith((".jpg", ".jpeg")):
        mime = "image/jpeg"
    elif content.startswith(b"\x89PNG\r\n\x1a\n") and photo.filename.lower().endswith(".png"):
        mime = "image/png"
    else:
        flash(_t("msg_upload_format"), "error")
        return redirect(url_for("participants.mine"))
    try:
        with Image.open(BytesIO(content)) as image:
            if image.format != ("PNG" if mime == "image/png" else "JPEG"):
                raise UnidentifiedImageError("format tidak sesuai")
            image.verify()
    except (UnidentifiedImageError, OSError):
        flash(_t("msg_upload_unreadable"), "error")
        return redirect(url_for("participants.mine"))
    file_id = files.put(content, metadata={"content_type": mime})
    try:
        col("payments").update_one({"registration_id": registration["_id"]}, {"$set": {
            "bukti_file_id": file_id, "status": "menunggu", "tanggal_upload": now(),
            "verified_by": None, "verified_at": None}}, upsert=True)
    except Exception:
        files.delete(file_id)
        raise
    if old and old.get("bukti_file_id"):
        files.delete(old["bukti_file_id"])
    event = col("events").find_one({"_id": registration["event_id"]}, {"judul": 1})
    admin_user = col("users").find_one({"role": "admin"})
    if admin_user and event:
        add_notification(admin_user["_id"], "Konfirmasi pembayaran",
                         f"Bukti pembayaran untuk {event['judul']} menunggu verifikasi.",
                         "payment", registration["_id"])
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
    mime = _proof_mime(photo_file)
    return send_file(BytesIO(photo_file.read()), mimetype=mime,
                     download_name="bukti-pembayaran" + (".png" if mime == "image/png" else ".jpg"))


@bp.get("/admin/payments")
@login_required
@role_required("admin")
def payment_list():
    """Verifikasi pembayaran dikelompokkan per kegiatan.

    Tiap kegiatan menampilkan 5 bukti terbaru, bisa diperluas sampai 10,
    sisanya lewat pagination per kegiatan (`?page_<event_id>=N`).
    """
    preview = 5
    per_page = 10

    events = list(col("events").find({}, {"judul": 1, "tanggal": 1, "jenis": 1, "poster": 1}).sort(
        [("tanggal", -1), ("_id", -1)]))

    groups = []
    for event in events:
        registrations = {
            r["_id"]: r for r in col("registrations").find({"event_id": event["_id"]}, {"user_id": 1})
        }
        registration_ids = list(registrations)
        criteria = {"registration_id": {"$in": registration_ids}}
        total = col("payments").count_documents(criteria)
        pages = max(1, (total + per_page - 1) // per_page)
        try:
            page = int(request.args.get(f"page_{event['_id']}", "1"))
        except ValueError:
            abort(400)
        if page < 1 or page > pages:
            page = 1
        items = list(col("payments").find(criteria).sort([("tanggal_upload", -1), ("_id", -1)])
                     .skip((page - 1) * per_page).limit(per_page))
        groups.append({"event": event, "rows": items, "page": page, "pages": pages,
                       "total": total, "preview": preview,
                       "waiting": col("payments").count_documents({**criteria, "status": "menunggu"}),
                       "registrations": registrations})

    rows = [row for group in groups for row in group["rows"]]
    regs = {rid: reg for group in groups for rid, reg in group["registrations"].items()}
    return render_template(
        "payments/list.html",
        groups=groups,
        registrations=regs,
        users={u["_id"]: u for u in col("users").find(
            {"_id": {"$in": [r["user_id"] for r in regs.values()]}}, {"nama": 1})},
    )


@bp.post("/admin/payments/<payment_id>/verify")
@login_required
@role_required("admin")
def verify(payment_id):
    payment = required_record("payments", payment_id)
    status = request.form.get("status")
    if status not in ("diterima", "ditolak"):
        flash(_t("msg_status_invalid"), "error")
        back = request.form.get("back", "").strip()
        if back.startswith("/admin/payments"):
            return redirect(back)
        return redirect(url_for("payments.payment_list"))
    col("payments").update_one({"_id": payment["_id"]}, {"$set": {
        "status": status, "verified_by": ObjectId(current_user.id), "verified_at": now()}})
    flash(_t("msg_payment_updated"), "success")
    # Kembali ke panel kegiatan yang sedang dibuka.
    back = request.form.get("back", "").strip()
    if back.startswith("/admin/payments"):
        return redirect(back)
    return redirect(url_for("payments.payment_list"))
