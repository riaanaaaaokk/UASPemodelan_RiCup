"""Master data kegiatan: kategori, kegiatan, narasumber, panitia dan rundown."""
import base64
import binascii
import re
from datetime import datetime, time
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from bson import ObjectId
from bson.errors import InvalidId
from PIL import Image, UnidentifiedImageError
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, session, url_for
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from flask_login import current_user, login_required
from pymongo.errors import DuplicateKeyError, PyMongoError

from db import col
from i18n import DEFAULT_LANG, get_lang, translate
from middleware import role_required
from routes.notifications import add_notification
from timeutil import now, today as today_local

bp = Blueprint("master", __name__)
PHOTO_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "speakers"
EVENT_POSTER_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "events"
MAX_EVENT_POSTER = 5 * 1024 * 1024
EVENT_IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
# Foto narasumber tampil sebagai avatar bulat; simpan sebagai persegi 800px.
MAX_SPEAKER_PHOTO = 5 * 1024 * 1024
SPEAKER_PHOTO_SIZE = 800
SPEAKER_PHOTO_FORMATS = {"JPEG", "PNG"}


class PosterTidakValid(Exception):
    """Poster yang diunggah tidak memenuhi syarat; pesannya ditampilkan di form."""


def _t(key, **kwargs):
    return translate(key, get_lang(session), **kwargs)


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


JENIS_KATEGORI_FALLBACK = "lainnya"


def category_group(nama):
    """Petakan nama kategori bebas menjadi jenis kegiatan terkait (kata kunci)."""
    low = (nama or "").lower()
    if "seminar" in low:
        return "seminar"
    if "konferensi" in low or "conference" in low:
        return "konferensi"
    if "workshop" in low or "lokakarya" in low or "pelatihan" in low:
        return "workshop"
    if "webinar" in low:
        return "webinar"
    return JENIS_KATEGORI_FALLBACK


def categories_payload():
    """Kategori yang boleh dipilih untuk tiap jenis kegiatan.

    Jenis menampilkan kategorinya sendiri ditambah kategori 'lainnya' agar
    tidak ada data kategori yang tidak bisa dipakai sama sekali.
    """
    allowed = {}
    for cat in col("categories").find().sort("nama", 1):
        group = category_group(cat.get("nama"))
        target = group if group in ("seminar", "workshop", "webinar", "konferensi") else JENIS_KATEGORI_FALLBACK
        allowed.setdefault(target, []).append(str(cat["_id"]))
    shared = allowed.get(JENIS_KATEGORI_FALLBACK, [])
    return {jenis: allowed.get(jenis, []) + shared
            for jenis in ("seminar", "workshop", "webinar", "konferensi")}


def positive_cost(value):
    try:
        cost = int(value)
        if cost < 0:
            raise ValueError
        return cost
    except ValueError:
        return None


def validasi_gagal(pesan):
    """Tampilkan pesan di halaman form, bukan halaman error 400."""
    flash(pesan, "error")
    return None


def _cek_sesi(title, start, end, event):
    """Kembalikan pesan kesalahan sesi rundown, atau None bila valid."""
    if not title:
        return _t("msg_title_required")
    try:
        datetime.strptime(start, "%H:%M")
        datetime.strptime(end, "%H:%M")
    except ValueError:
        return _t("msg_time_invalid")
    if start >= end:
        return _t("msg_time_order")
    if start < event.get("waktu_mulai", "00:00") or end > event.get("waktu_selesai", "23:59"):
        return _t("msg_session_outside_event", start=event.get("waktu_mulai", ""), end=event.get("waktu_selesai", ""))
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
        flash(_t("msg_name_required"), "error")
        return redirect(url_for("master.categories"))
    try:
        col("categories").insert_one({"nama": name})
    except DuplicateKeyError:
        flash(_t("msg_category_exists"), "error")
    return redirect(url_for("master.categories"))


