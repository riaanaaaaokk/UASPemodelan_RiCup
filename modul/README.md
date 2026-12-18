# Modul Tutorial RiCup — Ringkasan Isi

Folder ini berisi bahan modul tutorial **Seminar & Conference Management System (RiCup)** sesuai lembar tugas UAS (keluaran b: modul DOC + daftar isi).

| Berkas | Isi |
|---|---|
| `PERENCANAAN_MODUL.md` | **Perencanaan modul**: struktur bab (mengikuti modul referensi Campus Facility), apa yang harus disiapkan, daftar screenshot (43 gambar), pemetaan spesifikasi tugas → implementasi, checklist rilis, cara build. |
| `PENJELASAN_TEKNIS_MODUL.md` | **Naskah teknis** lengkap (isi modul): Bab I–VIII + Daftar Pustaka, kode diambil dari sumber proyek, tabel kamus data, tabel endpoint, hasil pengujian, panduan penggunaan. |
| `build_docx.py` | Generator DOCX (`python modul/build_docx.py`). |
| `Modul_Projek_Draf.docx` | **Modul draf terbaru dalam format DOCX** — sudah termasuk halaman judul, kata pengantar, Daftar Isi/Tabel/Gambar (field Word), seluruh bab, dan 46 kotak placeholder `[ SISIPKAN GAMBAR DI SINI ]` untuk screenshot (Gambar 3.1 ERD sudah tersisip otomatis). |

## Setelah membuka DOCX di Word
1. Word akan menawarkan **Update fields** (atau tekan `Ctrl+A` lalu `F9`) → Daftar Isi, Daftar Tabel, Daftar Gambar terisi nomor halaman.
2. Ganti kotak placeholder di Bab V (5.1–5.14) dan Bab VII (7.1–7.28) dengan screenshot dari daftar di `PERENCANAAN_MODUL.md` §5.
3. Buat 2 diagram tersisa: Gambar 1.1 (arsitektur) dan Gambar 3.2 (alur status); ERD (Gambar 3.1) sudah tersisip dari `docs/erd_crowsfoot.png`.
4. Isi halaman judul (nama + NIM penyusun).
5. File → Save As → PDF.

## Menjalankan ulang generator (jika naskah diubah)
```powershell
.\.venv\Scripts\python.exe modul\build_docx.py
```
