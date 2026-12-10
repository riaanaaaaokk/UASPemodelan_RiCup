# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Peserta** — mahasiswa dan dosen Fakultas Sains dan Teknologi yang mengikuti seminar, workshop, webinar, atau konferensi. Biasanya membuka aplikasi seluler untuk mendaftar kegiatan, mengunggah bukti pembayaran dan makalah, memeriksa status verifikasi, mengambil kartu peserta, materi, dan sertifikat. Tugasnya: menyelesaikan satu rangkaian langkah per kegiatan tanpa kehilangan jejak di mana posisinya.

**Admin/Panitia** — staf fakultas yang mengelola kegiatan. Duduk di depan desktop, bekerja berurutan: menyiapkan kegiatan dan narasumber, memverifikasi pendaftaran dan pembayaran, mencatat kehadiran, menerbitkan sertifikat, mengekspor laporan. Tugasnya: memindahkan antrean verifikasi sampai nol dan menjaga data kegiatan tetap akurat.

Dua peran tetap. Narasumber dan moderator bukan pengguna aplikasi; datanya dikelola admin.

## Product Purpose

Seminar and Conference Management System untuk Fakultas Sains dan Teknologi: publikasi kegiatan, pendaftaran peserta, pengelolaan narasumber dan rundown, penerimaan makalah, verifikasi pembayaran, kehadiran, hingga penerbitan sertifikat digital ber-QR. Keberhasilan diukur dari dua hal: peserta bisa menyelesaikan seluruh langkah satu kegiatan tanpa bertanya ke panitia, dan admin bisa mengosongkan antrean verifikasi tanpa membuka spreadsheet.

## Positioning

Satu sistem yang menutup seluruh siklus kegiatan akademik — dari poster kegiatan sampai sertifikat yang bisa diverifikasi publik lewat kode unik — dalam satu tempat, dua bahasa, dengan data yang sama dipakai peserta dan panitia. Bukan kumpulan formulir terpisah, bukan alat pendaftaran saja.

## Operating Context

- Proyek akademik (UAS Pemrograman Berbasis Platform); dinilai sebagai demonstrasi lengkap fitur, bukan produk komersial.
- Data berjalan di MongoDB Atlas; unggahan berkas lewat GridFS.
- Kegiatan memiliki status alur: pendaftaran `menunggu` → `diterima`/`ditolak`, pembayaran menunggu verifikasi, kehadiran check-in, sertifikat terbit.
- Operasi harian admin berulang dan berkelompok per kegiatan: mata bergerak dari daftar kegiatan ke daftar peserta, lalu ke bukti bayar.
- Sebagian besar pengguna peserta memakai ponsel; admin memakai desktop.

## Capabilities and Constraints

- Flask + Jinja2, MongoDB, `unittest` (bukan pytest). Test memakai test double `FakeCollection`; kode harus tetap kompatibel dengan batasannya.
- Dua bahasa (ID/EN) wajib: semua teks tampil lewat `t()`; kunci baru harus ditambahkan ke kedua kamus dengan jumlah sama (`test_i18n` gagal bila tidak seimbang).
- Pagination memakai partial `_pagination.html` / `_pagination_event.html`.
- Tanggal bisa berupa `date`, `datetime`, atau string lama — selalu lewat filter `| waktu`.
- Responsif: di bawah 760px layout menumpuk satu kolom; sidebar menjadi drawer.
- Hapus kegiatan mempertahankan `registrations`, `certificates`, `papers` sebagai riwayat peserta (dikunci oleh test).
- Aksi form mengirim hidden `back` agar pengguna kembali ke halaman dan panel yang sama.

## Brand Commitments

- Nama aplikasi terpasang "Seminar & Conference Management"; konteks fakultas "Fakultas Sains dan Teknologi" (UIN Sunan Kalijaga).
- Logo resmi fakultas (`static/images/fst-logo.png`) dipakai di header dan sidebar; tidak diganti.
- Tema warna sudah ditetapkan dan harus dipertahankan: biru akademik (primary `#2563eb`, navy `#1e3a8a`/`#262b4f`), kanvas dingin terang, aksen kuning sebagai penanda navigasi aktif.
- Huruf Lato (self-hosted, tiga bobot) adalah wajah tipografi proyek.

## Evidence on Hand

- Data demo nyata di database: 7 kegiatan (seminar, workshop, webinar, konferensi), 24 peserta, 1 narasumber, pendaftaran dengan status campuran, bukti pembayaran, poster kegiatan di `static/uploads/events/`.
- Dokumen acuan: `C:\Users\PC\Downloads\UAS Ganjil - 5.pdf` (spesifikasi proyek: fitur wajib, bonus, dan keluaran).
- Tidak ada testimoni, logo mitra, atau klaim statistik pihak ketiga; jangan dibuat-buat.

## Product Principles

1. **Status selalu terbaca.** Setiap layar menjawab "di mana posisi saya / apa yang harus saya lakukan berikutnya" tanpa perlu dihitung ulang pengguna.
2. **Satu langkah, satu tombol.** Aksi utama tiap layar terlihat jelas; aksi sekunder tidak bersaing dengan aksi utama.
3. **Panitia bekerja dalam antrean.** Tampilkan apa yang menunggu tindakan lebih dulu, dengan jumlahnya, dan biarkan sisanya tenang.
4. **Data yang sama, dua bahasa.** Tidak ada teks tampil yang lolos dari kamus; tidak ada istilah yang berubah makna antar bahasa.
5. **Konsistensi mengalahkan variasi.** Satu bentuk kartu, satu bentuk lencana status, satu pola pagination — di seluruh aplikasi.

## Accessibility & Inclusion

Kontras teks minimal 4.5:1 untuk isi, 3:1 untuk teks besar. Status tidak boleh dibedakan hanya dengan warna. Target sentuh minimal 44px. Fokus keyboard terlihat di semua elemen interaktif. Gerak dihormati saat `prefers-reduced-motion`.