@bp.post("/admin/categories/<category_id>/edit")
@admin
def category_edit(category_id):
    item = required_record("categories", category_id)
    name = request.form.get("nama", "").strip()
    if not name:
        flash(_t("msg_name_required"), "error")
        return redirect(url_for("master.categories"))
    try:
        col("categories").update_one({"_id": item["_id"]}, {"$set": {"nama": name}})
    except DuplicateKeyError:
        flash(_t("msg_category_exists"), "error")
    return redirect(url_for("master.categories"))


@bp.post("/admin/categories/<category_id>/delete")
@admin
def category_delete(category_id):
    item = required_record("categories", category_id)
    if col("events").find_one({"kategori_id": item["_id"]}):
        flash(_t("msg_category_in_use"), "error")
    else:
        col("categories").delete_one({"_id": item["_id"]})
    return redirect(url_for("master.categories"))


@bp.get("/events")
def events():
    is_admin = current_user.is_authenticated and current_user.is_admin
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
    categories = {c["_id"]: c["nama"] for c in col("categories").find()}
    for item in items:
        item["kategori_nama"] = categories.get(item.get("kategori_id"), "-")
        item["jumlah_pendaftar"] = col("registrations").count_documents({"event_id": item["_id"]})
        item["kapasitas_terpenuhi"] = item.get("kuota", 0) > 0 and item["jumlah_pendaftar"] >= item["kuota"]
        if is_admin:
            item["terima"] = col("registrations").count_documents(
                {"event_id": item["_id"], "status": "diterima"})
            item["tolak"] = col("registrations").count_documents(
                {"event_id": item["_id"], "status": "ditolak"})
            item["menunggu"] = col("registrations").count_documents(
                {"event_id": item["_id"], "status": "menunggu"})
            item["bayar_menunggu"] = col("payments").count_documents(
                {"registration_id": {"$in": [r["_id"] for r in col("registrations").find(
                    {"event_id": item["_id"]}, {"_id": 1})]}, "status": "menunggu"})
            item["sertifikat"] = col("certificates").count_documents(
                {"event_id": item["_id"]})
            item["narasumber"] = col("event_speakers").count_documents(
                {"event_id": item["_id"]})
    filters = {key: value for key, value in (("judul", title), ("kategori", category_id),
               ("dari", date_start), ("sampai", date_end), ("narasumber", speaker)) if value}
    return render_template("master/events.html", items=items, filters=filters,
                           categories=col("categories").find().sort("nama", 1),
                           page=page, pages=(total + size - 1) // size, total=total,
                           is_admin=is_admin)


@bp.route("/admin/events/new", methods=["GET", "POST"])
@admin
def event_add():
    isian = None
    if request.method == "POST":
        isian = _isian_form_kegiatan()
        try:
            data = event_form()
        except PosterTidakValid as error:
            flash(str(error), "error")
            data = None
        if data is not None:
            data["created_by"] = oid(current_user.id)
            data["created_at"] = now()
            try:
                result = col("events").insert_one(data)
            except PyMongoError:
                delete_event_poster(data.get("poster"))
                raise
            flash(_t("msg_event_created_continue"), "success")
            return redirect(url_for("master.schedule", event_id=result.inserted_id))
    return render_template("master/event_form.html", item=isian or None,
                           categories=col("categories").find().sort("nama", 1),
                           kategori_grup=categories_payload())


def _isian_form_kegiatan():
    """Salin isian form agar tidak hilang saat validasi gagal."""
    form = request.form
    return {
        "judul": form.get("judul", "").strip(), "tema": form.get("tema", "").strip(),
        "deskripsi": form.get("deskripsi", "").strip(), "jenis": form.get("jenis", ""),
        "kategori_id": oid(form.get("kategori_id")) if form.get("kategori_id") else None,
        "tanggal": form.get("tanggal", "").strip(), "waktu_mulai": form.get("waktu_mulai", "").strip(),
        "waktu_selesai": form.get("waktu_selesai", "").strip(),
        "lokasi": form.get("lokasi", "").strip(), "biaya": form.get("biaya", "").strip(),
        "kuota": form.get("kuota", "").strip(), "batas_bayar": form.get("batas_bayar", "").strip(),
    }


