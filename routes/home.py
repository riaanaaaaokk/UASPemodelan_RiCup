from datetime import date

from bson import ObjectId
from flask import Blueprint, render_template
from flask_login import current_user

from db import col

bp = Blueprint("home", __name__)


def _steps(reg, ev, pay, paper, cert, today):
    status = reg["status"]
    steps = [{"label": "Daftar", "state": "done", "note": "Pendaftaran tercatat"}]
    if status == "ditolak":
        steps.append({"label": "Verifikasi panitia", "state": "rejected", "note": "Pendaftaran ditolak"})
        return steps
    if status == "diterima":
        steps.append({"label": "Verifikasi panitia", "state": "done", "note": "Diterima panitia"})
    else:
        steps.append({"label": "Verifikasi panitia", "state": "current", "note": "Menunggu verifikasi panitia"})
    paid = ev.get("biaya", 0) <= 0 or bool(pay and pay["status"] == "diterima")
    if ev.get("biaya", 0) > 0:
        if pay and pay["status"] == "diterima":
            state, note = "done", "Pembayaran diterima"
        elif pay and pay["status"] == "ditolak":
            state, note = "rejected", "Bukti ditolak, unggah ulang"
        elif pay:
            state, note = "current", "Menunggu verifikasi pembayaran"
        elif status == "diterima":
            state, note = "current", "Unggah bukti pembayaran"
        else:
            state, note = "pending", "Bayar setelah diterima"
        steps.append({"label": "Pembayaran", "state": state, "note": note})
    if ev.get("jenis") == "konferensi":
        if paper:
            state, note = "done", "Makalah terkirim"
        elif status == "diterima" and paid:
            state, note = "current", "Unggah makalah"
        else:
            state, note = "pending", "Unggah makalah setelah diterima"
        steps.append({"label": "Makalah", "state": state, "note": note})
    if cert:
        steps.append({"label": "Sertifikat", "state": "done", "note": "Sertifikat terbit"})
    elif ev.get("tanggal", "") < today:
        steps.append({"label": "Sertifikat", "state": "current", "note": "Menunggu penerbitan panitia"})
    else:
        steps.append({"label": "Sertifikat", "state": "pending", "note": "Terbit setelah kegiatan selesai"})
    return steps


def _next_action(steps):
    for step in steps:
        if step["state"] in ("current", "rejected"):
            return step["note"]
    return "Semua langkah selesai."


def _journey(registrations, today):
    ids = [r["_id"] for r in registrations]
    events = {e["_id"]: e for e in col("events").find({"_id": {"$in": [r["event_id"] for r in registrations]}})}
    payments = {p["registration_id"]: p for p in col("payments").find({"registration_id": {"$in": ids}})}
    papers = {p["registration_id"]: p for p in col("papers").find({"registration_id": {"$in": ids}})}
    certs = {c["registration_id"]: c for c in col("certificates").find({"registration_id": {"$in": ids}})}
    accepted_events = [r["event_id"] for r in registrations if r["status"] == "diterima"]
    materials = {}
    for m in col("materials").find({"event_id": {"$in": accepted_events}}).sort("tanggal_upload", -1):
        materials.setdefault(m["event_id"], []).append(m)
    journey = []
    for r in registrations:
        ev = events.get(r["event_id"])
        if not ev:
            continue
        steps = _steps(r, ev, payments.get(r["_id"]), papers.get(r["_id"]), certs.get(r["_id"]), today)
        journey.append({
            "reg": r, "event": ev, "steps": steps, "next": _next_action(steps),
            "accepted": r["status"] == "diterima",
            "materials": materials.get(ev["_id"], []) if r["status"] == "diterima" else [],
            "cert": certs.get(r["_id"]),
        })
    return journey


@bp.route("/")
def index():
    today = date.today().isoformat()
    categories = {c["_id"]: c["nama"] for c in col("categories").find()}
    upcoming = list(col("events").find({"tanggal": {"$gte": today}}).sort([("tanggal", 1), ("_id", 1)]).limit(6))
    for ev in upcoming:
        ev["kategori_nama"] = categories.get(ev.get("kategori_id"), "-")
    context = {"upcoming": upcoming, "journey": [], "registered_ids": set(), "today": today}
    if current_user.is_authenticated and not current_user.is_admin:
        registrations = list(col("registrations").find({"user_id": ObjectId(current_user.id)}).sort("tanggal_daftar", -1))
        context["journey"] = _journey(registrations, today)
        context["registered_ids"] = {r["event_id"] for r in registrations}
        context["certificates"] = [j for j in context["journey"] if j["cert"]]
    return render_template("home.html", **context)
