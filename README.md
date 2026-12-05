# Menjalankan aplikasi (Windows PowerShell)

## Siapkan aplikasi

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Isi `MONGO_URI` dan `MONGO_DB` di `.env` dengan konfigurasi MongoDB yang berlaku. File `.env` hanya untuk lokal; jangan commit.

## Jika aktivasi venv diblokir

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

## Siapkan database dan admin

Masukkan password saat diminta (input tidak ditampilkan), jalankan inisialisasi, lalu hapus variabel dari sesi:

```powershell
$adminPassword = Read-Host "Password admin" -AsSecureString
$env:ADMIN_PASSWORD = [System.Net.NetworkCredential]::new("", $adminPassword).Password
.\.venv\Scripts\python.exe init_db.py
Remove-Item Env:ADMIN_PASSWORD
```

## Jalankan web

```powershell
.\.venv\Scripts\python.exe app.py
```

Buka `http://127.0.0.1:5000`. Jika port 5000 sedang digunakan, jalankan di port 5001:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --port 5001
```

Buka `http://127.0.0.1:5001`.

## Jika akses MongoDB ditolak

Periksa `MONGO_URI`, status cluster, pengguna database, dan allowlist IP untuk alamat jaringan saat ini. Pertahankan TLS dan batasi allowlist ke alamat yang diperlukan.
