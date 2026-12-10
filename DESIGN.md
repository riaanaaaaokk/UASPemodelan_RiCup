# Design

<!-- impeccable:design-schema 1 -->

## World

**Ruang akademik yang tenang, berlapis, dan punya gravitasi.** Permukaan kertas dingin, kartu putih yang duduk di atasnya dengan bayangan pendek dan sudut 14px, satu keluarga tipografi Lato dari bobot 400 sampai 800, dan aksen navy yang dipakai hemat sebagai otoritas. Warna tidak dipakai untuk menghias; warna dipakai untuk memberi tahu status dan memisahkan kelompok. Keseluruhan harus terasa seperti dokumen resmi fakultas yang kebetulan pintar, bukan dashboard SaaS.

## Modes

- **Persuade** — beranda publik (etalase kegiatan untuk tamu). Satu komposisi hero, etalase kegiatan nyata, langkah mengikuti kegiatan, dan ajakan.
- **Operate** — seluruh aplikasi setelah login (peserta dan admin). Efisiensi, keterbacaan status, dan pola yang sudah dikenal.

## Commitments

- Palet dipertahankan: biru akademik sebagai primary, navy sebagai otoritas, kuning sebagai penanda navigasi aktif.
- Lato tetap wajah tunggal. Tidak ada font baru tanpa persetujuan.
- Logo fakultas tetap di header dan sidebar.
- Kerja ini adalah **penyempurnaan**, bukan penggantian dunia visual.

## Tokens

Lihat `static/css/style.css` blok `:root`. Ringkas:

| Peran | Nilai |
| --- | --- |
| primary / hover | `#2563eb` / `#1d4ed8` |
| navy (otoritas, judul, rail sidebar) | `#1e3a8a`, rail `#262b4f` |
| kanvas | `#eef2f7` + radial putih di atas |
| permukaan kartu | `#fff` |
| garis | `#dbe3ef` |
| teks / muted | `#0f172a` / `#556274` |
| aksen navigasi aktif | `#facc15` |
| status | hijau `#166534`, merah `#991b1b`, kuning `#854d0e`, biru `#1d4ed8` |
| radius kartu / tombol | `14px` / `10px` |
| bayangan | `0 1px 2px rgb(15 23 42/.05)` → `0 2px 4px + 0 10px 22px -16px` |
| spasi | 4 / 8 / 12 / 16 / 24 / 32 / 48 |

## Rules

1. **Satu elevasi.** Kartu memakai garis *atau* bayangan, bukan garis tipis + bayangan lebar. Bawaan: putih, garis `--stroke`, bayangan `--shadow-1`.
2. **Tanpa pita di tepi kartu.** Status memakai lencana, bukan garis warna satu sisi.
3. **Tanpa eyebrow.** Judul berdiri sendiri; konteks diberikan oleh navigasi dan judul halaman sebelumnya.
4. **Kicker hanya di mana ia membawa informasi** (jenis kegiatan, tanggal di poster) — bukan label merek.
5. **Radius:** 14px untuk permukaan, 10px untuk kontrol, 999px hanya untuk lencana dan chip.
6. **Gerak:** satu momen per halaman (masuk konten), sisanya transisi 160ms `ease-out`. Tidak ada animasi pada setiap kartu.
7. **Tipografi:** skala jelas — display 1.75–2.4rem / 800 / -0.025em, judul bagian 1.15rem / 700, label 0.72rem / 800 / +0.08em uppercase, isi 0.95–1rem / 1.6.
8. **Numerik** selalu `font-variant-numeric: tabular-nums` di tabel dan KPI.
9. **Permukaan browser ikut didesain:** seleksi, kursor, ring fokus, scrollbar, dan garis bawah tautan memakai palet.
10. **Kontras:** muted `#556274` di atas putih = 7.1:1; di atas kanvas = 6.4:1. Label di rail navy = `#cbd5e1` (10:1) atau `#a7b4c8` (7.6:1).

## Surfaces

| Permukaan | Pola | Mode |
| --- | --- | --- |
| Beranda publik | hero komposisi + etalase kegiatan + langkah | Persuade |
| Daftar & detail kegiatan | toolbar filter → grid kartu → pagination | Operate |
| Beranda peserta | ringkasan langkah per kegiatan (accordion) + sertifikat + kegiatan | Operate |
| Beranda admin | strip KPI → antrean tindakan → status kegiatan → peserta per kegiatan | Operate |
| Daftar admin (pendaftaran, pembayaran, kehadiran) | accordion per kegiatan dengan jumlah tindakan | Operate |
| Tabel data (peserta, narasumber, kategori) | toolbar + tabel + pagination kotak | Operate |
| Form (kegiatan, narasumber, peserta) | panel satu kolom dua-baris, aksi menempel bawah | Operate |
| Autentikasi | kartu tunggal di tengah, latar lembut | Persuade |

## Tema

Satu tema: **terang**. Tidak ada mode gelap — tema terang adalah keputusan pemilik
proyek, bukan kelalaian. Jangan menambahkan varian `prefers-color-scheme` tanpa
persetujuan. Kontras teks tetap dijaga di tema terang ini (`--muted` 7.1:1,
`--muted-soft` 5.3:1, `--muted-faint` 4.6:1).

## Anti-patterns (jangan dikembalikan)

- Garis atas berwarna pada kartu KPI.
- Border kiri tebal pada flash, notifikasi, dan item tindakan.
- Eyebrow "Seminar & Conference Management" di atas judul halaman.
- Kerangka poster palsu (SVG kalender/ikon) di posisi poster kegiatan.
- Nomor besar "01/02/03" sebagai hiasan langkah tanpa makna urutan.
- Kartu `details` yang seragam untuk setiap kegiatan tanpa judul yang membedakan.
- Dua CTA sekaligus ("Daftar akun peserta" + "Masuk") di tempat yang sama.
- Gradien lavender penuh pada area konten.