def event_form(previous=None):
    """Validasi form kegiatan. Kembalikan dict data, atau None bila ada isian salah."""
    form = request.form
    title = form.get("judul", "").strip()
    date = form.get("tanggal", "").strip()
    start = form.get("waktu_mulai", "").strip()
    end = form.get("waktu_selesai", "").strip()
    kind = form.get("jenis", "")

    if not title:
        return validasi_gagal(_t("msg_title_required"))
    if kind not in ("seminar", "workshop", "webinar", "konferensi"):
        return validasi_gagal(_t("msg_kind_invalid"))

    category = col("categories").find_one({"_id": oid(form.get("kategori_id"))}) if form.get("kategori_id") else None
    if not category:
        return validasi_gagal(_t("msg_category_required"))
    if category_group(category.get("nama")) not in (kind, JENIS_KATEGORI_FALLBACK):
        return validasi_gagal(_t("msg_kategori_invalid"))

    if not date:
        return validasi_gagal(_t("msg_date_required"))
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return validasi_gagal(_t("msg_date_invalid"))

    if not start or not end:
        return validasi_gagal(_t("msg_time_required"))
    try:
        datetime.strptime(start, "%H:%M")
        datetime.strptime(end, "%H:%M")
    except ValueError:
        return validasi_gagal(_t("msg_time_invalid"))
    if start >= end:
        return validasi_gagal(_t("msg_time_order"))

    cost = positive_cost(form.get("biaya", "0"))
    if cost is None:
        return validasi_gagal(_t("msg_cost_invalid"))
    quota = positive_cost(form.get("kuota", "0") or "0")
    if quota is None:
        return validasi_gagal(_t("msg_quota_invalid"))

    payment_deadline = form.get("batas_bayar", "").strip()
    if payment_deadline:
        try:
            datetime.strptime(payment_deadline, "%Y-%m-%d")
        except ValueError:
            return validasi_gagal(_t("msg_date_invalid"))

    data = {
        "judul": title, "tema": form.get("tema", "").strip(),
        "deskripsi": form.get("deskripsi", "").strip(), "jenis": kind,
        "kategori_id": category["_id"], "tanggal": date,
        "waktu_mulai": start, "waktu_selesai": end,
        "lokasi": form.get("lokasi", "").strip(), "biaya": cost,
        "kuota": quota, "batas_bayar": payment_deadline,
    }
    data["poster"] = event_poster_from_form((previous or {}).get("poster"))
    return data


def event_poster_from_form(previous=None):
    uploaded = request.files.get("poster")
    if not uploaded or not uploaded.filename:
        return previous
    content = uploaded.stream.read(MAX_EVENT_POSTER + 1)
    if len(content) > MAX_EVENT_POSTER:
        raise PosterTidakValid(_t("msg_poster_too_large"))
    try:
        image = Image.open(BytesIO(content))
        image_format = image.format
        if image_format not in EVENT_IMAGE_FORMATS or image.width * image.height > 20_000_000:
            raise PosterTidakValid(_t("msg_poster_invalid"))
        image.verify()
        image = Image.open(BytesIO(content))
        image.load()
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, ValueError):
        raise PosterTidakValid(_t("msg_poster_invalid"))

    EVENT_POSTER_DIR.mkdir(parents=True, exist_ok=True)
    filename = uuid4().hex + EVENT_IMAGE_FORMATS[image_format]
    target = EVENT_POSTER_DIR / filename
    normalized = BytesIO()
    image.save(normalized, format=image_format, optimize=True)
    target.write_bytes(normalized.getvalue())
    return filename


