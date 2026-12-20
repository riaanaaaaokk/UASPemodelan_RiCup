"""Isi database dengan gelombang data dummy "banyak kegiatan": kegiatan yang
sedang berjalan hari ini, agenda mendatang, dan riwayat yang sudah lewat.

Semua dokumen buatan skrip ini ditandai ``_demo: True`` sehingga bisa dihapus
kembali tanpa menyentuh data asli:

    .venv/Scripts/python.exe scripts/seed_prod_dummy.py            # isi
    .venv/Scripts/python.exe scripts/seed_prod_dummy.py --hapus     # bersihkan

Skrip aman dijalankan berulang: kegiatan dengan judul yang sama dilewati.
"""
import random
import sys
from datetime import date, datetime, timedelta
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gridfs import GridFS
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas
from werkzeug.security import generate_password_hash

from db import col, database

random.seed(2026)

PAYMENT_FILES = GridFS(database, collection="payment_files")
DOCUMENT_FILES = GridFS(database, collection="document_files")
MATERIAL_FILES = GridFS(database, collection="material_files")

TODAY = date.today()
NOW = datetime.now()
PASSWORD = generate_password_hash("Demo12345!")
POSTER_DIR = Path(__file__).resolve().parent.parent / "static" / "uploads" / "events"

# (judul, tema, jenis, kategori, offset_hari, mulai, selesai, lokasi, biaya, kuota)
KEGIATAN = [
    # --- sedang berlangsung hari ini ---
    ("Konferensi Nasional Transformasi Digital 2026", "Kolaborasi Lintas Sektor untuk Ekonomi Digital",
     "konferensi", "Konferensi", 0, "08:00", "21:00", "Gedung Konvensi Nusantara, Jakarta", 275000, 220),
    ("Seminar Nasional Energi Terbarukan", "Percepatan Transisi Energi Menuju Net Zero 2060",
     "seminar", "Seminar Nasional", 0, "08:30", "20:00", "Aula Utama Fakultas Teknik, Bandung", 95000, 150),
    ("Workshop Intensif Data Science", "Dari Eksplorasi Data sampai Model Prediktif",
     "workshop", "Workshop", 0, "09:00", "19:30", "Lab Komputasi Terpadu, Yogyakarta", 150000, 40),
    ("Webinar Series: Karier Digital 2026", "Membangun Portofolio yang Dilirik Industri",
     "webinar", "Webinar", 0, "13:00", "20:30", "https://meet.example.test/karier-digital-2026", 0, 500),
    # --- agenda mendatang ---
    ("Seminar Nasional Kecerdasan Artifisial", "Etika dan Regulasi AI untuk Indonesia",
     "seminar", "Seminar Nasional", 2, "08:00", "13:00", "Auditorium Kampus Merdeka, Depok", 100000, 180),
    ("Workshop UI/UX Design Sprint", "Rancang Prototipe Produk dalam Dua Hari",
     "workshop", "Workshop", 3, "09:00", "16:30", "Studio Desain Kreatif, Surabaya", 125000, 35),
    ("Webinar Keamanan Siber untuk UMKM", "Langkah Praktis Melindungi Data Usaha",
     "webinar", "Webinar", 5, "14:00", "16:00", "https://meet.example.test/cyber-umkm", 0, 400),
    ("Seminar Internasional Smart City", "Kota Inklusif, Hijau, dan Terhubung",
     "seminar", "Seminar Internasional", 7, "08:00", "16:00", "Hotel Grand Ballroom, Jakarta", 250000, 200),
    ("Workshop Cloud dan DevOps", "Implementasi CI/CD serta Infrastruktur Modern",
     "workshop", "Workshop", 9, "09:00", "17:00", "Lab Cloud Computing, Bandung", 175000, 30),
    ("Konferensi Internasional Sistem Informasi", "Data, Kecerdasan Buatan, dan Tata Kelola",
     "konferensi", "Konferensi", 12, "07:30", "17:30", "Bali Convention Center, Denpasar", 450000, 300),
    ("Webinar Riset dan Publikasi Ilmiah", "Strategi Menembus Jurnal Bereputasi",
     "webinar", "Webinar", 14, "13:30", "16:00", "https://meet.example.test/riset-ilmiah", 0, 350),
    ("Seminar Nasional Kesehatan Digital", "Inovasi Layanan Kesehatan Berbasis Teknologi",
     "seminar", "Seminar Nasional", 18, "08:30", "13:00", "Auditorium RS Pendidikan, Semarang", 85000, 140),
    ("Workshop Manajemen Proyek Agile", "Scrum Praktik untuk Tim Produk",
     "workshop", "Workshop", 21, "09:00", "16:00", "Ruang Pelatihan Nusantara, Jakarta", 110000, 32),
    ("Seminar Nasional Literasi Keuangan", "Perencanaan Finansial bagi Generasi Muda",
     "seminar", "Seminar Nasional", 26, "09:00", "12:30", "Aula Fakultas Ekonomika, Yogyakarta", 60000, 160),
    ("Webinar AI Generatif untuk Produktivitas", "Memanfaatkan AI dalam Pekerjaan Harian",
     "webinar", "Webinar", 32, "13:00", "15:00", "https://meet.example.test/ai-produktif", 0, 600),
    ("Workshop Internet of Things", "Prototipe Perangkat Cerdas dari Nol",
     "workshop", "Workshop", 40, "09:00", "16:30", "Lab Sistem Tertanam, Surabaya", 140000, 28),
    ("Konferensi Nasional Pendidikan", "Kurikulum Adaptif di Era Teknologi",
     "konferensi", "Konferensi", 48, "08:00", "16:00", "Gedung Serbaguna Universitas, Malang", 200000, 180),
    ("Seminar Internasional Green Energy", "Teknologi dan Kebijakan Energi Bersih",
     "seminar", "Seminar Internasional", 60, "09:00", "15:00", "Gedung Serbaguna Lantai 3, Bandung", 150000, 130),
    ("Webinar Desain Kurikulum Digital", "Menyesuaikan Pembelajaran dengan Kebutuhan Industri",
     "webinar", "Webinar", 75, "14:00", "16:30", "https://meet.example.test/kurikulum-digital", 0, 300),
    # --- 1 sampai 3 bulan ke depan ---
    ("Seminar Nasional Transformasi Pendidikan", "Merancang Pembelajaran Hybrid yang Efektif",
     "seminar", "Seminar Nasional", 30, "08:30", "13:00", "Auditorium Fakultas Ilmu Pendidikan, Malang", 90000, 170),
    ("Workshop Keamanan Aplikasi Web", "Praktik Pengujian dan Pengerasan Aplikasi",
     "workshop", "Workshop", 45, "09:00", "16:30", "Lab Keamanan Informasi, Bandung", 160000, 30),
    ("Konferensi Nasional Ekonomi Digital", "Model Bisnis Baru di Era Platform",
     "konferensi", "Konferensi", 58, "08:00", "16:30", "Hotel Santika Premiere, Surabaya", 240000, 200),
    ("Webinar Manajemen Data Penelitian", "Tata Kelola Data untuk Repositori Ilmiah",
     "webinar", "Webinar", 72, "13:30", "16:00", "https://meet.example.test/data-penelitian", 0, 320),
    ("Seminar Internasional Ketahanan Pangan", "Teknologi Pertanian Presisi untuk Indonesia",
     "seminar", "Seminar Internasional", 88, "08:00", "15:30", "Gedung Widyaloka, Denpasar", 180000, 150),
    # --- sudah berlangsung ---
    ("Seminar Nasional Teknologi Terapan", "Transformasi Digital untuk Ketahanan Industri",
     "seminar", "Seminar Nasional", -5, "09:00", "12:00", "Aula Fakultas Sains dan Teknologi, Semarang", 75000, 120),
    ("Workshop Analitik Data dengan Python", "Pembersihan Data sampai Visualisasi Interaktif",
     "workshop", "Workshop", -14, "09:00", "15:00", "Lab Komputer Terpadu, Yogyakarta", 100000, 40),
    ("Konferensi Nasional Sistem Informasi", "Data dan Kecerdasan Artifisial untuk Indonesia Emas",
     "konferensi", "Konferensi", -30, "08:00", "16:00", "Gedung Auditorium Ekonomika, Depok", 225000, 160),
    ("Webinar Karier di Industri Teknologi", "Menyiapkan Langkah Awal Menuju Dunia Profesional",
     "webinar", "Webinar", -45, "13:00", "15:00", "https://meet.example.test/karier-tech", 0, 250),
    ("Seminar Nasional Keamanan Siber", "Melindungi Data di Era Serangan Digital",
     "seminar", "Seminar Nasional", -60, "08:30", "12:30", "Aula Utama Fakultas Teknik, Bandung", 90000, 110),
    ("Workshop Public Speaking Akademik", "Menyampaikan Gagasan di Forum Ilmiah",
     "workshop", "Workshop", -75, "09:00", "15:30", "Ruang Seminar Kampus, Malang", 80000, 36),
]

