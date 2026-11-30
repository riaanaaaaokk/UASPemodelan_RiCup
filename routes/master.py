"""Master data kegiatan: kategori, kegiatan, narasumber, panitia dan rundown."""
import re
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from pymongo.errors import DuplicateKeyError

from db import col
from middleware import role_required

bp = Blueprint("master", __name__)
PHOTO_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "speakers"


def oid(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        abort(404)


def required_record(name, value):
    record = col(name).find_one({"_id": oid(value)})
    if not record:
        abort(404)
    return record


def admin(view):
    return login_required(role_required("admin")(view))


def positive_cost(value):
    try:
        cost = int(value)
        if cost < 0:
            raise ValueError
        return cost
    except ValueError:
        return None


@bp.get("/admin/categories")
@admin
def categories():
    return render_template("master/categories.html", items=col("categories").find().sort("nama", 1))


@bp.post("/admin/categories")
@admin
def category_add():
    name = request.form.get("nama", "").strip()
    if not name:
        abort(400)
    try:
        col("categories").insert_one({"nama": name})
    except DuplicateKeyError:
        flash("Kategori sudah ada.", "error")
    return redirect(url_for("master.categories"))


@bp.post("/admin/categories/<category_id>/edit")
@admin
def category_edit(category_id):
    item = required_record("categories", category_id)
    name = request.form.get("nama", "").strip()
    if not name:
        abort(400)
    try:
        col("categories").update_one({"_id": item["_id"]}, {"$set": {"nama": name}})
    except DuplicateKeyError:
        flash("Kategori sudah ada.", "error")
    return redirect(url_for("master.categories"))


@bp.post("/admin/categories/<category_id>/delete")
@admin
def category_delete(category_id):
    item = required_record("categories", category_id)
    if col("events").find_one({"kategori_id": item["_id"]}):
        flash("Kategori masih digunakan kegiatan.", "error")
    else:
        col("categories").delete_one({"_id": item["_id"]})
    return redirect(url_for("master.categories"))


@bp.get("/events")
def events():
    title = request.args.get("judul", "").strip()[:100]
    category_id = request.args.get("kategori", "").strip()
    date_start = request.args.get("dari", "").strip()
    date_end = request.args.get("sampai", "").strip()
    speaker = request.args.get("narasumber", "").strip()[:100]
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        abort(400)
    if page < 1:
        abort(400)
    criteria = {}
    if title:
        criteria["judul"] = {"$regex": re.escape(title), "$options": "i"}
    if category_id:
        criteria["kategori_id"] = oid(category_id)
    dates = {}
    for value, operator in ((date_start, "$gte"), (date_end, "$lte")):
        if value:
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError:
                abort(400)
            dates[operator] = value
    if dates:
        criteria["tanggal"] = dates
    if speaker:
        people = [p["_id"] for p in col("speakers").find({"nama": {"$regex": re.escape(speaker), "$options": "i"}}, {"_id": 1})]
        linked = col("event_speakers").distinct("event_id", {"speaker_id": {"$in": people}, "peran": "narasumber"})
        criteria["_id"] = {"$in": linked}

    total = col("events").count_documents(criteria)
    size = 10
    items = list(col("events").find(criteria).sort([("tanggal", 1), ("_id", 1)]).skip((page - 1) * size).limit(size))
    names = {c["_id"]: c["nama"] for c in col("categories").find()}
    for item in items:
        item["kategori_nama"] = names.get(item.get("kategori_id"), "-")
    filters = {key: value for key, value in (("judul", title), ("kategori", category_id),
               ("dari", date_start), ("sampai", date_end), ("narasumber", speaker)) if value}
    return render_template("master/events.html", items=items, filters=filters,
                           categories=col("categories").find().sort("nama", 1),
                           page=page, pages=(total + size - 1) // size, total=total)


@bp.route("/admin/events/new", methods=["GET", "POST"])
@admin
def event_add():
    if request.method == "POST":
        data = event_form()
        if data is not None:
            data["created_by"] = oid(current_user.id)
            data["created_at"] = datetime.now()
            result = col("events").insert_one(data)
            return redirect(url_for("master.event_detail", event_id=result.inserted_id))
    return render_template("master/event_form.html", item=None, categories=col("categories").find())


def event_form():
    form = request.form
    category = required_record("categories", form.get("kategori_id"))
    cost = positive_cost(form.get("biaya", "0"))
    title = form.get("judul", "").strip()
    date = form.get("tanggal", "")
    start = form.get("waktu_mulai", "")
    end = form.get("waktu_selesai", "")
    kind = form.get("jenis", "")
    try:
        datetime.strptime(date, "%Y-%m-%d")
        datetime.strptime(start, "%H:%M")
        datetime.strptime(end, "%H:%M")
    except ValueError:
        abort(400)
    if not title or cost is None or kind not in ("seminar", "workshop", "webinar", "konferensi") or start >= end:
        abort(400)
    return {
        "judul": title, "tema": form.get("tema", "").strip(),
        "deskripsi": form.get("deskripsi", "").strip(), "jenis": kind,
        "kategori_id": category["_id"], "tanggal": date,
        "waktu_mulai": start, "waktu_selesai": end,
        "lokasi": form.get("lokasi", "").strip(), "biaya": cost,
    }


@bp.get("/events/<event_id>")
def event_detail(event_id):
    event = required_record("events", event_id)
    category = col("categories").find_one({"_id": event.get("kategori_id")})
    links = list(col("event_speakers").find({"event_id": event["_id"]}))
    speakers = {p["_id"]: p for p in col("speakers").find()}
    sessions = list(col("sessions").find({"event_id": event["_id"]}).sort("waktu_mulai", 1))
    committee = list(col("committees").find({"event_id": event["_id"]}))
    reviews = list(col("reviews").find({"event_id": event["_id"]}).sort("tanggal", -1))
    reviewers = {user["_id"]: user for user in col("users").find({"_id": {"$in": [r["user_id"] for r in reviews]}}, {"nama": 1})}
    can_review = current_user.is_authenticated and not current_user.is_admin and bool(col("registrations").find_one(
        {"event_id": event["_id"], "user_id": ObjectId(current_user.id), "status": "diterima"}))
    return render_template("master/event_detail.html", event=event,
                           category=category, links=links, speakers=speakers,
                           sessions=sessions, committee=committee, reviews=reviews, reviewers=reviewers,
                           can_review=can_review, average=(sum(r["rating"] for r in reviews) / len(reviews) if reviews else None))


@bp.route("/admin/events/<event_id>/edit", methods=["GET", "POST"])
@admin
def event_edit(event_id):
    item = required_record("events", event_id)
    if request.method == "POST":
        col("events").update_one({"_id": item["_id"]}, {"$set": event_form()})
        return redirect(url_for("master.event_detail", event_id=event_id))
    return render_template("master/event_form.html", item=item, categories=col("categories").find())


@bp.post("/admin/events/<event_id>/delete")
@admin
def event_delete(event_id):
    item = required_record("events", event_id)
    if col("registrations").find_one({"event_id": item["_id"]}):
        flash("Kegiatan masih memiliki pendaftar.", "error")
    else:
        for name in ("event_speakers", "sessions", "committees", "reviews"):
            col(name).delete_many({"event_id": item["_id"]})
        col("events").delete_one({"_id": item["_id"]})
    return redirect(url_for("master.events"))


@bp.get("/admin/speakers")
@admin
def speaker_list():
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        abort(400)
    if page < 1:
        abort(400)
    total = col("speakers").count_documents({})
    items = col("speakers").find().sort([("nama", 1), ("_id", 1)]).skip((page - 1) * 10).limit(10)
    return render_template("master/speakers.html", items=items, page=page,
                           pages=(total + 9) // 10)


def photo_from_form(previous=None):
    photo = request.files.get("foto")
    if not photo or not photo.filename:
        return previous
    # Header diperiksa agar file dengan ekstensi palsu tidak langsung diterima.
    header = photo.stream.read(12)
    photo.stream.seek(0)
    ext = ".png" if header.startswith(b"\x89PNG\r\n\x1a\n") else ".jpg" if header.startswith(b"\xff\xd8\xff") else None
    if ext is None or not photo.filename.lower().endswith((".jpg", ".jpeg", ".png")):
        abort(400)
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    filename = uuid4().hex + ext
    photo.save(PHOTO_DIR / filename)
    return filename


def speaker_form(previous=None):
    name = request.form.get("nama", "").strip()
    if not name:
        abort(400)
    return {"nama": name, "foto": photo_from_form(previous),
            "institusi": request.form.get("institusi", "").strip(),
            "jabatan": request.form.get("jabatan", "").strip(),
            "profil": request.form.get("profil", "").strip()}


@bp.route("/admin/speakers/new", methods=["GET", "POST"])
@admin
def speaker_add():
    if request.method == "POST":
        col("speakers").insert_one(speaker_form())
        return redirect(url_for("master.speaker_list"))
    return render_template("master/speaker_form.html", item=None)


@bp.route("/admin/speakers/<speaker_id>/edit", methods=["GET", "POST"])
@admin
def speaker_edit(speaker_id):
    item = required_record("speakers", speaker_id)
    if request.method == "POST":
        data = speaker_form(item.get("foto"))
        col("speakers").update_one({"_id": item["_id"]}, {"$set": data})
        if item.get("foto") and data["foto"] != item["foto"]:
            (PHOTO_DIR / item["foto"]).unlink(missing_ok=True)
        return redirect(url_for("master.speaker_list"))
    return render_template("master/speaker_form.html", item=item)


@bp.post("/admin/speakers/<speaker_id>/delete")
@admin
def speaker_delete(speaker_id):
    item = required_record("speakers", speaker_id)
    col("event_speakers").delete_many({"speaker_id": item["_id"]})
    col("sessions").update_many({"speaker_id": item["_id"]}, {"$set": {"speaker_id": None}})
    col("sessions").update_many({"moderator_id": item["_id"]}, {"$set": {"moderator_id": None}})
    col("speakers").delete_one({"_id": item["_id"]})
    if item.get("foto"):
        (PHOTO_DIR / item["foto"]).unlink(missing_ok=True)
    return redirect(url_for("master.speaker_list"))


@bp.post("/admin/events/<event_id>/speakers")
@admin
def assign_speaker(event_id):
    required_record("events", event_id)
    person = required_record("speakers", request.form.get("speaker_id"))
    role = request.form.get("peran")
    if role not in ("narasumber", "moderator"):
        abort(400)
    col("event_speakers").update_one(
        {"event_id": oid(event_id), "speaker_id": person["_id"], "peran": role},
        {"$setOnInsert": {"event_id": oid(event_id), "speaker_id": person["_id"], "peran": role}}, upsert=True)
    return redirect(url_for("master.schedule", event_id=event_id))


@bp.post("/admin/events/<event_id>/speakers/<link_id>/delete")
@admin
def unassign_speaker(event_id, link_id):
    required_record("events", event_id)
    col("event_speakers").delete_one({"_id": oid(link_id), "event_id": oid(event_id)})
    return redirect(url_for("master.schedule", event_id=event_id))


@bp.route("/admin/events/<event_id>/schedule", methods=["GET", "POST"])
@admin
def schedule(event_id):
    event = required_record("events", event_id)
    if request.method == "POST":
        start = request.form.get("waktu_mulai", "")
        end = request.form.get("waktu_selesai", "")
        title = request.form.get("judul", "").strip()
        try:
            datetime.strptime(start, "%H:%M")
            datetime.strptime(end, "%H:%M")
        except ValueError:
            abort(400)
        if not title or start >= end or start < event["waktu_mulai"] or end > event["waktu_selesai"]:
            abort(400)
        speaker = request.form.get("speaker_id")
        moderator = request.form.get("moderator_id")
        if speaker:
            required_record("speakers", speaker)
        if moderator:
            required_record("speakers", moderator)
        col("sessions").insert_one({"event_id": event["_id"], "judul": title,
                                     "waktu_mulai": start, "waktu_selesai": end,
                                     "speaker_id": oid(speaker) if speaker else None,
                                     "moderator_id": oid(moderator) if moderator else None})
        return redirect(url_for("master.schedule", event_id=event_id))
    links = list(col("event_speakers").find({"event_id": event["_id"]}))
    return render_template("master/schedule.html", event=event,
                           speakers=list(col("speakers").find().sort("nama", 1)),
                           sessions=col("sessions").find({"event_id": event["_id"]}).sort("waktu_mulai", 1),
                           links=links, committee=col("committees").find({"event_id": event["_id"]}))


@bp.post("/admin/events/<event_id>/schedule/<session_id>/edit")
@admin
def session_edit(event_id, session_id):
    event = required_record("events", event_id)
    session = required_record("sessions", session_id)
    if session["event_id"] != event["_id"]:
        abort(404)
    start = request.form.get("waktu_mulai", "")
    end = request.form.get("waktu_selesai", "")
    title = request.form.get("judul", "").strip()
    try:
        datetime.strptime(start, "%H:%M")
        datetime.strptime(end, "%H:%M")
    except ValueError:
        abort(400)
    if not title or start >= end or start < event["waktu_mulai"] or end > event["waktu_selesai"]:
        abort(400)
    for field in ("speaker_id", "moderator_id"):
        if request.form.get(field):
            required_record("speakers", request.form[field])
    col("sessions").update_one({"_id": session["_id"]}, {"$set": {
        "judul": title, "waktu_mulai": start, "waktu_selesai": end,
        "speaker_id": oid(request.form["speaker_id"]) if request.form.get("speaker_id") else None,
        "moderator_id": oid(request.form["moderator_id"]) if request.form.get("moderator_id") else None}})
    return redirect(url_for("master.schedule", event_id=event_id))


@bp.post("/admin/events/<event_id>/schedule/<session_id>/delete")
@admin
def session_delete(event_id, session_id):
    required_record("events", event_id)
    col("sessions").delete_one({"_id": oid(session_id), "event_id": oid(event_id)})
    return redirect(url_for("master.schedule", event_id=event_id))


@bp.post("/admin/events/<event_id>/committee")
@admin
def committee_add(event_id):
    required_record("events", event_id)
    name = request.form.get("nama", "").strip()
    role = request.form.get("jabatan", "").strip()
    if not name or not role:
        abort(400)
    col("committees").insert_one({"event_id": oid(event_id), "nama": name, "jabatan": role})
    return redirect(url_for("master.schedule", event_id=event_id))


@bp.post("/admin/events/<event_id>/committee/<committee_id>/delete")
@admin
def committee_delete(event_id, committee_id):
    required_record("events", event_id)
    col("committees").delete_one({"_id": oid(committee_id), "event_id": oid(event_id)})
    return redirect(url_for("master.schedule", event_id=event_id))
