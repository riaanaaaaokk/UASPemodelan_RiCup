"""Materi narasumber per kegiatan (PDF), disimpan di GridFS."""
from datetime import datetime
from io import BytesIO

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, session, url_for
from flask_login import current_user, login_required
from gridfs import GridFS, NoFile

from db import col, database
from i18n import get_lang, translate
from middleware import role_required
from routes.master import oid, required_record
from timeutil import now

bp = Blueprint("materials", __name__)
files = GridFS(database, collection="material_files")
MAX_MATERIAL = 10 * 1024 * 1024


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


def admin(view):
    return login_required(role_required("admin")(view))


@bp.get("/admin/events/<event_id>/materials")
@admin
def index(event_id):
    event = required_record("events", event_id)
    links = list(col("event_speakers").find({"event_id": event["_id"]}))
    speakers = {s["_id"]: s for s in col("speakers").find({"_id": {"$in": [l["speaker_id"] for l in links]}})}
    items = list(col("materials").find({"event_id": event["_id"]}).sort("tanggal_upload", -1))
    return render_template("materials/list.html", event=event, links=links, speakers=speakers, items=items)


@bp.post("/admin/events/<event_id>/materials")
@admin
def upload(event_id):
    event = required_record("events", event_id)
    tujuan = redirect(url_for("materials.index", event_id=event_id))
    speaker_value = request.form.get("speaker_id", "").strip()
    speaker_id = oid(speaker_value) if speaker_value else None
    if not speaker_id or not col("event_speakers").find_one({"event_id": event["_id"], "speaker_id": speaker_id}):
        flash(_t("msg_material_speaker_required"), "error")
        return tujuan
    title = request.form.get("judul", "").strip()
    uploaded = request.files.get("materi")
    if not title:
        flash(_t("msg_title_required"), "error")
        return tujuan
    if not uploaded or not uploaded.filename:
        flash(_t("msg_upload_required"), "error")
        return tujuan
    if not uploaded.filename.lower().endswith(".pdf"):
        flash(_t("msg_upload_format"), "error")
        return tujuan
    content = uploaded.stream.read(MAX_MATERIAL + 1)
    if len(content) > MAX_MATERIAL:
        flash(_t("msg_upload_too_large"), "error")
        return tujuan
    if not content.startswith(b"%PDF"):
        flash(_t("msg_upload_unreadable"), "error")
        return tujuan
    old = col("materials").find_one({"event_id": event["_id"], "speaker_id": speaker_id})
    file_id = files.put(content, content_type="application/pdf")
    col("materials").replace_one({"event_id": event["_id"], "speaker_id": speaker_id}, {
        "event_id": event["_id"], "speaker_id": speaker_id, "judul": title,
        "file_id": file_id, "tanggal_upload": now()}, upsert=True)
    if old:
        files.delete(old["file_id"])
    flash(_t("msg_material_uploaded"), "success")
    return redirect(url_for("materials.index", event_id=event_id))


@bp.get("/materials/<material_id>/download")
@login_required
def download(material_id):
    material = required_record("materials", material_id)
    if not current_user.is_admin and not col("registrations").find_one(
            {"event_id": material["event_id"], "user_id": ObjectId(current_user.id), "status": "diterima"}):
        abort(403)
    try:
        pdf = files.get(material["file_id"])
    except NoFile:
        abort(404)
    return send_file(BytesIO(pdf.read()), mimetype="application/pdf", as_attachment=True, download_name="materi.pdf")