NARASUMBER = [
    ("Prof. Dr. Bambang Suryadi", "Universitas Indonesia", "Guru Besar Ilmu Komputer",
     "Peneliti kecerdasan artifisial dengan lebih dari 80 publikasi ilmiah."),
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
    ("Dimas Adi Saputra, M.T.", "PT Telkom Indonesia", "Principal Data Engineer",
     "Membangun platform data skala nasional dan pipeline real-time."),
    ("Dr. Maya Kartika", "Universitas Negeri Malang", "Dosen Teknologi Pendidikan",
     "Meneliti desain pembelajaran digital dan kurikulum adaptif."),
]

PESERTA = [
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
    ("Untari Wulandari", "2021021", "Universitas Negeri Semarang"),
    ("Vino Ardiansyah", "2021022", "Universitas Islam Indonesia"),
    ("Wahyu Pratama", "2021023", "Universitas Bina Nusantara"),
    ("Yuni Astuti", "2021024", "Universitas Jenderal Soedirman"),
    ("Zaki Firmansyah", "2021025", "Universitas Muhammadiyah Yogyakarta"),
    ("Anisa Rahmadani", "2021026", "Universitas Andalas"),
    ("Bayu Setiawan", "2021027", "Universitas Lambung Mangkurat"),
    ("Cahya Nugraha", "2021028", "Universitas Syiah Kuala"),
    ("Dewi Lestari", "2021029", "Universitas Udayana"),
    ("Erlangga Putra", "2021030", "Universitas Ciputra"),
    ("Farah Nabila", "2021031", "Universitas Multimedia Nusantara"),
    ("Gunawan Saputra", "2021032", "Universitas Telkom"),
    ("Hilda Rahmawati", "2021033", "Universitas Negeri Surabaya"),
    ("Ilham Kurniawan", "2021034", "Universitas Riau"),
    ("Jasmine Aulia", "2021035", "Universitas Pelita Harapan"),
    ("Krisna Aditya", "2021036", "Universitas Sanata Dharma"),
    ("Laila Nuraini", "2021037", "Universitas Sriwijaya"),
    ("Muhammad Farhan", "2021038", "Universitas Tanjungpura"),
    ("Nadia Safitri", "2021039", "Universitas Hasanuddin"),
    ("Oscar Simanjuntak", "2021040", "Universitas Sumatera Utara"),
]

