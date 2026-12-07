"""Dashboard admin, laporan pendaftar per kegiatan dan ekspor Excel."""
from datetime import date
from io import BytesIO

from flask import Blueprint, redirect, render_template, send_file, url_for
from flask_login import login_required
from openpyxl import Workbook
from openpyxl.styles import Font

from db import col
from middleware import role_required
from routes.master import required_record

bp = Blueprint("reports", __name__)


def admin(view):
    return login_required(role_required("admin")(view))


def admin_overview(today):
    """Data ringkasan untuk beranda admin: total, status pendaftaran, tabel kegiatan, peserta disetujui."""
    totals = {name: col(name).count_documents(query) for name, query in (
        ("events", {}), ("users", {"role": "peserta"}), ("speakers", {}))}
    statuses = {status: col("registrations").count_documents({"status": status})
                for status in ("menunggu", "diterima", "ditolak")}
    events = list(col("events").find({}, {"judul": 1, "jenis": 1, "tanggal": 1}).sort("tanggal", -1))
    registrations = list(col("registrations").find({}, {"event_id": 1, "user_id": 1, "status": 1}))
    certificates = list(col("certificates").find({}, {"registration_id": 1}))
    users = {u["_id"]: u for u in col("users").find({"_id": {"$in": [r["user_id"] for r in registrations]}}, {"nama": 1, "email": 1})}
    certified = {c["registration_id"] for c in certificates}

    rows, approved_by_event = [], {}
    for event in events:
        mine = [r for r in registrations if r["event_id"] == event["_id"]]
        approved = [r for r in mine if r["status"] == "diterima"]
        issued = sum(r["_id"] in certified for r in approved)
        speakers_total = col("event_speakers").count_documents({"event_id": event["_id"], "peran": "narasumber"})
        materials_total = col("materials").count_documents({"event_id": event["_id"]})
        if approved and issued == len(approved):
            state = "selesai"
        elif event["tanggal"] < today:
            complete = (not approved or issued == len(approved)) and materials_total >= speakers_total
            state = "selesai" if complete else "belum lengkap"
        else:
            state = "akan datang"
        rows.append({"event": event, "total": len(mine), "diterima": len(approved),
                     "menunggu": sum(r["status"] == "menunggu" for r in mine),
                     "ditolak": sum(r["status"] == "ditolak" for r in mine),
                     "sertifikat": issued, "materi": f"{materials_total}/{speakers_total}", "state": state})
        if approved:
            approved_by_event[event["_id"]] = [users[r["user_id"]] for r in approved if r["user_id"] in users]

    return {"totals": totals, "statuses": statuses, "rows": rows,
            "approved_by_event": approved_by_event, "events": events}


def report_rows(event_id):
    event = required_record("events", event_id)
    registrations = list(col("registrations").find(
        {"event_id": event["_id"]}).sort("tanggal_daftar", -1))
    user_ids = [registration["user_id"] for registration in registrations]
    users = {
        user["_id"]: user
        for user in col("users").find(
            {"_id": {"$in": user_ids}},
            {"nama": 1, "nim_nip": 1, "email": 1, "no_telp": 1, "institusi": 1},
        )
    }
    return event, [(registration, users.get(registration["user_id"]))
                   for registration in registrations]


@bp.get("/admin/dashboard")
@admin
def dashboard():
    # Dashboard sudah digabung ke beranda admin; tautan lama tetap berfungsi.
    return redirect(url_for("home.index"))


@bp.get("/admin/events/<event_id>/report")
@admin
def report(event_id):
    event, rows = report_rows(event_id)
    statuses = {status: sum(r["status"] == status for r, _ in rows) for status in ("menunggu", "diterima", "ditolak")}
    return render_template("reports/event.html", event=event, rows=rows, statuses=statuses)


@bp.get("/admin/events/<event_id>/participants.xlsx")
@admin
def export(event_id):
    event, rows = report_rows(event_id)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Peserta"
    sheet.append(["Nama", "NIM/NIP", "Email", "Telepon", "Institusi", "Status"])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for reg, user in rows:
        if user:
            sheet.append([user.get("nama", ""), user.get("nim_nip", ""), user.get("email", ""),
                          user.get("no_telp", ""), user.get("institusi", ""), reg["status"]])
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return send_file(stream, as_attachment=True,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     download_name="peserta-kegiatan.xlsx")
