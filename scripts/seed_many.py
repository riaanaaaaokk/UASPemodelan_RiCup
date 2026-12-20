"""Isi database dengan banyak data dummy (events, peserta, pendaftaran, pembayaran,
kehadiran, sertifikat, makalah, materi, narasumber, rundown, notifikasi, ulasan).

Dipakai oleh run_local.py (database tiruan di memori) atau bisa dijalankan langsung
terhadap MongoDB sungguhan: .venv/Scripts/python.exe scripts/seed_many.py
"""
import random
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bson import ObjectId
from gridfs import GridFS
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas
from werkzeug.security import generate_password_hash

from db import col, database

random.seed(42)

payment_files = GridFS(database, collection="payment_files")
document_files = GridFS(database, collection="document_files")
material_files = GridFS(database, collection="material_files")

NOW = datetime.now(timezone.utc)
PASSWORD = generate_password_hash("Demo12345!")

PARTICIPANTS = [
    ("Ayu Prameswari", "2021001", "Universitas Hasanuddin"),
    ("Bagas Nugroho", "2021002", "Universitas Airlangga"),
    ("Citra Halimah", "2021003", "Universitas Padjadjaran"),
    ("Dimas Saputra", "2021004", "Universitas Brawijaya"),
    ("Eka Fitriani", "2021005", "Universitas Indonesia"),
    ("Fajar Ramadhan", "2021006", "Institut Teknologi Bandung"),
    ("Gita Maharani", "2021007", "Universitas Gadjah Mada"),
    ("Hendra Wijaya", "2021008", "Institut Teknologi Sepuluh Nopember"),
    ("Intan Permata", "2021009", "Universitas Diponegoro"),
    ("Joko Susilo", "2021010", "Universitas Negeri Malang"),
    ("Kartika Sari", "2021011", "Universitas Sebelas Maret"),
    ("Lukman Hakim", "2021012", "Universitas Sumatera Utara"),
    ("Maya Anggraini", "2021013", "Universitas Padjadjaran"),
    ("Naufal Rizky", "2021014", "UIN Sunan Kalijaga"),
    ("Oktavia Putri", "2021015", "Universitas Brawijaya"),
    ("Putra Mahendra", "2021016", "Universitas Udayana"),
    ("Qonita Azzahra", "2021017", "UIN Jakarta"),
    ("Rizki Febrian", "2021018", "Universitas Diponegoro"),
    ("Salsabila Nur", "2021019", "Universitas Airlangga"),
    ("Taufik Hidayat", "2021020", "Universitas Hasanuddin"),
]

SPEAKERS = [
    ("Prof. Dr. Bambang Suryadi", "Universitas Indonesia", "Guru Besar Ilmu Komputer",
     "Peneliti kecerdasan artifisial dan sistem cerdas dengan lebih dari 80 publikasi ilmiah."),
    ("Dr. Ratna Dewi Kusuma", "Institut Teknologi Bandung", "Kepala Pusat Riset Energi",
     "Pakar energi terbarukan dan transisi energi berkelanjutan."),
    ("Ir. Hendro Prasetyo, M.T.", "Universitas Gadjah Mada", "Dosen Teknik Elektro",
     "Praktisi IoT dan sistem tertanam untuk industri manufaktur."),
    ("Dr. Sinta Maharani", "Universitas Padjadjaran", "Ketua Program Studi Sistem Informasi",
     "Fokus pada tata kelola data, privasi, dan keamanan informasi."),
    ("Andi Wijaya, S.Kom., M.Kom.", "PT Nusantara Digital", "Senior Cloud Architect",
     "Arsitek cloud dengan pengalaman lebih dari 12 tahun di industri teknologi."),
    ("dr. Lestari Wulandari, M.Kes.", "RSUP Dr. Kariadi", "Dokter Spesialis Kesehatan Masyarakat",
     "Penggiat transformasi kesehatan digital dan rekam medis elektronik."),
    ("Prof. Dr. Ahmad Fauzi", "Universitas Airlangga", "Guru Besar Manajemen",
     "Konsultan transformasi organisasi dan kepemimpinan strategis."),
    ("Nadia Salsabila, S.Ds.", "Studio Kreasi Nusantara", "Lead Product Designer",
     "Perancang produk digital dengan pendekatan design thinking."),
    ("Dr. Rudi Hartono", "Badan Riset dan Inovasi Nasional", "Peneliti Utama",
     "Pakar kebijakan riset nasional dan publikasi ilmiah internasional."),
    ("Wulan Purnama, M.Sc.", "Universitas Diponegoro", "Dosen Statistika Terapan",
     "Spesialis analisis data eksperimen dan pemodelan statistik."),
]