ULASAN = [
    "Acara sangat bagus dan materinya relevan dengan kebutuhan peserta.",
    "Narasumbernya kompeten, sesi diskusi berjalan aktif.",
    "Materi mudah dipahami, semoga ada kegiatan lanjutan.",
    "Rundown tepat waktu dan fasilitasnya mendukung.",
    "Menambah wawasan baru, terutama pada sesi praktik.",
    "Panitia responsif, proses registrasi cepat.",
]

PEMBICARA_SESI = ["Registrasi dan Pembukaan", "Sesi Utama", "Diskusi Panel", "Penutup dan Sertifikasi"]
PANITIA = ["Ketua Panitia", "Sekretaris", "Bendahara", "Koordinator Acara", "Divisi Publikasi"]


def pdf_ringkas(judul, subjudul, isi):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=(440, 300))
    c.setFont("Helvetica-Bold", 15)
    c.drawString(28, 240, judul[:52])
    c.setFont("Helvetica", 10)
    c.drawString(28, 216, subjudul[:70])
    c.line(28, 198, 412, 198)
    c.setFont("Helvetica", 9)
    y = 176
    for baris in isi[:6]:
        c.drawString(28, y, baris[:78])
        y -= 17
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(28, 30, "Dokumen contoh - data demo RiCup")
    c.showPage()
    c.save()
    return buf.getvalue()


