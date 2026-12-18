# Perencanaan Modul Tutorial

**Proyek:** RiCup — Seminar & Conference Management System
**Mata Kuliah:** Pemrograman Berbasis Platform (UAS)
**Acuan format:** Modul Tutorial *Campus Service & Facility Management* (referensi di `ref/dokumen ref/`) + spesifikasi tugas `UAS Ganjil - 5.pdf`

Dokumen ini menjelaskan **kerangka modul** (apa yang harus disiapkan, bagaimana tiap bab diisi, di mana screenshot dibutuhkan). Isi teknis/naskah yang masuk ke modul ada di file kedua: `PENJELASAN_TEKNIS_MODUL.md`.

---

## 1. Keluaran (Output) yang Harus Dikumpulkan

Sesuai lembar tugas (bobot 50% / 50%):

| # | Keluaran | Bentuk | Status |
|---|---|---|---|
| a | Folder proyek lengkap (kode sumber, database, file pendukung) | folder repositori | sudah ada di repo ini |
| b | Modul tutorial pembuatan aplikasi | **DOCX** (dan PDF), lengkap dengan Daftar Isi, Daftar Tabel, Daftar Gambar | DOCX dihasilkan dari `BUILD_MODUL` (lihat §7) |

Modul harus mengikuti alur: perancangan database → struktur folder → coding → implementasi tiap fitur → aplikasi dapat dijalankan. Ditambah **Bab VI** (menjalankan & menguji) dan **Bab VII** (panduan penggunaan + screenshot).

---

## 2. Perbedaan Stack dengan Contoh Referensi

| Aspek | Contoh referensi (Campus Facility) | Proyek ini (RiCup) |
|---|---|---|
| Backend | Node.js + Express 5 (REST API) | **Flask 3 (Jinja2, server-rendered)** |
| Frontend | React 19 + Vite (SPA) | **Jinja2 templates + CSS + JS vanilla** |
| Database | PostgreSQL 16 (tabel relasional) | **MongoDB Atlas (dokumen/collection)** |
| Auth | JWT + localStorage | **Flask-Login (session cookie)** |
| Upload | Multer disk + `/uploads` | **GridFS** (berkas) + `static/uploads/` (poster, foto narasumber) |
| PDF/QR | — | **ReportLab + qrcode** (sertifikat, e-ticket) |
| Excel | — | **openpyxl** (ekspor peserta, impor rundown, template) |
| i18n | i18next | **`i18n.py`** (kamus `id`/`en`, `t()` di template) |
| Test | — | **unittest** 148 test (termasuk Playwright) |
| Deployment | Docker Compose | MongoDB Atlas (cloud) + `python app.py` |

> Karena stack berbeda, **struktur bab dipertahankan** (Bab I–VIII), tetapi isinya disesuaikan: "Controller" → "Blueprint/route Flask", "schema.sql" → "struktur dokumen MongoDB + `init_db.py`", "Axios" → "form HTML + fetch/JS", dan seterusnya. Pola yang sama (kamus data per koleksi, tabel endpoint, matriks hak akses, black-box test, pemetaan spesifikasi, troubleshooting, FAQ) tetap dipakai.

---

## 3. Struktur Modul (Bab → Isi → Status Screenshot)

Setiap bab punya file naskahnya sendiri di `PENJELASAN_TEKNIS_MODUL.md` (bagian 1–8). Tanda **[SCREENSHOT]** = perlu tangkapan layar; daftar lengkap ada di §5.

### Front matter
| Bagian | Isi | Screenshot |
|---|---|---|
| Halaman Judul | Judul modul, proyek, mata kuliah, penyusun + NIM, program studi, fakultas, universitas, tahun | – |
| Kata Pengantar | Pengantar singkat: modul ini tutorial lengkap membangun aplikasi; kode diambil langsung dari kode sumber | – |
| Daftar Isi | Daftar bab/subbab — **otomatis** dari `BUILD_MODUL` (ditombol ulang di Word: References → Update Table) | – |
| Daftar Tabel | Tabel 1.1 … 7.x — otomatis | – |
| Daftar Gambar | Gambar 1.1 … 7.x — otomatis | – |