EVENT_TEMPLATES = [
    ("Seminar Nasional Teknologi Terapan 2026", "Transformasi Digital untuk Ketahanan Industri",
     "seminar", "Seminar Nasional", "seminar", -30, "09:00", "12:00", "Aula Fakultas Sains dan Teknologi", 75000, 80),
    ("Konferensi Nasional Sistem Informasi 2026", "Data dan Kecerdasan Artifisial untuk Indonesia Emas",
     "konferensi", "Konferensi", "konferensi", -45, "08:00", "16:00", "Gedung Auditorium Ekonomika", 200000, 150),
    ("Workshop Data Analytics dengan Python", "Dari Pembersihan Data sampai Visualisasi Interaktif",
     "workshop", "Workshop", "workshop", -60, "09:00", "15:00", "Lab Komputer Terpadu", 100000, 40),
    ("Webinar Karier di Industri Teknologi", "Menyiapkan Langkah Awal Menuju Dunia Profesional",
     "webinar", "Webinar", "webinar", -15, "13:00", "15:00", "https://meet.example.test/karier-tech", 0, 200),
    ("Seminar Internasional Green Energy", "Menuju Net Zero 2060: Teknologi dan Kebijakan",
     "seminar", "Seminar Internasional", "seminar", -7, "09:00", "14:30", "Gedung Serbaguna Lantai 3", 125000, 120),
    ("Workshop UI/UX Design Sprint", "Rancang Solusi Digital dalam Satu Hari",
     "workshop", "Workshop", "workshop", 0, "09:00", "16:00", "Studio Desain Kreatif", 85000, 30),
    ("Webinar AI Generatif untuk Produktivitas", "Memanfaatkan AI dalam Pekerjaan Harian",
     "webinar", "Webinar", "webinar", 1, "13:30", "15:30", "https://meet.example.test/ai-produktif", 0, 250),
    ("Seminar Nasional Keamanan Siber", "Melindungi Data di Era Serangan Digital",
     "seminar", "Seminar Nasional", "seminar", 7, "08:30", "12:30", "Aula Utama FST", 90000, 100),
    ("Konferensi Internasional Smart City", "Kota Pintar yang Inklusif dan Berkelanjutan",
     "konferensi", "Konferensi", "konferensi", 14, "08:00", "16:30", "Hotel Grand Ballroom", 250000, 200),
    ("Workshop Cloud dan DevOps", "Implementasi CI/CD dan Infrastruktur Modern",
     "workshop", "Workshop", "workshop", 21, "09:00", "15:30", "Lab Cloud Computing", 120000, 35),
    ("Webinar Riset dan Publikasi Ilmiah", "Strategi Menembus Jurnal Bereputasi",
     "webinar", "Webinar", "webinar", 30, "14:00", "16:00", "https://meet.example.test/riset-ilmiah", 0, 300),
    ("Seminar Nasional Kesehatan Digital", "Inovasi Layanan Kesehatan Berbasis Teknologi",
     "seminar", "Seminar Nasional", "seminar", 45, "09:00", "12:00", "Auditorium Rumah Sakit Pendidikan", 80000, 110),
]


def make_pdf(title, subtitle):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=(400, 260))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(30, 190, title[:48])
    c.setFont("Helvetica", 11)
    c.drawString(30, 165, subtitle[:60])
    c.line(30, 140, 370, 140)
    c.setFont("Helvetica", 9)
    c.drawString(30, 115, "Dokumen contoh - RiCup Demo Data")
    c.drawString(30, 95, "Dibuat otomatis oleh seed_many.py")
    c.showPage()
    c.save()
    return buf.getvalue()


