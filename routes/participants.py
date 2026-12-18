"""Pengelolaan peserta dan pendaftaran kegiatan."""
import re
from datetime import date, datetime

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from pymongo.errors import DuplicateKeyError
from werkzeug.security import generate_password_hash

from db import col
from i18n import get_lang, translate
from middleware import role_required
from routes.master import oid, required_record
from routes.notifications import add_notification, notify_registration_status
from timeutil import now, today as today_local

bp = Blueprint("participants", __name__)


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


def admin(view):
    return login_required(role_required("admin")(view))


def page_number():
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        abort(400)
    if page < 1:
        abort(400)
    return page


def participant_form():
    """Validasi isian peserta. Kembalikan dict data, atau None bila ada isian salah."""
    data = {field: request.form.get(field, "").strip() for field in ("nama", "nim_nip", "no_telp", "institusi")}
    data["email"] = request.form.get("email", "").strip().lower()
    if not data["nama"]:
        flash(_t("msg_name_required"), "error")
        return None
    if not data["email"]:
        flash(_t("msg_email_required"), "error")
        return None
    if "@" not in data["email"] or "." not in data["email"].split("@")[-1]:
        flash(_t("msg_email_invalid"), "error")
        return None
    return data


@bp.get("/admin/participants")
@admin
def participants():
    page = page_number()
    criteria = {"role": "peserta"}
    query = request.args.get("q", "").strip()[:100]
    sort_by = request.args.get("sort_by", "nama")
    sort_order = request.args.get("sort_order", "asc")
    sort_fields = {
        "nama": "nama",
        "nim_nip": "nim_nip",
        "email": "email",
        "no_telp": "no_telp",
        "institusi": "institusi",
    }
    if sort_by not in sort_fields or sort_order not in ("asc", "desc"):
        abort(400)
    if query:
        search = {"$regex": re.escape(query), "$options": "i"}
        criteria["$or"] = [{field: search} for field in sort_fields.values()]
    total = col("users").count_documents(criteria)
    direction = 1 if sort_order == "asc" else -1
    items = col("users").find(criteria, {"password_hash": 0}).sort(
        [(sort_fields[sort_by], direction), ("_id", 1)]
    ).skip((page - 1) * 10).limit(10)
    return render_template("participants/list.html", items=items, page=page, pages=(total + 9) // 10,
                           query=query, sort_by=sort_by, sort_order=sort_order)


@bp.route("/admin/participants/new", methods=["GET", "POST"])
@admin
def participant_add():
    isian = None
    if request.method == "POST":
        isian = {f: request.form.get(f, "").strip() for f in ("nama", "nim_nip", "no_telp", "institusi", "email")}
        data = participant_form()
        password = request.form.get("password", "")
        if data is None:
            pass
        elif not password:
            flash(_t("msg_password_required"), "error")
            data = None
        if data is not None:
            data.update(role="peserta", password_hash=generate_password_hash(password))
            try:
                col("users").insert_one(data)
            except DuplicateKeyError:
                flash(_t("msg_email_taken"), "error")
            else:
                return redirect(url_for("participants.participants"))
    return render_template("participants/form.html", item=isian or None)


@bp.route("/admin/participants/<user_id>/edit", methods=["GET", "POST"])
@admin
def participant_edit(user_id):
    item = required_record("users", user_id)
    if item["role"] != "peserta":
        abort(404)
    isian = None
    if request.method == "POST":
        isian = {f: request.form.get(f, "").strip() for f in ("nama", "nim_nip", "no_telp", "institusi", "email")}
        data = participant_form()
        if data is not None:
            try:
                col("users").update_one({"_id": item["_id"]}, {"$set": data})
            except DuplicateKeyError:
                flash(_t("msg_email_taken"), "error")
            else:
                return redirect(url_for("participants.participants"))
    return render_template("participants/form.html", item=isian or item)


@bp.post("/admin/participants/<user_id>/delete")
@admin
def participant_delete(user_id):
    item = required_record("users", user_id)
    if item["role"] != "peserta":
        abort(404)
    if col("registrations").find_one({"user_id": item["_id"]}):
        flash(_t("msg_participant_has_registrations"), "error")
    else:
        col("users").delete_one({"_id": item["_id"], "role": "peserta"})
    return redirect(url_for("participants.participants"))


