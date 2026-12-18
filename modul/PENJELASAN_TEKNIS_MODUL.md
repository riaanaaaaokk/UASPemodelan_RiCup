# Penjelasan Teknis Modul — RiCup (Seminar & Conference Management)

Dokumen ini adalah **naskah isi modul** (materi yang masuk ke DOCX). Struktur bab mengikuti modul referensi *Campus Service & Facility Management* namun seluruh isi disesuaikan ke stack proyek: **Flask + Jinja2 + MongoDB Atlas + GridFS**.

> Keterangan: `[SCREENSHOT: kode — caption]` = posisi gambar yang harus diambil manual. Kode blok `path/file.py` diikuti kode sumber sebenarnya (diambil dari repositori).

---

# BAB I PENDAHULUAN

## 1.1 Latar Belakang

Kegiatan akademik seperti seminar, workshop, webinar, dan konferensi ilmiah merupakan bagian penting dalam mendukung pengembangan ilmu pengetahuan di lingkungan perguruan tinggi. Penyelenggaraannya membutuhkan pengelolaan terstruktur: publikasi informasi kegiatan, pendaftaran peserta, pengelolaan narasumber dan jadwal, penerimaan makalah, verifikasi pembayaran, pencatatan kehadiran, hingga penerbitan sertifikat.

Fakultas Sains dan Teknologi membutuhkan platform **Seminar and Conference Management System** berbasis web yang mengintegrasikan seluruh proses tersebut. Aplikasi **RiCup** dibangun untuk kebutuhan itu: satu sistem yang menutup siklus kegiatan dari poster sampai sertifikat yang dapat diverifikasi publik lewat kode unik (QR), dalam dua bahasa (Indonesia/English).

## 1.2 Tujuan

- Menerapkan konsep frontend dan backend web dalam pengembangan aplikasi nyata.
- Memahami pengelolaan data kegiatan akademik dan integrasinya dengan database.
- Meningkatkan kemampuan merancang UI/UX yang interaktif dan responsif.
- Melatih kemampuan membangun sistem autentikasi, manajemen data, pendaftaran peserta, dan pengelolaan dokumen digital.
- Mengembangkan aplikasi yang membantu proses administrasi penyelenggaraan seminar dan konferensi akademik.

## 1.3 Ruang Lingkup Fitur

**Tabel 1.1 Daftar fitur aplikasi (Keterangan Jenis: Wajib = fitur inti yang harus ada; Bonus = fitur tambahan nilai plus)**

| No | Fitur | Jenis |
|---|---|---|
| 1 | Login dan Register pengguna (termasuk lupa password) | Wajib |
| 2 | CRUD data kegiatan (seminar, workshop, webinar, konferensi) | Wajib |
| 3 | Pengelolaan narasumber (nama, foto, institusi, jabatan, profil) | Wajib |
| 4 | Pengelolaan data peserta (nama, NIM/NIP, email, telepon, institusi) | Wajib |
| 5 | Pendaftaran kegiatan online | Wajib |
| 6 | Upload makalah PDF (kegiatan konferensi) | Wajib |
| 7 | Kategori kegiatan (Seminar Nasional/Internasional, Workshop, Webinar, Konferensi) | Wajib |
| 8 | Jadwal dan rundown (waktu, sesi, narasumber, moderator) + impor Excel | Wajib |
| 9 | Status pendaftaran (menunggu verifikasi, diterima, ditolak) | Wajib |
| 10 | Sertifikat digital (terbit otomatis dengan QR / unggah PDF admin) | Wajib |
| 11 | Hak akses pengguna (Admin/Panitia dan Peserta) | Wajib |
| 12 | Language switcher (Indonesia/English) | Wajib |
| 13 | Dashboard statistik jumlah kegiatan, peserta, narasumber | Bonus |
| 14 | Pencarian kegiatan berdasarkan judul, kategori, tanggal, narasumber | Bonus |
| 15 | Upload bukti pembayaran dan verifikasinya | Bonus |
| 16 | QR Code pada sertifikat untuk validasi keaslian | Bonus |
| 17 | Cetak kartu peserta / e-ticket (HTML dan PDF) | Bonus |
| 18 | Notifikasi pendaftaran, pembayaran, status, dan pengingat jadwal H-1 | Bonus |
| 19 | Rating dan komentar peserta terhadap kegiatan | Bonus |
| 20 | Pagination daftar kegiatan dan peserta | Bonus |
| 21 | Download sertifikat dalam format PDF | Bonus |
| 22 | Laporan jumlah peserta berdasarkan kegiatan | Bonus |
| 23 | Riwayat kegiatan yang pernah diikuti pengguna | Bonus |
| 24 | Ekspor data peserta ke format Excel | Bonus |
| 25 | Tambahan: kehadiran/check-in, materi narasumber (PDF), verifikasi sertifikat publik | Bonus |

## 1.4 Teknologi yang Digunakan

**Tabel 1.2 Teknologi yang digunakan**

| Bagian | Teknologi | Fungsi |
|---|---|---|
| Backend | Python 3 + **Flask 3** | Server web, routing dan blueprint per domain |
| | **Jinja2** | Template engine (server-rendered HTML) |
| | **Flask-Login** | Manajemen sesi login dan user loader |
| | **PyMongo** | Driver MongoDB untuk Python |
| | **GridFS** | Penyimpanan berkas besar di MongoDB (bukti bayar, PDF) |
| | **Werkzeug Security** | Hashing password (`generate_password_hash`, `check_password_hash`) |
| | **itsdangerous** | Token bertanda tangan untuk reset password |
| | **ReportLab** + **qrcode** | Membuat PDF sertifikat/e-ticket dan QR Code |
| | **openpyxl** | Baca/tulis Excel (ekspor peserta, impor rundown, template) |
| | **Pillow** | Validasi & pemrosesan gambar (poster, foto narasumber, bukti bayar) |
| | **pypdf** | Validasi berkas PDF (makalah, sertifikat) |
| | **python-dotenv** | Membaca konfigurasi `.env` |
| Frontend | **Jinja2 templates** + HTML5 | Halaman dirender di server |
| | **CSS** (`static/css/style.css`) | Tema warna, layout responsif, animasi |
| | **JavaScript vanilla** (`static/js/app.js`) | Interaksi: sidebar, filter, accordion, crop foto |
| Database | **MongoDB Atlas** | Database dokumen (16 koleksi + GridFS) |
| Pengujian | **unittest** + Playwright | 148 test (unit, integrasi, browser, MongoDB live) |

## 1.5 Arsitektur Aplikasi

Aplikasi memakai arsitektur **server-rendered (MVC-like)**: browser mengirim permintaan HTTP ke Flask; Flask memproses route (blueprint), membaca/menulis MongoDB lewat PyMongo, lalu merender template Jinja2. Berkas biner (PDF, bukti bayar) disimpan di GridFS; poster kegiatan dan foto narasumber disimpan di `static/uploads/`.

`[SCREENSHOT: Gambar 1.1 — Arsitektur aplikasi RiCup]`

Alur singkat:

1. **Browser** → request HTTP (form POST / GET).
2. **Flask (`app.py`)** → `create_app()` mendaftarkan semua blueprint: `home`, `auth`, `master`, `participants`, `payments`, `documents`, `notifications`, `reviews`, `reports`, `materials`, `attendance`.
3. **Middleware** (`middleware.py`) → `login_required`, `role_required('admin')`; pengguna dari `Flask-Login`.
4. **Blueprint (route)** → validasi input, logika bisnis, akses MongoDB (`col('...')`).
5. **MongoDB Atlas** → koleksi dokumen + GridFS (`payment_files`, `document_files`, `material_files`, `fs`).
6. **Template Jinja2** → `render_template(...)`, teks lewat `t()` (i18n).

## 1.6 Hak Akses Pengguna

**Tabel 1.3 Matriks hak akses**

| Fitur | Tamu | Peserta | Admin |
|---|---|---|---|
| Lihat beranda, daftar & detail kegiatan | ✅ | ✅ | ✅ |
| Verifikasi sertifikat publik (`/verify/<kode>`) | ✅ | ✅ | ✅ |
| Daftar akun, login, lupa password | ✅ | – | – |
| Daftar kegiatan (pendaftaran) | – | ✅ | – |
| Unggah bukti pembayaran, makalah | – | ✅ | – |
| Lihat pendaftaran, riwayat, sertifikat saya | – | ✅ | – |
| Beri ulasan kegiatan (pendaftaran diterima) | – | ✅ | – |
| Unduh materi (pendaftaran diterima) | – | ✅ | ✅ |
| Kelola kategori, narasumber, kegiatan, rundown, panitia | – | – | ✅ |
| Verifikasi pendaftaran & pembayaran | – | – | ✅ |
| Check-in kehadiran | – | – | ✅ |
| Terbitkan/unggah sertifikat, laporan, ekspor Excel | – | – | ✅ |
| Ganti bahasa ID/EN | ✅ | ✅ | ✅ |

---

# BAB II PERSIAPAN LINGKUNGAN KERJA

## 2.1 Perangkat Lunak yang Dibutuhkan

**Tabel 2.1 Perangkat lunak yang dibutuhkan**

| Perangkat Lunak | Versi | Keterangan |
|---|---|---|
| Python | 3.11 atau lebih baru | Menjalankan Flask dan skrip |
| VS Code | Terbaru | Code editor |
| Git | Terbaru | Version control (opsional) |
| Browser | Chrome/Edge/Firefox | Menjalankan aplikasi |
| MongoDB Atlas | Akun cloud | Database dokumen |
| Playwright (opsional) | chromium | Hanya untuk tes browser (`requirements-dev.txt`) |

Periksa instalasi:

```powershell
python --version
pip --version
```

## 2.2 Struktur Folder Proyek

```
RiCup/
├─ app.py                  # create_app, filter template, konteks global
├─ db.py                   # koneksi MongoDB, helper koleksi & GridFS
├─ i18n.py                 # kamus teks ID/EN (387 kunci)
├─ middleware.py           # proteksi route (login/admin)
├─ init_db.py              # inisialisasi koleksi, index, kategori, admin
├─ seed_demo.py            # data demo (bisa dibersihkan --clean)
├─ timeutil.py             # konvensi waktu: simpan UTC, tampil lokal
├─ migrate_time_utc.py     # migrasi data lama ke UTC (sekali jalan)
├─ requirements.txt        # dependensi produksi
├─ requirements-dev.txt    # tambahan: playwright
├─ .env.example            # contoh konfigurasi
├─ models/
│  ├─ user.py              # kelas User(UserMixin) + query users
│  └─ attendance.py        # mark_attendance (check-in idempoten)
├─ routes/                 # blueprint per domain
│  ├─ auth.py              # login, register, reset password, ganti bahasa
│  ├─ home.py              # beranda publik/peserta/admin + /sertifikat
│  ├─ master.py            # kategori, kegiatan, narasumber, rundown, panitia
│  ├─ participants.py      # pendaftaran, data peserta, riwayat
│  ├─ payments.py          # bukti bayar (GridFS) & verifikasi
│  ├─ documents.py         # makalah, sertifikat, QR, e-ticket, verifikasi
│  ├─ notifications.py     # notifikasi & pengingat H-1
│  ├─ reviews.py           # ulasan peserta
│  ├─ reports.py           # dashboard admin, laporan, ekspor Excel
│  ├─ materials.py         # materi PDF narasumber
│  └─ attendance.py        # halaman kehadiran & check-in
├─ templates/              # Jinja2, dipisah per domain
│  ├─ base.html            # layout: sidebar, topbar, notifikasi, lang
│  ├─ home.html            # beranda (publik/peserta/admin)
│  ├─ _pagination.html     # partial pagination ?page=N
│  ├─ _pagination_event.html  # partial pagination ?page_<event_id>=N
│  ├─ auth/                # auth.html, forgot_password.html, reset_password.html
│  ├─ master/              # categories, events, event_form, event_detail, speakers, schedule
│  ├─ participants/        # list, form, mine, history, certificates, registrations
│  ├─ payments/list.html
│  ├─ attendance/index.html
│  ├─ materials/list.html
│  ├─ notifications/list.html
│  ├─ reports/event.html
│  ├─ documents/ticket.html, verify.html
│  └─ errors/http.html
├─ static/
│  ├─ css/style.css        # tema + layout + animasi
│  ├─ js/app.js            # interaksi sisi klien
│  ├─ images/              # logo FST, favicon, foto latar auth
│  ├─ assets/fonts/        # Lato + Roboto Serif (self-hosted)
│  └─ uploads/
│     ├─ events/           # poster kegiatan (JPG/PNG/WEBP)
│     └─ speakers/         # foto narasumber (JPEG 800px persegi)
├─ tests/                  # unittest (12 berkas, 148 test)
│  ├─ support.py           # FakeDB, Harness, demo_data
│  └─ test_*.py
├─ backups/                # cadangan JSON dari migrasi
└─ shots/                  # tangkapan layar pengembangan
```

## 2.3 Menyiapkan MongoDB Atlas

1. Buat akun di `https://www.mongodb.com/atlas` dan buat cluster (tier gratis cukup).
2. Buat **Database User** (Database Access → Add New Database User).
3. Tambahkan IP jaringan saat ini di **Network Access** (allowlist).
4. Klik **Connect → Drivers → Python**, salin connection string `mongodb+srv://<user>:<password>@<cluster>.mongodb.net/...`.
5. Isi ke `.env` (lihat 2.4).