def bukti_bayar(nama, nominal, referensi):
    img = Image.new("RGB", (540, 340), "#f8fafc")
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, 529, 329], outline="#2563eb", width=3)
    d.text((32, 36), "BUKTI TRANSFER (DEMO)", fill="#1e3a8a")
    d.text((32, 84), f"Pengirim : {nama}", fill="#0f172a")
    d.text((32, 112), "Bank     : BSI", fill="#0f172a")
    d.text((32, 140), f"Nominal  : Rp {int(nominal):,}".replace(",", "."), fill="#0f172a")
    d.text((32, 168), f"Ref      : {referensi}", fill="#0f172a")
    d.line([32, 204, 508, 204], fill="#cbd5e1", width=2)
    d.text((32, 230), "Status   : BERHASIL", fill="#166534")
    d.text((32, 258), "Catatan  : Data contoh untuk uji tampilan", fill="#64748b")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def menit(jam):
    jam, menit_ke = map(int, jam.split(":"))
    return jam * 60 + menit_ke


def jam_dari(total_menit):
    return f"{total_menit // 60:02d}:{total_menit % 60:02d}"


def bagi_sesi(mulai, selesai, tema):
    """Bagi rentang waktu kegiatan menjadi tiga blok rundown yang valid."""
    awal, akhir = menit(mulai), menit(selesai)
    panjang = max(akhir - awal, 30)
    potongan = [awal + round(panjang * porsi) for porsi in (0.0, 0.15, 0.65, 1.0)]
    langkah = (
        ("Pembukaan", PEMBICARA_SESI[0]),
        ("Sesi Utama", f"{PEMBICARA_SESI[1]}: {tema}"),
        ("Panel", PEMBICARA_SESI[2]),
    )
    hasil = []
    for (blok, judul), mulai_blok, selesai_blok in zip(langkah, potongan, potongan[1:]):
        if selesai_blok <= mulai_blok:
            continue
        hasil.append((blok, judul, jam_dari(mulai_blok), jam_dari(selesai_blok)))
    return hasil


def poster_terpilih():
    """Poster contoh yang sudah ada di static/uploads/events (bila ada)."""
    if not POSTER_DIR.is_dir():
        return []
    return sorted(p.name for p in POSTER_DIR.glob("poster-*.png"))