### BAB I PENDAHULUAN
| Subbab | Isi | Tabel/Gambar |
|---|---|---|
| 1.1 Latar Belakang | Kebutuhan FST akan platform seminar/konferensi terintegrasi | – |
| 1.2 Tujuan | 4–5 butir dari lembar tugas | – |
| 1.3 Ruang Lingkup Fitur | Tabel fitur wajib (a–l) + bonus (a–m), kolom "Jenis: Wajib/Bonus" | Tabel 1.1 |
| 1.4 Teknologi yang Digunakan | Tabel bagian/teknologi/fungsi: Flask, Jinja2, MongoDB, GridFS, Flask-Login, ReportLab, qrcode, openpyxl, Pillow, pypdf, i18n.py, CSS/JS | Tabel 1.2 |
| 1.5 Arsitektur Aplikasi | Klien (browser) ↔ Flask (blueprint per domain) ↔ MongoDB + GridFS + `static/uploads` | **Gambar 1.1** (diagram arsitektur) |
| 1.6 Hak Akses Pengguna | Matriks fitur × peran (Tamu, Peserta, Admin) | Tabel 1.3 |

### BAB II PERSIAPAN LINGKUNGAN KERJA
| Subbab | Isi | Tabel/Gambar |
|---|---|---|
| 2.1 Perangkat Lunak yang Dibutuhkan | Python 3.11+, VS Code, Git, MongoDB Atlas (cloud), browser, Playwright (opsional) | Tabel 2.1 |
| 2.2 Struktur Folder Proyek | Pohon folder (lihat `PENJELASAN_TEKNIS_MODUL.md` §2.2) | – |
| 2.3 Menyiapkan MongoDB Atlas | Buat cluster, user database, allowlist IP, connection string `mongodb+srv://…` | **Gambar 2.1** (dashboard Atlas) |
| 2.4 Virtual Environment & `.env` | `py -m venv .venv`, install `requirements.txt`, salin `.env.example` → `.env`, isi `MONGO_URI`, `MONGO_DB`, `SECRET_KEY` | – |

### BAB III PERANCANGAN DATABASE
| Subbab | Isi | Tabel/Gambar |
|---|---|---|
| 3.1 Analisis Kebutuhan Data | Daftar koleksi: users, categories, events, speakers, event_speakers, committees, sessions, registrations, attendance, payments, certificates, materials, notifications, reviews, papers, pending_certificates + GridFS | – |
| 3.2 Skema/Dokumen Data (ERD) | Relasi antar koleksi (1:N, referensi `_id`) + bucket GridFS | **Gambar 3.1** (ERD/diagram relasi) |
| 3.3 Kamus Data | Tabel per koleksi: field, tipe, keterangan, aturan (dari komentar `init_db.py`) | Tabel 3.1–3.x |
| 3.4 Inisialisasi Database (`init_db.py`) | Koleksi, index unik, 5 kategori awal, akun admin dari env; aman dijalankan ulang | – |
| 3.5 Data Demo (`seed_demo.py`) | 1 kegiatan `[DEMO]`, 3 peserta, pendaftaran menunggu, 2 bukti bayar; `--clean` | – |
| 3.6 Alur Status Pendaftaran | `menunggu` → `diterima`/`ditolak`; pembayaran menunggu/diterima/ditolak; kehadiran; sertifikat | **Gambar 3.2** (diagram alur status) |

