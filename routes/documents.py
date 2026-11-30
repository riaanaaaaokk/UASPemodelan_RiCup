"""Makalah PDF, sertifikat PDF, QR dan halaman validasi publik."""
from datetime import datetime
from io import BytesIO
from uuid import uuid4

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from gridfs import GridFS, NoFile
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
import qrcode

from db import col, database
from middleware import role_required
from routes.master import oid, required_record

bp = Blueprint("documents", __name__)
files = GridFS(database, collection="document_files")
MAX_PAPER = 10 * 1024 * 1024


def admin(view):
    return login_required(role_required("admin")(view))


def registration_for_user(registration_id):
    registration = required_record("registrations", registration_id)
    if not current_user.is_admin and registration["user_id"] != ObjectId(current_user.id):
        abort(403)
    return registration


def pdf_bytes(registration, event, user, number, code):
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    width, height = A4
    pdf.setTitle("Sertifikat " + number)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawCentredString(width / 2, height - 150, "SERTIFIKAT KEIKUTSERTAAN")
    pdf.setFont("Helvetica", 13)
    pdf.drawCentredString(width / 2, height - 205, "Diberikan kepada")
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(width / 2, height - 245, user["nama"])
    pdf.setFont("Helvetica", 13)
    pdf.drawCentredString(width / 2, height - 290, f"atas keikutsertaan dalam kegiatan {event['judul']}")
    pdf.drawCentredString(width / 2, height - 320, f"Tanggal: {event['tanggal']}")
    pdf.drawString(72, 90, f"Nomor: {number}")
    qr = qrcode.make(url_for("documents.verify", code=code, _external=True))
    qr_stream = BytesIO(); qr.save(qr_stream, format="PNG"); qr_stream.seek(0)
    from reportlab.lib.utils import ImageReader
    pdf.drawImage(ImageReader(qr_stream), width - 160, 50, 90, 90)
    pdf.drawString(width - 160, 38, "Scan untuk validasi")
    pdf.showPage(); pdf.save(); stream.seek(0)
    return stream.read()


@bp.post("/registrations/<registration_id>/paper")
@login_required
def upload_paper(registration_id):
    registration = registration_for_user(registration_id)
    if registration["status"] != "diterima":
        abort(403)
    event = required_record("events", str(registration["event_id"]))
    if event["jenis"] != "konferensi":
        abort(400)
    uploaded = request.files.get("makalah")
    title = request.form.get("judul", "").strip()
    if not uploaded or not uploaded.filename.lower().endswith(".pdf") or not title:
        abort(400)
    content = uploaded.stream.read(MAX_PAPER + 1)
    if len(content) > MAX_PAPER or not content.startswith(b"%PDF"):
        abort(400)
    old = col("papers").find_one({"registration_id": registration["_id"]})
    file_id = files.put(content, content_type="application/pdf")
    col("papers").replace_one({"registration_id": registration["_id"]}, {
        "registration_id": registration["_id"], "judul": title, "file_id": file_id,
        "tanggal_upload": datetime.now()}, upsert=True)
    if old and old.get("file_id"):
        files.delete(old["file_id"])
    flash("Makalah PDF berhasil diunggah.", "success")
    return redirect(url_for("participants.mine"))


@bp.get("/papers/<paper_id>/download")
@login_required
def download_paper(paper_id):
    paper = required_record("papers", paper_id)
    registration = registration_for_user(str(paper["registration_id"]))
    try:
        uploaded = files.get(paper["file_id"])
    except NoFile:
        abort(404)
    return send_file(BytesIO(uploaded.read()), mimetype="application/pdf", as_attachment=True, download_name="makalah.pdf")


@bp.post("/admin/registrations/<registration_id>/certificate")
@admin
def issue_certificate(registration_id):
    registration = required_record("registrations", registration_id)
    if registration["status"] != "diterima":
        abort(400)
    event = required_record("events", str(registration["event_id"]))
    user = required_record("users", str(registration["user_id"]))
    old = col("certificates").find_one({"registration_id": registration["_id"]})
    number = old["nomor"] if old else "CERT-" + datetime.now().strftime("%Y%m%d") + "-" + uuid4().hex[:8].upper()
    code = old["kode_verifikasi"] if old else uuid4().hex
    content = pdf_bytes(registration, event, user, number, code)
    file_id = files.put(content, content_type="application/pdf")
    col("certificates").replace_one({"registration_id": registration["_id"]}, {
        "registration_id": registration["_id"], "nomor": number, "kode_verifikasi": code,
        "file_id": file_id, "tanggal_terbit": datetime.now()}, upsert=True)
    if old and old.get("file_id"):
        files.delete(old["file_id"])
    flash("Sertifikat berhasil diterbitkan.", "success")
    return redirect(url_for("participants.registrations"))


