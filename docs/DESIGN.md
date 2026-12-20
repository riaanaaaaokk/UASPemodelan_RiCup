# Design

<!-- impeccable:design-schema 1 -->

## Reference Direction (Oxford Abstracts Adaptation)

Adaptasi alur kerja konferensi akademik dari Oxford Abstracts ke dalam palet dan token yang sudah dikunci di atas:

- **Progressive Academic Workflow (Alur Bertahap):** Setiap kegiatan di sisi peserta disajikan sebagai tahapan yang jelas dan tenang: `1. Registrasi` → `2. Verifikasi Pembayaran` → `3. Unggah Makalah (PDF)` → `4. E-Ticket & Sertifikat`, bukan tumpukan tabel terpisah.
- **Editorial Scannability:** Informasi ilmiah (judul kegiatan/makalah, nama & institusi narasumber, jadwal sesi) memakai hierarki tipografi tegas di atas kartu putih `#fff` dengan ruang napas minimal `24px`, tanpa kotak-kotak bersarang (*card inside card*).
- **Focused Admin Triage:** Halaman panitia memisahkan ringkasan angka (KPI) dari antrean verifikasi; aksi detail (pratinjau bukti bayar, unduh makalah PDF, ubah status) dibuka lewat modal atau panel ringkas agar tabel utama hanya memuat 4–5 kolom inti.
- **Academic Microcopy:** Hindari istilah database/backend (`CRUD`, `Master Data`, `Input File`, status kapital mentah). Gunakan bahasa layanan konferensi akademik yang ringkas dan konsisten dengan kunci `i18n.py`.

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

## Reference Blueprints