### BAB IV MEMBANGUN BACKEND (FLASK)
| Subbab | Isi | Tabel/Gambar |
|---|---|---|
| 4.1 Inisialisasi Proyek & `requirements.txt` | Dependensi & alasannya | Tabel 4.1 |
| 4.2 Konfigurasi Environment (`.env`) | `MONGO_URI`, `MONGO_DB`, `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `MAIL_*` (opsional) | – |
| 4.3 Koneksi Database (`db.py`) | MongoClient, `col(name)`, error bila `MONGO_URI` kosong | – |
| 4.4 App Factory & Konteks Global (`app.py`) | `create_app()`, `context_processor` (i18n, notifikasi), filter `|waktu`, error handler terjemahan, `ASSET_VERSION` | – |
| 4.5 Middleware Autentikasi & Hak Akses (`middleware.py`) | `login_required`, `role_required('admin')`, `admin()` helper | – |
| 4.6 Model Bantuan (`models/user.py`, `models/attendance.py`) | Kelas `User(UserMixin)`, `mark_attendance()` idempoten | – |
| 4.7 Blueprint `auth.py` | register, login, logout, forgot/reset password (token itsdangerous, 30 menit, single-use), ganti bahasa `/lang/<code>` | – |
| 4.8 Blueprint `master.py` | Kategori, kegiatan (validasi form, poster), narasumber (crop foto 800px, data URL), jadwal/rundown + impor xlsx, panitia | – |
| 4.9 Blueprint `participants.py` | Daftar, verifikasi pendaftaran, data peserta (cari/urut/pagination), riwayat, pendaftaran saya | – |
| 4.10 Blueprint `payments.py` | Upload bukti (GridFS `payment_files`), validasi gambar, verifikasi admin | – |
| 4.11 Blueprint `documents.py` | Makalah PDF, sertifikat (unggah/admin atau generate otomatis), QR verifikasi, e-ticket HTML/PDF, halaman `/verify/<kode>` publik | – |
| 4.12 Blueprint `notifications.py` | `add_notification`, target url per jenis, lokalisasi teks notifikasi, reminder H-1, read-all, buka notifikasi | – |
| 4.13 Blueprint `reviews.py` | Ulasan peserta (rating 1–5, komentar ≤1000, hanya pendaftaran diterima) | – |
| 4.14 Blueprint `reports.py` | `admin_overview()`, laporan per kegiatan, ekspor peserta `.xlsx` | – |
| 4.15 Blueprint `materials.py` | Materi PDF (GridFS `material_files`), akses hanya peserta diterima | – |
| 4.16 Blueprint `attendance.py` | Daftar check-in per kegiatan, check-in idempoten | – |
| 4.17 Routing & Daftar Endpoint | Tabel method/URL/akses untuk semua route | Tabel 4.2 |
| 4.18 i18n (`i18n.py`) | `TEXTS['id'/'en']` 387 kunci, `translate()`, `display_label()`, `get_lang(session)` | – |
| 4.19 Keamanan | Hashing password, CSRF-free (session), token reset, validasi upload, query parameter MongoDB | – |
| 4.20 Menguji Backend | unittest + FakeDB, `tests/support.py` | – |

### BAB V MEMBANGUN FRONTEND (JINJA2 + CSS + JS)
| Subbab | Isi | Tabel/Gambar |
|---|---|---|
| 5.1 Templating & Base Layout | `base.html`: sidebar per role, topbar, language switch, lonceng notifikasi, flash, skip-link | – |
| 5.2 Identitas Visual & Token CSS | Palet primary `#2563eb`, navy `#1e3a8a`/`#262b4f`, aksen `#facc15`, Lato self-hosted, radius, bayangan (dari `DESIGN.md`) | Tabel 5.1 (token warna) |
| 5.3 Struktur Folder Frontend | `templates/` per domain, `static/css`, `static/js`, `static/uploads`, `static/images`, `fonts` | Tabel 5.2 |
| 5.4 Halaman Publik & Peserta | Beranda (hero, statistik nyata, etalase kegiatan), daftar & filter kegiatan, detail, riwayat, sertifikat | **Gambar 5.1–5.5** |
| 5.5 Halaman Admin | Beranda admin (KPI, perlu tindakan, status kegiatan), kategori, narasumber, kegiatan + form, narasumber & panitia, jadwal/rundown, pendaftaran, kehadiran, pembayaran, laporan | **Gambar 5.6–5.13** |
| 5.6 Multi Bahasa (Language Switcher) | Tombol ID/EN `/lang/<code>`, `session['lang']`, `t()` di template | – |
| 5.7 Pagination | Partial `_pagination.html` & `_pagination_event.html` | – |
| 5.8 Interaksi JavaScript (`static/js/app.js`) | Sidebar drawer + overlay, accordion admin, filter tab, popover notifikasi, salin tautan, reveal-on-scroll, crop foto narasumber, panel info auth | – |
| 5.9 Aksesibilitas & Responsif | skip-link, aria-current/label, fokus keyboard, target 44px, breakpoint 760px, `prefers-reduced-motion` | – |
| 5.10 Pratinjau PDF & QR | Sertifikat, e-ticket, halaman verifikasi publik | **Gambar 5.14** (sertifikat + QR / halaman verify) |