def receipt_image(name, amount):
    img = Image.new("RGB", (520, 320), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 509, 309], outline="#2563eb", width=3)
    d.text((32, 34), "BUKTI TRANSFER (DEMO)", fill="#1e3a8a")
    d.text((32, 80), f"Pengirim : {name}", fill="#0f172a")
    d.text((32, 108), "Bank     : BSI", fill="#0f172a")
    d.text((32, 136), f"Nominal  : Rp {int(amount):,}".replace(",", "."), fill="#0f172a")
    d.text((32, 164), f"Ref      : DEMO{random.randint(10000, 99999)}", fill="#0f172a")
    d.line([32, 200, 488, 200], fill="#cbd5e1", width=2)
    d.text((32, 226), "Status   : BERHASIL", fill="#166534")
    d.text((32, 254), "Catatan  : Data contoh untuk uji tampilan", fill="#64748b")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main():
    random.seed(42)
    admin = col("users").find_one({"role": "admin"})
    if not admin:
        raise SystemExit("Jalankan init_db.py dulu.")

    categories = {c["nama"]: c["_id"] for c in col("categories").find()}

    # --- Peserta ---
    user_ids = []
    for name, nim, institusi in PARTICIPANTS:
        email = name.split()[0].lower() + ".demo@kampus.ac.id"
        existing = col("users").find_one({"email": email})
        if existing:
            user_ids.append(existing["_id"])
            continue
        uid = col("users").insert_one({
            "nama": name, "email": email, "password_hash": PASSWORD,
            "role": "peserta", "nim_nip": nim,
            "no_telp": f"0821{nim[-7:]}", "institusi": institusi, "_demo": True,
        }).inserted_id
        user_ids.append(uid)

    # --- Narasumber ---
    speaker_ids = []
    for nama, institusi, jabatan, profil in SPEAKERS:
        existing = col("speakers").find_one({"nama": nama})
        if existing:
            speaker_ids.append(existing["_id"])
            continue
        sid = col("speakers").insert_one({
            "nama": nama, "foto": None, "institusi": institusi,
            "jabatan": jabatan, "profil": profil, "_demo": True,
        }).inserted_id
        speaker_ids.append(sid)

    # --- Kegiatan ---
    event_ids = []
    event_infos = []
    for (judul, tema, jenis, kategori, _jenis2, offset, mulai, selesai,
         lokasi, biaya, kuota) in EVENT_TEMPLATES:
        tanggal = (NOW + timedelta(days=offset)).strftime("%Y-%m-%d")
        existing = col("events").find_one({"judul": judul})
        if existing:
            eid = existing["_id"]
        else:
            eid = col("events").insert_one({
                "judul": judul, "tema": tema,
                "deskripsi": f"{tema}. Kegiatan {jenis} ini dirancang untuk peserta dari kalangan "
                             "mahasiswa, peneliti, praktisi, dan umum. Dilengkapi sesi tanya jawab, "
                             "materi pendukung, serta sertifikat bagi peserta yang memenuhi ketentuan.",
                "jenis": jenis, "kategori_id": categories.get(kategori),
                "tanggal": tanggal, "waktu_mulai": mulai, "waktu_selesai": selesai,
                "lokasi": lokasi, "biaya": biaya, "kuota": kuota,
                "batas_bayar": (NOW + timedelta(days=offset - 3)).strftime("%Y-%m-%d"),
                "poster": None, "created_by": admin["_id"],
                "created_at": NOW - timedelta(days=max(10, -offset + 20)),
                "_demo": True,
            }).inserted_id
        event_ids.append(eid)
        event_infos.append({"id": eid, "judul": judul, "jenis": jenis,
                            "offset": offset, "biaya": biaya, "tanggal": tanggal})

    # --- Relasi narasumber + rundown + panitia ---
    for idx, info in enumerate(event_infos):
        eid = info["id"]
        picked = random.sample(speaker_ids, k=3)
        if not col("event_speakers").find_one({"event_id": eid}):
            for j, sid in enumerate(picked):
                col("event_speakers").insert_one({
                    "event_id": eid, "speaker_id": sid,
                    "peran": "moderator" if j == 2 else "narasumber",
                })
        if not col("sessions").find_one({"event_id": eid}):
            col("sessions").insert_one({
                "event_id": eid, "judul": "Registrasi dan Pembukaan",
                "waktu_mulai": "08:30", "waktu_selesai": "09:00",
                "speaker_id": None, "moderator_id": None,
            })
            col("sessions").insert_one({
                "event_id": eid, "judul": "Sesi Utama: " + (
                    "Pemaparan Materi" if info["jenis"] != "konferensi" else "Presentasi Paper"),
                "waktu_mulai": "09:00", "waktu_selesai": "11:30",
                "speaker_id": picked[0], "moderator_id": picked[2],
            })
            col("sessions").insert_one({
                "event_id": eid, "judul": "Diskusi Panel dan Penutupan",
                "waktu_mulai": "11:30", "waktu_selesai": "12:30",
                "speaker_id": picked[1], "moderator_id": picked[2],
            })
        if not col("committees").find_one({"event_id": eid}):
            for uid in random.sample(user_ids, k=3):
                user = col("users").find_one({"_id": uid})
                col("committees").insert_one({
                    "event_id": eid, "user_id": uid, "nama": user["nama"],
                    "jabatan": random.choice(["Ketua Panitia", "Sekretaris", "Anggota Divisi Acara"]),
                })

    # --- Materi ---
    for idx, info in enumerate(event_infos):
        eid = info["id"]
        for sid in list(col("event_speakers").find({"event_id": eid}).limit(2)):
            if col("materials").find_one({"event_id": eid, "speaker_id": sid["speaker_id"]}):
                continue
            speaker = col("speakers").find_one({"_id": sid["speaker_id"]})
            pdf = make_pdf("Materi: " + info["judul"], speaker["nama"])
            fid = material_files.put(pdf, content_type="application/pdf",
                                     filename=f"materi-{idx+1}-{str(sid['speaker_id'])[-4:]}.pdf")
            col("materials").insert_one({
                "event_id": eid, "speaker_id": sid["speaker_id"],
                "judul": f"Materi {speaker['nama'].split()[-1]} - {info['judul'][:40]}",
                "file_id": fid, "tanggal_upload": NOW - timedelta(days=3),
            })

    cert_counter = col("certificates").count_documents({})
    reg_counter = 0
    notif_count = 0

    # --- Pendaftaran, pembayaran, kehadiran, sertifikat, makalah, ulasan ---
    for ei, info in enumerate(event_infos):
        eid = info["id"]
        offset = info["offset"]
        # past event: mostly accepted & attended; upcoming: mixture
        candidates = user_ids[:]
        random.shuffle(candidates)
        if offset < 0:
            chosen = candidates[: random.randint(8, 14)]
        else:
            chosen = candidates[: random.randint(5, 10)]

        for ui, uid in enumerate(chosen):
            if col("registrations").find_one({"user_id": uid, "event_id": eid}):
                continue
            user = col("users").find_one({"_id": uid})
            reg_counter += 1
            daftar = NOW - timedelta(days=max(1, abs(offset) + random.randint(1, 10)))
            if offset < 0:
                status = random.choices(["diterima", "ditolak"], weights=[90, 10])[0]
            else:
                status = random.choices(["menunggu", "diterima", "ditolak"], weights=[45, 45, 10])[0]

            reg_id = col("registrations").insert_one({
                "user_id": uid, "event_id": eid, "status": status,
                "tanggal_daftar": daftar, "_demo": True,
            }).inserted_id

            # Pembayaran (event berbayar)
            paid = False
            if info["biaya"] > 0 and status != "ditolak":
                r = random.random()
                if offset < 0:
                    pay_status = "diterima" if r < 0.92 else random.choice(["menunggu", "ditolak"])
                else:
                    pay_status = random.choices(["diterima", "menunggu", "ditolak"], weights=[45, 45, 10])[0]
                if random.random() < 0.85:
                    img = receipt_image(user["nama"], info["biaya"])
                    fid = payment_files.put(img, filename=f"bukti-{user['nim_nip']}-{ei}.png",
                                            contentType="image/png")
                    col("payments").insert_one({
                        "registration_id": reg_id, "bukti_file_id": fid,
                        "status": pay_status,
                        "tanggal_upload": daftar + timedelta(hours=4),
                        "verified_by": admin["_id"] if pay_status != "menunggu" else None,
                        "verified_at": (daftar + timedelta(days=1)) if pay_status != "menunggu" else None,
                    })
                    paid = pay_status == "diterima"
            else:
                paid = True

            # Kehadiran untuk kegiatan lampau
            attended = False
            if offset < 0 and status == "diterima" and random.random() < 0.8:
                col("attendance").insert_one({
                    "registration_id": reg_id, "event_id": eid, "user_id": uid,
                    "checked_in_at": NOW + timedelta(days=offset, hours=-3),
                    "checked_in_by": admin["_id"],
                })
                attended = True

            # Sertifikat untuk peserta yang hadir
            if attended:
                cert_counter += 1
                pdf = make_pdf("SERTIFIKAT", f"Diberikan kepada {user['nama']} - {info['judul'][:30]}")
                fid = document_files.put(pdf, content_type="application/pdf",
                                         filename=f"sertifikat-{cert_counter}.pdf")
                col("certificates").replace_one({"registration_id": reg_id}, {
                    "registration_id": reg_id,
                    "nomor": f"RICUP/{NOW.year}/{cert_counter:04d}",
                    "kode_verifikasi": f"RC{random.randint(100000, 999999)}{cert_counter}",
                    "file_id": fid, "tanggal_terbit": NOW + timedelta(days=offset + 1),
                    "sumber": "dibuat sistem",
                    "nama_file": f"sertifikat-{cert_counter}.pdf",
                }, upsert=True)

            # Makalah untuk konferensi
            if info["jenis"] == "konferensi" and status == "diterima" and random.random() < 0.6:
                pdf = make_pdf("MAKALAH", f"Penulis: {user['nama']} - {info['judul'][:30]}")
                fid = document_files.put(pdf, content_type="application/pdf",
                                         filename=f"makalah-{user['nim_nip']}.pdf")
                col("papers").replace_one({"registration_id": reg_id}, {
                    "registration_id": reg_id, "judul": f"Kontribusi {user['nama']} pada {info['judul']}",
                    "file_id": fid,
                    "tanggal_upload": daftar + timedelta(days=3),
                }, upsert=True)

            # Ulasan untuk kegiatan lampau
            if offset < 0 and status == "diterima" and random.random() < 0.7:
                rating = random.choice([4, 4, 5, 5, 5])
                komentar = random.choice([
                    "Acara sangat bagus dan materinya relevan dengan kebutuhan peserta.",
                    "Narasumbernya kompeten, sesi diskusi berjalan aktif.",
                    "Materi mudah dipahami, semoga ada kegiatan lanjutan.",
                    "Rundown tepat waktu dan fasilitasnya mendukung.",
                    "Menambah wawasan baru, terutama pada sesi praktik.",
                ])
                col("reviews").update_one({"event_id": eid, "user_id": uid}, {
                    "$set": {"rating": rating, "komentar": komentar,
                             "tanggal": NOW + timedelta(days=offset + 2)},
                }, upsert=True)

            # Notifikasi
            if notif_count < 80 and random.random() < 0.5:
                notif_count += 1
                if status == "menunggu" and not col("notifications").find_one(
                        {"user_id": uid, "kind": "registration", "reference_id": eid}):
                    col("notifications").insert_one({
                        "user_id": uid, "kind": "registration",
                        "judul": "Pendaftaran diterima",
                        "pesan": f"Pendaftaran untuk {info['judul']} sedang menunggu verifikasi.",
                        "dibaca": False, "tanggal": daftar, "reference_id": eid,
                    })
                elif paid and offset >= 0 and not col("notifications").find_one(
                        {"user_id": uid, "kind": "payment", "reference_id": reg_id}):
                    col("notifications").insert_one({
                        "user_id": uid, "kind": "payment",
                        "judul": "Pembayaran terverifikasi",
                        "pesan": f"Pembayaran untuk {info['judul']} telah diverifikasi.",
                        "dibaca": random.choice([True, False]),
                        "tanggal": daftar + timedelta(days=1), "reference_id": reg_id,
                    })

    print("Data dummy banyak dibuat:")
    print(f"  Peserta       : {col('users').count_documents({'role': 'peserta'})}")
    print(f"  Kegiatan      : {col('events').count_documents({})}")
    print(f"  Narasumber    : {col('speakers').count_documents({})}")
    print(f"  Pendaftaran   : {col('registrations').count_documents({})}")
    print(f"  Pembayaran    : {col('payments').count_documents({})}")
    print(f"  Kehadiran     : {col('attendance').count_documents({})}")
    print(f"  Sertifikat    : {col('certificates').count_documents({})}")
    print(f"  Makalah       : {col('papers').count_documents({})}")
    print(f"  Materi        : {col('materials').count_documents({})}")
    print(f"  Sesi rundown  : {col('sessions').count_documents({})}")
    print(f"  Notifikasi    : {col('notifications').count_documents({})}")
    print(f"  Ulasan        : {col('reviews').count_documents({})}")
    print("  Password semua peserta demo: Demo12345!")


if __name__ == "__main__":
    main()