<!-- Sumber: ref/*.png — 6 tangkapan layar situs Oxford Abstracts, viewport 1876–1920px. -->

Blueprint di bawah mengekstrak **tata letak, hierarki tipografi, pembagian kolom, irama jarak, dan disiplin aksi** dari referensi. Tidak satu pun mengubah token di atas: palet `#1e3a8a` / `#262b4f` / `#eef2f7`, Lato sebagai wajah tunggal, radius `14px` / `10px` / `999px`, tema terang, dan seluruh anti-pattern tetap berlaku.

**Tidak portabel dari referensi.** Wajah serif display, aksen merah pada CTA, permukaan sage/olive, mask lengkung pada foto, gelembung anotasi merah, dan bayangan lebar berlapis. Yang diambil hanya *struktur*-nya, lalu dipetakan ke token yang sudah ada.

### Tipografi: peran dari referensi → Lato

| Peran | Referensi | Di proyek ini |
| --- | --- | --- |
| Display hero | 3–4 baris pendek, leading rapat (≤1.05), satu frasa ditandai | `clamp(1.75rem, 4.5vw, 2.4rem)` / 800 / -0.025em / leading 1.1, maks 14 kata |
| Judul bagian | satu baris, ±40–44px, di tengah | `1.75rem` / 800, satu baris, maks 8 kata |
| Judul item/kartu | ±26–30px | `1.15rem` / 700 |
| Lede bagian | satu kalimat, ±20–22px, maks ±75ch | `1.05rem` / `--muted` / 1.55, maks 60ch |
| Isi | ±18–20px, leading 1.65, kolom 45–55ch | `0.95–1rem` / 1.6, maks 60ch |
| Label/tab/nav | 600, tanpa uppercase | `0.72rem` / 800 / +0.08em uppercase (khusus label) |

Aturan turunan: **satu wajah, dua suara** — hierarki dibangun dari ukuran, bobot, dan lebar kolom, bukan dari keluarga huruf kedua. Setiap judul bagian membawa **maksimal satu** kalimat pendukung.

### Blueprint 1 — Header satu baris

Satu baris, tinggi ±96px, semua item sejajar secara vertikal:

- Logo di tepi kiri kontainer, lalu navigasi utama **menempel setelah logo** (bukan di tengah kanvas).
- Di tepi kanan: satu tautan teks (masuk) + satu tombol padat (aksi utama). Jarak antar keduanya 16–24px.
- Navigasi memakai teks biasa dengan `padding-block` cukup agar target sentuh ≥44px; penanda aktif berupa garis bawah tipis, bukan pil.
- Tidak ada eyebrow, tidak ada tagline di dalam header.

### Blueprint 2 — Hero asimetris (38 / gutter / 55)

Dua kolom, proporsi ±38% teks / 8% gutter / 55% visual. Kolom teks berisi, berurutan:

1. Display hero 3–4 baris; **satu frasa kunci** boleh diberi latar penanda `--primary-soft` (tanpa radius, hanya di hero publik, maksimal satu frasa).
2. Satu kalimat lede, maks 50ch, jarak 24px dari judul.
3. Baris aksi: **satu** tombol primer padat + **maksimal satu** tombol sekunder bergaris; tinggi dan radius sama (`10px`), gap 12–16px.
4. Strip angka 2–3 item dengan jarak 48px dari baris aksi (lihat Blueprint 7).

Kolom visual: satu gambar besar, sudut `14px`, satu elevasi (`--shadow-1`) — bukan kartu bertumpuk. Maksimal **satu** kartu bukti kecil menempel di sudut bawah visual; kartu itu memakai permukaan putih, `--stroke`, `--shadow-1`, tanpa garis tepi berwarna.

Di layar sempit: kolom menumpuk, teks tetap lebih dulu, strip angka turun ke bawah sebagai satu baris bergulir horizontal jika perlu.

### Blueprint 3 — Kepala bagian tengah + pemilih

Pola pembuka setiap bagian panjang:

- Judul bagian + satu kalimat lede, keduanya rata tengah, lebar blok ≤60ch, gap 16px.
- Di bawahnya, **satu baris pemilih** (2–4 tab teks) dengan penanda aktif garis bawah; track garis `--stroke` selebar baris itu. Jarak judul → pemilih 32–40px.
- Pemilih menggantikan tumpukan bagian; hanya satu isi tampil, tidak ada dua daftar sejajar di layar yang sama.

### Blueprint 4 — Rail langkah 24 / 72

Dipakai untuk alur bertahap (registrasi peserta, verifikasi admin):

- Kolom kiri ±24%: daftar langkah vertikal, jarak antar langkah 32–48px, setiap langkah pemisah tipis `--line-soft`.
- Langkah aktif: nama + 2–3 baris penjelasan, dengan **satu** aturan vertikal `--primary` di sisi kiri blok (2px) sebagai penanda posisi.
- Langkah non-aktif: hanya nama, bobot lebih ringan, tanpa penjelasan, tetap dapat diklik.
- Kolom kanan ±72%: satu panel pratinjau/isi langkah aktif, tanpa bingkai berlapis.
- Penomoran hanya sah bila urutannya nyata dan langkah aktif membawa penjelasan; **angka tanpa urutan nyata tetap anti-pattern** (lihat daftar di atas).
- Di layar sempit: rail berubah menjadi daftar horizontal bergulir di atas konten, bukan dua kolom.

### Blueprint 5 — Baris fitur zig-zag

Untuk daftar panjang (etalase kegiatan, penjelasan modul):

- Dua kolom: teks ±42%, visual ±53%, gutter 6–8%, bergantian kiri/kanan per baris.
- Urutan isi kolom teks selalu sama: judul → 1–2 paragraf (maks 55ch) → **satu** CTA → kutipan/bukti opsional dengan aturan vertikal kiri 3px dan atribusi berbaris.
- Jarak internal: judul→paragraf 16px, paragraf→CTA 24–32px, CTA→kutipan 32–40px.
- Jarak antar baris fitur 64–96px, tanpa kartu pembungkus dan tanpa garis pemisah antar baris.
- Setiap baris hanya punya satu aksi. Aksi tambahan (detail, unduh) pindah ke modal/panel ringkas.

### Blueprint 6 — Grid item tanpa kartu

Untuk kemampuan kecil, kategori, atau ringkasan modul:

- Dua kolom setara (44% + gutter ±6%), blok di tengah kontainer (bukan selebar band).
- Setiap item: ikon blok persegi ±48–52px di kiri (radius `10px`), lalu kolom teks bertumpuk: judul item + 2–3 baris isi. Ikon dan teks sejajar di baris pertama, bukan ditumpuk.
- Tanpa kartu, tanpa garis, tanpa bayangan. Pemisah antar item hanya jarak (32–48px vertikal).
- Tidak ada CTA per item. Bila perlu tindakan, satu tautan teks di akhir bagian.

### Blueprint 7 — Strip angka

- 2–3 item sejajar, bukan kartu: angka ukuran display (tabular-nums) + label 1–2 baris di bawahnya, gap 8px.
- Jarak antar item 48px; tanpa kotak, tanpa garis, tanpa ikon hias.
- Hanya menampilkan angka yang benar-benar dihitung sistem; tidak ada angka dekoratif.

### Blueprint 8 — Penyederhanaan aksi

Aturan yang berlaku lintas halaman:

1. **Satu aksi utama per wilayah layar.** Tombol padat hanya satu; sisanya tautan teks atau tombol bergaris.
2. **Header publik** membawa satu tautan masuk + satu CTA utama. Ini **tidak** melonggarkan anti-pattern dua CTA: di dalam hero dan halaman autentikasi tetap hanya satu CTA.
3. Aksi per baris item maksimal dua; selebihnya masuk ke menu `⋯` atau panel detail — bukan deretan tombol di dalam tabel.
4. Aksi destruktif/verifikasi dibuka dalam modal pratinjau dengan konfirmasi, bukan tombol langsung di baris.
5. Tabel inti memuat 4–5 kolom; kolom lain menjadi detail yang bisa dibuka.
6. Satu **penanda atensi** per layar (mis. ring fokus/anotasi pada satu kontrol), bukan penanda di setiap kartu.

### Irama jarak

| Hubungan | Jarak |
| --- | --- |
| Judul bagian → lede | 16px |
| Lede → isi/pemilih | 32–40px |
| Label → nilai, ikon → judul item | 8–12px |
| Paragraf → CTA | 24–32px |
| Antar item grid | 32–48px |
| Antar baris fitur / antar bagian | 64–96px (kelipatan 8) |

Padding band bagian minimal 48px; jangan memadatkan dua bagian menjadi satu blok. Semua jarak berasal dari skala 4 / 8 / 12 / 16 / 24 / 32 / 48.

### Responsif

- ≤980px: semua dua kolom menumpuk menjadi satu kolom; kolom teks selalu lebih dulu kecuali hero (visual ikut setelah teks).
- Pemilih tab menjadi baris bergulir horizontal; rail langkah menjadi daftar horizontal pendek.
- Padding band turun dari 96px ke 48px; jarak antar item grid 32px.
- Tidak ada aksi yang hilang saat menyempit — pindahkan ke menu `⋯`, jangan hapus.

### Penjaga anti-pattern

Blueprint ini tidak boleh dipakai untuk menghidupkan kembali: garis warna di tepi kartu, eyebrow di atas judul, nomor hiasan, kerangka poster palsu, dua CTA setara, atau gradien penuh pada area konten. Bila sebuah pola dari referensi hanya bisa dicapai dengan salah satu dari itu, pola tersebut **tidak** diadopsi.