### BAB VI MENJALANKAN DAN MENGUJI APLIKASI
| Subbab | Isi | Tabel/Gambar |
|---|---|---|
| 6.1 Menjalankan Aplikasi dari Awal | 8 langkah (venv → install → .env → init_db → seed → app.py → buka 127.0.0.1:5000) | – |
| 6.2 Skenario Pengujian | Tabel black box (register, login, daftar, upload bukti, verifikasi, check-in, sertifikat, verifikasi QR, i18n, ekspor) | Tabel 6.1 |
| 6.3 Pengujian Otomatis | 148 test di 12 berkas, `unittest`, Playwright skip, tes MongoDB live `RICUP_LIVE_DB=1` | Tabel 6.2 |
| 6.4 Kesesuaian dengan Spesifikasi Tugas | Pemetaan feature wajib/bonus → file/route | Tabel 6.3 |
| 6.5 Mengatasi Masalah (Troubleshooting) | tabel masalah/penyebab/solusi | Tabel 6.4 |

### BAB VII PANDUAN PENGGUNAAN APLIKASI
| Subbab | Isi | Screenshot |
|---|---|---|
| 7.1 Pengenalan Aplikasi | Peran: Tamu, Peserta, Admin; arti status; alur peserta | **Gambar 7.1** (alur status) |
| 7.2 Memulai Menggunakan Aplikasi | Register, login, lupa password, kenalan tampilan, ganti bahasa, tampilan HP | **Gambar 7.2–7.8** |
| 7.3 Panduan untuk Peserta | Beranda/journey, cari & daftar kegiatan, upload bukti, makalah, kartu peserta, sertifikat, notifikasi, ulasan | **Gambar 7.9–7.16** |
| 7.4 Panduan untuk Admin | Beranda KPI, kelola kategori/narasumber/kegiatan/rundown, verifikasi pendaftaran, check-in, verifikasi pembayaran, laporan & ekspor, penerbitan sertifikat | **Gambar 7.17–7.28** |
| 7.5 Pertanyaan yang Sering Diajukan (FAQ) | tabel Q&A | Tabel 7.1 |

### BAB VIII PENUTUP + DAFTAR PUSTAKA
Kesimpulan, saran pengembangan, daftar pustaka (Flask, Jinja2, MongoDB, PyMongo, GridFS, Flask-Login, ReportLab, qrcode, openpyxl, Pillow, pypdf, itsdangerous, unittest, Playwright).

---

## 4. Hal yang Harus Disiapkan untuk Modul