@bp.post("/events/<event_id>/register")
@login_required
def register_event(event_id):
    if current_user.role != "peserta":
        abort(403)
    event = required_record("events", event_id)
    if event["tanggal"] < today_local():
        flash(_t("msg_event_past"), "error")
    elif event.get("kuota", 0) > 0 and col("registrations").count_documents({"event_id": event["_id"]}) >= event["kuota"]:
        flash(_t("msg_event_full"), "error")
    else:
        try:
            col("registrations").insert_one({"user_id": ObjectId(current_user.id),
                "event_id": event["_id"], "status": "menunggu", "tanggal_daftar": now()})
        except DuplicateKeyError:
            flash(_t("msg_already_registered"), "error")
        else:
            admin_user = col("users").find_one({"role": "admin"})
            if admin_user:
                add_notification(admin_user["_id"], "Pendaftaran baru",
                                 f"Pendaftaran baru untuk {event['judul']}.", "registration", event["_id"])
            flash(_t("msg_registration_success"), "success")
    return redirect(url_for("master.event_detail", event_id=event_id))


@bp.get("/my-registrations")
@login_required
def mine():
    if current_user.role != "peserta":
        abort(403)
    registrations = list(col("registrations").find({"user_id": ObjectId(current_user.id)}).sort("tanggal_daftar", -1))
    events = {event["_id"]: event for event in col("events").find({"_id": {"$in": [r["event_id"] for r in registrations]}})}
    certificates = {p["registration_id"]: p for p in col("certificates").find({"registration_id": {"$in": [r["_id"] for r in registrations]}})}
    papers = {p["registration_id"]: p for p in col("papers").find({"registration_id": {"$in": [r["_id"] for r in registrations]}})}
    today = date.today().isoformat()
    registrations = [
        registration for registration in registrations
        if registration["_id"] not in certificates
        and (
            events.get(registration["event_id"], {}).get("tanggal", "") > today
            or (
                events.get(registration["event_id"], {}).get("tanggal", "") == today
                and registration.get("status") == "diterima"
                and events.get(registration["event_id"], {}).get("jenis") == "konferensi"
                and registration["_id"] not in papers
            )
        )
    ]
    payments = {p["registration_id"]: p for p in col("payments").find({"registration_id": {"$in": [r["_id"] for r in registrations]}})}
    papers = {p["registration_id"]: p for p in col("papers").find({"registration_id": {"$in": [r["_id"] for r in registrations]}})}
    event_ids = [r["event_id"] for r in registrations if r["status"] == "diterima"]
    materials = {}
    for item in col("materials").find({"event_id": {"$in": event_ids}}).sort("tanggal_upload", -1):
        materials.setdefault(item["event_id"], []).append(item)
    registrations = _action_first(registrations, events, payments, papers, certificates)
    return render_template("participants/mine.html", items=registrations, events=events, payments=payments,
                           papers=papers, certificates=certificates, materials=materials)


def _action_first(registrations, events, payments, papers, certificates):
    """Urutkan kartu: kegiatan yang menunggu tindakan peserta tampil paling atas."""
    def rank(item):
        event = events.get(item["event_id"])
        payment = payments.get(item["_id"])
        paper = papers.get(item["_id"])
        certificate = certificates.get(item["_id"])
        if certificate:
            return 4
        if item["status"] == "ditolak":
            return 0
        if event and event.get("biaya", 0) > 0:
            if payment is None or payment.get("status") == "ditolak":
                return 1
            if payment.get("status") != "diterima":
                return 2
        if item["status"] == "menunggu":
            return 2
        if event and event.get("jenis") == "konferensi" and not paper:
            return 1
        return 3
    return sorted(registrations, key=lambda item: (rank(item), item.get("tanggal_daftar", "")))