def delete_event_poster(filename):
    if not filename or Path(filename).name != filename:
        return
    target = EVENT_POSTER_DIR / filename
    if target.parent == EVENT_POSTER_DIR and target.is_file():
        target.unlink()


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
    already_registered = current_user.is_authenticated and bool(col("registrations").find_one(
        {"event_id": event["_id"], "user_id": ObjectId(current_user.id)}))
    event["jumlah_pendaftar"] = col("registrations").count_documents({"event_id": event["_id"]})
    today = today_local()
    can_register = (
        current_user.is_authenticated and not current_user.is_admin
        and not already_registered
        and event["tanggal"] >= today
        and not (event.get("kuota", 0) > 0
                 and col("registrations").count_documents({"event_id": event["_id"]}) >= event["kuota"])
    )
    return render_template("master/event_detail.html", event=event,
                           category=category, links=links, speakers=speakers,
                           sessions=sessions, rundown=rundown_view(sessions, speakers), committee=committee, reviews=reviews, reviewers=reviewers,
                           can_review=can_review, can_register=can_register, already_registered=already_registered, today=today,
                           average=(sum(r["rating"] for r in reviews) / len(reviews) if reviews else None))


@bp.route("/admin/events/<event_id>/edit", methods=["GET", "POST"])
@admin
def event_edit(event_id):
    item = required_record("events", event_id)
    isian = None
    if request.method == "POST":
        isian = _isian_form_kegiatan()
        isian["poster"] = item.get("poster")
        try:
            data = event_form(item)
        except PosterTidakValid as error:
            flash(str(error), "error")
            data = None
        if data is not None:
            try:
                col("events").update_one({"_id": item["_id"]}, {"$set": data})
            except PyMongoError:
                if data.get("poster") != item.get("poster"):
                    delete_event_poster(data.get("poster"))
                raise
            if data.get("poster") != item.get("poster"):
                delete_event_poster(item.get("poster"))
            if request.form.get("lanjut_ke") == "schedule":
                return redirect(url_for("master.schedule", event_id=event_id))
            return redirect(url_for("master.event_detail", event_id=event_id))
    return render_template("master/event_form.html", item=isian or item,
                           categories=col("categories").find().sort("nama", 1),
                           kategori_grup=categories_payload())