### 4.1 Sebelum menulis/mengisi modul
- [x] Repositori aplikasi lengkap & dapat dijalankan (Flask + MongoDB Atlas). — ada di repo ini
- [x] `requirements.txt`, `.env.example`, `README.md`, `PRODUCT.md`, `DESIGN.md` sudah ada
- [x] Data seed (`init_db.py`, `seed_demo.py`)
- [x] Test otomatis (`tests/`, 148 test)
- [ ] **Akun MongoDB Atlas** yang aktif + connection string (untuk bab II/VI dan screenshot)
- [ ] **Admin password** saat `init_db.py` (disarankan lewat env `ADMIN_PASSWORD`)
- [ ] Database sudah diisi data demo / realistis untuk screenshot (7 kegiatan, 24 peserta, poster, narasumber, pendaftaran campuran, bukti bayar, sertifikat)

### 4.2 Aset gambar yang harus disediakan (manual)
- [ ] Logo FST UIN Jakarta — sudah ada di `static/images/` (dipakai di header/sidebar)
- [ ] Poster kegiatan contoh — sebagian sudah di `static/uploads/events/`
- [ ] Foto narasumber — sudah 1 di `static/uploads/speakers/`
- [ ] **Screenshot layar** sesuai daftar §5 (diambil manual dari aplikasi yang berjalan)
- [ ] Diagram (bisa dibuat di draw.io/Word): arsitektur (Gambar 1.1), ERD (Gambar 3.1), alur status (Gambar 3.2)

### 4.3 Data akun untuk panduan penggunaan
| Peran | Email | Password |
|---|---|---|
| Admin | `ADMIN_EMAIL` (`admin@kampus.ac.id` default) | `ADMIN_PASSWORD` (diisi saat `init_db.py`) |
| Peserta demo | `ayu.demo@kampus.ac.id` | `Demo12345!` |
| Peserta demo | `bagas.demo@kampus.ac.id` | `Demo12345!` |
| Peserta demo | `citra.demo@kampus.ac.id` | `Demo12345!` |

### 4.4 Alat & lingkungan untuk membangun DOCX
- `python-docx` (sudah di v1.2.0 di `.venv`) — generator DOCX
- Word/LibreOffice — untuk membuka & **memperbarui field Daftar Isi/Tabel/Gambar** (F9 → Update entire table)
- Opsional: konversi DOCX → PDF dari Word (Side → Save as PDF)

### 4.5 Konvensi penamaan gambar/tabel
- Format: `Gambar <bab>.<n>` dan `Tabel <bab>.<n>`, caption di bawah gambar / di atas tabel.
- Setiap **[SCREENSHOT]** di naskah akan menjadi gambar bernomor otomatis saat DOCX dibangun.

---

## 5. Daftar Kebutuhan Screenshot (Checklist)

> Ambil dengan lebar ±1440px (desktop) untuk halaman admin, dan 390px untuk tampilan HP. Simpan dengan nama sesuai caption agar mudah dipasang.

### Front matter / Bab I
| Kode | Caption gambar | Halaman/aksi | Cara |
|---|---|---|---|
| Gambar 1.1 | Arsitektur aplikasi RiCup | diagram | buat manual (draw.io) |

### Bab II
| Kode | Caption | Halaman |
|---|---|---|
| Gambar 2.1 | Dashboard MongoDB Atlas (cluster & connection string) | cloud.mongodb.com |

### Bab III
| Kode | Caption | Cara |
|---|---|---|
| Gambar 3.1 | Entity Relationship Diagram database `seminar_conference` | diagram manual |
| Gambar 3.2 | Alur perubahan status pendaftaran | diagram manual |

