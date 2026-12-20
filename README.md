# RiCup — Seminar & Conference Management

Aplikasi web untuk mengelola kegiatan seminar, workshop, webinar, dan konferensi: mulai dari
pendaftaran peserta, verifikasi pembayaran, kehadiran, materi, makalah, sampai penerbitan
sertifikat PDF yang bisa diverifikasi publik lewat QR code.

Dibuat dengan Flask + MongoDB (Atlas), antarmuka dua bahasa (Indonesia/English).

---

## Daftar isi

- [Menjalankan aplikasi](#menjalankan-aplikasi)
- [Data demo](#data-demo)
- [Menjalankan pengujian](#menjalankan-pengujian)
- [Peran pengguna](#peran-pengguna)
- [Fitur](#fitur)
- [Peta halaman](#peta-halaman)
- [Struktur proyek](#struktur-proyek)
- [Konvensi pengembangan](#konvensi-pengembangan)
- [Pemecahan masalah](#pemecahan-masalah)

---

## Menjalankan aplikasi

### 1. Siapkan aplikasi (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Isi `MONGO_URI` dan `MONGO_DB` di `.env` dengan konfigurasi MongoDB yang berlaku.
File `.env` hanya untuk lokal; **jangan di-commit**.

### 2. Jika aktivasi venv diblokir

Izinkan skrip hanya untuk sesi PowerShell ini, lalu coba aktivasi lagi:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\.venv\Scripts\Activate.ps1
```

Atau jalankan Python dari venv tanpa aktivasi:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### 3. Siapkan database dan admin

Masukkan password saat diminta (input tidak ditampilkan), jalankan inisialisasi, lalu
hapus variabel dari sesi:

```powershell
$adminPassword = Read-Host "Password admin" -AsSecureString
$env:ADMIN_PASSWORD = [System.Net.NetworkCredential]::new("", $adminPassword).Password
.\.venv\Scripts\python.exe init_db.py
Remove-Item Env:ADMIN_PASSWORD
```

`init_db.py` **aman dijalankan ulang**: tidak menghapus data. Koleksi, index, kategori, dan
akun admin hanya dibuat jika belum ada.

### 4. Jalankan web

```powershell
.\.venv\Scripts\python.exe app.py
```

Buka `http://127.0.0.1:5000`. Jika port 5000 sedang digunakan, jalankan di port 5001:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --port 5001
```

---

## Data demo

`scripts/seed_demo.py` mengisi data contoh agar panel admin dan halaman peserta tidak kosong.
Semua data ditandai `_demo: True` sehingga bisa dibersihkan tanpa menyentuh data asli.

```powershell
# buat data demo
.\.venv\Scripts\python.exe scripts\seed_demo.py

# hapus semua data demo
.\.venv\Scripts\python.exe scripts\seed_demo.py --clean
```

Yang dibuat: kegiatan `[DEMO] ...`, peserta demo (password `Demo12345!`), pendaftaran,
pembayaran dengan bukti transfer, dan sertifikat.

### Data dummy banyak kegiatan ke database sungguhan

`scripts/seed_prod_dummy.py` mengisi database yang sedang dipakai `.env` (termasuk Atlas)
dengan 25 kegiatan: 4 kegiatan berjalan hari ini, 15 agenda mendatang sampai ±2,5 bulan,
dan 6 riwayat yang sudah lewat — lengkap dengan narasumber, rundown, panitia, materi PDF,
pendaftaran, bukti bayar, kehadiran, sertifikat, makalah, ulasan, dan notifikasi.

```powershell
# isi database
.\.venv\Scripts\python.exe scripts\seed_prod_dummy.py

# bersihkan lagi (hanya dokumen bertanda _demo)
.\.venv\Scripts\python.exe scripts\seed_prod_dummy.py --hapus
```

Skrip aman diulang: kegiatan dan pendaftaran yang sudah ada tidak diduplikasi.
Semua peserta demo memakai password `Demo12345!`.

> Data demo hanya untuk pengembangan dan demonstrasi. Jangan gunakan pada data sesungguhnya.

---

## Menjalankan pengujian

```powershell
# 1) Unit + integrasi + browser (tanpa MongoDB, tanpa jaringan)
.\.venv\Scripts\python.exe -m unittest discover -s tests -q

# 2) Hanya tes browser (Playwright/Chromium)
.\.venv\Scripts\python.exe -m unittest tests.test_e2e_browser -v

# 3) Tambahan: terhadap MongoDB Atlas sungguhan (database sementara, dihapus otomatis)
$env:RICUP_LIVE_DB = "1"
.\.venv\Scripts\python.exe -m unittest tests.test_mongodb_live -v
```

Saat ini **136 test** di 11 berkas:

| Berkas | Test | Cakupan |
| --- | --- | --- |
| `test_unit_core.py` | 31 | i18n, format tanggal, konvensi waktu, id, kontrak basis data tiruan |
| `test_integration_admin.py` | 38 | halaman admin/peserta lewat HTTP, verifikasi, check-in, pendaftaran, hak akses, pagination, smoke |
| `test_e2e_browser.py` | 27 | filter tab, akordeon, form kegiatan, alur daftar & ulasan, notifikasi, keyboard, layout 390px, sidebar, tombol salin, animasi gulir, kebersihan konsol & struktur a11y |
| `test_mongodb_live.py` | 12 | baca/tulis MongoDB & GridFS sungguhan, index unik, ekspor laporan |
| `test_i18n.py` | 8 | keseimbangan kunci ID/EN & kunci di template |
| `test_reports.py` | 9 | laporan, ekspor, hapus kegiatan |
| `test_certificate_routes.py` | 6 | penerbitan & unduh sertifikat |
| `test_attendance.py` | 4 | model kehadiran |
| `test_documents.py` | 4 | validasi PDF, kartu peserta, makalah |
| `test_event_posters.py` | 3 | unggah poster kegiatan |
| `test_attendance_routes.py` | 1 | route check-in |

Perkakas uji ada di `tests/support.py`:

- `FakeDB` / `Collection` / `Cursor` — MongoDB tiruan (projection, `$in/$regex/$or/$ne/$gte/$lte`,
  `sort/skip/limit`, `$set/$inc/$unset`, upsert, `distinct`, `delete_*`), dipasang ke seluruh
  modul lewat `Harness`.
- `demo_data()` — fixture satu kegiatan berantrean, satu selesai, satu tanpa bukti.
- Tes browser menjalankan aplikasi Flask di port acak dalam proses tes (tetap memakai `FakeDB`),
  jadi tidak menyentuh database kerja.
- Tes MongoDB sungguhan memakai `<MONGO_DB>_livetest` dan menghapusnya di akhir; tidak pernah
  menulis ke database kerja.

> Tes browser otomatis **di-skip** bila Playwright belum terpasang
> (`pip install -r requirements-dev.txt` lalu `python -m playwright install chromium`).
> Tes MongoDB sungguhan juga **di-skip** kecuali `RICUP_LIVE_DB=1`.

> Jika sebuah test gagal, tentukan dulu apakah itu bug nyata atau test double yang usang.
> **Jangan melonggarkan validasi aplikasi hanya agar test lama lulus** — perbaiki test-nya.

`pytest` tidak dipakai; gunakan `unittest` bawaan.

---

## Konvensi waktu

**Simpan UTC, tampilkan waktu lokal.** Semua penulisan stempel waktu memakai
`timeutil.now()` (UTC aware); template memakai filter `|waktu` yang mengubahnya
ke zona waktu server sebelum diformat.

- `timeutil.py` — `now()`, `today()`, `as_utc()`, `to_local()`.
- `scripts/migrate_time_utc.py` — migrasi satu kali untuk data lama yang terlanjur
  disimpan sebagai waktu lokal. Aman diulang (penanda di koleksi `meta`),
  membuat backup JSON di `backups/`, dan tidak menyentuh `attendance.checked_in_at`
  yang sejak awal sudah UTC.

```powershell
.\.venv\Scripts\python.exe scripts\migrate_time_utc.py            # ringkasan saja
.\.venv\Scripts\python.exe scripts\migrate_time_utc.py --apply    # tulis + backup
```

---

## Peran pengguna

| Peran | Akses |
| --- | --- |
| **Tamu** | Beranda, daftar kegiatan, detail kegiatan, verifikasi sertifikat publik |
| **Peserta** | Semua di atas + pendaftaran, pembayaran, makalah, kehadiran, riwayat, sertifikat |
| **Admin** | Seluruh data master, verifikasi, kehadiran, laporan, ekspor, penerbitan sertifikat |

---

## Fitur

### Untuk peserta

- **Pendaftaran kegiatan** — daftar sekali per kegiatan; status `menunggu` → `diterima`/`ditolak`.
- **Unggah bukti pembayaran** — JPG/PNG/PDF, diverifikasi admin; bisa unggah ulang bila ditolak.
- **Unggah makalah** (khusus konferensi) — PDF, tersimpan di GridFS.
- **Kartu peserta** — halaman dan PDF, bisa ditunjukkan saat check-in.
- **Progres kegiatan** — ringkasan langkah per kegiatan (daftar → verifikasi → bayar → makalah
  → sertifikat) dengan penanda langkah berikutnya.
- **Riwayat kegiatan** dan **sertifikat saya** — unduh PDF dan verifikasi lewat kode unik.
- **Notifikasi** — pemberitahuan perubahan status pendaftaran, pembayaran, dan pembatalan kegiatan.

### Untuk admin

- **Dashboard** — KPI, panel "Perlu tindakan segera", dan ringkasan status.
- **Data master** — kategori, narasumber, pengguna; kegiatan beserta poster, susunan acara
  (rundown), narasumber, dan kepanitiaan.
- **Pendaftaran** — verifikasi status pendaftar, unggah/terbitkan sertifikat.
- **Kehadiran** — check-in peserta per kegiatan.
- **Pembayaran** — verifikasi bukti transfer, lihat foto bukti.
- **Materi** — unggah bahan kegiatan untuk peserta yang diterima.
- **Laporan** — rekap per kegiatan, ekspor peserta ke Excel (`.xlsx`), impor rundown dari Excel.
- **Penerbitan sertifikat** — dua jalur: unggah PDF sendiri, atau biarkan sistem membuatkannya
  otomatis lengkap dengan QR verifikasi.

### Lintas fitur

- **Dua bahasa** (ID/EN) — tombol ganti bahasa di sidebar; semua teks lewat `i18n.py`.
- **Verifikasi sertifikat publik** — `/verify/<kode>` tanpa login, aman dibagikan.
- **Notifikasi yang bisa diklik** — langsung menuju halaman terkait.

---

## Peta halaman

### Publik dan peserta

| URL | Keterangan |
| --- | --- |
| `/` | Beranda (tamu) atau dashboard peserta |
| `/events` | Daftar kegiatan + filter judul/kategori/tanggal/narasumber |
| `/events/<id>` | Detail kegiatan, pendaftaran |
| `/my-registrations` | Pendaftaran aktif: pembayaran, makalah, kartu peserta |
| `/my-history` | Riwayat kegiatan yang sudah selesai |
| `/sertifikat` | Semua sertifikat, 8 per halaman |
| `/notifications` | Daftar notifikasi |
| `/verify/<kode>` | Verifikasi sertifikat (publik) |
| `/registrations/<id>/ticket` | Kartu peserta (HTML) |
| `/registrations/<id>/ticket.pdf` | Kartu peserta (PDF) |
| `/certificates/<id>/download` | Unduh sertifikat PDF |
| `/lang/<code>` | Ganti bahasa (`id` / `en`) |

### Admin

| URL | Keterangan |
| --- | --- |
| `/admin/dashboard` | Dashboard & KPI |
| `/admin/categories` | Kelola kategori |
| `/admin/speakers` | Kelola narasumber |
| `/admin/participants` | Kelola pengguna |
| `/admin/events/new`, `/admin/events/<id>/edit` | Tambah/ubah kegiatan |
| `/admin/events/<id>/schedule` | Susunan acara + impor rundown |
| `/admin/events/<id>/materials` | Materi kegiatan |
| `/admin/registrations` | Verifikasi pendaftaran & sertifikat |
| `/admin/attendance` | Check-in kehadiran |
| `/admin/payments` | Verifikasi pembayaran |
| `/admin/events/<id>/report` | Laporan kegiatan |
| `/admin/events/<id>/participants.xlsx` | Ekspor peserta |

Halaman beranda admin juga memuat pagination dan panel yang bisa dilipat.

---

## Struktur proyek

```
app.py              # create_app, filter template, konteks global
init_db.py          # inisialisasi koleksi, index, kategori, admin
core/               # modul inti yang dipakai lintas domain
  db.py             #   koneksi MongoDB, helper koleksi
i18n.py             #   kamus teks ID/EN
middleware.py       #   proteksi route (login/admin)
timeutil.py         #   konvensi waktu: simpan UTC, tampil lokal
db.py, i18n.py,     # shim 1 baris di root: meneruskan ke `core/`, supaya
middleware.py,      #   impor lama (`from db import col`) tetap jalan
timeutil.py
models/             # model bantuan (attendance, user)
routes/             # blueprint per domain
  auth.py           #   login, register, ganti bahasa
  home.py           #   beranda, dashboard peserta, sertifikat
  master.py         #   kategori, narasumber, kegiatan, rundown
  participants.py   #   pendaftaran, riwayat, data peserta
  attendance.py     #   kehadiran
  payments.py       #   pembayaran
  documents.py      #   PDF: sertifikat, kartu peserta, makalah
  materials.py      #   materi kegiatan
  notifications.py  #   notifikasi
  reports.py        #   laporan & ekspor
  reviews.py        #   ulasan peserta
templates/          # Jinja2, dipisah per domain
  _pagination.html        # pagination `?page=N`
  _pagination_event.html  # pagination `?page_<event_id>=N`
static/css/style.css
static/uploads/     # poster kegiatan, foto narasumber (GridFS untuk berkas)
tests/              # unittest
scripts/            # perkakas pengembangan (bukan bagian runtime web)
  seed_demo.py      #   data demo (bisa dibersihkan)
  seed_many.py      #   data dummy dalam jumlah banyak
  seed_prod_dummy.py #  gelombang kegiatan dummy ke DB aktif (bisa --hapus)
  migrate_time_utc.py  # migrasi sekali jalan: waktu lokal → UTC
  make_erd.py       #   buat ulang docs/erd_crowsfoot.svg + .png
  run_local.py      #   jalankan app dengan MongoDB tiruan di memori
  (perintah di atas dijalankan dari akar proyek, mis.
   `.venv\Scripts\python.exe scripts\seed_demo.py`)
docs/               # dokumentasi
  erd_crowsfoot.svg/.png  #   ERD database
  DESIGN.md         #   panduan tampilan
  PRODUCT.md        #   ringkasan produk
```

### Koleksi MongoDB

`users`, `categories`, `events`, `speakers`, `event_speakers`, `committees`, `sessions`,
`registrations`, `attendance`, `payments`, `certificates`, `materials`, `notifications`,
`reviews`, `papers`, `pending_certificates`.

GridFS (empat bucket, masing-masing `<nama>.files` + `<nama>.chunks`):

- `payment_files` — bukti transfer
- `document_files` — sertifikat dan makalah (PDF)
- `material_files` — materi kegiatan
- `fs` — bucket default, dipakai untuk poster kegiatan

Index unik penting:

- `registrations.user_id_1_event_id_1` — satu pendaftaran per peserta per kegiatan
- `reviews.user_id_1_event_id_1`
- `certificates.registration_id_1`, `certificates.nomor_1`, `certificates.kode_verifikasi_1`

---

## Konvensi pengembangan

Beberapa keputusan yang perlu dijaga agar tampilan dan perilaku tetap konsisten.

**Bahasa ganda.** Semua teks yang dilihat pengguna harus lewat `t(...)`. Tambahkan kunci baru
ke **kedua** kamus (`TEXTS["id"]` dan `TEXTS["en"]`) dengan jumlah kunci tetap sama —
`test_i18n` akan gagal bila tidak seimbang. Banyak kunci memakai teks Indonesia apa adanya,
mis. `t('Lihat semua')`.

**Pagination.** Selalu pakai partial yang sudah ada agar tampilannya seragam:

- `_pagination.html` — parameter `?page=N`
- `_pagination_event.html` — parameter `?page_<event_id>=N` untuk daftar yang dikelompokkan per kegiatan

**Pengelompokan per kegiatan.** Halaman pendaftaran, kehadiran, dan pembayaran admin
dikelompokkan dalam accordion (`<details>`) tertutup secara default, menampilkan nama kegiatan
dan jumlah item yang perlu tindakan. Pagination di dalamnya independen per kegiatan.

**Kembali ke halaman asal.** Form aksi mengirim hidden input `back` berisi
`request.full_path.rstrip('?')` sehingga pengguna kembali ke halaman dan panel yang sama
setelah beraksi. Server memvalidasi prefix path `back` sebelum melakukan redirect.

**Hapus kegiatan.** `event_delete` menghapus pembayaran, kehadiran, `pending_certificates`,
materi, dan notifikasi, tetapi **mempertahankan `registrations`, `certificates`, dan `papers`**
sebagai riwayat peserta. Kontrak ini diuji di `test_reports.py`.

**Sertifikat.** Ada dua jalur penerbitan: bila admin mengunggah PDF sendiri, berkas itu yang
dipakai; bila tidak, sistem membuat PDF otomatis lewat `pdf_bytes()` (termasuk QR verifikasi).

**Cache aset.** `ASSET_VERSION` dihitung dari mtime `style.css` dan `templates/base.html`,
jadi perubahan CSS langsung terpakai tanpa perlu hard-refresh.

**Tanggal.** Nilai tanggal bisa berupa `date`, `datetime`, atau string (mis. dari data lama).
Gunakan filter `| waktu` di template, jangan memanggil `strftime` langsung.

**Responsif.** Di bawah 760px layout menumpuk satu kolom.

---

## Pemecahan masalah

**Akses MongoDB ditolak.** Periksa `MONGO_URI`, status cluster, pengguna database, dan allowlist
IP untuk alamat jaringan saat ini. Pertahankan TLS dan batasi allowlist ke alamat yang diperlukan.

**Perubahan kode/CSS tidak muncul.** Restart server. Pastikan tidak ada proses Python lama yang
masih melayani port tersebut:

```powershell
Get-Process python | Stop-Process -Force
```

**Port 5000 dipakai.** Jalankan dengan `--port 5001` seperti contoh di atas.

**Poster kegiatan atau foto narasumber tidak tampil.** Pastikan berkas ada di
`static/uploads/events/` atau `static/uploads/speakers/` dan formatnya JPG/PNG/WEBP.

