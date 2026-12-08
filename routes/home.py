from datetime import date

from bson import ObjectId
from flask import Blueprint, abort, render_template, request
from flask_login import current_user, login_required

from db import col
from routes.reports import admin_overview

bp = Blueprint("home", __name__)
CERT_PREVIEW_LIMIT = 2
JOURNEY_PREVIEW_LIMIT = 3
CERT_PER_PAGE = 8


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
            "completed": r["status"] == "diterima" and bool(certs.get(r["_id"])),
            "materials": materials.get(ev["_id"], []) if r["status"] == "diterima" else [],
            "cert": certs.get(r["_id"]),
            "countdown": _countdown(ev["tanggal"], today),
            "butuh_bayar": ev.get("biaya", 0) > 0 and not (pay and pay["status"] == "diterima"),
            "perlu_aksi": any(s["label"] in ("Pembayaran", "Makalah") and s["state"] in ("current", "rejected")
                              for s in steps),
        })
    return journey


def _upcoming(today, user_id=None):
    categories = {c["_id"]: c["nama"] for c in col("categories").find()}
    accepted = list(col("registrations").find({"status": "diterima"}, {"_id": 1, "event_id": 1}))
    registration_ids = [item["_id"] for item in accepted]
    certificate_ids = {item["registration_id"] for item in col("certificates").find(
        {"registration_id": {"$in": registration_ids}}, {"registration_id": 1})}
    accepted_by_event = {}
    issued_by_event = {}
    for item in accepted:
        accepted_by_event[item["event_id"]] = accepted_by_event.get(item["event_id"], 0) + 1
        if item["_id"] in certificate_ids:
            issued_by_event[item["event_id"]] = issued_by_event.get(item["event_id"], 0) + 1
    completed_event_ids = {
        event_id for event_id, total in accepted_by_event.items()
        if total and issued_by_event.get(event_id, 0) == total
    }
    if user_id:
        personal_registrations = list(col("registrations").find(
            {"user_id": user_id, "status": "diterima"}, {"_id": 1, "event_id": 1}))
        personal_certificate_ids = {
            item["registration_id"] for item in col("certificates").find(
                {"registration_id": {"$in": [registration["_id"] for registration in personal_registrations]}},
                {"registration_id": 1})
        }
        completed_event_ids.update(
            registration["event_id"] for registration in personal_registrations
            if registration["_id"] in personal_certificate_ids
        )
    upcoming = [
        item for item in col("events").find({"tanggal": {"$gte": today}})
        if item["_id"] not in completed_event_ids
    ]
    upcoming.sort(key=lambda item: (item["tanggal"], item["_id"]))
    upcoming = upcoming[:6]
    for ev in upcoming:
        ev["kategori_nama"] = categories.get(ev.get("kategori_id"), "-")
    return upcoming


def _page_number(args, key):
    try:
        value = int(args.get(key, "1"))
    except (TypeError, ValueError):
        abort(400)
    if value < 1:
        abort(400)
    return value


HOME_PAGE_SIZE = 10


def _paginate_home(args, tindakan, rows):
    """Paging terpisah untuk panel 'Perlu tindakan' dan 'Status kegiatan' (10 per halaman)."""
    aksi_page = _page_number(args, "aksi_page")
    status_page = _page_number(args, "status_page")
    aksi_pages = max(1, (len(tindakan) + HOME_PAGE_SIZE - 1) // HOME_PAGE_SIZE)
    status_pages = max(1, (len(rows) + HOME_PAGE_SIZE - 1) // HOME_PAGE_SIZE)
    if aksi_page > aksi_pages or status_page > status_pages:
        abort(404)
    aksi_start = (aksi_page - 1) * HOME_PAGE_SIZE
    status_start = (status_page - 1) * HOME_PAGE_SIZE
    return {
        "tindakan_page": tindakan[aksi_start:aksi_start + HOME_PAGE_SIZE],
        "tindakan_page_no": aksi_page,
        "tindakan_pages": aksi_pages,
        "tindakan_total": len(tindakan),
        "rows_page": rows[status_start:status_start + HOME_PAGE_SIZE],
        "rows_page_no": status_page,
        "rows_pages": status_pages,
        "rows_total": len(rows),
    }


@bp.route("/")
def index():
    today = date.today().isoformat()
    user_id = ObjectId(current_user.id) if current_user.is_authenticated and not current_user.is_admin else None
    upcoming = _upcoming(today, user_id)
    context = {"upcoming": upcoming, "journey": [], "registered_ids": set(), "today": today}
    if current_user.is_authenticated and current_user.is_admin:
        overview = admin_overview(today)
        totals, statuses = overview["totals"], overview["statuses"]
        context.update(overview)
        context["kpi"] = {"kegiatan": totals["events"], "peserta": totals["users"],
                          "narasumber": totals["speakers"], "menunggu": statuses["menunggu"],
                          "diterima": statuses["diterima"], "ditolak": statuses["ditolak"]}
        context["tindakan"] = [r for r in overview["rows"] if r["menunggu"]]
        context["pembayaran_pending"] = col("payments").count_documents({"status": "menunggu"})
        context.update(_paginate_home(request.args, context["tindakan"], overview["rows"]))
    elif current_user.is_authenticated:
        registrations = list(col("registrations").find({"user_id": ObjectId(current_user.id)}).sort("tanggal_daftar", -1))
        all_journey = _journey(registrations, today)
        # Progres hanya untuk kegiatan yang belum selesai dilaksanakan.
        # Kegiatan yang sudah lewat/sertifikat terbit pindah ke Riwayat & Sertifikat.
        journey = [j for j in all_journey
                   if not j["completed"] and str(j["event"].get("tanggal", "")) >= today]
        context["journey"] = journey
        # Kegiatan yang perlu ditindaklanjuti tampil lebih dulu, sisanya di balik tombol.
        context["journey_perlu_aksi"] = [j for j in journey if j["perlu_aksi"]]
        context["journey_total"] = len(journey)
        context["journey_limit"] = JOURNEY_PREVIEW_LIMIT
        context["journey_sisa"] = max(0, len(journey) - JOURNEY_PREVIEW_LIMIT)
        context["registered_ids"] = {r["event_id"] for r in registrations}
        context["ada_aksi_tertunda"] = any(j["perlu_aksi"] for j in context["journey"])
        certificates = [j for j in all_journey if j["cert"]]
        certificates.sort(key=lambda j: str(j["event"].get("tanggal", "")), reverse=True)
        context["certificates_total"] = len(certificates)
        context["certificates"] = certificates[:CERT_PREVIEW_LIMIT]
    else:
        # Halaman publik dipakai sebagai etalase: tampilkan angka nyata
        # sebagai bukti sosial (kegiatan, peserta, narasumber).
        context["stats"] = {
            "kegiatan": col("events").count_documents({}),
            "peserta": col("users").count_documents({"role": "peserta"}),
            "narasumber": col("speakers").count_documents({}),
        }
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
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        abort(400)
    pages = max(1, (len(items) + CERT_PER_PAGE - 1) // CERT_PER_PAGE)
    if page < 1 or page > pages:
        page = 1
    start = (page - 1) * CERT_PER_PAGE
    return render_template("participants/certificates.html",
                           items=items[start:start + CERT_PER_PAGE],
                           page=page, pages=pages, total=len(items))