### Bab V (halaman aplikasi)
| Kode | Caption | Halaman & kondisi |
|---|---|---|
| Gambar 5.1 | Beranda publik (hero + statistik kegiatan) | `/` saat belum login |
| Gambar 5.2 | Daftar kegiatan dengan pencarian & filter | `/events` + filter judul/kategori/tanggal/narasumber |
| Gambar 5.3 | Detail kegiatan + rundown + ulasan | `/events/<id>` |
| Gambar 5.4 | Pendaftaran saya (progres langkah) | `/my-registrations` sebagai peserta |
| Gambar 5.5 | Riwayat & sertifikat | `/my-history`, `/sertifikat` |
| Gambar 5.6 | Beranda admin (KPI + perlu tindakan + status kegiatan) | `/` sebagai admin |
| Gambar 5.7 | Form tambah/ubah kegiatan | `/admin/events/new` |
| Gambar 5.8 | Susunan acara (rundown) + impor Excel | `/admin/events/<id>/schedule` |
| Gambar 5.9 | Kelola narasumber & panitia + pencarian panitia | `/admin/events/<id>/people` |
| Gambar 5.10 | Verifikasi pendaftaran (accordion per kegiatan) | `/admin/registrations` |
| Gambar 5.11 | Verifikasi pembayaran + lihat bukti | `/admin/payments` |
| Gambar 5.12 | Kehadiran / check-in | `/admin/attendance` |
| Gambar 5.13 | Laporan kegiatan + ekspor peserta | `/admin/events/<id>/report` |
| Gambar 5.14 | Sertifikat PDF + QR verifikasi + halaman `/verify/<kode>` | unduh sertifikat, lalu buka verify |

### Bab VII (panduan pengguna)
| Kode | Caption | Halaman & kondisi |
|---|---|---|
| Gambar 7.1 | Alur status pendaftaran | diagram/replika Gambar 3.2 |
| Gambar 7.2 | Halaman daftar akun | `/register` |
| Gambar 7.3 | Halaman login | `/login` |
| Gambar 7.4 | Halaman lupa password | `/forgot-password` |
| Gambar 7.5 | Halaman reset password (link valid) | `/reset-password/<token>` |
| Gambar 7.6 | Ganti bahasa ID/EN (tampilan Bahasa Inggris) | klik EN |
| Gambar 7.7 | Tampilan HP: beranda peserta | 390×844 |
| Gambar 7.8 | Tampilan HP: menu drawer terbuka | 390×844 |
| Gambar 7.9 | Beranda peserta (progres kegiatan saya) | `/` peserta |
| Gambar 7.10 | Form pendaftaran kegiatan dari detail | `/events/<id>` tombol daftar |
| Gambar 7.11 | Unggah bukti pembayaran | `/my-registrations` |
| Gambar 7.12 | Unggah makalah (konferensi) | `/my-registrations` |
| Gambar 7.13 | Kartu peserta / e-ticket | `/registrations/<id>/ticket` |
| Gambar 7.14 | Sertifikat saya + unduh | `/sertifikat` |
| Gambar 7.15 | Notifikasi (lonceng + halaman notifikasi) | `/notifications` |
| Gambar 7.16 | Ulasan kegiatan | detail kegiatan bagian ulasan |
| Gambar 7.17 | Beranda admin: KPI | `/` admin |
| Gambar 7.18 | Kelola kategori | `/admin/categories` |
| Gambar 7.19 | Kelola narasumber + form foto | `/admin/speakers`, `/admin/speakers/new` |
| Gambar 7.20 | Kelola kegiatan + form + poster | `/admin/events/new` |
| Gambar 7.21 | Kelola narasumber & panitia + pencarian panitia | `/admin/events/<id>/people` |
| Gambar 7.22 | Susunan acara (rundown) + impor Excel | `/admin/events/<id>/schedule` |
| Gambar 7.23 | Verifikasi pendaftaran | `/admin/registrations` |
| Gambar 7.24 | Check-in kehadiran | `/admin/attendance` |
| Gambar 7.25 | Verifikasi pembayaran | `/admin/payments` |
| Gambar 7.26 | Laporan kegiatan & ekspor Excel | `/admin/events/<id>/report` |
| Gambar 7.27 | Penerbitan sertifikat (unggah PDF / terbitkan) | `/admin/registrations` panel sertifikat |
| Gambar 7.28 | Halaman verifikasi sertifikat publik | `/verify/<kode>` |

---