@bp.get("/my-history")
@login_required
def history():
    if current_user.role != "peserta":
        abort(403)
    registrations = list(col("registrations").find({"user_id": ObjectId(current_user.id)}).sort("tanggal_daftar", -1))
    certificates = {c["registration_id"]: c for c in col("certificates").find({"registration_id": {"$in": [r["_id"] for r in registrations]}})}
    certified_event_ids = [r["event_id"] for r in registrations if r["_id"] in certificates]
    events = {event["_id"]: event for event in col("events").find({"_id": {"$in": [r["event_id"] for r in registrations]},
                                                                     "$or": [{"tanggal": {"$lte": date.today().isoformat()}},
                                                                             {"_id": {"$in": certified_event_ids}}]})}
    rows = [{"reg": r, "event": events[r["event_id"]], "cert": certificates.get(r["_id"])}
            for r in registrations if r["event_id"] in events]
    return render_template("participants/history.html", items=registrations, events=events,
                           certificates=certificates, rows=rows)


@bp.get("/admin/registrations")
@admin
def registrations():
    """Pendaftaran dikelompokkan per kegiatan.

    Setiap kegiatan menampilkan 5 pendaftar terbaru, bisa diperluas sampai 10,
    lalu sisanya diakses lewat pagination per kegiatan (`?<slug>_page=N`).
    """
    preview = 5
    per_page = 10

    events = list(col("events").find({}, {"judul": 1, "tanggal": 1, "jenis": 1, "poster": 1}).sort(
        [("tanggal", -1), ("_id", -1)]))

    groups = []
    for event in events:
        total = col("registrations").count_documents({"event_id": event["_id"]})
        pages = max(1, (total + per_page - 1) // per_page)
        # Nomor halaman memakai id kegiatan agar tiap panel punya state sendiri.
        try:
            page = int(request.args.get(f"page_{event['_id']}", "1"))
        except ValueError:
            abort(400)
        if page < 1 or page > pages:
            page = 1
        items = list(col("registrations").find({"event_id": event["_id"]}).sort(
            [("tanggal_daftar", -1), ("_id", -1)]).skip((page - 1) * per_page).limit(per_page))
        groups.append({"event": event, "rows": items, "page": page, "pages": pages,
                       "total": total, "preview": preview,
                       "waiting": col("registrations").count_documents(
                           {"event_id": event["_id"], "status": "menunggu"})})

    return render_template("participants/registrations.html", groups=groups,
                           lookup=lookup_registration_context(
                               [item for group in groups for item in group["rows"]]))


def lookup_registration_context(items):
    """Ambil data peserta, kehadiran dan sertifikat untuk daftar pendaftaran."""
    registration_ids = [item["_id"] for item in items]
    return {
        "users": {u["_id"]: u for u in col("users").find(
            {"_id": {"$in": [item["user_id"] for item in items]}}, {"nama": 1, "email": 1})},
        "attendance": {row["registration_id"] for row in col("attendance").find(
            {"registration_id": {"$in": registration_ids}}, {"registration_id": 1})},
        "certificates": {row["registration_id"]: row for row in col("certificates").find(
            {"registration_id": {"$in": registration_ids}})},
        "pending_certificates": {row["registration_id"]: row for row in col("pending_certificates").find(
            {"registration_id": {"$in": registration_ids}})},
    }


@bp.post("/admin/registrations/<registration_id>/status")
@admin
def set_status(registration_id):
    item = required_record("registrations", registration_id)
    status = request.form.get("status")
    if status not in ("diterima", "ditolak"):
        flash(_t("msg_status_invalid"), "error")
        back = request.form.get("back", "").strip()
        if back.startswith("/admin/registrations"):
            return redirect(back)
        return redirect(url_for("participants.registrations"))
    if status != item["status"]:
        col("registrations").update_one({"_id": item["_id"]}, {"$set": {"status": status}})
        notify_registration_status(item, status)
        flash(_t("msg_registration_updated"), "success")
    # Kembali ke panel kegiatan yang sedang dibuka (termasuk nomor halamannya).
    back = request.form.get("back", "").strip()
    if back.startswith("/admin/registrations"):
        return redirect(back)
    return redirect(url_for("participants.registrations"))