@bp.get("/certificates/<certificate_id>/download")
@login_required
def download_certificate(certificate_id):
    certificate = required_record("certificates", certificate_id)
    registration = registration_for_user(str(certificate["registration_id"]))
    try:
        pdf = files.get(certificate["file_id"])
    except NoFile:
        abort(404)
    return send_file(BytesIO(pdf.read()), mimetype="application/pdf", as_attachment=True, download_name="sertifikat.pdf")


def ticket_data(registration_id):
    registration = registration_for_user(registration_id)
    if registration["status"] != "diterima":
        abort(403)
    event = required_record("events", str(registration["event_id"]))
    user = required_record("users", str(registration["user_id"]))
    return registration, event, user


@bp.get("/registrations/<registration_id>/ticket")
@login_required
def ticket(registration_id):
    registration, event, user = ticket_data(registration_id)
    return render_template("documents/ticket.html", registration=registration, event=event, user=user)


@bp.get("/registrations/<registration_id>/ticket.pdf")
@login_required
def ticket_pdf(registration_id):
    registration, event, user = ticket_data(registration_id)
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    width, height = A4
    pdf.setTitle("E-ticket " + str(registration["_id"]))
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(72, height - 100, "KARTU PESERTA / E-TICKET")
    pdf.setFont("Helvetica", 12)
    for index, (label, value) in enumerate((
        ("Nama", user["nama"]), ("Kegiatan", event["judul"]),
        ("Tanggal", event["tanggal"]),
        ("Waktu", f"{event['waktu_mulai']} - {event['waktu_selesai']}"),
        ("Lokasi", event.get("lokasi", "")),
        ("ID registrasi", str(registration["_id"])),
    )):
        pdf.drawString(72, height - 150 - index * 30, f"{label}: {value}"[:95])
    qr = qrcode.make(url_for("documents.ticket", registration_id=registration["_id"], _external=True))
    qr_stream = BytesIO()
    qr.save(qr_stream, format="PNG")
    qr_stream.seek(0)
    pdf.drawImage(ImageReader(qr_stream), 72, height - 470, 120, 120)
    pdf.drawString(72, height - 490, "Scan untuk melihat pendaftaran (perlu login).")
    pdf.showPage()
    pdf.save()
    stream.seek(0)
    return send_file(stream, mimetype="application/pdf", as_attachment=True, download_name="e-ticket.pdf")


@bp.post("/admin/registrations/<registration_id>/certificate/upload")
@admin
def upload_certificate(registration_id):
    registration = required_record("registrations", registration_id)
    if registration["status"] != "diterima":
        abort(400)
    uploaded = request.files.get("sertifikat")
    if not uploaded or not uploaded.filename.lower().endswith(".pdf"):
        abort(400)
    content = uploaded.stream.read(MAX_PAPER + 1)
    if len(content) > MAX_PAPER or not content.startswith(b"%PDF"):
        abort(400)
    old = col("certificates").find_one({"registration_id": registration["_id"]})
    number = old["nomor"] if old else "CERT-" + datetime.now().strftime("%Y%m%d") + "-" + uuid4().hex[:8].upper()
    code = old["kode_verifikasi"] if old else uuid4().hex
    file_id = files.put(content, content_type="application/pdf")
    col("certificates").replace_one({"registration_id": registration["_id"]}, {
        "registration_id": registration["_id"], "nomor": number, "kode_verifikasi": code,
        "file_id": file_id, "tanggal_terbit": datetime.now(), "sumber": "unggahan admin"}, upsert=True)
    if old and old.get("file_id"):
        files.delete(old["file_id"])
    flash("Sertifikat berhasil diunggah.", "success")
    return redirect(url_for("participants.registrations"))


@bp.get("/verify/<code>")
def verify(code):
    certificate = col("certificates").find_one({"kode_verifikasi": code})
    if not certificate:
        abort(404)
    registration = col("registrations").find_one({"_id": certificate["registration_id"]})
    user = col("users").find_one({"_id": registration["user_id"]}) if registration else None
    event = col("events").find_one({"_id": registration["event_id"]}) if registration else None
    if not registration or not user or not event:
        abort(404)
    return render_template("documents/verify.html", certificate=certificate, user=user, event=event)