@bp.post("/admin/events/<event_id>/delete")
@admin
def event_delete(event_id):
    item = required_record("events", event_id)
    registrations = list(col("registrations").find({"event_id": item["_id"]}))
    registration_ids = [registration["_id"] for registration in registrations]
    user_ids = {registration["user_id"] for registration in registrations}
    for user_id in user_ids:
        add_notification(user_id, "Kegiatan dibatalkan",
                         f"Kegiatan {item['judul']} dibatalkan.", "event_cancelled", item["_id"])

    # Kegiatan dihapus, tetapi riwayat pendaftaran & karya peserta (sertifikat,
    # makalah) sengaja dipertahankan agar tidak hilang dari akun peserta.
    # Data operasional kegiatan (pembayaran, kehadiran, materi) dibersihkan.
    file_ids = []
    for material in col("materials").find({"event_id": item["_id"]}, {"file_id": 1}):
        if material.get("file_id"):
            file_ids.append(material["file_id"])
    if registration_ids:
        for doc in col("payments").find({"registration_id": {"$in": registration_ids}}, {"bukti_file_id": 1}):
            if doc.get("bukti_file_id"):
                file_ids.append(doc["bukti_file_id"])
        for name in ("payments", "attendance", "pending_certificates"):
            col(name).delete_many({"registration_id": {"$in": registration_ids}})

    for name in ("event_speakers", "sessions", "committees", "reviews", "materials"):
        col(name).delete_many({"event_id": item["_id"]})
    col("notifications").delete_many({"kind": "reminder", "reference_id": item["_id"]})
    col("events").delete_one({"_id": item["_id"]})
    delete_event_poster(item.get("poster"))

    if file_ids:
        from gridfs import GridFS, NoFile
        from db import database
        store = GridFS(database)
        for file_id in file_ids:
            try:
                store.delete(file_id)
            except NoFile:
                pass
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
    keyword = (request.args.get("q") or "").strip()[:80]
    criteria = {}
    if keyword:
        pattern = re.compile(re.escape(keyword), re.IGNORECASE)
        criteria = {"$or": [{"nama": pattern}, {"institusi": pattern},
                            {"jabatan": pattern}, {"profil": pattern}]}
    total = col("speakers").count_documents(criteria)
    overall = total if not keyword else col("speakers").count_documents({})
    if page > max(1, (total + 9) // 10):
        page = max(1, (total + 9) // 10)
    items = list(col("speakers").find(criteria).sort([("nama", 1), ("_id", 1)])
                 .skip((page - 1) * 10).limit(10))
    # Berapa kegiatan memakai tiap narasumber (read-only, sekadar info kartu).
    speaker_ids = [item["_id"] for item in items]
    links_by_speaker = {}
    for link in col("event_speakers").find({"speaker_id": {"$in": speaker_ids}}, {"speaker_id": 1}):
        links_by_speaker[link["speaker_id"]] = links_by_speaker.get(link["speaker_id"], 0) + 1
    # Statistik kepala halaman selalu menggambarkan seluruh koleksi.
    matching = col("speakers").find({}, {"foto": 1, "institusi": 1, "jabatan": 1})
    complete = with_photo = 0
    for item in matching:
        if item.get("institusi") and item.get("jabatan"):
            complete += 1
        if str(item.get("foto") or "").strip() not in ("", "None"):
            with_photo += 1
    return render_template("master/speakers.html", items=items, page=page, total=total,
                           pages=(total + 9) // 10,
                           keyword=keyword, overall=overall,
                           links_by_speaker=links_by_speaker,
                           complete=complete, with_photo=with_photo)


def _save_speaker_photo(data):
    """Validasi, potong persegi, kecilkan, lalu simpan foto narasumber sebagai JPEG."""
    if len(data) > MAX_SPEAKER_PHOTO:
        raise PosterTidakValid(_t("msg_photo_too_large"))
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in SPEAKER_PHOTO_FORMATS:
                raise PosterTidakValid(_t("msg_upload_format"))
            image.load()
            width, height = image.size
            side = min(width, height)
            left = (width - side) // 2
            top = (height - side) // 2
            square = image.crop((left, top, left + side, top + side))
            if square.mode in ("RGBA", "LA", "P"):
                square = square.convert("RGBA")
                background = Image.new("RGB", square.size, (255, 255, 255))
                background.paste(square, mask=square.split()[-1])
                square = background
            else:
                square = square.convert("RGB")
            if square.width > SPEAKER_PHOTO_SIZE:
                square = square.resize((SPEAKER_PHOTO_SIZE, SPEAKER_PHOTO_SIZE), Image.LANCZOS)
            PHOTO_DIR.mkdir(parents=True, exist_ok=True)
            filename = uuid4().hex + ".jpg"
            square.save(PHOTO_DIR / filename, "JPEG", quality=88, optimize=True)
    except PosterTidakValid:
        raise
    except (UnidentifiedImageError, OSError, ValueError):
        raise PosterTidakValid(_t("msg_upload_format"))
    return filename


def _photo_from_crop():
    """Foto hasil penyesuaian di browser (data URL) untuk peramban tanpa DataTransfer."""
    raw = request.form.get("foto_data", "").strip()
    if not raw:
        return None
    header, separator, payload = raw.partition(",")
    if not separator or not header.startswith("data:image/"):
        raise PosterTidakValid(_t("msg_upload_format"))
    try:
        return _save_speaker_photo(base64.b64decode(payload, validate=True))
    except (binascii.Error, ValueError):
        raise PosterTidakValid(_t("msg_upload_format"))


def photo_from_form(previous=None):
    cropped = _photo_from_crop()
    if cropped:
        return cropped
    photo = request.files.get("foto")
    if not photo or not photo.filename:
        return previous
    return _save_speaker_photo(photo.read())


def speaker_form(previous=None):
    name = request.form.get("nama", "").strip()
    if not name:
        flash(_t("msg_name_required"), "error")
        return None
    return {"nama": name, "foto": photo_from_form(previous),
            "institusi": request.form.get("institusi", "").strip(),
            "jabatan": request.form.get("jabatan", "").strip(),
            "profil": request.form.get("profil", "").strip()}


@bp.route("/admin/speakers/new", methods=["GET", "POST"])
@admin
def speaker_add():
    isian = None
    if request.method == "POST":
        isian = _isian_form_speaker()
        try:
            data = speaker_form()
        except PosterTidakValid as error:
            flash(str(error), "error")
            data = None
        if data is not None:
            col("speakers").insert_one(data)
            return redirect(url_for("master.speaker_list"))
    return render_template("master/speaker_form.html", item=isian or None)


def _isian_form_speaker():
    return {field: request.form.get(field, "").strip() for field in ("nama", "institusi", "jabatan", "profil")}


@bp.route("/admin/speakers/<speaker_id>/edit", methods=["GET", "POST"])
@admin
def speaker_edit(speaker_id):
    item = required_record("speakers", speaker_id)
    isian = None
    if request.method == "POST":
        isian = _isian_form_speaker()
        isian["foto"] = item.get("foto")
        try:
            data = speaker_form(item.get("foto"))
        except PosterTidakValid as error:
            flash(str(error), "error")
            data = None
        if data is not None:
            col("speakers").update_one({"_id": item["_id"]}, {"$set": data})
            if item.get("foto") and data["foto"] != item["foto"]:
                (PHOTO_DIR / item["foto"]).unlink(missing_ok=True)
            return redirect(url_for("master.speaker_list"))
    return render_template("master/speaker_form.html", item=isian or item)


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
        flash(_t("msg_role_invalid"), "error")
        return redirect(url_for("master.event_detail", event_id=event_id))
    col("event_speakers").update_one(
        {"event_id": oid(event_id), "speaker_id": person["_id"], "peran": role},
        {"$setOnInsert": {"event_id": oid(event_id), "speaker_id": person["_id"], "peran": role}}, upsert=True)
    flash(_t("msg_speaker_assigned"), "success")
    return redirect(url_for("master.people", event_id=event_id))


@bp.post("/admin/events/<event_id>/speakers/<link_id>/delete")
@admin
def unassign_speaker(event_id, link_id):
    required_record("events", event_id)
    col("event_speakers").delete_one({"_id": oid(link_id), "event_id": oid(event_id)})
    return redirect(url_for("master.people", event_id=event_id))


@bp.route("/admin/events/<event_id>/schedule", methods=["GET", "POST"])
@admin
def schedule(event_id):
    event = required_record("events", event_id)
    if request.method == "POST":
        start = request.form.get("waktu_mulai", "")
        end = request.form.get("waktu_selesai", "")
        title = request.form.get("judul", "").strip()
        pesan = _cek_sesi(title, start, end, event)
        if pesan:
            flash(pesan, "error")
            return redirect(url_for("master.schedule", event_id=event_id))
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
    return render_template("master/schedule.html", event=event,
                           speakers=list(col("speakers").find().sort("nama", 1)),
                           sessions=col("sessions").find({"event_id": event["_id"]}).sort("waktu_mulai", 1))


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
    pesan = _cek_sesi(title, start, end, event)
    if pesan:
        flash(pesan, "error")
        return redirect(url_for("master.schedule", event_id=event_id))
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


RUNDOWN_COLUMNS = {"block": "blok", "waktu mulai": "mulai", "waktu selesai": "selesai", "agenda": "judul"}


def parse_clock(value):
    if isinstance(value, (datetime, time)):
        return value.strftime("%H:%M")
    if isinstance(value, str):
        try:
            return datetime.strptime(value.strip(), "%H:%M").strftime("%H:%M")
        except ValueError:
            return None
    return None


def duration_minutes(start, end):
    start_h, start_m = map(int, start.split(":"))
    end_h, end_m = map(int, end.split(":"))
    return (end_h * 60 + end_m) - (start_h * 60 + start_m)


def rundown_view(sessions, speakers=None):
    speakers = speakers or {}
    return [{"blok": s.get("blok", ""), "mulai": s["waktu_mulai"], "selesai": s["waktu_selesai"],
             "durasi": duration_minutes(s["waktu_mulai"], s["waktu_selesai"]), "judul": s["judul"],
             "narasumber": speakers.get(s.get("speaker_id"), {}).get("nama", "-"),
             "moderator": speakers.get(s.get("moderator_id"), {}).get("nama", "-")}
            for s in sessions]


def read_rundown(upload, event, lang=DEFAULT_LANG):
    try:
        workbook = load_workbook(upload, read_only=True, data_only=True)
    except Exception:
        return None, [translate("msg_rundown_file_unreadable", lang)]
    rows = list(workbook.active.iter_rows(values_only=True))
    workbook.close()
    if not rows:
        return None, [translate("msg_rundown_file_empty", lang)]
    header = [str(c).strip().lower() if c is not None else "" for c in rows[0]]
    missing = [name.title() for name in RUNDOWN_COLUMNS if name not in header]
    if missing:
        return None, [translate("msg_rundown_missing_columns", lang, columns=", ".join(missing))]
    index = {RUNDOWN_COLUMNS[name]: header.index(name) for name in RUNDOWN_COLUMNS}
    sessions, errors = [], []
    for number, row in enumerate(rows[1:], start=2):
        values = {field: row[i] if i < len(row) else None for field, i in index.items()}
        if all(v in (None, "") for v in values.values()):
            continue
        judul = str(values["judul"] or "").strip()
        mulai = parse_clock(values["mulai"])
        selesai = parse_clock(values["selesai"])
        if not judul or mulai is None or selesai is None or mulai >= selesai:
            errors.append(translate("msg_rundown_row_invalid", lang, row=number))
            continue
        if mulai < event["waktu_mulai"] or selesai > event["waktu_selesai"]:
            errors.append(translate("msg_rundown_outside_event", lang, row=number,
                                    start=event["waktu_mulai"], end=event["waktu_selesai"]))
            continue
        sessions.append({"blok": str(values["blok"] or "").strip(), "judul": judul,
                         "waktu_mulai": mulai, "waktu_selesai": selesai})
    if errors:
        return None, errors
    if not sessions:
        return None, [translate("msg_rundown_no_rows", lang)]
    return sessions, []


@bp.get("/admin/rundown-template.xlsx")
@admin
def rundown_template():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Rundown"
    sheet.append(["Block", "Waktu Mulai", "Waktu Selesai", "Agenda"])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    sheet.append(["Pre-Opening", "07:45", "09:15", "OC Preparation & Briefing"])
    sheet.append(["Opening", "09:40", "09:45", "Opening by MC"])
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return send_file(stream, as_attachment=True,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     download_name="template-rundown.xlsx")


@bp.post("/admin/events/<event_id>/rundown/import")
@admin
def rundown_import(event_id):
    event = required_record("events", event_id)
    upload = request.files.get("file")
    if not upload or not upload.filename.lower().endswith(".xlsx"):
        flash(_t("msg_rundown_file_required"), "error")
        return redirect(url_for("master.schedule", event_id=event_id))
    rows, errors = read_rundown(upload, event, get_lang(session))
    if errors:
        for message in errors[:10]:
            flash(message, "error")
        return redirect(url_for("master.schedule", event_id=event_id))
    col("sessions").delete_many({"event_id": event["_id"]})
    col("sessions").insert_many([{**row, "event_id": event["_id"], "speaker_id": None, "moderator_id": None}
                                 for row in rows])
    flash(_t("msg_rundown_updated", count=len(rows)), "success")
    return redirect(url_for("master.schedule", event_id=event_id))


TITLES = {"dr", "drs", "drg", "prof", "ir", "s", "m", "a", "ph", "h", "hj"}


def _inisial(nama):
    """Inisial dua kata pertama, melewati gelar ("Dr.", "M.Kom.")."""
    words = [w for w in nama.replace(",", " ").split() if w[:1].isalpha() and not w.endswith(".")]
    words = [w for w in words if w.strip(".").lower() not in TITLES]
    return "".join(w[0].upper() for w in words[:2]) or "?"


@bp.get("/admin/events/<event_id>/people")
@admin
def people(event_id):
    event = required_record("events", event_id)
    directory = {person["_id"]: person for person in col("speakers").find()}
    on_duty = []
    for link in col("event_speakers").find({"event_id": event["_id"]}):
        person = directory.get(link.get("speaker_id"))
        if not person:
            continue
        on_duty.append({"link_id": link["_id"], "nama": person["nama"], "inisial": _inisial(person["nama"]),
                        "institusi": person.get("institusi", ""), "peran": link.get("peran", "narasumber")})
    on_duty.sort(key=lambda row: (row["peran"] != "narasumber", row["nama"].lower()))
    committee = [{"_id": row["_id"], "nama": row["nama"], "inisial": _inisial(row["nama"]),
                  "jabatan": row.get("jabatan", "")}
                 for row in col("committees").find({"event_id": event["_id"]}).sort("nama", 1)]
    return render_template("master/people.html", event=event,
                           speakers=list(col("speakers").find().sort("nama", 1)),
                           on_duty=on_duty, committee=committee,
                           n_narasumber=sum(1 for row in on_duty if row["peran"] == "narasumber"),
                           n_moderator=sum(1 for row in on_duty if row["peran"] == "moderator"))


@bp.post("/admin/events/<event_id>/committee")
@admin
def committee_add(event_id):
    required_record("events", event_id)
    name = request.form.get("nama", "").strip()
    role = request.form.get("jabatan", "").strip()
    if not name:
        flash(_t("msg_name_required"), "error")
        return redirect(url_for("master.people", event_id=event_id))
    if not role:
        flash(_t("msg_role_required"), "error")
        return redirect(url_for("master.people", event_id=event_id))
    col("committees").insert_one({"event_id": oid(event_id), "nama": name, "jabatan": role})
    flash(_t("msg_committee_added", nama=name), "success")
    return redirect(url_for("master.people", event_id=event_id))


@bp.post("/admin/events/<event_id>/committee/<committee_id>/edit")
@admin
def committee_edit(event_id, committee_id):
    required_record("events", event_id)
    name = request.form.get("nama", "").strip()
    role = request.form.get("jabatan", "").strip()
    if not name:
        flash(_t("msg_name_required"), "error")
        return redirect(url_for("master.people", event_id=event_id))
    if not role:
        flash(_t("msg_role_required"), "error")
        return redirect(url_for("master.people", event_id=event_id))
    col("committees").update_one({"_id": oid(committee_id), "event_id": oid(event_id)},
                                 {"$set": {"nama": name, "jabatan": role}})
    flash(_t("msg_committee_updated", nama=name), "success")
    return redirect(url_for("master.people", event_id=event_id))


@bp.post("/admin/events/<event_id>/committee/<committee_id>/delete")
@admin
def committee_delete(event_id, committee_id):
    required_record("events", event_id)
    col("committees").delete_one({"_id": oid(committee_id), "event_id": oid(event_id)})
    flash(_t("msg_committee_removed"), "success")
    return redirect(url_for("master.people", event_id=event_id))