`[SCREENSHOT: Gambar 2.1 — Dashboard MongoDB Atlas (cluster & connection string)]`

> **Keamanan:** password database dan `SECRET_KEY` jangan di-commit ke Git. File `.env` sudah masuk `.gitignore`.

## 2.4 Virtual Environment & `.env`

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Jika aktivasi diblokir PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\.venv\Scripts\Activate.ps1
```

Isi `.env`:

```env
MONGO_URI=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGO_DB=seminar_conference
SECRET_KEY=ganti-dengan-string-acak-panjang
```

`SECRET_KEY` untuk penandatanganan cookie sesi dan token reset password — buat dengan string acak panjang (mis. `python -c "import secrets; print(secrets.token_hex(32))"`).

---

# BAB III PERANCANGAN DATABASE

## 3.1 Analisis Kebutuhan Data

Aplikasi memakai **MongoDB (database dokumen)** dengan 16 koleksi dan 4 GridFS bucket. Setiap dokumen memiliki `_id` bertipe `ObjectId` dan merujuk dokumen lain melalui field `..._id`.

| Koleksi | Fungsi |
|---|---|
| `users` | Akun pengguna: `role` `admin` \| `peserta`, identitas (`nim_nip`, `no_telp`, `institusi`) |
| `categories` | Kategori kegiatan (Seminar Nasional, Seminar Internasional, Workshop, Webinar, Konferensi) |
| `events` | Kegiatan: judul, tema, deskripsi, jenis, kategori, tanggal, waktu, lokasi, biaya, kuota, poster |
| `speakers` | Narasumber/moderator: nama, foto, institusi, jabatan, profil |
| `event_speakers` | Penugasan narasumber/moderator ke kegiatan (`peran`) |
| `committees` | Panitia kegiatan (`nama`, `jabatan`) |
| `sessions` | Rundown: `event_id`, `blok`, `judul`, `waktu_mulai`, `waktu_selesai`, `speaker_id`, `moderator_id` |
| `registrations` | Pendaftaran peserta: `user_id`, `event_id`, `status`, `tanggal_daftar` |
| `attendance` | Check-in: `registration_id` (unik), `event_id`, `user_id`, `checked_in_at`, `checked_in_by` |
| `payments` | Bukti bayar (`bukti_file_id`), `status`, `tanggal_upload`, `verified_by`, `verified_at` |
| `papers` | Makalah (konferensi): `registration_id`, `judul`, `file_id`, `tanggal_upload` |
| `certificates` | Sertifikat: `registration_id` (unik), `nomor` (unik), `kode_verifikasi` (unik), `file_id`, `tanggal_terbit`, `sumber` |
| `pending_certificates` | Sertifikat PDF unggahan admin yang belum diterbitkan |
| `materials` | Materi PDF narasumber per kegiatan |
| `notifications` | Notifikasi: `user_id`, `judul`, `pesan`, `kind`, `reference_id`, `dibaca`, `tanggal` |
| `reviews` | Ulasan: `user_id` + `event_id` (unik), `rating` 1–5, `komentar`, `tanggal` |

**GridFS bucket** (`<nama>.files` + `<nama>.chunks`):
- `payment_files` — bukti transfer (JPG/PNG)
- `document_files` — sertifikat & makalah (PDF)
- `material_files` — materi kegiatan (PDF)
- `fs` — bucket default (poster kegiatan)

## 3.2 Entity Relationship Diagram (ERD)

`[SCREENSHOT: Gambar 3.1 — Entity Relationship Diagram database seminar_conference (notasi Crow's Foot)]`

Gambar 3.1 menyajikan ERD 16 koleksi `seminar_conference` dalam notasi **Crow's Foot**.
Karena MongoDB tidak memiliki foreign key fisik, relasi di bawah ini adalah relasi
**referensi logis** antar field `ObjectId` (`..._id`) yang dijaga aplikasi, ditambah
index unik yang menegakkan kardinalitas 1:1.

**Notasi:** garis dengan dua garis tegak (‖) berarti *tepat satu*; ujung berkaki
gagak berarti *banyak*; garis hijau = 1:1, biru = 1:N. Kolom **PK** = `_id`
(`ObjectId`), **FK** = referensi `ObjectId`, **UQ** = index unik.

### a. Relasi 1:N (satu ke banyak)

| Induk (1) | Anak (N) | Field penghubung | Keterangan |
|---|---|---|---|
| `users` | `registrations` | `registrations.user_id` | satu peserta mendaftar banyak kegiatan |
| `users` | `reviews` | `reviews.user_id` | satu pengguna menulis banyak ulasan |
| `users` | `notifications` | `notifications.user_id` | notifikasi milik satu pengguna |
| `users` | `attendance` | `attendance.user_id` | kehadiran peserta |
| `users` | `attendance` | `attendance.checked_in_by` | admin yang melakukan check-in |
| `users` | `payments` | `payments.verified_by` | admin yang memverifikasi pembayaran |
| `users` | `events` | `events.created_by` | admin pembuat kegiatan |
| `users` | `committees` | `committees.user_id` (opsional) | panitia yang punya akun |
| `categories` | `events` | `events.kategori_id` | satu kategori menaungi banyak kegiatan |
| `events` | `registrations` | `registrations.event_id` | pendaftaran per kegiatan |
| `events` | `sessions` | `sessions.event_id` | rundown kegiatan |
| `events` | `event_speakers` | `event_speakers.event_id` | penugasan narasumber |
| `events` | `committees` | `committees.event_id` | kepanitiaan kegiatan |
| `events` | `materials` | `materials.event_id` | materi PDF per kegiatan |
| `events` | `reviews` | `reviews.event_id` | ulasan per kegiatan |
| `events` | `attendance` | `attendance.event_id` | kehadiran per kegiatan (denormalisasi) |
| `speakers` | `event_speakers` | `event_speakers.speaker_id` | narasumber bertugas di banyak kegiatan |
| `speakers` | `sessions` | `sessions.speaker_id` | narasumber sesi |
| `speakers` | `sessions` | `sessions.moderator_id` | moderator sesi |
| `speakers` | `materials` | `materials.speaker_id` | materi milik narasumber |

### b. Relasi 1:1 (satu ke satu)

Ditegakkan oleh **index unik** pada `registration_id` (kecuali `papers` yang
dikunci lewat `replace_one` sehingga maksimal satu dokumen per pendaftaran):

| Koleksi | Field kunci | Penegak |
|---|---|---|
| `attendance` | `registration_id` | index unik |
| `payments` | `registration_id` | `update_one(..., upsert=True)` — satu dokumen per pendaftaran |
| `papers` | `registration_id` | `replace_one` (satu makalah per pendaftaran) |
| `certificates` | `registration_id` | index unik (`nomor`, `kode_verifikasi` juga unik) |
| `pending_certificates` | `registration_id` | `replace_one` (staging sertifikat) |

Jadi setiap **registration** memiliki paling banyak satu **attendance**, satu
**payment**, satu **paper**, satu **certificate**, dan satu **pending_certificate**.

### c. Relasi many-to-many (N:M) lewat koleksi penghubung

| Koleksi penghubung | Menghubungkan | Atribut tambahan |
|---|---|---|
| `event_speakers` | `events` ↔ `speakers` | `peran` (`narasumber` \| `moderator`) |
| `committees` | `events` ↔ `users` (opsional) | `nama`, `jabatan` |

`event_speakers` adalah koleksi *junction*: satu event dapat memiliki banyak
speaker dan satu speaker dapat bertugas di banyak event. Kolom `user_id` pada
`committees` bersifat **opsional** karena panitia bisa berupa nama saja tanpa akun.

### d. Constraint unik (komposit dan tunggal)

| Koleksi | Kunci unik | Mencegah |
|---|---|---|
| `users` | `email` | akun ganda |
| `categories` | `nama` | kategori ganda |
| `registrations` | `(user_id, event_id)` | satu user mendaftar dua kali di event yang sama |
| `reviews` | `(user_id, event_id)` | satu user mengulas dua kali event yang sama |
| `attendance` | `registration_id` | presensi ganda |
| `certificates` | `registration_id`, `nomor`, `kode_verifikasi` | sertifikat ganda / nomor bentrok |

### e. Relasi khusus notifikasi

`notifications.reference_id` bersifat **polimorfik**: menunjuk dokumen berbeda
tergantung `kind` — `registration`, `registration_status`, `payment` (menunjuk
dokumen tersebut), serta `reminder` dan `event_cancelled` (menunjuk `events`).
Karena itu `reference_id` tidak digambar sebagai FK tunggal di ERD, melainkan
sebagai referensi `ObjectId` nullable yang di-resolve saat notifikasi ditampilkan.

### f. Penyimpanan file (GridFS)

File besar tidak disimpan di dokumen koleksi, melainkan di **GridFS bucket**
(`<nama>.files` + `<nama>.chunks`), sedangkan dokumen menyimpan id file-nya:

| Field | Bucket | Isi |
|---|---|---|
| `payments.bukti_file_id` | `payment_files` | bukti transfer (JPG/PNG) |
| `materials.file_id` | `material_files` | materi kegiatan (PDF) |
| `papers.file_id`, `certificates.file_id`, `pending_certificates.file_id` | `document_files` | makalah & sertifikat (PDF) |
| `events.poster` | `fs` | poster kegiatan |

## 3.3 Kamus Data

**Tabel 3.1 Struktur koleksi `users`**

| Field | Tipe | Keterangan |
|---|---|---|
| `_id` | ObjectId | ID pengguna |
| `nama` | string | Nama lengkap |
| `email` | string | **unique** — email login |
| `password_hash` | string | Hash password (Werkzeug) |
| `role` | string | `admin` \| `peserta` |
| `nim_nip` | string | NIM/NIP |
| `no_telp` | string | Nomor telepon |
| `institusi` | string | Asal institusi |

**Tabel 3.2 Struktur koleksi `events`**

| Field | Tipe | Keterangan |
|---|---|---|
| `judul`, `tema`, `deskripsi` | string | Informasi kegiatan |
| `jenis` | string | `seminar` \| `workshop` \| `webinar` \| `konferensi` |
| `kategori_id` | ObjectId → categories | Kategori kegiatan |
| `tanggal` | string `YYYY-MM-DD` | Tanggal pelaksanaan |
| `waktu_mulai`, `waktu_selesai` | string `HH:MM` | Jam |
| `lokasi` | string | Tempat |
| `biaya` | int | Biaya pendaftaran (0 = gratis) |
| `kuota` | int | Kuota peserta (0 = tanpa batas) |
| `batas_bayar` | string `YYYY-MM-DD` | Tenggat pembayaran (opsional) |
| `poster` | string \| null | Nama file di `static/uploads/events/` |
| `created_by` | ObjectId → users | Admin pembuat |
| `created_at` | datetime (UTC) | Waktu dibuat |

**Tabel 3.3 Struktur koleksi `registrations`**

| Field | Tipe | Keterangan |
|---|---|---|
| `user_id` | ObjectId → users | Peserta |
| `event_id` | ObjectId → events | Kegiatan |
| `status` | string | `menunggu` \| `diterima` \| `ditolak` |
| `tanggal_daftar` | datetime (UTC) | Waktu daftar |
| `_demo` | bool | Penanda data demo (opsional) |

Index unik: `(user_id, event_id)` — satu pendaftaran per peserta per kegiatan.

**Tabel 3.4 Struktur koleksi `payments`**

| Field | Tipe | Keterangan |
|---|---|---|
| `registration_id` | ObjectId → registrations | Pendaftaran terkait |
| `bukti_file_id` | ObjectId → GridFS | Berkas bukti bayar (`payment_files`) |
| `status` | string | `menunggu` \| `diterima` \| `ditolak` |
| `tanggal_upload` | datetime (UTC) | Waktu unggah |
| `verified_by` | ObjectId → users | Admin verifikator |
| `verified_at` | datetime (UTC) | Waktu verifikasi |

**Tabel 3.5 Struktur koleksi `certificates`**

| Field | Tipe | Keterangan |
|---|---|---|
| `registration_id` | ObjectId → registrations | **unique** |
| `nomor` | string | Nomor sertifikat `CERT-YYYYMMDD-XXXXXXXX` (unique) |
| `kode_verifikasi` | string | Kode acak untuk URL verifikasi (unique) |
| `file_id` | ObjectId → GridFS | PDF sertifikat (`document_files`) |
| `tanggal_terbit` | datetime (UTC) | Waktu terbit |
| `sumber` | string | `unggahan admin` \| `dibuat sistem` |
| `nama_file` | string | Nama berkas |

**Tabel 3.6 Struktur koleksi `attendance`**

| Field | Tipe | Keterangan |
|---|---|---|
| `registration_id` | ObjectId → registrations | **unique** — satu check-in per pendaftaran |
| `event_id` | ObjectId → events | Kegiatan |
| `user_id` | ObjectId → users | Peserta |
| `checked_in_at` | datetime (UTC) | Waktu check-in |
| `checked_in_by` | ObjectId → users | Admin yang mencatat |

**Tabel 3.7 Struktur koleksi `sessions` (rundown)**

| Field | Tipe | Keterangan |
|---|---|---|
| `event_id` | ObjectId → events | Kegiatan |
| `blok` | string | Blok acara (mis. Opening) |
| `judul` | string | Judul sesi |
| `waktu_mulai`, `waktu_selesai` | string `HH:MM` | Waktu sesi |
| `speaker_id`, `moderator_id` | ObjectId → speakers \| null | Pengisi sesi |

**Tabel 3.8 Struktur koleksi `notifications`**

| Field | Tipe | Keterangan |
|---|---|---|
| `user_id` | ObjectId → users | Penerima |
| `judul`, `pesan` | string | Teks notifikasi (dilokalisasi saat tampil) |
| `kind` | string | `registration` \| `payment` \| `registration_status` \| `reminder` \| `event_cancelled` |
| `reference_id` | ObjectId \| null | Dokumen terkait (event/registration) |
| `dibaca` | bool | Status baca |
| `tanggal` | datetime (UTC) | Waktu dibuat |

**Tabel 3.9 Struktur koleksi `reviews`**

| Field | Tipe | Keterangan |
|---|---|---|
| `user_id` | ObjectId → users | Peserta |
| `event_id` | ObjectId → events | Kegiatan |
| `rating` | int 1–5 | Nilai bintang |
| `komentar` | string ≤ 1000 | Ulasan |
| `tanggal` | datetime (UTC) | Waktu ulasan |

Index unik: `(user_id, event_id)`.

**Tabel 3.10 Struktur koleksi `speakers`**

| Field | Tipe | Keterangan |
|---|---|---|
| `nama` | string | Nama lengkap |
| `foto` | string \| null | Nama file di `static/uploads/speakers/` (JPEG 800×800) |
| `institusi` | string | Asal institusi |
| `jabatan` | string | Jabatan |
| `profil` | string | Profil singkat |

## 3.4 Inisialisasi Database (`init_db.py`)

Skrip ini membuat koleksi + index, mengisi 5 kategori awal, dan membuat akun admin pertama dari environment `ADMIN_EMAIL` / `ADMIN_PASSWORD`. **Aman dijalankan ulang**: tidak menghapus data; koleksi, index, kategori, dan admin hanya dibuat jika belum ada.

```python
# init_db.py (ringkas)
COLLECTIONS = {
    "users": [([("email", ASCENDING)], {"unique": True})],
    "categories": [([("nama", ASCENDING)], {"unique": True})],
    "events": [([("tanggal", ASCENDING)], {})],
    "speakers": [],
    "event_speakers": [([("event_id", ASCENDING)], {})],
    "committees": [([("event_id", ASCENDING)], {})],
    "sessions": [([("event_id", ASCENDING)], {})],
    "registrations": [
        ([("user_id", ASCENDING), ("event_id", ASCENDING)], {"unique": True}),
        ([("event_id", ASCENDING)], {}),
    ],
    "attendance": [
        ([("registration_id", ASCENDING)], {"unique": True}),
        ([("event_id", ASCENDING)], {}),
    ],
    "papers": [([("registration_id", ASCENDING)], {})],
    "certificates": [
        ([("registration_id", ASCENDING)], {"unique": True}),
        ([("nomor", ASCENDING)], {"unique": True}),
        ([("kode_verifikasi", ASCENDING)], {"unique": True}),
    ],
    "payments": [([("registration_id", ASCENDING)], {})],
    "notifications": [([("user_id", ASCENDING), ("dibaca", ASCENDING)], {})],
    "reviews": [([("user_id", ASCENDING), ("event_id", ASCENDING)], {"unique": True})],
}

CATEGORIES = ["Seminar Nasional", "Seminar Internasional", "Workshop", "Webinar", "Konferensi"]

def main():
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@kampus.ac.id")
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not admin_password:
        raise RuntimeError("ADMIN_PASSWORD belum diatur di environment.")
    for name, indexes in COLLECTIONS.items():
        coll = database[name]
        for keys, opts in indexes:
            coll.create_index(keys, **opts)
    for nama in CATEGORIES:
        database["categories"].update_one({"nama": nama}, {"$setOnInsert": {"nama": nama}}, upsert=True)
    if not database["users"].find_one({"email": admin_email}):
        database["users"].insert_one({
            "nama": "Administrator", "email": admin_email,
            "password_hash": generate_password_hash(admin_password),
            "role": "admin", "nim_nip": "", "no_telp": "", "institusi": "",
        })
```

Menjalankan (dari PowerShell):

```powershell
$adminPassword = Read-Host "Password admin" -AsSecureString
$env:ADMIN_PASSWORD = [System.Net.NetworkCredential]::new("", $adminPassword).Password
.\.venv\Scripts\python.exe init_db.py
Remove-Item Env:ADMIN_PASSWORD
```

## 3.5 Data Demo (`seed_demo.py`)

Untuk demonstrasi, `seed_demo.py` membuat satu kegiatan `[DEMO]`, 3 akun peserta demo (password `Demo12345!`), pendaftaran berstatus `menunggu`, dan 2 bukti pembayaran (gambar yang di-generate). Semua data demo ditandai `_demo: True` dan bisa dihapus dengan `--clean`.

```powershell
.\.venv\Scripts\python.exe seed_demo.py          # buat data demo
.\.venv\Scripts\python.exe seed_demo.py --clean  # hapus data demo
```

## 3.6 Alur Status Pendaftaran

`[SCREENSHOT: Gambar 3.2 — Alur perubahan status pendaftaran]`

Alur:

1. Peserta mendaftar → `registrations.status = menunggu`; admin menerima notifikasi `registration`.
2. Admin **Diterima** / **Ditolak** → status berubah, peserta menerima notifikasi `registration_status`, dan teks notifikasi dilokalisasi sesuai bahasa saat dibuka.
3. Bila kegiatan berbayar: peserta mengunggah bukti → `payments.status = menunggu`; admin verifikasi → `diterima` / `ditolak`.
4. Untuk konferensi: peserta yang diterima mengunggah makalah PDF (`papers`).
5. Hari kegiatan: admin mencatat check-in (`attendance`) — hanya untuk pendaftaran `diterima`, idempoten.
6. Sertifikat: syarat = status `diterima` **dan** sudah check-in. Admin dapat mengunggah PDF sendiri (`pending_certificates`) atau membiarkan sistem membuat PDF otomatis ber-QR; sertifikat bisa diverifikasi publik di `/verify/<kode>`.

---

# BAB IV MEMBANGUN BACKEND (FLASK)

## 4.1 Inisialisasi Proyek & `requirements.txt`

```text
flask
flask-login
pymongo
python-dotenv
reportlab
qrcode
pillow
pypdf
openpyxl
```

**Tabel 4.1 Dependensi backend**

| Paket | Kegunaan |
|---|---|
| `flask` | Framework web, routing, Jinja2, session |
| `flask-login` | Sesi login, `login_required`, `current_user` |
| `pymongo` | Koneksi & query MongoDB (termasuk `gridfs`) |
| `python-dotenv` | Membaca `.env` |
| `reportlab` | Membuat PDF sertifikat & e-ticket |
| `qrcode` | Membuat QR Code verifikasi |
| `pillow` | Validasi & pemrosesan gambar (poster, foto narasumber, bukti bayar) |
| `pypdf` | Validasi berkas PDF (makalah, sertifikat) |
| `openpyxl` | Ekspor peserta `.xlsx`, impor rundown, template |
| `playwright` (dev) | Tes browser end-to-end |

## 4.2 Konfigurasi Environment (`.env`)

```env
MONGO_URI=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGO_DB=seminar_conference
SECRET_KEY=ganti-dengan-string-acak-panjang

# Dipakai init_db.py saat pertama kali menyiapkan admin
ADMIN_EMAIL=admin@kampus.ac.id
ADMIN_PASSWORD=

# Opsional — untuk mengirim email lupa password lewat SMTP.
# Jika kosong, link reset ditampilkan di log server (mode pengembangan).
MAIL_SERVER=
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_DEFAULT_SENDER=noreply@localhost
```

## 4.3 Koneksi Database (`db.py`)

`db.py` membaca `.env`, membuat `MongoClient`, dan menyediakan helper `col(name)` untuk mengambil koleksi.

```python
# db.py
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
MONGO_URI = os.environ.get("MONGO_URI")
DB_NAME = os.environ.get("MONGO_DB", "seminar_conference")

if not MONGO_URI:
    raise RuntimeError("MONGO_URI belum diatur. Isi dengan connection string MongoDB Atlas ...")

_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
database = _client[DB_NAME]

def col(name):
    """Ambil koleksi MongoDB berdasarkan nama."""
    return database[name]
```

## 4.4 App Factory & Konteks Global (`app.py`)

`create_app()` merangkai aplikasi:
- `LoginManager` (Flask-Login) dengan `user_loader` → `get_user_by_id`.
- `context_processor` `inject_i18n` menyediakan `lang`, `t()`, `display_label()`, `tanggal_panjang()`, `unread_notifications`, `recent_notifications`, `asset_version` untuk semua template.
- Filter `|waktu` mengubah waktu UTC tersimpan menjadi waktu lokal.
- Error handler `localized_http_error` (400/403/404/405/413/500) memakai bahasa aktif.
- `MAX_CONTENT_LENGTH = 11 MB`; `TEMPLATES_AUTO_RELOAD = True`.

```python
# app.py (bagian inti)
login_manager = LoginManager()
login_manager.login_view = "auth.login"

@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)

def create_app():
    app = Flask(__name__, template_folder=..., static_folder=...)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-ganti-saat-deploy")
    app.config["MAX_CONTENT_LENGTH"] = 11 * 1024 * 1024
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    login_manager.init_app(app)

    @app.context_processor
    def inject_i18n():
        lang = get_lang(session)
        recent_notifications = []
        if current_user.is_authenticated and not getattr(g, "rendering_http_error", False):
            recent_notifications = attach_targets([
                localize_notification(item, lang)
                for item in col("notifications").find({"user_id": ObjectId(current_user.id)}).sort("tanggal", -1).limit(5)
            ], current_user.is_admin)
        unread_notifications = ...
        return {"lang": lang, "asset_version": ASSET_VERSION,
                "t": lambda key, **kw: translate(key, lang, **kw),
                "display_label": lambda value: display_label(value, lang), ...}

    @app.template_filter("waktu")
    def format_waktu(value, fmt="%Y-%m-%d %H:%M"):
        if not value: return "-"
        if hasattr(value, "strftime"): return to_local(value).strftime(fmt)
        return str(value)

    app.register_blueprint(home.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(master.bp)
    app.register_blueprint(participants.bp)
    app.register_blueprint(payments.bp)
    app.register_blueprint(documents.bp)
    app.register_blueprint(notifications.bp)
    app.register_blueprint(reviews.bp)
    app.register_blueprint(reports.bp)
    app.register_blueprint(materials.bp)
    app.register_blueprint(attendance.bp)
    return app
```

## 4.5 Middleware Autentikasi & Hak Akses (`middleware.py`)

- `login_required` (dari Flask-Login) mewajibkan login.
- `role_required('admin')` menolak (403) pengguna yang bukan role tertentu.
- Pola `admin(view)` dipakai di hampir semua route admin: `login_required(role_required("admin")(view))`.

```python
# middleware.py
def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role != role:
                flash(translate("msg_forbidden", get_lang(session)), "error")
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
```

## 4.6 Model Bantuan (`models/user.py`, `models/attendance.py`)

`User(UserMixin)` membungkus dokumen `users` agar bisa dipakai Flask-Login; `is_admin` property memudahkan template.

```python
# models/user.py
class User(UserMixin):
    def __init__(self, doc):
        self.id = str(doc["_id"])
        self.nama = doc["nama"]
        self.email = doc["email"]
        self.password_hash = doc["password_hash"]
        self.role = doc["role"]
        self.nim_nip = doc.get("nim_nip", "")
        self.no_telp = doc.get("no_telp", "")
        self.institusi = doc.get("institusi", "")

    @property
    def is_admin(self):
        return self.role == "admin"
```

`mark_attendance()` mencatat check-in **idempoten** (upsert dengan `$setOnInsert` + `DuplicateKeyError` ditangani) dan menolak pendaftaran yang belum `diterima`.

```python
# models/attendance.py (bagian inti)
def mark_attendance(registration_id, checked_in_by):
    registration = col("registrations").find_one({"_id": _object_id(registration_id)})
    if registration is None:
        raise LookupError("Pendaftaran tidak ditemukan.")
    if registration.get("status") != "diterima":
        raise ValueError("Check-in hanya dapat dilakukan untuk pendaftaran yang diterima.")
    record = {"registration_id": registration_id, "event_id": registration["event_id"],
              "user_id": registration["user_id"], "checked_in_at": now(),
              "checked_in_by": checked_in_by}
    col("attendance").update_one({"registration_id": registration_id},
                                 {"$setOnInsert": record}, upsert=True)
    return col("attendance").find_one({"registration_id": registration_id})
```

## 4.7 Blueprint `auth.py`

Fungsi utama:
- `register` — validasi nama/email/password; email unik; role selalu `peserta`; password di-hash.
- `login` — `check_password_hash`; jika peserta, panggil `remind_tomorrow(user.id)`.
- `forgot_password` & `reset_password/<token>` — token bertanda tangan `URLSafeTimedSerializer` (salt `password-reset`, berlaku 30 menit, sekali pakai lewat pengecekan `password_reset_token` di dokumen user); respons **selalu sama** untuk email terdaftar/tidak.
- `logout`, `set_lang('/lang/<code>')` — menyimpan bahasa di `session['lang']`.

```python
# routes/auth.py (login)
@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home.index"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_user_by_email(email)
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            if user.role == "peserta":
                remind_tomorrow(user.id)
            flash(_t("msg_login_ok", nama=user.nama), "success")
            return redirect(url_for("home.index"))
        flash(_t("msg_login_fail"), "error")
    return render_template("auth/auth.html", mode="login")
```

```python
# routes/auth.py (reset password — token sekali pakai)
@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")
    try:
        payload = serializer.loads(token, max_age=1800)
    except (BadSignature, SignatureExpired):
        flash(_t("reset_link_invalid"), "error")
        return redirect(url_for("auth.forgot_password"))
    user_doc = col("users").find_one({"email": payload.get("email", "")})
    if not user_doc or not secrets.compare_digest(user_doc.get("password_reset_token", ""), token):
        flash(_t("reset_link_invalid"), "error")
        return redirect(url_for("auth.forgot_password"))
    if request.method == "POST":
        password = request.form.get("password", "")
        confirmation = request.form.get("password_confirmation", "")
        if len(password) < 8:
            flash(_t("reset_password_short"), "error")
        elif password != confirmation:
            flash(_t("reset_password_mismatch"), "error")
        else:
            col("users").update_one({"email": user_doc["email"]},
                {"$set": {"password_hash": generate_password_hash(password)},
                 "$unset": {"password_reset_token": "", "password_reset_expires": ""}})
            flash(_t("reset_password_done"), "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html")
```

## 4.8 Blueprint `master.py`

Domain terbesar: kategori, kegiatan, narasumber, jadwal/rundown, panitia.

- **Kategori** — CRUD; tidak bisa dihapus bila masih dipakai kegiatan (`msg_category_in_use`).
- **Kegiatan** — `events()` publik dengan filter `judul` (regex case-insensitive), `kategori`, `dari`/`sampai` tanggal, `narasumber`; pagination 10/halaman; `event_add/edit` dengan validasi lengkap (`event_form()`), unggah poster (JPEG/PNG/WEBP maks 5 MB, divalidasi Pillow, disimpan dengan nama `uuid`), `event_delete` menghapus data operasional tetapi **mempertahankan** pendaftaran/sertifikat/makalah.
- **Narasumber** — `_save_speaker_photo()` memotong persegi & mengecilkan ke 800px JPEG; menerima unggahan langsung atau `foto_data` (data URL hasil crop di browser).
- **Rundown** — `schedule()` menampilkan susunan acara satu kegiatan; tambah sesi lewat `/schedule/add`, `_cek_sesi()` memastikan judul wajib, `mulai < selesai`, dan seluruh sesi berada di dalam rentang `waktu_mulai`–`waktu_selesai` kegiatan; `session_edit`, `session_delete`, **impor Excel** (`rundown_import`) + **template** (`rundown_template`).
- **Narasumber & panitia** — `people()` menggabungkan dua daftar dalam satu halaman: penugasan narasumber/moderator (join `event_speakers` → `speakers`, diurutkan peran lalu nama) dan susunan panitia (diurutkan nama). Perubahan data dilakukan lewat POST kecil, bukan halaman terpisah: `assign_speaker`, `unassign_speaker`, `committee_add`, `committee_edit` (ubah nama/jabatan), `committee_delete`. Semua redirect kembali ke `master.people` dan mengirim flash message (`msg_committee_added`, `msg_committee_updated`, `msg_committee_removed`).
- **Form mengambang (`<dialog>`)** — penugasan narasumber, tambah panitia, ubah panitia, dan tambah sesi rundown memakai elemen `<dialog>` native (`showModal()`/`close()`); tanpa JavaScript tetap bisa dipakai karena tombolnya berupa tautan ke `#float-*` dan dialog diberi atribut `open` oleh browser saat target anchor dipilih. Fokus otomatis berpindah ke field pertama.
- **Pusat kerja per kegiatan** — `events()` admin menghitung jumlah pendaftar per kegiatan dari `registration_id`, lalu menyediakan empat pintu masuk: *Ubah kegiatan*, *Narasumber & panitia* (`master.people`), *Jadwal*, dan *Pendaftaran*. Setelah `event_add` berhasil, admin langsung diarahkan ke halaman detail kegiatan agar dapat melanjutkan ke langkah berikutnya.

```python
# routes/master.py (validasi sesi rundown)
def _cek_sesi(title, start, end, event):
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
        return _t("msg_session_outside_event", start=..., end=...)
    return None
```

```python
# routes/master.py (poster kegiatan — validasi gambar & simpan)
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
```

## 4.9 Blueprint `participants.py`

- `participants()` — daftar peserta (role `peserta`) dengan pencarian (regex OR pada nama/nim_nip/email/no_telp/institusi), urut (`sort_by`, `sort_order`), pagination 10/halaman; proyeksi `{"password_hash": 0}` agar hash tidak terkirim.
- `participant_add/edit/delete` — CRUD peserta; peserta yang sudah punya pendaftaran tidak bisa dihapus.
- `register_event()` — peserta mendaftar ke kegiatan (cek kegiatan lewat tanggal, kuota, duplikat index unik); kirim notifikasi ke admin (kind `registration`).
- `mine()`, `history()` — pendaftaran aktif (belum bersertifikat & belum lewat) dan riwayat.
- `registrations()` — halaman admin **dikelompokkan per kegiatan** dengan panel `<details>` (accordion) dan pagination per kegiatan `?page_<event_id>=N`.
- `set_status()` — admin menerima/menolak; `notify_registration_status()`; kembali ke `back` (divalidasi prefix `/admin/registrations`).

```python
# routes/participants.py (pendaftaran kegiatan)
@bp.post("/events/<event_id>/register")
@login_required
def register_event(event_id):
    if current_user.role != "peserta":
        abort(403)
    event = required_record("events", event_id)
    if event["tanggal"] < today_local():
        flash(_t("msg_event_past"), "error")
    elif event.get("kuota", 0) > 0 and col("registrations").count_documents(
            {"event_id": event["_id"]}) >= event["kuota"]:
        flash(_t("msg_event_full"), "error")
    else:
        try:
            col("registrations").insert_one({"user_id": ObjectId(current_user.id),
                "event_id": event["_id"], "status": "menunggu", "tanggal_daftar": now()})
        except DuplicateKeyError:
            flash(_t("msg_already_registered"), "error")
        else:
            admin_user = col("users").find_one({"role": "admin"})
            if admin_user:
                add_notification(admin_user["_id"], "Pendaftaran baru",
                                 f"Pendaftaran baru untuk {event['judul']}.", "registration", event["_id"])
            flash(_t("msg_registration_success"), "success")
    return redirect(url_for("master.event_detail", event_id=event_id))
```

```python
# routes/participants.py (verifikasi status)
@bp.post("/admin/registrations/<registration_id>/status")
@admin
def set_status(registration_id):
    item = required_record("registrations", registration_id)
    status = request.form.get("status")
    if status not in ("diterima", "ditolak"):
        flash(_t("msg_status_invalid"), "error")
        return redirect(url_for("participants.registrations"))
    if status != item["status"]:
        col("registrations").update_one({"_id": item["_id"]}, {"$set": {"status": status}})
        notify_registration_status(item, status)
        flash(_t("msg_registration_updated"), "success")
    back = request.form.get("back", "").strip()
    return redirect(back if back.startswith("/admin/registrations")
                    else url_for("participants.registrations"))
```

## 4.10 Blueprint `payments.py`

- `upload()` — peserta mengunggah bukti (JPG/PNG, maks 5 MB, dicek magic bytes + Pillow `verify()`), disimpan di GridFS `payment_files`; cosong diganti bila unggah ulang; pembayaran yang sudah `diterima` tidak bisa diubah; notifikasi ke admin (kind `payment`).
- `photo()` — menyajikan berkas bukti; hanya pemilik pendaftaran atau admin (`owner_or_admin()`).
- `payment_list()` — halaman admin per kegiatan (grouped), pagination per kegiatan.
- `verify()` — admin menerima/menolak; menyimpan `verified_by`, `verified_at`; kembali ke panel (`back`).

```python
# routes/payments.py (validasi & simpan bukti)
content = photo.stream.read(MAX_PHOTO + 1)
if len(content) > MAX_PHOTO:
    flash(_t("msg_upload_too_large"), "error")
    return redirect(url_for("participants.mine"))
if content.startswith(b"\xff\xd8\xff") and photo.filename.lower().endswith((".jpg", ".jpeg")):
    mime = "image/jpeg"
elif content.startswith(b"\x89PNG\r\n\x1a\n") and photo.filename.lower().endswith(".png"):
    mime = "image/png"
else:
    flash(_t("msg_upload_format"), "error")
    return redirect(url_for("participants.mine"))
with Image.open(BytesIO(content)) as image:
    if image.format != ("PNG" if mime == "image/png" else "JPEG"):
        raise UnidentifiedImageError("format tidak sesuai")
    image.verify()
file_id = files.put(content, metadata={"content_type": mime})
col("payments").update_one({"registration_id": registration["_id"]}, {"$set": {
    "bukti_file_id": file_id, "status": "menunggu", "tanggal_upload": now(),
    "verified_by": None, "verified_at": None}}, upsert=True)
```

## 4.11 Blueprint `documents.py`

- `upload_paper()` — makalah PDF (maks 10 MB, diawali `%PDF`), hanya untuk pendaftaran `diterima`; disimpan di GridFS `document_files`; `download_paper()` hanya untuk pemilik/admin.
- `issue_certificate()` — syarat: pendaftaran `diterima` & sudah check-in. Jika ada `pending_certificates` (PDF unggahan admin), berkas itu yang dipakai; jika tidak, `pdf_bytes()` membuat PDF otomatis (ReportLab + QR ke `/verify/<kode>`). Nomor `CERT-YYYYMMDD-XXXXXXXX`, kode `uuid4().hex`.
- `upload_certificate()` — admin mengunggah PDF (divalidasi `valid_pdf()` pypdf) → disimpan di `pending_certificates` untuk diterbitkan.
- `ticket()` / `ticket_pdf()` — kartu peserta HTML & PDF ber-QR.
- `verify(code)` — **publik** (`/verify/<kode>`), menampilkan keaslian sertifikat: nama, kegiatan, nomor.

```python
# routes/documents.py (PDF sertifikat otomatis + QR)
def pdf_bytes(registration, event, user, number, code, lang=DEFAULT_LANG):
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
    qr = qrcode.make(url_for("documents.verify", code=code, _external=True))
    qr_stream = BytesIO(); qr.save(qr_stream, format="PNG"); qr_stream.seek(0)
    pdf.drawImage(ImageReader(qr_stream), width - 160, 50, 90, 90)
    pdf.drawString(width - 160, 38, pdf_text("pdf_scan_validate"))
    pdf.showPage(); pdf.save(); stream.seek(0)
    return stream.read()
```

```python
# routes/documents.py (syarat sertifikat)
def certificate_registration(registration_id):
    registration = required_record("registrations", registration_id)
    if registration.get("status") != "diterima":
        return registration, _t("msg_certificate_not_eligible")
    if not col("attendance").find_one({"registration_id": registration["_id"]}):
        return registration, _t("msg_certificate_not_eligible")
    return registration, None
```

## 4.12 Blueprint `notifications.py`

- `add_notification(user_id, title, message, kind, reference_id)` — menyimpan notifikasi.
- `notification_target(item, is_admin)` — menentukan URL tujuan saat diklik (admin → halaman verifikasi; peserta → halaman pendaftaran/tiket).
- `localize_notification(item, lang)` — menerjemahkan judul/pesan notifikasi yang dikenali saat ditampilkan dalam bahasa Inggris **tanpa mengubah** dokumen tersimpan (nama kegiatan tidak diterjemahkan).
- `remind_tomorrow(user_id)` — membuat pengingat H-1 untuk kegiatan yang didaftar dan diterima (dipanggil saat login & buka daftar notifikasi).
- `notify_registration_status()` — notifikasi perubahan status.
- Route: `index()` (50 terbaru), `open_notification()` (tandai dibaca lalu arahkan), `read_all()`.

```python
# routes/notifications.py (ringkas)
def add_notification(user_id, title, message, kind, reference_id=None):
    col("notifications").insert_one({
        "user_id": ObjectId(user_id), "kind": kind, "pesan": message,
        "judul": title, "dibaca": False, "tanggal": now(), "reference_id": reference_id})

def remind_tomorrow(user_id):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    registrations = col("registrations").find({"user_id": ObjectId(user_id), "status": "diterima"})
    event_ids = [item["event_id"] for item in registrations]
    for event in col("events").find({"_id": {"$in": event_ids}, "tanggal": tomorrow}):
        if not col("notifications").find_one({"user_id": ObjectId(user_id), "kind": "reminder",
                                               "reference_id": event["_id"]}):
            add_notification(user_id, "Pengingat kegiatan",
                             f"Kegiatan {event['judul']} berlangsung besok.",
                             "reminder", event["_id"])
```

## 4.13 Blueprint `reviews.py`

Peserta dengan pendaftaran `diterima` dapat memberi rating 1–5 dan komentar ≤ 1000 karakter; satu ulasan per (user, event) dengan `upsert`; ulasan tampil di detail kegiatan.

```python
# routes/reviews.py
@bp.post("/events/<event_id>/reviews")
@login_required
def submit(event_id):
    if current_user.role != "peserta":
        abort(403)
    event = required_record("events", event_id)
    if not col("registrations").find_one({"event_id": event["_id"],
            "user_id": ObjectId(current_user.id), "status": "diterima"}):
        abort(403)
    rating = int(request.form.get("rating", ""))  # 1..5
    comment = request.form.get("komentar", "").strip()
    if not 1 <= rating <= 5:
        flash(_t("msg_rating_invalid"), "error")
        return redirect(url_for("master.event_detail", event_id=event_id))
    col("reviews").update_one({"event_id": event["_id"], "user_id": ObjectId(current_user.id)},
        {"$set": {"rating": rating, "komentar": comment, "tanggal": now()}}, upsert=True)
    flash(_t("msg_review_saved"), "success")
    return redirect(url_for("master.event_detail", event_id=event_id))
```

## 4.14 Blueprint `reports.py`

- `admin_overview(today)` — ringkasan untuk beranda admin: total kegiatan/peserta/narasumber, jumlah pendaftaran per status, dan baris per kegiatan (total, diterima, menunggu, ditolak, sertifikat, materi, state: `akan datang` / `selesai` / `belum lengkap`).
- `report(event_id)` — laporan jumlah peserta per kegiatan + komposisi status.
- `export(event_id)` — ekspor peserta ke `.xlsx` (Nama, NIM/NIP, Email, Telepon, Institusi, Status) memakai openpyxl.
- `dashboard()` — redirect ke beranda admin (tautan lama tetap jalan).

```python
# routes/reports.py (ekspor Excel)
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
    stream = BytesIO(); workbook.save(stream); stream.seek(0)
    return send_file(stream, as_attachment=True,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     download_name="peserta-kegiatan.xlsx")
```

## 4.15 Blueprint `materials.py`

Admin mengunggah materi PDF per narasumber (`speaker_id` harus terdaftar di `event_speakers`); disimpan di GridFS `material_files`; peserta hanya bisa mengunduh bila pendaftarannya `diterima`.

```python
# routes/materials.py (unduh)
@bp.get("/materials/<material_id>/download")
@login_required
def download(material_id):
    material = required_record("materials", material_id)
    if not current_user.is_admin and not col("registrations").find_one(
            {"event_id": material["event_id"], "user_id": ObjectId(current_user.id), "status": "diterima"}):
        abort(403)
    pdf = files.get(material["file_id"])
    return send_file(BytesIO(pdf.read()), mimetype="application/pdf",
                     as_attachment=True, download_name="materi.pdf")
```

## 4.16 Blueprint `attendance.py`

Halaman kehadiran admin dikelompokkan per kegiatan (kegiatan dengan peserta belum check-in tampil lebih dulu), dan `check_in()` mencatat kehadiran lewat `mark_attendance()` (idempoten) — hanya untuk pendaftaran `diterima`.

```python
# routes/attendance.py (check-in)
@bp.post("/admin/attendance/<registration_id>")
@admin
def check_in(registration_id):
    registration = required_record("registrations", registration_id)
    back = request.form.get("back", "").strip()
    def kembali():
        return redirect(back) if back.startswith("/admin/attendance") else redirect(url_for("attendance.index"))
    if registration.get("status") != "diterima":
        flash(_t("msg_attendance_not_accepted"), "error")
        return kembali()
    already_checked_in = get_attendance(registration["_id"]) is not None
    mark_attendance(registration["_id"], ObjectId(current_user.id))
    flash(_t("msg_checkin_exists") if already_checked_in else _t("msg_checkin_saved"), "success")
    return kembali()
```

## 4.17 Routing & Daftar Endpoint

**Tabel 4.2 Daftar endpoint aplikasi**

| Method | URL | Keterangan | Akses |
|---|---|---|---|
| GET | `/` | Beranda (publik/peserta/admin) | Publik/Login |
| GET | `/events` | Daftar kegiatan + filter (judul, kategori, dari, sampai, narasumber) + pagination | Publik |
| GET | `/events/<event_id>` | Detail kegiatan, narasumber, rundown, panitia, ulasan | Publik |
| GET/POST | `/register` | Daftar akun peserta | Publik |
| GET/POST | `/login` | Masuk | Publik |
| GET | `/logout` | Keluar | Login |
| GET/POST | `/forgot-password` | Minta link reset password | Publik |
| GET/POST | `/reset-password/<token>` | Buat password baru (token sekali pakai, 30 menit) | Publik |
| GET | `/lang/<code>` | Ganti bahasa `id`/`en` | Publik |
| POST | `/events/<event_id>/register` | Daftar kegiatan | Peserta |
| GET | `/my-registrations` | Pendaftaran aktif: bukti bayar, makalah, kartu, materi | Peserta |
| GET | `/my-history` | Riwayat kegiatan | Peserta |
| GET | `/sertifikat` | Semua sertifikat saya (8/halaman) | Peserta |
| POST | `/registrations/<id>/payment` | Unggah bukti pembayaran (GridFS) | Peserta (pemilik) |
| GET | `/payments/<id>/photo` | Lihat bukti pembayaran | Pemilik/Admin |
| POST | `/registrations/<id>/paper` | Unggah makalah PDF (konferensi) | Peserta (pemilik, diterima) |
| GET | `/papers/<id>/download` | Unduh makalah | Pemilik/Admin |
| GET | `/materials/<id>/download` | Unduh materi | Admin / Peserta diterima |
| GET | `/registrations/<id>/ticket` | Kartu peserta (HTML) | Pemilik/Admin |
| GET | `/registrations/<id>/ticket.pdf` | Kartu peserta (PDF + QR) | Pemilik/Admin |
| GET | `/certificates/<id>/download` | Unduh sertifikat PDF | Pemilik/Admin |
| GET | `/verify/<code>` | Verifikasi keaslian sertifikat | **Publik** |
| GET | `/notifications` | Daftar notifikasi + pengingat H-1 | Login |
| GET | `/notifications/<id>/open` | Tandai dibaca & buka tujuan | Login |
| POST | `/notifications/read-all` | Tandai semua dibaca | Login |
| POST | `/events/<event_id>/reviews` | Beri ulasan (rating 1–5) | Peserta diterima |
| GET | `/admin/dashboard` | Redirect ke beranda admin | Admin |
| GET | `/admin/categories` | Kelola kategori | Admin |
| POST | `/admin/categories` | Tambah kategori | Admin |
| POST | `/admin/categories/<id>/edit` | Ubah kategori | Admin |
| POST | `/admin/categories/<id>/delete` | Hapus kategori | Admin |
| GET | `/admin/events/new` | Form tambah kegiatan | Admin |
| GET/POST | `/admin/events/<id>/edit` | Ubah kegiatan | Admin |
| POST | `/admin/events/<id>/delete` | Hapus kegiatan | Admin |
| GET/POST | `/admin/events/<id>/schedule` | Susunan acara (rundown) | Admin |
| POST | `/admin/events/<id>/schedule/<sid>/edit` | Ubah sesi | Admin |
| POST | `/admin/events/<id>/schedule/<sid>/delete` | Hapus sesi | Admin |
| GET | `/admin/rundown-template.xlsx` | Unduh template rundown | Admin |
| POST | `/admin/events/<id>/rundown/import` | Impor rundown dari Excel | Admin |
| GET | `/admin/events/<id>/people` | Kelola narasumber, moderator & panitia | Admin |
| POST | `/admin/events/<id>/speakers` | Tugaskan narasumber/moderator | Admin |
| POST | `/admin/events/<id>/speakers/<lid>/delete` | Lepas penugasan | Admin |
| POST | `/admin/events/<id>/committee` | Tambah panitia | Admin |
| POST | `/admin/events/<id>/committee/<cid>/edit` | Ubah nama/jabatan panitia | Admin |
| POST | `/admin/events/<id>/committee/<cid>/delete` | Hapus panitia | Admin |
| GET | `/admin/speakers` | Daftar narasumber | Admin |
| GET/POST | `/admin/speakers/new` | Tambah narasumber (foto) | Admin |
| GET/POST | `/admin/speakers/<id>/edit` | Ubah narasumber | Admin |
| POST | `/admin/speakers/<id>/delete` | Hapus narasumber | Admin |
| GET | `/admin/participants` | Data peserta (cari, urut, pagination) | Admin |
| GET/POST | `/admin/participants/new` | Tambah peserta | Admin |
| GET/POST | `/admin/participants/<id>/edit` | Ubah peserta | Admin |
| POST | `/admin/participants/<id>/delete` | Hapus peserta | Admin |
| GET | `/admin/registrations` | Verifikasi pendaftaran (per kegiatan) | Admin |
| POST | `/admin/registrations/<id>/status` | Terima/tolak pendaftaran | Admin |
| GET | `/admin/attendance` | Kehadiran (per kegiatan) | Admin |
| POST | `/admin/attendance/<id>` | Check-in peserta | Admin |
| GET | `/admin/payments` | Verifikasi pembayaran (per kegiatan) | Admin |
| POST | `/admin/payments/<id>/verify` | Terima/tolak pembayaran | Admin |
| GET | `/admin/events/<id>/materials` | Materi kegiatan | Admin |
| POST | `/admin/events/<id>/materials` | Unggah materi PDF | Admin |
| POST | `/admin/registrations/<id>/certificate` | Terbitkan sertifikat (otomatis/unggahan) | Admin |
| POST | `/admin/registrations/<id>/certificate/upload` | Unggah PDF sertifikat (staging) | Admin |
| GET | `/admin/events/<id>/report` | Laporan peserta per kegiatan | Admin |
| GET | `/admin/events/<id>/participants.xlsx` | Ekspor peserta Excel | Admin |

## 4.18 i18n (`i18n.py`)

- `TEXTS = {"id": {...}, "en": {...}}` — **387 kunci di kedua kamus** (dijaga seimbang oleh `test_i18n`).
- `translate(key, lang, **kwargs)` — ambil teks; jika tidak ada di kamus bahasa aktif, pakai key mentah (bahasa Indonesia) atau `LITERAL_TRANSLATIONS` / `STATUS_TRANSLATIONS` untuk Inggris; format kwargs.
- `display_label(value, lang)` — menerjemahkan nilai status/jenis terkontrol (`menunggu` → `Pending`) tanpa mengubah nilai tersimpan.
- `get_lang(session)` — bahasa dari `session['lang']` (default `id`).

```python
# i18n.py (inti)
def translate(key, lang, **kwargs):
    if lang not in SUPPORTED_LANGS:
        lang = DEFAULT_LANG
    text = TEXTS[lang].get(key)
    if text is None:
        text = key if lang == DEFAULT_LANG else LITERAL_TRANSLATIONS.get(key, STATUS_TRANSLATIONS.get(key, key))
    return text.format(**kwargs) if kwargs else text

def display_label(value, lang):
    if lang == "en":
        return STATUS_TRANSLATIONS.get(value, value)
    return value
```

## 4.19 Keamanan

| Aspek | Penerapan |
|---|---|
| Password | Hash `generate_password_hash` (Werkzeug), verifikasi `check_password_hash` |
| Sesi | Cookie bertanda tangan `SECRET_KEY` (Flask session) + Flask-Login |
| Hak akses | `login_required` + `role_required('admin')` di setiap route admin; cek kepemilikan (`registration["user_id"] == current_user.id`) |
| Reset password | Token `URLSafeTimedSerializer`, 30 menit, satu kali pakai, respons seragam untuk email terdaftar/tidak |
| Unggah berkas | Batas ukuran (`MAX_CONTENT_LENGTH` 11 MB + batas per fitur 5/10 MB), validasi magic bytes + Pillow/pypdf, nama file `uuid`, `secure_filename` |
| Query | PyMongo parameter; input pengguna di-escape untuk regex (`re.escape`); validasi `ObjectId` (InvalidId → 404) |
| Redirect | `back` divalidasi prefix path sebelum redirect |
| Data sensitif | Proyeksi `{"password_hash": 0}` pada daftar peserta |

## 4.20 Menguji Backend

- Test memakai `unittest`, tanpa MongoDB sungguhan: `tests/support.py` menyediakan `FakeDB`/`Collection`/`Cursor` yang dipasang ke seluruh modul lewat `Harness`, plus klien Flask yang sudah login.
- `tests/test_mongodb_live.py` (opsional, `RICUP_LIVE_DB=1`) menguji terhadap MongoDB Atlas sungguhan memakai database `<MONGO_DB>_livetest` yang dihapus di akhir.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

---

# BAB V MEMBANGUN FRONTEND (JINJA2 + CSS + JS)

## 5.1 Templating & Base Layout (`templates/base.html`)

`base.html` adalah kerangka seluruh halaman:
- **Sidebar** (`<aside class="sidebar">`) — tampil setelah login; menu disaring berdasarkan `current_user.is_admin` (admin: Beranda, Kegiatan, Data master: Kategori/Narasumber/Peserta, Operasi: Pendaftaran/Kehadiran/Pembayaran; peserta: Beranda, Kegiatan, Pendaftaran Saya, Riwayat, Sertifikat, Notifikasi, Panduan).
- **Topbar** — brand (logo FST + nama aplikasi), tombol menu (mobile), **language switcher** `ID | EN` (link `/lang/id`, `/lang/en`), **lonceng notifikasi** (`<details class="notification-menu">` dengan daftar 5 notifikasi terbaru + jumlah belum dibaca), chip profil pengguna.
- **Flash messages** — `get_flashed_messages(with_categories=true)`.
- **Aset berversi** — `style.css?v={{ asset_version }}` dan `app.js?v=...` (dihitung dari mtime berkas agar CSS/JS baru langsung terpakai).
- **Skip link** & atribut ARIA (`aria-current`, `aria-label`).

```html
{{! templates/base.html (ringkas) }}
<nav class="lang" aria-label="{{ t('lang_label') }}">
  <a href="{{ url_for('auth.set_lang', code='id') }}" class="{{ 'active' if lang == 'id' }}">ID</a>
  <a href="{{ url_for('auth.set_lang', code='en') }}" class="{{ 'active' if lang == 'en' }}">EN</a>
</nav>
...
{% with messages = get_flashed_messages(with_categories=true) %}
  {% for category, message in messages %}
    <div class="flash {{ category }}">{{ message }}</div>
  {% endfor %}
{% endwith %}
{% block content %}{% endblock %}
```

## 5.2 Identitas Visual & Token CSS

Tema diambil dari `DESIGN.md`; palet dan tipografi dikunci:

**Tabel 5.1 Token warna & gaya**

| Peran | Nilai | Dipakai untuk |
|---|---|---|
| Primary / hover | `#2563eb` / `#1d4ed8` | Tombol utama, tautan, aksen |
| Navy (otoritas) | `#1e3a8a`, rail sidebar `#262b4f` | Judul, rail sidebar |
| Kanvas | `#eef2f7` + radial putih | Latar halaman |
| Permukaan kartu | `#fff` | Kartu |
| Garis | `#dbe3ef` | Border |
| Teks / muted | `#0f172a` / `#556274` | Teks |
| Aksen navigasi aktif | `#facc15` | Penanda menu aktif |
| Status | hijau `#166534`, merah `#991b1b`, kuning `#854d0e`, biru `#1d4ed8` | Badge status |
| Radius kartu / tombol | `14px` / `10px` | Bentuk |
| Bayangan | `0 1px 2px rgb(15 23 42/.05)` | Elevasi tunggal |
| Tipografi | **Lato** (self-hosted 4 bobot) + Roboto Serif untuk judul | Wajah proyek |

## 5.3 Struktur Folder Frontend

**Tabel 5.2 Struktur folder frontend**

| Folder/File | Isi |
|---|---|
| `static/css/style.css` | Tema, layout (sidebar/topbar/kartu), komponen, breakpoint, animasi |
| `static/js/app.js` | Sidebar drawer, filter tab admin, accordion, popover notifikasi, salin tautan, reveal-on-scroll, crop foto narasumber, panel info auth, slideshow latar |
| `static/assets/fonts/` | Lato (300/400/700/700italic), Roboto Serif |
| `static/images/` | Logo FST (`fst-logo.png`, 96/144/192), favicon, foto latar auth |
| `static/uploads/events/` | Poster kegiatan |
| `static/uploads/speakers/` | Foto narasumber (JPEG 800px) |
| `templates/base.html` | Layout global |
| `templates/home.html` | Beranda: publik (hero, statistik nyata, etalase), peserta (progres kegiatan saya), admin (KPI, perlu tindakan, status kegiatan) |
| `templates/_pagination.html`, `_pagination_event.html` | Partial pagination |
| `templates/auth/` | `auth.html` (login/register), `forgot_password.html`, `reset_password.html` |
| `templates/master/` | Kategori, daftar kegiatan, form kegiatan, detail kegiatan, narasumber + form, narasumber & panitia (`people.html`), jadwal/rundown (`schedule.html`) |
| `templates/participants/` | Daftar peserta, form, pendaftaran saya, riwayat, sertifikat, verifikasi pendaftaran |
| `templates/payments/list.html` | Verifikasi pembayaran |
| `templates/attendance/index.html` | Kehadiran |
| `templates/materials/list.html` | Materi kegiatan |
| `templates/notifications/list.html` | Notifikasi |
| `templates/reports/event.html` | Laporan kegiatan |
| `templates/documents/` | `ticket.html`, `verify.html` |
| `templates/errors/http.html` | Halaman error berbahasa |

## 5.4 Halaman Publik & Peserta

`[SCREENSHOT: Gambar 5.1 — Beranda publik (hero + statistik kegiatan)]`

`[SCREENSHOT: Gambar 5.2 — Daftar kegiatan dengan pencarian & filter]`

`[SCREENSHOT: Gambar 5.3 — Detail kegiatan + rundown + ulasan]`

`[SCREENSHOT: Gambar 5.4 — Pendaftaran saya (progres langkah)]`

`[SCREENSHOT: Gambar 5.5 — Riwayat & sertifikat]`

Beranda (`home.index`) memiliki tiga tampilan sesuai peran:
- **Tamu** — hero, angka nyata (kegiatan, peserta, narasumber), etalase kegiatan akan datang, langkah mengikuti kegiatan, CTA daftar.
- **Peserta** — "Beranda saya" dengan **progres langkah per kegiatan** (`_steps()`: Daftar → Verifikasi → Pembayaran → Makalah → Sertifikat, dengan state `done/current/pending/rejected` dan `next` = langkah berikutnya), sertifikat saya, kegiatan akan datang.
- **Admin** — "Beranda admin" dengan KPI (kegiatan, peserta, narasumber, menunggu, diterima, ditolak), panel **Perlu tindakan segera**, dan tabel **Status kegiatan**.

```python
# routes/home.py (_steps — progres langkah peserta)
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
        if pay and pay["status"] == "diterima": state, note = "done", "Pembayaran diterima"
        elif pay and pay["status"] == "ditolak": state, note = "rejected", "Bukti ditolak, unggah ulang"
        elif pay: state, note = "current", "Menunggu verifikasi pembayaran"
        elif status == "diterima": state, note = "current", "Unggah bukti pembayaran"
        else: state, note = "pending", "Bayar setelah diterima"
        steps.append({"label": "Pembayaran", "state": state, "note": note})
    ...
    return steps
```

## 5.5 Halaman Admin

`[SCREENSHOT: Gambar 5.6 — Beranda admin (KPI + perlu tindakan + status kegiatan)]`

`[SCREENSHOT: Gambar 5.7 — Form tambah/ubah kegiatan]`

`[SCREENSHOT: Gambar 5.8 — Susunan acara (rundown) + impor Excel]`

`[SCREENSHOT: Gambar 5.9 — Kelola narasumber & panitia + pencarian panitia]`

`[SCREENSHOT: Gambar 5.10 — Verifikasi pendaftaran (accordion per kegiatan)]`

`[SCREENSHOT: Gambar 5.11 — Verifikasi pembayaran + lihat bukti]`

`[SCREENSHOT: Gambar 5.12 — Kehadiran / check-in]`

`[SCREENSHOT: Gambar 5.13 — Laporan kegiatan + ekspor peserta]`

Pola halaman admin: daftar (tabel/kartu) → aksi (**terima/tolak**, check-in, terbitkan) dikirim lewat form POST dengan hidden input `back = request.full_path.rstrip('?')` agar pengguna kembali ke panel yang sama:

```html
{{! templates/participants/registrations.html (aksi verifikasi) }}
<form method="post" action="{{ url_for('participants.set_status', registration_id=item._id) }}">
  <input type="hidden" name="status" value="diterima">
  <input type="hidden" name="back" value="{{ request.full_path.rstrip('?') }}">
  ...
</form>
```

## 5.6 Multi Bahasa (Language Switcher)

- Tombol `ID`/`EN` di topbar → route `/lang/<code>` → `session["lang"] = code` → redirect ke halaman sebelumnya.
- Semua teks tampil memakai `t('kunci')` di template; nama kategori/kegiatan dari data.
- Status terkontrol memakai `display_label()` (`menunggu` → `Pending` bila bahasa Inggris), tanggal memakai `tanggal_panjang()` dan filter `|waktu`.
- Notifikasi sistem dilokalisasi di `localize_notification()` tanpa mengubah dokumen.

```html
{{! templates/base.html (switcher) }}
<nav class="lang" aria-label="{{ t('lang_label') }}">
  <a href="{{ url_for('auth.set_lang', code='id') }}">ID</a>
  <a href="{{ url_for('auth.set_lang', code='en') }}">EN</a>
</nav>
```

```python
# routes/auth.py (ganti bahasa)
@bp.route("/lang/<code>")
def set_lang(code):
    if code in ("id", "en"):
        session["lang"] = code
    return redirect(request.referrer or url_for("home.index"))
```

## 5.7 Pagination

Dua partial: `_pagination.html` (parameter `?page=N`) dan `_pagination_event.html` (parameter `?page_<event_id>=N` untuk daftar yang dikelompokkan per kegiatan). Halaman admin pendaftaran/kehadiran/pembayaran punya pagination independen per panel.

```jinja
{# templates/_pagination.html (ringkas) #}
{% if pages > 1 %}
<nav class="pagination" aria-label="...">
  {% for p in range(1, pages + 1) %}
    <a href="{{ url_for(request.endpoint, **dict(request.view_args, **dict(request.args, page=p))) }}"
       aria-current="{{ 'page' if p == page else 'false' }}">{{ p }}</a>
  {% endfor %}
</nav>
{% endif %}
```

## 5.8 Interaksi JavaScript (`static/js/app.js`)

- **Sidebar drawer** (mobile) + overlay: `setSidebarOpen(open)`, tutup dengan Escape, focus trap, `aria-expanded`.
- **Antrean admin**: tab status, pratinjau baris, filter saringan tingkat kegiatan (board filter) yang menyembunyikan/menampilkan kartu sesuai status + input chip.
- **Popover lonceng notifikasi**: tutup saat klik di luar atau Escape.
- **Salin tautan**: `navigator.clipboard` dengan pesan `RICUP_I18N.copied/copyFailed` dari template.
- **Reveal-on-scroll** beranda publik: IntersectionObserver, `prefers-reduced-motion` dihormati.
- **Autentikasi**: latar slideshow memudar, panel info (privasi/bantuan).
- **Crop foto narasumber**: pratinjau & crop sisi klien → data URL `foto_data` dikirim jika browser tidak mendukung `DataTransfer`.

```javascript
// static/js/app.js (sidebar mobile — ringkas)
function setSidebarOpen(open) {
  sidebar.classList.toggle('is-open', open);
  toggle.setAttribute('aria-expanded', String(open));
  document.body.classList.toggle('sidebar-open', open);
}
```

## 5.9 Aksesibilitas & Responsif

- Skip link ke konten utama; `aria-current`, `aria-label`, `aria-haspopup`, `aria-expanded`.
- Kontras teks ≥ 4,5:1; status memakai teks + warna (bukan warna saja).
- Target sentuh ≥ 44px; fokus keyboard terlihat.
- Breakpoint: < 760px satu kolom, sidebar jadi drawer; beberapa breakpoint (520/760/900/980/1024px).
- `@media (prefers-reduced-motion: reduce)` mematikan animasi.

## 5.10 Pratinjau PDF & QR

`[SCREENSHOT: Gambar 5.14 — Sertifikat PDF + QR verifikasi + halaman verify]`

Sertifikat PDF otomatis memuat judul, nama penerima, nama kegiatan, tanggal, nomor, dan QR yang mengarah ke `/verify/<kode>`; halaman verifikasi publik menampilkan nama, kegiatan, dan nomor sertifikat. E-ticket PDF memuat data peserta + QR ke halaman tiket.

---

# BAB VI MENJALANKAN DAN MENGUJI APLIKASI

## 6.1 Menjalankan Aplikasi dari Awal

1. Pastikan Python 3.11+ terpasang.
2. Buka terminal di folder root proyek.
3. Buat venv, aktifkan, dan instal dependensi:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```
4. Salin `.env.example` menjadi `.env`, isi `MONGO_URI`, `MONGO_DB`, `SECRET_KEY`.
5. Siapkan database & admin (password diminta lewat env `ADMIN_PASSWORD`):
   ```powershell
   $env:ADMIN_PASSWORD = "..."
   .\.venv\Scripts\python.exe init_db.py
   ```
6. (Opsional) buat data demo: `.\.venv\Scripts\python.exe seed_demo.py`.
7. Jalankan aplikasi: `.\.venv\Scripts\python.exe app.py`.
8. Buka `http://127.0.0.1:5000` lalu login dengan akun admin/peserta.

## 6.2 Skenario Pengujian (Black Box)

**Tabel 6.1 Hasil pengujian black box**

| No | Skenario | Hasil yang Diharapkan | Hasil |
|---|---|---|---|
| 1 | Register akun peserta dengan data valid | Akun dibuat, diarahkan ke halaman login | Berhasil |
| 2 | Register dengan email yang sudah terdaftar | Muncul pesan email sudah digunakan | Berhasil |
| 3 | Login dengan password salah | Muncul pesan email atau password salah | Berhasil |
| 4 | Lupa password dengan email terdaftar | Pesan seragam; email berisi link reset (atau link tampil di log saat pengembangan) | Berhasil |
| 5 | Lupa password dengan email tidak terdaftar | Pesan sama seperti email terdaftar | Berhasil |
| 6 | Reset password lewat link, lalu login | Password berubah, login dengan password baru berhasil | Berhasil |
| 7 | Membuka link reset yang sudah dipakai/kedaluwarsa | Muncul pesan link tidak valid | Berhasil |
| 8 | Admin membuat kegiatan dengan data valid + poster | Kegiatan tersimpan dan tampil di daftar | Berhasil |
| 9 | Admin mengisi form dengan jam selesai ≤ mulai | Ditolak dengan pesan validasi | Berhasil |
| 10 | Admin mengunggah narasumber dengan foto non-gambar | Ditolak dengan pesan format | Berhasil |
| 11 | Peserta mendaftar kegiatan | Pendaftaran `menunggu`, admin menerima notifikasi | Berhasil |
| 12 | Peserta mendaftar dua kali ke kegiatan yang sama | Ditolak index unik (sudah terdaftar) | Berhasil |
| 13 | Peserta mengunggah bukti bayar non-JPG/PNG | Ditolak dengan pesan format | Berhasil |
| 14 | Admin verifikasi pembayaran diterima | Status pembayaran `diterima`, peserta menerima notifikasi | Berhasil |
| 15 | Admin check-in peserta yang diterima | Kehadiran tercatat sekali (idempoten) | Berhasil |
| 16 | Check-in untuk pendaftaran `menunggu` | Ditolak dengan pesan | Berhasil |
| 17 | Admin menerbitkan sertifikat sebelum check-in | Ditolak (syarat belum terpenuhi) | Berhasil |
| 18 | Admin menerbitkan sertifikat setelah check-in | PDF dibuat otomatis ber-QR, peserta dapat mengunduh | Berhasil |
| 19 | Membuka `/verify/<kode>` tanpa login | Halaman verifikasi menampilkan keaslian sertifikat | Berhasil |
| 20 | Peserta mengunggah makalah PDF pada konferensi | Makalah tersimpan dan dapat diunduh | Berhasil |
| 21 | Impor rundown dari Excel valid | Sesi rundown tergantikan | Berhasil |
| 22 | Impor rundown dengan kolom kurang | Muncul pesan kolom yang hilang | Berhasil |
| 23 | Pencarian kegiatan (judul, kategori, tanggal, narasumber) | Hanya kegiatan yang cocok tampil | Berhasil |
| 24 | Pagination daftar kegiatan & peserta | 10 per halaman, navigasi halaman berfungsi | Berhasil |
| 25 | Ganti bahasa ke Inggris | Seluruh teks, status, notifikasi berbahasa Inggris | Berhasil |
| 26 | Peserta membuka halaman admin | Diarahkan / 403 | Berhasil |
| 27 | Ekspor peserta Excel | Berkas `.xlsx` berisi kolom Nama…Status | Berhasil |
| 28 | Hapus kegiatan | Data operasional terhapus; pendaftaran/sertifikat/makalah peserta dipertahankan; peserta diberi notifikasi | Berhasil |

## 6.3 Pengujian Otomatis

**Tabel 6.2 Hasil pengujian otomatis (`unittest`, 148 test)**

| Berkas | Test | Cakupan |
|---|---|---|
| `test_unit_core.py` | 31 | i18n, label status, format tanggal, kontrak FakeDB |
| `test_integration_admin.py` | 31 | halaman admin/peserta via HTTP, verifikasi, check-in, pagination, hak akses, smoke |
| `test_e2e_browser.py` | 29 | Playwright: filter tab, accordion, form, alur daftar & ulasan, notifikasi, keyboard, layout 390px, sidebar, a11y |
| `test_mongodb_live.py` | 12 | MongoDB & GridFS sungguhan (opsional `RICUP_LIVE_DB=1`) |
| `test_reports.py` | 9 | laporan, ekspor, hapus kegiatan, pencarian peserta |
| `test_i18n.py` | 8 | keseimbangan kunci ID/EN, kunci di template |
| `test_certificate_routes.py` | 6 | penerbitan & unggah sertifikat, syarat check-in |
| `test_password_reset.py` | 5 | alur lupa/reset password |
| `test_speaker_photo.py` | 5 | validasi & crop foto narasumber |
| `test_attendance.py` | 4 | model kehadiran |
| `test_documents.py` | 4 | validasi PDF, sertifikat |
| `test_event_posters.py` | 3 | unggah poster kegiatan |
| `test_attendance_routes.py` | 1 | route check-in |
| **Total** | **148** | |

```powershell
# 1) Unit + integrasi + browser (tanpa MongoDB)
.\.venv\Scripts\python.exe -m unittest discover -s tests -q

# 2) Tambahan: MongoDB Atlas sungguhan (database sementara)
$env:RICUP_LIVE_DB = "1"
.\.venv\Scripts\python.exe -m unittest tests.test_mongodb_live -v
```

## 6.4 Kesesuaian dengan Spesifikasi Tugas

**Tabel 6.3 Pemetaan spesifikasi tugas ke implementasi**

| Spesifikasi | Implementasi |
|---|---|
| 4.a Login & Register + hak akses | `routes/auth.py`, `models/user.py`, `middleware.py`, `templates/auth/` |
| 4.b CRUD kegiatan | `routes/master.py` (`event_add/edit/delete`, `events`, `event_detail`) |
| 4.c Data narasumber | `routes/master.py` (`speaker_*`, `_save_speaker_photo`) |
| 4.d Data peserta | `routes/participants.py` (`participants`, `participant_add/edit/delete`) |
| 4.e Pendaftaran online | `participants.register_event`, `templates/master/event_detail.html` |
| 4.f Upload makalah PDF | `documents.upload_paper` (+ GridFS `document_files`) |
| 4.g Kategori kegiatan | `master.categories` + `init_db.CATEGORIES` |
| 4.h Jadwal & rundown | `master.schedule/session_edit/rundown_import/rundown_template`, `master.people` (narasumber/moderator & panitia) |
| 4.i Status pendaftaran | `participants.set_status`, `registrations.status`, `notify_registration_status` |
| 4.j Sertifikat digital | `documents.issue_certificate/upload_certificate/download_certificate` |
| 4.k Hak akses Admin/Peserta | `middleware.role_required('admin')`, sidebar per role |
| 4.l Language switcher | `i18n.py`, `auth.set_lang`, `base.html` |
| Bonus a Dashboard statistik | `reports.admin_overview`, `home.index` (KPI) |
| Bonus b Pencarian kegiatan | `master.events` (judul, kategori, tanggal, narasumber) |
| Bonus c Upload bukti pembayaran | `payments.upload` (GridFS `payment_files`) |
| Bonus d Verifikasi pembayaran | `payments.payment_list`, `payments.verify` |
| Bonus e QR Code sertifikat | `documents.pdf_bytes` + `/verify/<code>` |
| Bonus f Kartu peserta / e-ticket | `documents.ticket`, `documents.ticket_pdf` |
| Bonus g Notifikasi & pengingat | `routes/notifications.py`, lonceng di `base.html` |
| Bonus h Rating & komentar | `routes/reviews.py` |
| Bonus i Pagination | `_pagination.html`, `_pagination_event.html` |
| Bonus j Download sertifikat PDF | `documents.download_certificate` |
| Bonus k Laporan peserta per kegiatan | `reports.report` |
| Bonus l Riwayat kegiatan | `participants.history` |
| Bonus m Ekspor peserta Excel | `reports.export` |
| Tambahan | Kehadiran/check-in, materi PDF, impor rundown Excel, unggah sertifikat PDF, verifikasi sertifikat publik |

## 6.5 Mengatasi Masalah (Troubleshooting)

**Tabel 6.4 Troubleshooting**

| Masalah | Penyebab & Solusi |
|---|---|
| `RuntimeError: MONGO_URI belum diatur` | `.env` belum berisi `MONGO_URI` atau belum dibuat (salin dari `.env.example`) |
| Koneksi MongoDB gagal / timeout | Periksa cluster Atlas, user database, dan allowlist IP (Network Access) |
| `ADMIN_PASSWORD belum diatur` saat `init_db.py` | Set env `ADMIN_PASSWORD` sebelum menjalankan `init_db.py` |
| Port 5000 sudah dipakai | Jalankan di port lain: `python -m flask --app app run --port 5001` atau hentikan proses lama |
| Perubahan CSS/template tidak muncul | Restart server; aset memakai `?v=ASSET_VERSION`, pastikan tidak ada proses lama melayani port |
| Poster kegiatan atau foto narasumber tidak tampil | Pastikan berkas ada di `static/uploads/events/` atau `static/uploads/speakers/`, format JPG/PNG/WEBP |
| Unggahan gagal (413) | Ukuran berkas melebihi batas (poster 5 MB, PDF 10 MB, total request 11 MB) |
| Email reset password tidak masuk | Isi `MAIL_SERVER` dst.; tanpa SMTP link tampil di log server saat pengembangan |
| Sertifikat tidak bisa diterbitkan | Syarat: pendaftaran `diterima` dan sudah check-in |
| Tes browser di-skip | Pasang `pip install -r requirements-dev.txt` lalu `python -m playwright install chromium` |

---

# BAB VII PANDUAN PENGGUNAAN APLIKASI

## 7.1 Pengenalan Aplikasi

RiCup adalah aplikasi web untuk mengelola kegiatan akademik (seminar, workshop, webinar, konferensi): publikasi kegiatan, pendaftaran, verifikasi pembayaran, kehadiran, makalah, materi, hingga penerbitan sertifikat digital ber-QR.

**Tabel 7.1 Peran pengguna aplikasi**

| Peran | Siapa | Yang dapat dilakukan |
|---|---|---|
| Tamu | Pengunjung | Melihat beranda, daftar & detail kegiatan, verifikasi sertifikat publik, daftar akun |
| Peserta | Mahasiswa/dosen | Mendaftar kegiatan, unggah bukti bayar & makalah, unduh kartu peserta & materi, ikuti progres, beri ulasan, unduh sertifikat |
| Admin/Panitia | Staf fakultas | Semua data master, verifikasi pendaftaran & pembayaran, check-in, penerbitan sertifikat, laporan & ekspor Excel |

`[SCREENSHOT: Gambar 7.1 — Alur status pendaftaran]`

Arti status pendaftaran:

| Status | Arti |
|---|---|
| Menunggu | Pendaftaran baru masuk, belum diverifikasi panitia |
| Diterima | Peserta boleh lanjut (membayar, mengunggah makalah, check-in, sertifikat) |
| Ditolak | Pendaftaran tidak dapat ditindaklanjuti |

## 7.2 Memulai Menggunakan Aplikasi

### 7.2.1 Membuka Aplikasi
Pastikan aplikasi sudah berjalan, buka browser ke `http://127.0.0.1:5000`.

### 7.2.2 Mendaftar Akun Baru (Register)
1. Klik **Daftar akun** di beranda (atau tautan Daftar di halaman login).
2. Isi Nama, Email, NIM/NIP, No. Telepon, Institusi, Password.
3. Klik **Daftar**. Akun dibuat dengan role Peserta, lalu diarahkan ke halaman Login.

`[SCREENSHOT: Gambar 7.2 — Halaman daftar akun]`

### 7.2.3 Masuk (Login)
Masukkan Email dan Password terdaftar, lalu klik **Masuk**.

`[SCREENSHOT: Gambar 7.3 — Halaman login]`

### 7.2.4 Lupa Password
1. Klik **Lupa password?** di halaman login.
2. Masukkan email, klik kirim. Pesan yang tampil selalu sama (aman dari pembukaan email terdaftar).
3. Buka link di email (atau link di log server saat pengembangan), isi password baru (minimal 8 karakter) dan konfirmasinya.
4. Login dengan password baru. Link hanya berlaku 30 menit dan sekali pakai.

`[SCREENSHOT: Gambar 7.4 — Halaman lupa password]`

`[SCREENSHOT: Gambar 7.5 — Halaman reset password (link valid)]`

### 7.2.5 Mengenal Tampilan Utama
Setelah login, tampilan terdiri dari **sidebar** (menu sesuai peran), **topbar** (pengganti bahasa ID/EN, lonceng notifikasi, chip profil), dan **area konten**.

### 7.2.6 Mengganti Bahasa (Indonesia/English)
Klik **ID** atau **EN** di kanan atas. Seluruh teks, label status, notifikasi, dan format tanggal langsung berganti bahasa.

`[SCREENSHOT: Gambar 7.6 — Ganti bahasa ID/EN (tampilan Bahasa Inggris)]`

### 7.2.7 Menggunakan Aplikasi di HP
Di bawah 760px sidebar menjadi drawer yang dibuka lewat tombol menu di kiri atas.

`[SCREENSHOT: Gambar 7.7 — Tampilan HP: beranda peserta]`

`[SCREENSHOT: Gambar 7.8 — Tampilan HP: menu drawer terbuka]`

## 7.3 Panduan untuk Peserta

### 7.3.1 Beranda Peserta
Menampilkan **progres kegiatan saya** per langkah (Daftar → Verifikasi → Pembayaran → Makalah → Sertifikat) dengan penanda langkah berikutnya, sertifikat saya, dan kegiatan akan datang.

`[SCREENSHOT: Gambar 7.9 — Beranda peserta (progres kegiatan saya)]`

### 7.3.2 Mencari & Mendaftar Kegiatan
Menu **Kegiatan** menampilkan daftar dengan filter judul, kategori, tanggal, dan narasumber. Klik **Lihat** untuk membuka detail (deskripsi, rundown, narasumber, panitia, ulasan), lalu klik **Daftar**. Pendaftaran tidak meminta isian panjang: identitas diambil dari profil akun, kuota dan tanggal ditutup dicek di server, lalu status pendaftaran tercatat **Menunggu**. Bila sudah terdaftar, tombol berubah menjadi lencana "sudah terdaftar" sehingga tidak ada pendaftaran ganda.

`[SCREENSHOT: Gambar 7.10 — Form pendaftaran kegiatan dari detail]`

### 7.3.3 Mengunggah Bukti Pembayaran
Pada **Pendaftaran Saya**, setiap kegiatan tampil pada satu kartu berisi rel langkah (Pendaftaran → Pembayaran → Makalah → Sertifikat) dan **satu panel aksi**: hanya aksi yang paling perlu dikerjakan yang ditonjolkan, sedangkan sisanya menjadi tautan sekunder. Kartu diurutkan berdasarkan kebutuhan tindakan (`_action_first`): pendaftaran ditolak, lalu bukti belum diunggah, lalu menunggu verifikasi. Untuk kegiatan berbayar, unggah bukti transfer (JPG/PNG maks 5 MB); status pembayaran menunggu → diterima/ditolak dan dapat diunggah ulang bila ditolak.

`[SCREENSHOT: Gambar 7.11 — Unggah bukti pembayaran]`

### 7.3.4 Mengunggah Makalah (Konferensi)
Untuk kegiatan jenis **konferensi** yang sudah diterima, unggah makalah PDF (maks 10 MB).

`[SCREENSHOT: Gambar 7.12 — Unggah makalah (konferensi)]`

### 7.3.5 Kartu Peserta (e-ticket)
Setelah diterima, buka kartu peserta (HTML) atau unduh PDF ber-QR untuk ditunjukkan saat check-in.

`[SCREENSHOT: Gambar 7.13 — Kartu peserta / e-ticket]`

### 7.3.6 Sertifikat Saya
Menu **Sertifikat** menampilkan semua sertifikat (8 per halaman). Klik unduh untuk mengambil PDF; sertifikat dapat diverifikasi publik lewat QR.

`[SCREENSHOT: Gambar 7.14 — Sertifikat saya + unduh]`

### 7.3.7 Notifikasi
Lonceng di topbar menampilkan 5 notifikasi terbaru; halaman **Notifikasi** menampilkan daftar lengkap. Notifikasi diklik → menandai dibaca dan membuka halaman terkait.

`[SCREENSHOT: Gambar 7.15 — Notifikasi (lonceng + halaman notifikasi)]`

### 7.3.8 Memberi Ulasan
Pada detail kegiatan yang sudah diikuti (pendaftaran diterima), isi rating 1–5 dan komentar, lalu kirim.

`[SCREENSHOT: Gambar 7.16 — Ulasan kegiatan]`

## 7.4 Panduan untuk Admin

### 7.4.1 Beranda Admin (KPI & Antrean)
Menampilkan KPI jumlah kegiatan, peserta, narasumber, pendaftaran per status; panel **Perlu tindakan segera**; tabel **Status kegiatan**.

`[SCREENSHOT: Gambar 7.17 — Beranda admin: KPI]`

### 7.4.2 Mengelola Kategori
Tambah/ubah/hapus kategori; kategori yang masih dipakai kegiatan tidak dapat dihapus.

`[SCREENSHOT: Gambar 7.18 — Kelola kategori]`

### 7.4.3 Mengelola Narasumber
Tambah/ubah narasumber dengan nama, foto (crop persegi 800px), institusi, jabatan, profil.

`[SCREENSHOT: Gambar 7.19 — Kelola narasumber + form foto]`

### 7.4.4 Mengelola Kegiatan
Tambah/ubah kegiatan: judul, tema, deskripsi, jenis, kategori, tanggal, waktu, lokasi, biaya, kuota, batas bayar, poster. Form dikelompokkan dalam tiga fieldset bernomor — **1 Informasi utama**, **2 Waktu & tempat**, **3 Biaya & peserta** — sehingga admin tahu bagian mana yang belum diisi. Validasi jam & tanggal dilakukan di server, dan bila ada isian yang salah, nilai yang sudah diketik dikembalikan utuh. Setelah tersimpan, admin diarahkan ke halaman detail kegiatan untuk melanjutkan ke narasumber, jadwal, atau pendaftaran.

`[SCREENSHOT: Gambar 7.20 — Kelola kegiatan + form + poster]`

### 7.4.5 Mengelola Narasumber, Panitia & Rundown
Halaman **Kegiatan** menampilkan satu baris per kegiatan dengan empat tombol aksi: *Ubah kegiatan*, *Narasumber & panitia*, *Jadwal*, dan *Pendaftaran* — semuanya bekerja pada kegiatan pada baris tersebut, tanpa perlu memilih kegiatan lagi di halaman berikutnya.

**Narasumber & panitia** (`/admin/events/<id>/people`) memisahkan dua urusan yang sering tertukar:

1. **Narasumber dan moderator** — daftar orang yang mengisi sesi beserta perannya. Tambah lewat form mengambang (pilih orang dan peran), lepas lewat tautan *Lepas* pada baris.
2. **Panitia** — susunan kepanitiaan (nama + jabatan). Tambah, ubah (form mengambang terisi otomatis), dan hapus lewat baris masing-masing.

Di atas kedua daftar ada ringkasan angka (jumlah narasumber, moderator, panitia). Bila daftar cukup panjang, kotak **cari panitia** menyaring baris berdasarkan nama atau jabatan tanpa memuat ulang halaman; jumlah hasil diumumkan lewat `aria-live` ("2 / 5 orang") dan keadaan kosong menjelaskan bahwa tidak ada yang cocok.

`[SCREENSHOT: Gambar 7.21 — Kelola narasumber & panitia + pencarian panitia]`

**Jadwal** (`/admin/events/<id>/schedule`) hanya berisi susunan acara: tambah sesi (blok, judul, jam mulai–selesai, narasumber, moderator) lewat form mengambang, ubah/hapus sesi, serta **impor rundown dari Excel** (unduh template lebih dulu). Semua jam divalidasi agar berada di dalam rentang waktu kegiatan.

`[SCREENSHOT: Gambar 7.22 — Susunan acara (rundown) + impor Excel]`

### 7.4.6 Verifikasi Pendaftaran
Menu **Pendaftaran** dikelompokkan per kegiatan (accordion). Klik **Diterima**/**Ditolak**; peserta menerima notifikasi.

`[SCREENSHOT: Gambar 7.23 — Verifikasi pendaftaran]`

### 7.4.7 Check-in Kehadiran
Menu **Kehadiran** per kegiatan; klik check-in untuk peserta yang diterima. Kegiatan dengan peserta belum check-in tampil lebih dulu.

`[SCREENSHOT: Gambar 7.24 — Check-in kehadiran]`

### 7.4.8 Verifikasi Pembayaran
Menu **Pembayaran** per kegiatan; lihat bukti, lalu terima/tolak.

`[SCREENSHOT: Gambar 7.25 — Verifikasi pembayaran]`

### 7.4.9 Laporan & Ekspor Peserta
Menu laporan per kegiatan menampilkan rekap pendaftar; tombol ekspor menghasilkan `peserta-kegiatan.xlsx`.

`[SCREENSHOT: Gambar 7.26 — Laporan kegiatan & ekspor Excel]`

### 7.4.10 Penerbitan Sertifikat
Sertifikat hanya dapat diterbitkan bila peserta **diterima** dan sudah **check-in**. Admin dapat mengunggah PDF sendiri (staged) atau membiarkan sistem membuat PDF otomatis ber-QR.

`[SCREENSHOT: Gambar 7.27 — Penerbitan sertifikat (unggah PDF / terbitkan)]`

### 7.4.11 Verifikasi Sertifikat Publik
Buka `/verify/<kode>` (dari QR di sertifikat) tanpa login untuk memeriksa keaslian.

`[SCREENSHOT: Gambar 7.28 — Halaman verifikasi sertifikat publik]`

## 7.5 Pertanyaan yang Sering Diajukan (FAQ)

**Tabel 7.2 Pertanyaan yang sering diajukan**

| Pertanyaan | Jawaban |
|---|---|
| Mengapa tombol sertifikat tidak aktif? | Sertifikat hanya terbit untuk peserta yang pendaftarannya diterima dan sudah check-in |
| Bukti pembayaran ditolak, apa yang harus dilakukan? | Unggah ulang bukti yang benar pada halaman Pendaftaran Saya |
| Makalah saya tidak muncul | Pastikan kegiatan berjenis konferensi dan pendaftaran sudah diterima; format PDF maks 10 MB |
| Mengapa ulasan tidak bisa dikirim? | Ulasan hanya untuk peserta dengan pendaftaran diterima pada kegiatan tersebut |
| Lupa password? | Klik Lupa password? di halaman login, ikuti link yang dikirim/ditampilkan |
| Email reset tidak masuk? | Periksa spam; saat pengembangan, link tampil di log server karena SMTP belum dikonfigurasi |
| Bagaimana menambah akun panitia/admin? | Akun admin dibuat lewat `init_db.py` (env `ADMIN_EMAIL`/`ADMIN_PASSWORD`) atau langsung di MongoDB |
| Bagaimana mengganti bahasa? | Klik ID atau EN di kanan atas |

---

# BAB VIII PENUTUP

## 8.1 Kesimpulan

- Aplikasi RiCup (Seminar & Conference Management System) berhasil dibangun dengan **Flask + Jinja2** di sisi server dan **MongoDB Atlas + GridFS** sebagai penyimpanan data & berkas.
- Database dirancang dengan **16 koleksi** dan 4 bucket GridFS yang saling merujuk untuk menyimpan pengguna, kategori, kegiatan, narasumber, rundown, pendaftaran, kehadiran, pembayaran, makalah, sertifikat, materi, notifikasi, dan ulasan.
- Seluruh **12 fitur wajib** dan **12 fitur bonus** pada spesifikasi tugas telah diimplementasikan, ditambah fitur pendukung (kehadiran, materi, impor rundown Excel, verifikasi sertifikat publik).
- Keamanan didukung hashing password (Werkzeug), session bertanda tangan, kontrol peran (`role_required`), token reset password sekali pakai, validasi unggahan (tipe, ukuran, magic bytes, Pillow/pypdf), dan proyeksi data sensitif.
- Pengujian otomatis mencakup **148 test** (unit, integrasi HTTP, browser Playwright, dan MongoDB live opsional).

## 8.2 Saran Pengembangan

- Notifikasi real-time (WebSocket) untuk antrean verifikasi admin.
- Pengiriman email transaksional untuk perubahan status pendaftaran dan pengingat jadwal.
- Kompresi otomatis gambar poster dan bukti bayar; penyimpanan berkas di object storage.
- Ekspor laporan ke PDF dan ringkasan statistik per periode.
- Deployment (gunicorn + reverse proxy) agar dapat diakses dari jaringan kampus.

---

# DAFTAR PUSTAKA

- Flask. (n.d.). *Flask documentation*. https://flask.palletsprojects.com/
- Pallets. (n.d.). *Jinja2 documentation*. https://jinja.palletsprojects.com/
- MongoDB. (n.d.). *MongoDB Atlas documentation*. https://www.mongodb.com/docs/atlas/
- MongoDB. (n.d.). *GridFS*. https://www.mongodb.com/docs/manual/core/gridfs/
- PyMongo. (n.d.). *PyMongo documentation*. https://pymongo.readthedocs.io/
- Flask-Login. (n.d.). *Flask-Login documentation*. https://flask-login.readthedocs.io/
- ReportLab. (n.d.). *ReportLab documentation*. https://docs.reportlab.com/
- qrcode. (n.d.). *python-qrcode*. https://github.com/lincolnloop/python-qrcode
- openpyxl. (n.d.). *openpyxl documentation*. https://openpyxl.readthedocs.io/
- Pillow. (n.d.). *Pillow documentation*. https://pillow.readthedocs.io/
- pypdf. (n.d.). *pypdf documentation*. https://pypdf.readthedocs.io/
- itsdangerous. (n.d.). *itsdangerous documentation*. https://itsdangerous.palletsprojects.com/
- Python. (n.d.). *unittest — Unit testing framework*. https://docs.python.org/3/library/unittest.html
- Playwright. (n.d.). *Playwright Python*. https://playwright.dev/python/
- OWASP Foundation. (n.d.). *Password Storage Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
- OWASP Foundation. (n.d.). *File Upload Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- Fielding, R. T. (2000). *Architectural styles and the design of network-based software architectures* [Disertasi doktoral, University of California, Irvine].
- Elmasri, R., & Navathe, S. B. (2016). *Fundamentals of database systems* (7th ed.). Pearson.
- Myers, G. J., Sandler, C., & Badgett, T. (2011). *The art of software testing* (3rd ed.). John Wiley & Sons.
