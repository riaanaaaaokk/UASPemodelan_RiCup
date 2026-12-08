"""Makalah PDF, sertifikat PDF, QR dan halaman validasi publik."""
from datetime import datetime
from io import BytesIO
from uuid import uuid4

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, session, url_for
from flask_login import current_user, login_required
from gridfs import GridFS, NoFile
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from pymongo.errors import PyMongoError
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
import qrcode
from werkzeug.utils import secure_filename

from db import col, database
from i18n import DEFAULT_LANG, get_lang, translate
from middleware import role_required
from routes.master import oid, required_record

bp = Blueprint("documents", __name__)
files = GridFS(database, collection="document_files")
MAX_PAPER = 10 * 1024 * 1024
MAX_CERTIFICATE = 10 * 1024 * 1024


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


def admin(view):
    return login_required(role_required("admin")(view))


def registration_for_user(registration_id):
    registration = required_record("registrations", registration_id)
    if not current_user.is_admin and registration["user_id"] != ObjectId(current_user.id):
        abort(403)
    return registration


def certificate_registration(registration_id):
    """Kembalikan (registration, pesan). Pesan berisi alasan bila belum memenuhi syarat."""
    registration = required_record("registrations", registration_id)
    if registration.get("status") != "diterima":
        return registration, _t("msg_certificate_not_eligible")
    if not col("attendance").find_one({"registration_id": registration["_id"]}):
        return registration, _t("msg_certificate_not_eligible")
    return registration, None


def _kembali_ke_pendaftaran():
    back = request.form.get("back", "").strip()
    if back.startswith("/admin/registrations"):
        return redirect(back)
    return redirect(request.referrer or url_for("home.index"))


def valid_pdf(content, limit):
    if len(content) > limit:
        return False
    try:
        reader = PdfReader(BytesIO(content), strict=True)
        return not reader.is_encrypted and len(reader.pages) > 0
    except (PdfReadError, ValueError, OSError, EOFError):
        return False


def delete_gridfs_file(file_id):
    if file_id:
        try:
            files.delete(file_id)
        except NoFile:
            pass


def pdf_bytes(registration, event, user, number, code, lang=DEFAULT_LANG):
    def pdf_text(key, **kwargs):
        return translate(key, lang, **kwargs)

    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    width, height = A4
    pdf.setTitle(pdf_text("certificate_pdf_title") + " " + number)
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawCentredString(width / 2, height - 150, pdf_text("certificate_pdf_title"))
    pdf.setFont("Helvetica", 13)
    pdf.drawCentredString(width / 2, height - 205, pdf_text("certificate_pdf_recipient"))
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(width / 2, height - 245, user["nama"])
    pdf.setFont("Helvetica", 13)
    pdf.drawCentredString(width / 2, height - 290, pdf_text("certificate_pdf_body", event=event["judul"]))
    pdf.drawCentredString(width / 2, height - 320, f"{pdf_text('pdf_date')}: {event['tanggal']}")
    pdf.drawString(72, 90, f"{pdf_text('pdf_number')}: {number}")
    qr = qrcode.make(url_for("documents.verify", code=code, _external=True))
    qr_stream = BytesIO(); qr.save(qr_stream, format="PNG"); qr_stream.seek(0)
    from reportlab.lib.utils import ImageReader
    pdf.drawImage(ImageReader(qr_stream), width - 160, 50, 90, 90)
    pdf.drawString(width - 160, 38, pdf_text("pdf_scan_validate"))
    pdf.showPage(); pdf.save(); stream.seek(0)
    return stream.read()


