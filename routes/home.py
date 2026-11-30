from datetime import date

from bson import ObjectId
from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

from db import col

bp = Blueprint("home", __name__)
RECENT_LIMIT = 5
CERT_PREVIEW_LIMIT = 2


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


def _countdown(tanggal, today):
    days = (date.fromisoformat(tanggal) - date.fromisoformat(today)).days
    if days > 0:
        return f"H-{days}"
    if days == 0:
        return "Hari ini"
    return None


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
        pay = payments.get(r["_id"])
        steps = _steps(r, ev, pay, papers.get(r["_id"]), certs.get(r["_id"]), today)
        journey.append({
            "reg": r, "event": ev, "steps": steps, "next": _next_action(steps),
            "accepted": r["status"] == "diterima",
            "materials": materials.get(ev["_id"], []) if r["status"] == "diterima" else [],
            "cert": certs.get(r["_id"]),
            "countdown": _countdown(ev["tanggal"], today),
            "butuh_bayar": ev.get("biaya", 0) > 0 and not (pay and pay["status"] == "diterima"),
            "perlu_aksi": any(s["label"] in ("Pembayaran", "Makalah") and s["state"] in ("current", "rejected")
                              for s in steps),
        })
    return journey


def _upcoming(today):
    categories = {c["_id"]: c["nama"] for c in col("categories").find()}
    upcoming = list(col("events").find({"tanggal": {"$gte": today}}).sort([("tanggal", 1), ("_id", 1)]).limit(6))
    for ev in upcoming:
        ev["kategori_nama"] = categories.get(ev.get("kategori_id"), "-")
    return upcoming


def _admin_kpi(today):
    past_ids = [e["_id"] for e in col("events").find({"tanggal": {"$lt": today}}, {"_id": 1})]
    accepted_past = [r["_id"] for r in col("registrations").find(
        {"status": "diterima", "event_id": {"$in": past_ids}}, {"_id": 1})]
    certified = col("certificates").count_documents({"registration_id": {"$in": accepted_past}})
    return {
        "kegiatan_aktif": col("events").count_documents({"tanggal": {"$gte": today}}),
        "pendaftar_pending": col("registrations").count_documents({"status": "menunggu"}),
        "pembayaran_pending": col("payments").count_documents({"status": "menunggu"}),
        "sertifikat_pending": len(accepted_past) - certified,
    }


def _with_quota(upcoming):
    ids = [ev["_id"] for ev in upcoming]
    taken = {row["_id"]: row["n"] for row in col("registrations").aggregate([
        {"$match": {"event_id": {"$in": ids}, "status": {"$ne": "ditolak"}}},
        {"$group": {"_id": "$event_id", "n": {"$sum": 1}}},
    ])}
    for ev in upcoming:
        ev["jumlah_terdaftar"] = taken.get(ev["_id"], 0)
        kuota = ev.get("kuota") or 0
        ev["persen_kuota"] = min(100, round(ev["jumlah_terdaftar"] * 100 / kuota)) if kuota else None
    return upcoming


def _recent_activities():
    regs = list(col("registrations").find({}, {"user_id": 1, "event_id": 1, "tanggal_daftar": 1})
                .sort("tanggal_daftar", -1).limit(RECENT_LIMIT))
    pays = list(col("payments").find({"tanggal_upload": {"$exists": True}}, {"registration_id": 1, "tanggal_upload": 1})
                .sort("tanggal_upload", -1).limit(RECENT_LIMIT))
    pay_regs = {r["_id"]: r for r in col("registrations").find(
        {"_id": {"$in": [p["registration_id"] for p in pays]}}, {"user_id": 1, "event_id": 1})}
    items = [{"waktu": r["tanggal_daftar"], "aksi": "mendaftar", "user_id": r["user_id"], "event_id": r["event_id"]}
             for r in regs]
    for p in pays:
        r = pay_regs.get(p["registration_id"])
        if r:
            items.append({"waktu": p["tanggal_upload"], "aksi": "mengunggah bukti bayar",
                          "user_id": r["user_id"], "event_id": r["event_id"]})
    items.sort(key=lambda i: i["waktu"], reverse=True)
    items = items[:RECENT_LIMIT]
    users = {u["_id"]: u.get("nama", "") for u in col("users").find(
        {"_id": {"$in": [i["user_id"] for i in items]}}, {"nama": 1})}
    events = {e["_id"]: e.get("judul", "") for e in col("events").find(
        {"_id": {"$in": [i["event_id"] for i in items]}}, {"judul": 1})}
    return [{"waktu": i["waktu"], "teks": f"{users.get(i['user_id'], 'Peserta')} {i['aksi']} · {events.get(i['event_id'], '-')}"}
            for i in items]


@bp.route("/")
def index():
    today = date.today().isoformat()
    upcoming = _upcoming(today)
    context = {"upcoming": upcoming, "journey": [], "registered_ids": set(), "today": today}
    if current_user.is_authenticated and current_user.is_admin:
        context["kpi"] = _admin_kpi(today)
        context["upcoming"] = _with_quota(upcoming)
        context["activities"] = _recent_activities()
    elif current_user.is_authenticated:
        registrations = list(col("registrations").find({"user_id": ObjectId(current_user.id)}).sort("tanggal_daftar", -1))
        context["journey"] = _journey(registrations, today)
        context["registered_ids"] = {r["event_id"] for r in registrations}
        context["ada_aksi_tertunda"] = any(j["perlu_aksi"] for j in context["journey"])
        certificates = [j for j in context["journey"] if j["cert"]]
        context["certificates_total"] = len(certificates)
        context["certificates"] = certificates[:CERT_PREVIEW_LIMIT]
    return render_template("home.html", **context)


@bp.get("/sertifikat")
@login_required
def certificates():
    if current_user.is_admin:
        abort(403)
    registrations = list(col("registrations").find({"user_id": ObjectId(current_user.id)}))
    certs = {c["registration_id"]: c for c in col("certificates").find(
        {"registration_id": {"$in": [r["_id"] for r in registrations]}})}
    events = {e["_id"]: e for e in col("events").find(
        {"_id": {"$in": [r["event_id"] for r in registrations if r["_id"] in certs]}})}
    items = [{"event": events[r["event_id"]], "cert": certs[r["_id"]]}
             for r in registrations if r["_id"] in certs and r["event_id"] in events]
    items.sort(key=lambda i: i["event"]["tanggal"], reverse=True)
    return render_template("participants/certificates.html", items=items)