def main():
    admin = col("users").find_one({"role": "admin"})
    if not admin:
        raise SystemExit("Jalankan init_db.py dulu: belum ada akun admin.")

    categories = {c["nama"]: c["_id"] for c in col("categories").find()}
    if not categories:
        raise SystemExit("Kategori belum ada. Jalankan init_db.py dulu.")

    posters = poster_terpilih()

    # --- peserta ---
    user_ids = []
    for nama, nim, institusi in PESERTA:
        email = nama.split()[0].lower() + ".demo@kampus.ac.id"
        existing = col("users").find_one({"email": email})
        if existing:
            user_ids.append(existing["_id"])
            continue
        user_ids.append(col("users").insert_one({
            "nama": nama, "email": email, "password_hash": PASSWORD,
            "role": "peserta", "nim_nip": nim, "no_telp": f"0821{nim[-7:]}",
            "institusi": institusi, "_demo": True,
        }).inserted_id)

    # --- narasumber ---
    speaker_ids = []
    for nama, institusi, jabatan, profil in NARASUMBER:
        existing = col("speakers").find_one({"nama": nama})
        if existing:
            speaker_ids.append(existing["_id"])
            continue
        speaker_ids.append(col("speakers").insert_one({
            "nama": nama, "foto": None, "institusi": institusi,
            "jabatan": jabatan, "profil": profil, "_demo": True,
        }).inserted_id)

    dibuat = {"kegiatan": 0, "pendaftaran": 0, "pembayaran": 0, "kehadiran": 0,
              "sertifikat": 0, "makalah": 0, "materi": 0, "ulasan": 0, "notifikasi": 0}
    total_bayar = 0

    for index, (judul, tema, jenis, kategori, offset, mulai, selesai,
                lokasi, biaya, kuota) in enumerate(KEGIATAN):
        tanggal = TODAY + timedelta(days=offset)
        event = col("events").find_one({"judul": judul})
        if event is None:
            event = {"_id": col("events").insert_one({
                "judul": judul, "tema": tema,
                "deskripsi": (
                    f"{tema}. Kegiatan {jenis} ini dirancang untuk mahasiswa, peneliti, praktisi, "
                    "dan masyarakat umum. Dilengkapi sesi tanya jawab, materi pendukung, serta "
                    "sertifikat bagi peserta yang memenuhi ketentuan kehadiran."
                ),
                "jenis": jenis, "kategori_id": categories.get(kategori),
                "tanggal": tanggal.strftime("%Y-%m-%d"),
                "waktu_mulai": mulai, "waktu_selesai": selesai,
                "lokasi": lokasi, "biaya": biaya, "kuota": kuota,
                "batas_bayar": (tanggal - timedelta(days=3)).strftime("%Y-%m-%d") if biaya else "",
                "poster": posters[index % len(posters)] if posters else None,
                "created_by": admin["_id"],
                "created_at": datetime.combine(tanggal - timedelta(days=random.randint(20, 45)),
                                               datetime.min.time()),
                "_demo": True,
            }).inserted_id}
            dibuat["kegiatan"] += 1
        event_id = event["_id"]

        # --- narasumber, rundown, panitia ---
        dipilih = random.sample(speaker_ids, k=3)
        if not col("event_speakers").find_one({"event_id": event_id}):
            for urutan, speaker_id in enumerate(dipilih):
                col("event_speakers").insert_one({
                    "event_id": event_id, "speaker_id": speaker_id,
                    "peran": "moderator" if urutan == 2 else "narasumber",
                })
        if not col("sessions").find_one({"event_id": event_id}):
            for posisi, (blok, judul_sesi, jam_mulai, jam_selesai) in enumerate(
                    bagi_sesi(mulai, selesai, tema)):
                col("sessions").insert_one({
                    "event_id": event_id, "blok": blok, "judul": judul_sesi,
                    "waktu_mulai": jam_mulai, "waktu_selesai": jam_selesai,
                    "speaker_id": dipilih[0] if posisi == 1 else None,
                    "moderator_id": dipilih[2] if posisi > 0 else None,
                })
        if not col("committees").find_one({"event_id": event_id}):
            for user_id in random.sample(user_ids, k=3):
                pengguna = col("users").find_one({"_id": user_id})
                col("committees").insert_one({
                    "event_id": event_id, "user_id": user_id,
                    "nama": pengguna["nama"], "jabatan": random.choice(PANITIA), "_demo": True,
                })

        # --- materi (satu set per kegiatan) ---
        if col("materials").find_one({"event_id": event_id}):
            dipilih_materi = []
        else:
            dipilih_materi = dipilih[:2]
        for speaker_id in dipilih_materi:
            speaker = col("speakers").find_one({"_id": speaker_id})
            berkas = pdf_ringkas("Materi: " + judul, speaker["nama"],
                                 [tema, f"Narasumber: {speaker['nama']} - {speaker.get('institusi', '')}"])
            file_id = MATERIAL_FILES.put(berkas, content_type="application/pdf",
                                         filename=f"materi-{index + 1}.pdf")
            col("materials").insert_one({
                "event_id": event_id, "speaker_id": speaker_id,
                "judul": f"Materi {speaker['nama'].split()[-1]} - {judul[:40]}",
                "file_id": file_id,
                "tanggal_upload": datetime.combine(tanggal - timedelta(days=4), datetime.min.time()),
                "_demo": True,
            })
            dibuat["materi"] += 1

        # --- pendaftaran (dilewati bila kegiatan ini sudah pernah diisi) ---
        if col("registrations").find_one({"event_id": event_id, "_demo": True}):
            continue

        kandidat = user_ids[:]
        random.shuffle(kandidat)
        peluang = min(kuota or 20, len(kandidat))
        if offset < 0:
            jumlah = random.randint(max(6, peluang // 2), peluang)
        elif offset == 0:
            jumlah = random.randint(max(5, peluang // 2), peluang)
        else:
            jumlah = random.randint(max(4, peluang // 3), peluang)

        for user_id in kandidat[:jumlah]:
            if col("registrations").find_one({"user_id": user_id, "event_id": event_id}):
                continue
            pengguna = col("users").find_one({"_id": user_id})
            tanggal_daftar = datetime.combine(
                tanggal - timedelta(days=random.randint(2, 25)), datetime.min.time()
            ) + timedelta(hours=random.randint(8, 21))

            if offset < 0:
                status = random.choices(["diterima", "ditolak"], weights=[92, 8])[0]
            elif offset == 0:
                status = random.choices(["diterima", "menunggu", "ditolak"], weights=[70, 25, 5])[0]
            else:
                status = random.choices(["diterima", "menunggu", "ditolak"], weights=[45, 47, 8])[0]

            registration_id = col("registrations").insert_one({
                "user_id": user_id, "event_id": event_id, "status": status,
                "tanggal_daftar": tanggal_daftar, "_demo": True,
            }).inserted_id
            dibuat["pendaftaran"] += 1

            # --- pembayaran ---
            lunas = biaya <= 0
            if biaya > 0 and status != "ditolak":
                total_bayar += 1
                referensi = f"DEMO{total_bayar:05d}"
                bukti = bukti_bayar(pengguna["nama"], biaya, referensi)
                file_id = PAYMENT_FILES.put(
                    bukti, content_type="image/png",
                    filename=f"bukti-{pengguna.get('nim_nip', 'peserta')}-{index + 1}.png",
                )
                if offset < 0:
                    status_bayar = "diterima" if random.random() < 0.93 else random.choice(["menunggu", "ditolak"])
                elif offset == 0:
                    status_bayar = random.choices(["diterima", "menunggu", "ditolak"], weights=[72, 24, 4])[0]
                else:
                    status_bayar = random.choices(["diterima", "menunggu", "ditolak"], weights=[40, 52, 8])[0]
                col("payments").insert_one({
                    "registration_id": registration_id, "bukti_file_id": file_id,
                    "status": status_bayar,
                    "tanggal_upload": tanggal_daftar + timedelta(hours=random.randint(1, 20)),
                    "verified_by": admin["_id"] if status_bayar != "menunggu" else None,
                    "verified_at": (tanggal_daftar + timedelta(days=1)) if status_bayar != "menunggu" else None,
                    "_demo": True,
                })
                dibuat["pembayaran"] += 1
                lunas = status_bayar == "diterima"

            # --- kehadiran (kegiatan hari ini dan yang sudah lewat) ---
            hadir = False
            if offset <= 0 and status == "diterima":
                rasio = 0.55 if offset == 0 else 0.85
                if random.random() < rasio:
                    col("attendance").insert_one({
                        "registration_id": registration_id, "event_id": event_id,
                        "user_id": user_id,
                        "checked_in_at": datetime.combine(tanggal, datetime.min.time())
                        + timedelta(hours=random.randint(7, 10)),
                        "checked_in_by": admin["_id"],
                    })
                    hadir = True
                    dibuat["kehadiran"] += 1

            # --- sertifikat untuk peserta yang hadir di kegiatan lampau ---
            if hadir and offset < 0:
                nomor = col("certificates").count_documents({}) + 1
                berkas = pdf_ringkas("SERTIFIKAT", f"Diberikan kepada {pengguna['nama']}",
                                     [judul, f"Diselenggarakan {tanggal.strftime('%d-%m-%Y')}"])
                file_id = DOCUMENT_FILES.put(berkas, content_type="application/pdf",
                                             filename=f"sertifikat-{nomor:04d}.pdf")
                col("certificates").replace_one({"registration_id": registration_id}, {
                    "registration_id": registration_id,
                    "nomor": f"RICUP/{tanggal.year}/{nomor:04d}",
                    "kode_verifikasi": f"RC{random.randint(100000, 999999)}",
                    "file_id": file_id,
                    "tanggal_terbit": datetime.combine(tanggal + timedelta(days=1), datetime.min.time()),
                    "sumber": "dibuat sistem", "nama_file": f"sertifikat-{nomor:04d}.pdf",
                }, upsert=True)
                dibuat["sertifikat"] += 1

            # --- makalah konferensi ---
            if jenis == "konferensi" and status == "diterima" and random.random() < 0.6:
                berkas = pdf_ringkas("MAKALAH", f"Penulis: {pengguna['nama']}",
                                     [f"Kontribusi pada {judul}", tema])
                file_id = DOCUMENT_FILES.put(berkas, content_type="application/pdf",
                                             filename=f"makalah-{pengguna.get('nim_nip', 'x')}.pdf")
                col("papers").replace_one({"registration_id": registration_id}, {
                    "registration_id": registration_id,
                    "judul": f"Kontribusi {pengguna['nama']} pada {judul}",
                    "file_id": file_id,
                    "tanggal_upload": tanggal_daftar + timedelta(days=3), "_demo": True,
                }, upsert=True)
                dibuat["makalah"] += 1

            # --- ulasan kegiatan lampau ---
            if offset < 0 and status == "diterima" and random.random() < 0.7:
                col("reviews").update_one({"event_id": event_id, "user_id": user_id}, {"$set": {
                    "rating": random.choice([4, 4, 5, 5, 5]),
                    "komentar": random.choice(ULASAN),
                    "tanggal": datetime.combine(tanggal + timedelta(days=2), datetime.min.time()),
                }}, upsert=True)
                dibuat["ulasan"] += 1

            # --- notifikasi ---
            if random.random() < 0.55:
                if status == "menunggu":
                    kind, judul_notif = "registration", "Pendaftaran diterima"
                    pesan = f"Pendaftaran untuk {judul} sedang menunggu verifikasi."
                    acuan = event_id
                elif lunas and offset >= 0:
                    kind, judul_notif = "payment", "Pembayaran terverifikasi"
                    pesan = f"Pembayaran untuk {judul} telah diverifikasi."
                    acuan = registration_id
                else:
                    kind = None
                if kind and not col("notifications").find_one(
                        {"user_id": user_id, "kind": kind, "reference_id": acuan}):
                    col("notifications").insert_one({
                        "user_id": user_id, "kind": kind, "judul": judul_notif,
                        "pesan": pesan, "dibaca": random.choice([True, False]),
                        "tanggal": tanggal_daftar + timedelta(days=1), "reference_id": acuan,
                        "_demo": True,
                    })
                    dibuat["notifikasi"] += 1

    print("Data dummy kegiatan dibuat:")
    for kunci, nilai in dibuat.items():
        print(f"  {kunci:<12}: {nilai}")
    print("  kegiatan     :", ", ".join(f"{judul} ({offset:+d} hari)"
                                        for judul, _t, _j, _k, offset, *_r in KEGIATAN[:4]), "...")
    print(f"  total kegiatan di database : {col('events').count_documents({})}")
    print(f"  total pendaftaran          : {col('registrations').count_documents({})}")
    print("  Password semua peserta demo: Demo12345!")


def hapus():
    """Hapus dokumen bertanda _demo beserta berkas GridFS-nya."""
    registrations = [r["_id"] for r in col("registrations").find({"_demo": True}, {"_id": 1})]
    payments = list(col("payments").find({"_demo": True}))
    for payment in payments:
        if payment.get("bukti_file_id"):
            PAYMENT_FILES.delete(payment["bukti_file_id"])
    col("payments").delete_many({"_demo": True})
    for collection in ("attendance", "certificates", "papers"):
        for dokumen in col(collection).find({"registration_id": {"$in": registrations}}):
            berkas = dokumen.get("file_id")
            if berkas:
                DOCUMENT_FILES.delete(berkas)
    col("attendance").delete_many({"registration_id": {"$in": registrations}})
    col("certificates").delete_many({"registration_id": {"$in": registrations}})
    col("papers").delete_many({"registration_id": {"$in": registrations}})
    col("reviews").delete_many({"_demo": True})
    col("notifications").delete_many({"_demo": True})
    col("registrations").delete_many({"_demo": True})
    for material in col("materials").find({"_demo": True}):
        if material.get("file_id"):
            MATERIAL_FILES.delete(material["file_id"])
    col("materials").delete_many({"_demo": True})
    col("committees").delete_many({"_demo": True})
    events = [e["_id"] for e in col("events").find({"_demo": True}, {"_id": 1})]
    col("event_speakers").delete_many({"event_id": {"$in": events}})
    col("sessions").delete_many({"event_id": {"$in": events}})
    col("events").delete_many({"_demo": True})
    col("speakers").delete_many({"_demo": True})
    col("users").delete_many({"_demo": True})
    print(f"Dokumen demo dihapus ({len(events)} kegiatan, {len(registrations)} pendaftaran).")


if __name__ == "__main__":
    if "--hapus" in sys.argv:
        hapus()
    else:
        main()
