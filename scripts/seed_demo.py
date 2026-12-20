"""Buat data demo untuk panel 'Perlu tindakan segera' dan halaman verifikasi.

Aman dijalankan ulang: hanya menambah data bertanda _demo=True, dan
menghapus data demo lama sebelum membuat yang baru.

Jalankan: .venv/Scripts/python.exe scripts/seed_demo.py
Hapus:    .venv/Scripts/python.exe scripts/seed_demo.py --clean
"""
import sys
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bson import ObjectId
from gridfs import GridFS
from PIL import Image, ImageDraw
from werkzeug.security import generate_password_hash

from db import col, database

files = GridFS(database, collection="payment_files")

DEMO_USERS = [
    ("Ayu Prameswari", "ayu.demo@kampus.ac.id", "2021001", "082100000001", "Universitas Hasanuddin"),
    ("Bagas Nugroho", "bagas.demo@kampus.ac.id", "2021002", "082100000002", "Universitas Airlangga"),
    ("Citra Halimah", "citra.demo@kampus.ac.id", "2021003", "082100000003", "Universitas Padjadjaran"),
    ("Dimas Saputra", "dimas.demo@kampus.ac.id", "2021004", "082100000004", "Universitas Brawijaya"),
]

DEMO_EVENT_TITLE = "[DEMO] Seminar Nasional Teknologi Terapan 2026"
DEMO_EVENT_FEE = 75000


def clean():
    """Hapus seluruh data demo."""
    regs = list(col("registrations").find({"_demo": True}))
    reg_ids = [r["_id"] for r in regs]
    pays = list(col("payments").find({"registration_id": {"$in": reg_ids}}))
    for pay in pays:
        if pay.get("bukti_file_id"):
            try:
                files.delete(pay["bukti_file_id"])
            except Exception:
                pass
    col("payments").delete_many({"registration_id": {"$in": reg_ids}})
    col("registrations").delete_many({"_demo": True})
    col("users").delete_many({"email": {"$in": [u[1] for u in DEMO_USERS]}})
    col("events").delete_many({"judul": DEMO_EVENT_TITLE})
    print("Data demo dibersihkan.")


def receipt_image(name, amount):
    img = Image.new("RGB", (520, 320), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 509, 309], outline="#2563eb", width=3)
    d.text((32, 34), "BUKTI TRANSFER (DEMO)", fill="#1e3a8a")
    d.text((32, 80), f"Pengirim : {name}", fill="#0f172a")
    d.text((32, 108), "Bank     : BSI", fill="#0f172a")
    d.text((32, 136), f"Nominal  : Rp {amount:,}".replace(",", "."), fill="#0f172a")
    d.text((32, 164), "Ref      : DEMO" + str(int(datetime.now().timestamp()) % 100000), fill="#0f172a")
    d.line([32, 200, 488, 200], fill="#cbd5e1", width=2)
    d.text((32, 226), "Status   : BERHASIL", fill="#166534")
    d.text((32, 254), "Catatan  : Data contoh untuk uji tampilan", fill="#64748b")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main():
    if "--clean" in sys.argv:
        clean()
        return

    clean()

    admin = col("users").find_one({"role": "admin"})
    category = col("categories").find_one({"nama": "Seminar Nasional"}) or col("categories").find_one()
    if not admin or not category:
        raise SystemExit("Butuh 1 admin dan 1 kategori. Jalankan init_db.py dulu.")

    today = datetime.now()
    event_id = col("events").insert_one({
        "judul": DEMO_EVENT_TITLE,
        "tema": "Transformasi Digital untuk Ketahanan Industri",
        "deskripsi": "Kegiatan contoh untuk menguji panel verifikasi dan pembayaran.",
        "jenis": "seminar",
        "kategori_id": category["_id"],
        "tanggal": (today + timedelta(days=14)).strftime("%Y-%m-%d"),
        "waktu_mulai": "09:00", "waktu_selesai": "12:00",
        "lokasi": "Aula Fakultas Sains dan Teknologi",
        "biaya": DEMO_EVENT_FEE,
        "kuota": 50,
        "batas_bayar": (today + timedelta(days=7)).strftime("%Y-%m-%d"),
        "poster": None,
        "created_by": admin["_id"], "created_at": today,
    }).inserted_id

    # 3 pendaftar menunggu verifikasi (memenuhi panel "Perlu tindakan")
    for i, (nama, email, nim, telp, institusi) in enumerate(DEMO_USERS[:3]):
        user_id = col("users").insert_one({
            "nama": nama, "email": email,
            "password_hash": generate_password_hash("Demo12345!"),
            "role": "peserta", "nim_nip": nim, "no_telp": telp, "institusi": institusi,
        }).inserted_id
        # 2 di antaranya sudah unggah bukti bayar -> muncul di halaman pembayaran
        status = "menunggu"
        reg_id = col("registrations").insert_one({
            "user_id": user_id, "event_id": event_id, "status": status,
            "tanggal_daftar": today - timedelta(hours=6 - i), "_demo": True,
        }).inserted_id
        if i < 2:
            file_id = files.put(receipt_image(nama, DEMO_EVENT_FEE), filename=f"bukti-{nim}.png",
                                contentType="image/png")
            col("payments").insert_one({
                "registration_id": reg_id, "bukti_file_id": file_id, "status": "menunggu",
                "tanggal_upload": today - timedelta(hours=4 - i),
                "verified_by": None, "verified_at": None,
            })

    print("Data demo dibuat:")
    print(f"  Event   : {DEMO_EVENT_TITLE}")
    print("  Peserta : 3 akun demo (password: Demo12345!)")
    print("  Menunggu verifikasi: 3 pendaftar, 2 bukti pembayaran")
    print("Hapus dengan: .venv/Scripts/python.exe seed_demo.py --clean")


if __name__ == "__main__":
    main()