@bp.post("/registrations/<registration_id>/paper")
@login_required
def upload_paper(registration_id):
    registration = registration_for_user(registration_id)
    if registration["status"] != "diterima":
        abort(403)
    event = required_record("events", str(registration["event_id"]))
    tujuan = redirect(url_for("participants.mine"))
    uploaded = request.files.get("makalah")
    title = request.form.get("judul", "").strip()
    if not title:
        flash(_t("msg_title_required"), "error")
        return tujuan
    if not uploaded or not uploaded.filename:
        flash(_t("msg_upload_required"), "error")
        return tujuan
    if not uploaded.filename.lower().endswith(".pdf"):
        flash(_t("msg_upload_format"), "error")
        return tujuan
    content = uploaded.stream.read(MAX_PAPER + 1)
    if len(content) > MAX_PAPER:
        flash(_t("msg_upload_too_large"), "error")
        return tujuan
    if not content.startswith(b"%PDF"):
        flash(_t("msg_upload_unreadable"), "error")
        return tujuan
    old = col("papers").find_one({"registration_id": registration["_id"]})
    file_id = files.put(content, content_type="application/pdf")
    col("papers").replace_one({"registration_id": registration["_id"]}, {
        "registration_id": registration["_id"], "judul": title, "file_id": file_id,
        "tanggal_upload": datetime.now()}, upsert=True)
    if old and old.get("file_id"):
        files.delete(old["file_id"])
    flash(_t("msg_paper_uploaded"), "success")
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
    registration, pesan = certificate_registration(registration_id)
    if pesan:
        flash(pesan, "error")
        return _kembali_ke_pendaftaran()
    staged = col("pending_certificates").find_one({"registration_id": registration["_id"]})
    old = col("certificates").find_one({"registration_id": registration["_id"]})
    number = old["nomor"] if old else "CERT-" + datetime.now().strftime("%Y%m%d") + "-" + uuid4().hex[:8].upper()
    code = old["kode_verifikasi"] if old else uuid4().hex
    if staged:
        # Admin sudah mengunggah PDF sendiri: pakai berkas itu.
        try:
            content = files.get(staged["file_id"]).read()
        except NoFile:
            abort(404)
        source = "unggahan admin"
        filename = staged.get("nama_file", "sertifikat.pdf")
    else:
        # Tidak ada unggahan: buat sertifikat PDF otomatis lengkap dengan QR validasi.
        event = required_record("events", str(registration["event_id"]))
        user = required_record("users", str(registration["user_id"]))
        content = pdf_bytes(registration, event, user, number, code, get_lang(session))
        source = "dibuat sistem"
        filename = "sertifikat.pdf"
    if not valid_pdf(content, MAX_CERTIFICATE):
        flash(_t("msg_upload_unreadable"), "error")
        return _kembali_ke_pendaftaran()
    file_id = files.put(content, content_type="application/pdf", filename=filename)
    try:
        col("certificates").replace_one({"registration_id": registration["_id"]}, {
            "registration_id": registration["_id"], "nomor": number, "kode_verifikasi": code,
            "file_id": file_id, "tanggal_terbit": datetime.now(),
            "sumber": source, "nama_file": filename}, upsert=True)
    except PyMongoError:
        delete_gridfs_file(file_id)
        raise
    if old:
        delete_gridfs_file(old.get("file_id"))
    if staged:
        delete_gridfs_file(staged.get("file_id"))
        col("pending_certificates").delete_one({"_id": staged["_id"]})
    flash(_t("msg_certificate_issued"), "success")
    back = request.form.get("back", "").strip()
    if back.startswith("/admin/registrations"):
        return redirect(back)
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
    pdf.setTitle(_t("ticket_pdf_title") + " " + str(registration["_id"]))
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(72, height - 100, _t("ticket_pdf_title"))
    pdf.setFont("Helvetica", 12)
    for index, (label, value) in enumerate((
        (_t("ticket_pdf_name"), user["nama"]), (_t("ticket_pdf_event"), event["judul"]),
        (_t("ticket_pdf_date"), event["tanggal"]),
        (_t("ticket_pdf_time"), f"{event['waktu_mulai']} - {event['waktu_selesai']}"),
        (_t("ticket_pdf_location"), event.get("lokasi", "")),
        (_t("ticket_pdf_registration_id"), str(registration["_id"])),
    )):
        pdf.drawString(72, height - 150 - index * 30, f"{label}: {value}"[:95])
    qr = qrcode.make(url_for("documents.ticket", registration_id=registration["_id"], _external=True))
    qr_stream = BytesIO()
    qr.save(qr_stream, format="PNG")
    qr_stream.seek(0)
    pdf.drawImage(ImageReader(qr_stream), 72, height - 470, 120, 120)
    pdf.drawString(72, height - 490, _t("ticket_pdf_scan"))
    pdf.showPage()
    pdf.save()
    stream.seek(0)
    return send_file(stream, mimetype="application/pdf", as_attachment=True, download_name="e-ticket.pdf")


@bp.post("/admin/registrations/<registration_id>/certificate/upload")
@admin
def upload_certificate(registration_id):
    registration, pesan = certificate_registration(registration_id)
    if pesan:
        flash(pesan, "error")
        return _kembali_ke_pendaftaran()
    tujuan = _kembali_ke_pendaftaran()
    uploaded = request.files.get("sertifikat")
    filename = secure_filename(uploaded.filename) if uploaded and uploaded.filename else ""
    if not uploaded or not filename:
        flash(_t("msg_upload_required"), "error")
        return tujuan
    if not filename.lower().endswith(".pdf"):
        flash(_t("msg_upload_format"), "error")
        return tujuan
    content = uploaded.stream.read(MAX_CERTIFICATE + 1)
    if len(content) > MAX_CERTIFICATE:
        flash(_t("msg_upload_too_large"), "error")
        return tujuan
    if not valid_pdf(content, MAX_CERTIFICATE):
        flash(_t("msg_upload_unreadable"), "error")
        return tujuan
    old = col("pending_certificates").find_one({"registration_id": registration["_id"]})
    file_id = files.put(content, content_type="application/pdf", filename=filename)
    try:
        col("pending_certificates").replace_one({"registration_id": registration["_id"]}, {
            "registration_id": registration["_id"], "file_id": file_id,
            "nama_file": filename, "tanggal_upload": datetime.now()}, upsert=True)
    except PyMongoError:
        delete_gridfs_file(file_id)
        raise
    if old:
        delete_gridfs_file(old.get("file_id"))
    flash(_t("msg_certificate_uploaded"), "success")
    back = request.form.get("back", "").strip()
    if back.startswith("/admin/registrations"):
        return redirect(back)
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