## 6. Pemetaan Spesifikasi Tugas → Implementasi (untuk Tabel 6.3)

| Spesifikasi (lembar tugas) | Implementasi di proyek |
|---|---|
| 4.a Login & Register + hak akses | `routes/auth.py`, `models/user.py`, `middleware.py`, `templates/auth/` |
| 4.b CRUD kegiatan (seminar/workshop/webinar/konferensi) | `routes/master.py` (`event_add/edit/delete`, `events`, `event_detail`), `templates/master/event_form.html` |
| 4.c Data narasumber (nama, foto, institusi, jabatan, profil) | `routes/master.py` (`speaker_*`, `_save_speaker_photo`), `templates/master/speaker_form.html` |
| 4.d Data peserta (nama, NIM/NIP, email, telepon, institusi) | `routes/participants.py` (`participants`, `participant_add/edit/delete`), `templates/participants/list.html` |
| 4.e Pendaftaran online | `participants.register_event`, `templates/master/event_detail.html` |
| 4.f Upload makalah PDF (konferensi) | `documents.upload_paper`, `papers` collection, GridFS `document_files` |
| 4.g Kategori kegiatan | `master.categories/category_add/edit/delete`, `init_db.CATEGORIES` |
| 4.h Jadwal & rundown (waktu, sesi, narasumber, moderator) | `master.schedule/session_edit/session_delete`, `rundown_import`, `rundown_template`, `templates/master/schedule.html` |
| 4.i Status pendaftaran (menunggu verifikasi/diterima/ditolak) | `participants.set_status`, `registrations.status`, `notify_registration_status` |
| 4.j Sertifikat digital | `documents.issue_certificate/upload_certificate/download_certificate`, `pdf_bytes`, `pdf_bytes` + QR |
| 4.k Hak akses (Admin/Panitia & Peserta) | `middleware.role_required('admin')`, `templates/base.html` sidebar per role |
| 4.l Language switcher (ID/EN) | `i18n.py`, `auth.set_lang`, `templates/base.html` nav `.lang` |
| Bonus a: Dashboard statistik | `reports.admin_overview`, `home.index` (KPI admin), `templates/home.html` |
| Bonus b: Pencarian kegiatan (judul, kategori, tanggal, narasumber) | `master.events` (filter `judul/kategori/dari/sampai/narasumber`) |
| Bonus c: Upload bukti pembayaran | `payments.upload`, GridFS `payment_files`, `templates/participants/mine.html` |
| Bonus d: Verifikasi pembayaran oleh admin | `payments.payment_list`, `payments.verify` |
| Bonus e: QR Code pada sertifikat | `documents.pdf_bytes` (`qrcode`), `/verify/<code>` |
| Bonus f: Cetak kartu peserta / e-ticket | `documents.ticket`, `documents.ticket_pdf` |
| Bonus g: Notifikasi pendaftaran & pengingat jadwal | `routes/notifications.py` (`add_notification`, `remind_tomorrow`), lonceng di `base.html` |
| Bonus h: Rating & komentar | `routes/reviews.py`, `reviews` collection |
| Bonus i: Pagination daftar kegiatan & peserta | `_pagination.html`, `_pagination_event.html`, `master.events`, `participants.participants` |
| Bonus j: Download sertifikat PDF | `documents.download_certificate` |
| Bonus k: Laporan jumlah peserta per kegiatan | `reports.report` (`/admin/events/<id>/report`) |
| Bonus l: Riwayat kegiatan yang diikuti | `participants.history`, `/my-history` |
| Bonus m: Ekspor peserta ke Excel | `reports.export` (`.xlsx`) |

---

## 7. Cara Membangun DOCX

Modul DOCX dibangun dari `PENJELASAN_TEKNIS_MODUL.md` + skrip generator (folder `modul/`):

```powershell
.\.venv\Scripts\python.exe modul\build_docx.py
# hasil: modul/Modul_Projek_Draf.docx
```

- Daftar Isi, Daftar Tabel, Daftar Gambar dibuat sebagai field Word (Table of Contents) → buka di Word lalu **References → Update Table** (F9) agar nomor halaman terisi.
- Setiap `[SCREENSHOT]` dicetak sebagai kotak placeholder bergaris (mis. *"Gambar 7.2 — Halaman daftar akun — [SCREENSHOT]"*) sehingga mudah diganti dengan gambar nyata.
- Blok kode dicetak monospace dengan nama file di atasnya (pola sama dengan modul referensi).

---

## 8. Matriks Kelengkapan Fitur (Wajib vs Bonus)

| Fitur (lembar tugas) | Jenis | Ada di kode | Bukti |
|---|---|---|---|
| Login/Register + role | Wajib | ✅ | `routes/auth.py`, `middleware.py` |
| CRUD kegiatan | Wajib | ✅ | `routes/master.py` |
| Narasumber + foto | Wajib | ✅ | `routes/master.py` |
| Data peserta | Wajib | ✅ | `routes/participants.py` |
| Pendaftaran online | Wajib | ✅ | `participants.register_event` |
| Upload makalah PDF | Wajib | ✅ | `documents.upload_paper` |
| Kategori kegiatan | Wajib | ✅ | `master.categories` |
| Jadwal & rundown | Wajib | ✅ | `master.schedule` + impor xlsx |
| Status pendaftaran | Wajib | ✅ | `registrations.status` |
| Sertifikat digital | Wajib | ✅ | `documents.issue_certificate` |
| Hak akses Admin/Peserta | Wajib | ✅ | `role_required` |
| Language switcher | Wajib | ✅ | `i18n.py` + `/lang/<code>` |
| Dashboard statistik | Bonus | ✅ | `admin_overview` |
| Pencarian kegiatan | Bonus | ✅ | `master.events` |
| Upload bukti pembayaran | Bonus | ✅ | `payments.upload` |
| Verifikasi pembayaran | Bonus | ✅ | `payments.verify` |
| QR Code sertifikat | Bonus | ✅ | `pdf_bytes` + `/verify` |
| Kartu peserta/e-ticket | Bonus | ✅ | `documents.ticket(_pdf)` |
| Notifikasi & pengingat | Bonus | ✅ | `routes/notifications.py` |
| Rating & komentar | Bonus | ✅ | `routes/reviews.py` |
| Pagination | Bonus | ✅ | `_pagination*.html` |
| Download sertifikat PDF | Bonus | ✅ | `download_certificate` |
| Laporan peserta per kegiatan | Bonus | ✅ | `reports.report` |
| Riwayat kegiatan | Bonus | ✅ | `participants.history` |
| Ekspor peserta Excel | Bonus | ✅ | `reports.export` |
| **Tambahan di luar tugas** | – | ✅ | Kehadiran/check-in, materi PDF, impor rundown Excel, unggah sertifikat PDF, antrean "Perlu tindakan", progres langkah peserta, verifikasi sertifikat publik |

---

## 9. Checklist Kesiapan Rilis Modul

- [ ] Isi `.env` + `MONGO_URI` aktif, jalankan `init_db.py` & `seed_demo.py`
- [ ] Ambil semua screenshot di §5, simpan di `modul/screenshots/` dengan nama sesuai kode gambar
- [ ] Buat diagram Gambar 1.1, 3.1, 3.2
- [ ] Isi halaman judul (nama penyusun + NIM, prodi, fakultas, universitas, tahun)
- [ ] Jalankan `modul/build_docx.py`
- [ ] Buka di Word → Update Table (Daftar Isi, Daftar Tabel, Daftar Gambar)
- [ ] Ganti placeholder `[SCREENSHOT]` dengan gambar nyata
- [ ] Ekspor ke PDF (`File → Save As → PDF`)
- [ ] Periksa nomor tabel/gambar konsisten & tidak ada tulisan "TODO"
