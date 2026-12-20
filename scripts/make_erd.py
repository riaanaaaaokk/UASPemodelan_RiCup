"""Menghasilkan ERD Crow's Foot (SVG + PNG) untuk database seminar_conference.

Jalankan:  .venv/Scripts/python scripts/make_erd.py
Output:    docs/erd_crowsfoot.svg  dan  docs/erd_crowsfoot.png
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "docs" / "erd_crowsfoot"
W, H = 2890, 1960
FONT = "Segoe UI, Helvetica, Arial, sans-serif"
BW = 360           # lebar kotak entitas
HEAD, ROW, PAD = 42, 26, 12


# ---------------------------------------------------------------- entitas
# nama: (judul, [(field, tipe)], x_kiri, y_atas)
ENT = {
    "users": ("USERS", [
        ("_id", "ObjectId PK"), ("nama", "string"), ("email", "string UQ"),
        ("password_hash", "string"), ("role", "enum"), ("nim_nip", "string"),
        ("no_telp", "string"), ("institusi", "string")], 180, 180),
    "categories": ("CATEGORIES", [
        ("_id", "ObjectId PK"), ("nama", "string UQ")], 200, 520),
    "attendance": ("ATTENDANCE", [
        ("_id", "ObjectId PK"), ("registration_id", "FK registrations UQ"),
        ("event_id", "FK events"), ("user_id", "FK users"),
        ("checked_in_at", "datetime"), ("checked_in_by", "FK users")], 200, 1000),
    "payments": ("PAYMENTS", [
        ("_id", "ObjectId PK"), ("registration_id", "FK registrations"),
        ("bukti_file_id", "GridFS ref"), ("status", "enum"),
        ("tanggal_upload", "datetime"), ("verified_by", "FK users"),
        ("verified_at", "datetime")], 200, 1300),

    "registrations": ("REGISTRATIONS", [
        ("_id", "ObjectId PK"), ("user_id", "FK users"), ("event_id", "FK events"),
        ("status", "enum"), ("tanggal_daftar", "datetime"), ("_demo", "bool")], 780, 180),
    "events": ("EVENTS", [
        ("_id", "ObjectId PK"), ("judul", "string"), ("tema", "string"),
        ("deskripsi", "string"), ("jenis", "enum"), ("kategori_id", "FK categories"),
        ("tanggal", "string tgl"), ("waktu_mulai", "string jam"),
        ("waktu_selesai", "string jam"), ("lokasi", "string"), ("biaya", "int"),
        ("kuota", "int"), ("batas_bayar", "string tgl"), ("poster", "string|null"),
        ("created_by", "FK users"), ("created_at", "datetime")], 780, 760),
    "event_speakers": ("EVENT_SPEAKERS", [
        ("_id", "ObjectId PK"), ("event_id", "FK events"),
        ("speaker_id", "FK speakers"), ("peran", "enum")], 780, 1320),

    "pending_certificates": ("PENDING_CERTIFICATES", [
        ("_id", "ObjectId PK"), ("registration_id", "FK registrations"),
        ("file_id", "GridFS ref"), ("nama_file", "string"),
        ("tanggal_upload", "datetime")], 1420, 180),
    "reviews": ("REVIEWS", [
        ("_id", "ObjectId PK"), ("user_id", "FK users"), ("event_id", "FK events"),
        ("rating", "int 1-5"), ("komentar", "string"), ("tanggal", "datetime")], 1420, 420),
    "materials": ("MATERIALS", [
        ("_id", "ObjectId PK"), ("event_id", "FK events"),
        ("speaker_id", "FK speakers"), ("judul", "string"),
        ("file_id", "GridFS ref"), ("tanggal_upload", "datetime")], 1420, 760),
    "speakers": ("SPEAKERS", [
        ("_id", "ObjectId PK"), ("nama", "string"), ("foto", "string|null"),
        ("institusi", "string"), ("jabatan", "string"), ("profil", "string")], 1420, 1040),
    "committees": ("COMMITTEES", [
        ("_id", "ObjectId PK"), ("event_id", "FK events"),
        ("user_id", "FK users (opsional)"), ("nama", "string"),
        ("jabatan", "string")], 1420, 1360),

    "papers": ("PAPERS", [
        ("_id", "ObjectId PK"), ("registration_id", "FK registrations"),
        ("judul", "string"), ("file_id", "GridFS ref"),
        ("tanggal_upload", "datetime")], 2200, 180),
    "certificates": ("CERTIFICATES", [
        ("_id", "ObjectId PK"), ("registration_id", "FK registrations UQ"),
        ("nomor", "string UQ"), ("kode_verifikasi", "string UQ"),
        ("file_id", "GridFS ref"), ("tanggal_terbit", "datetime"),
        ("sumber", "enum"), ("nama_file", "string")], 2200, 420),
    "notifications": ("NOTIFICATIONS", [
        ("_id", "ObjectId PK"), ("user_id", "FK users"), ("judul", "string"),
        ("pesan", "string"), ("kind", "enum"), ("reference_id", "ObjectId|null"),
        ("dibaca", "bool"), ("tanggal", "datetime")], 2200, 760),
    "sessions": ("SESSIONS", [
        ("_id", "ObjectId PK"), ("event_id", "FK events"), ("blok", "string"),
        ("judul", "string"), ("waktu_mulai", "string jam"),
        ("waktu_selesai", "string jam"), ("speaker_id", "FK speakers"),
        ("moderator_id", "FK speakers")], 2200, 1100),
}


def box_of(name):
    title, fields, x, y = ENT[name]
    h = HEAD + len(fields) * ROW + PAD
    return x, y, BW, h


def anchor(name, side, at):
    x, y, w, h = box_of(name)
    if side == "l":
        return (x, at)
    if side == "r":
        return (x + w, at)
    if side == "t":
        return (at, y)
    return (at, y + h)          # 'b'


# ---------------------------------------------------------------- relasi
# (a, sisi, pos_a, b, sisi, pos_b, kardinalitas, label, waypoints)
# kardinalitas: "1N" = a(1) -> b(N) ; "11" = satu ke satu
REL = [
    ("users", "r", 210, "registrations", "l", 210, "1N", "mendaftar", []),
    ("users", "r", 300, "events", "l", 820, "1N", "membuat", [(620, 300), (620, 820)]),
    ("users", "r", 390, "reviews", "l", 470, "1N", "menulis ulasan", [(660, 390), (660, 470)]),
    ("users", "t", 460, "notifications", "r", 900, "1N", "menerima",
     [(460, 100), (2740, 100), (2740, 900)]),
    ("users", "l", 320, "payments", "l", 1450, "1N", "verifikasi",
     [(128, 320), (128, 1450)]),
    ("users", "l", 240, "attendance", "l", 1100, "1N", "hadir",
     [(40, 240), (40, 1100)]),
    ("users", "l", 280, "attendance", "l", 1160, "1N", "check-in",
     [(84, 280), (84, 1160)]),
    ("users", "t", 300, "committees", "r", 1500, "1N", "menjadi panitia",
     [(300, 160), (2000, 160), (2000, 1500)]),

    ("registrations", "r", 330, "events", "l", 1000, "N1", "untuk kegiatan",
     [(1240, 330), (1240, 540), (700, 540), (700, 1000)]),
    ("categories", "r", 580, "events", "l", 960, "1N", "mengelompokkan",
     [(660, 580), (660, 960)]),

    ("events", "r", 800, "reviews", "l", 560, "1N", "menerima ulasan",
     [(1180, 800), (1180, 560)]),
    ("events", "r", 860, "materials", "l", 860, "1N", "menyediakan", []),
    ("events", "r", 1200, "committees", "l", 1400, "1N", "memiliki panitia",
     [(1300, 1200), (1300, 1400)]),
    ("events", "r", 1210, "sessions", "b", 2380, "1N", "menyusun rundown",
     [(1220, 1210), (1220, 1640), (2380, 1640)]),
    ("events", "l", 1000, "attendance", "r", 1080, "1N", "dicatat pada",
     [(630, 1000), (630, 1080)]),
    ("events", "b", 960, "event_speakers", "t", 960, "1N", "menugaskan", []),

    ("registrations", "r", 250, "papers", "l", 250, "11", "mengunggah makalah",
     [(1180, 250), (1180, 134), (2100, 134), (2100, 250)]),
    ("registrations", "r", 240, "pending_certificates", "l", 240, "11", "menunggu terbit", []),
    ("registrations", "r", 320, "certificates", "l", 520, "11", "menerbitkan",
     [(1280, 320), (1280, 390), (2140, 390), (2140, 520)]),
    ("registrations", "l", 310, "attendance", "r", 1060, "11", "check-in",
     [(700, 310), (700, 1060)]),
    ("registrations", "l", 350, "payments", "r", 1380, "11", "pembayaran",
     [(740, 350), (740, 1380)]),

    ("speakers", "l", 1100, "event_speakers", "r", 1400, "1N", "ditugaskan",
     [(1330, 1100), (1330, 1400)]),
    ("speakers", "t", 1600, "materials", "b", 1600, "1N", "mengisi materi", []),
    ("speakers", "r", 1090, "sessions", "l", 1150, "1N", "narasumber sesi",
     [(1900, 1090), (1900, 1150)]),
    ("speakers", "r", 1180, "sessions", "l", 1290, "1N", "moderator sesi",
     [(1840, 1180), (1840, 1290)]),
]

COLORS = {"1N": "#1e3a5f", "N1": "#1e3a5f", "11": "#0f766e"}


def esc(t):
    return escape(str(t))


def entity_svg(name):
    title, fields, x, y = ENT[name]
    w, h = box_of(name)[2:]
    out = [f'<g class="entity" id="e-{name}">']
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#ffffff"/>')
    out.append(f'<path d="M{x} {y+12} a10 10 0 0 1 10 -10 h{w-20} a10 10 0 0 1 10 10 v{HEAD-12} h{-w} z" fill="#1e3a5f"/>')
    out.append(f'<text x="{x+14}" y="{y+29}" font-family="{FONT}" font-size="17" font-weight="700" '
               f'fill="#ffffff" letter-spacing="0.4">{esc(title)}</text>')
    fy = y + HEAD + 18
    for i, (fname, ftype) in enumerate(fields):
        if i % 2 == 1:
            out.append(f'<rect x="{x}" y="{fy-18}" width="{w}" height="{ROW}" fill="#f1f5f9"/>')
        is_pk = ftype.endswith("PK")
        is_fk = ftype.startswith("FK")
        color = "#b45309" if is_fk else ("#1d4ed8" if is_pk else "#1f2937")
        weight = "700" if (is_pk or is_fk) else "400"
        out.append(f'<text x="{x+14}" y="{fy}" font-family="{FONT}" font-size="14" font-weight="{weight}" '
                   f'fill="{color}">{esc(fname)}</text>')
        out.append(f'<text x="{x+w-12}" y="{fy}" text-anchor="end" font-family="{FONT}" '
                   f'font-size="11.5" fill="#64748b">{esc(ftype)}</text>')
        fy += ROW
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="none" stroke="#1e3a5f" stroke-width="2"/>')
    out.append('</g>')
    return "\n".join(out)


def unit(p, q):
    import math
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    return dx / L, dy / L


def bar(p, q, color, d):
    """Dua garis tegak lurus = 'tepat satu' (||)."""
    ux, uy = unit(p, q)
    for dist in (d, d + 8):
        cx, cy = p[0] + ux * dist, p[1] + uy * dist
        px, py = -uy * 10, ux * 10
        yield f'<path d="M{cx-px:.1f} {cy-py:.1f} L{cx+px:.1f} {cy+py:.1f}" stroke="{color}" stroke-width="2.2"/>'


def crow(p, q, color):
    """Kaki gagak (three toes): tiga jari menyentuh entitas, titik temu di sisi garis."""
    ux, uy = unit(p, q)
    d = 22
    ax, ay = p[0] + ux * d, p[1] + uy * d      # titik temu (menjauhi entitas)
    px, py = -uy * 11, ux * 11
    yield (f'<path d="M{ax:.1f} {ay:.1f} L{p[0]+px:.1f} {p[1]+py:.1f} '
           f'M{ax:.1f} {ay:.1f} L{p[0]-px:.1f} {p[1]-py:.1f} '
           f'M{ax:.1f} {ay:.1f} L{p[0]:.1f} {p[1]:.1f}" '
           f'stroke="{color}" stroke-width="2.2" fill="none"/>')


def seg_inter(a, b, c, d):
    """Apakah dua segmen ortogonal berpotongan."""
    h1 = a[1] == b[1]
    h2 = c[1] == d[1]
    if h1 and h2:
        return a[1] == c[1] and max(min(a[0], b[0]), min(c[0], d[0])) <= min(max(a[0], b[0]), max(c[0], d[0]))
    if (not h1) and (not h2):
        return a[0] == c[0] and max(min(a[1], b[1]), min(c[1], d[1])) <= min(max(a[1], b[1]), max(c[1], d[1]))
    if not h1:
        a, b, c, d = c, d, a, b      # a-b horizontal, c-d vertical
    return (min(c[0], d[0]) <= max(a[0], b[0]) and min(c[0], d[0]) >= min(a[0], b[0])
            and min(a[1], b[1]) <= max(c[1], d[1]) and min(a[1], b[1]) >= min(c[1], d[1]))


def rect_hits(poly, r):
    """poly: list titik segmen; r: (x0,y0,x1,y1)."""
    x0, y0, x1, y1 = r
    edges = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    if any(x0 <= px <= x1 and y0 <= py <= y1 for px in (x0, x1) for py in (y0, y1)):
        pass
    for a, b in zip(poly, poly[1:]):
        for c, d in edges:
            if seg_inter(a, b, c, d):
                return True
        if x0 <= a[0] <= x1 and y0 <= a[1] <= y1:
            return True
    return False


def pick_label(pts, w, h, boxes, placed, own, placed_paths):
    """Cari posisi label yang tidak menimpa kotak entitas, label lain, atau garis relasi."""
    segs = sorted(zip(pts, pts[1:]), key=lambda s: -(abs(s[1][0]-s[0][0]) + abs(s[1][1]-s[0][1])))
    horiz = [s for s in segs if s[0][1] == s[1][1]] + [s for s in segs if s[0][1] != s[1][1]]
    cands = []
    for a, b in horiz:
        L = abs(b[0]-a[0]) + abs(b[1]-a[1])
        if L < 40:
            continue
        for f in (0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74, 0.18, 0.82):
            cx, cy = a[0] + (b[0]-a[0])*f, a[1] + (b[1]-a[1])*f
            cands.append((a, b, cx, cy, L))
    for a, b, cx, cy, L in cands:
        # jangan terlalu dekat ujung segmen (tempat penanda kardinalitas)
        if min(abs(cx-a[0]) + abs(cy-a[1]), abs(cx-b[0]) + abs(cy-b[1])) < max(w / 2 + 34, 62):
            continue
        r = (cx - w/2 - 6, cy - h/2 - 5, cx + w/2 + 6, cy + h/2 + 5)
        if any(rect_hits([(q[0] - 8, q[1] - 8), (q[0]+q[2] + 8, q[1] - 8), (q[0]+q[2] + 8, q[1]+q[3] + 8), (q[0] - 8, q[1]+q[3] + 8)], r) for q in boxes.values()):
            continue
        if any(not (r[2] < q[0] or r[0] > q[2] or r[3] < q[1] or r[1] > q[3]) for q in placed):
            continue
        if any(rect_hits(other, r) for k, other in enumerate(placed_paths) if k != own):
            continue
        return cx, cy, r
    a, b = segs[0]
    cx, cy = (a[0]+b[0])/2, (a[1]+b[1])/2
    return cx, cy, (cx - w/2, cy - h/2, cx + w/2, cy + h/2)


def build():
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="#f8fafc"/>',
           f'<text x="60" y="58" font-family="{FONT}" font-size="32" font-weight="700" fill="#0f172a">'
           f'ERD Crow&#39;s Foot — Database seminar_conference (MongoDB)</text>',
           f'<text x="60" y="86" font-family="{FONT}" font-size="17" fill="#475569">'
           f'16 koleksi dokumen + 4 GridFS bucket (payment_files, document_files, material_files, fs)</text>']

    for name in ENT:
        svg.append(entity_svg(name))

    boxes = {n: box_of(n) for n in ENT}
    placed_paths = []
    placed = []
    labels_to_draw = []

    for a, sa, pa, b, sb, pb, card, label, wps in REL:
        color = COLORS[card]
        A = anchor(a, sa, pa)
        B = anchor(b, sb, pb)
        pts = [A] + list(wps) + [B]
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        svg.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" '
                   f'stroke-linejoin="round" stroke-linecap="round"/>')
        # --- penanda kardinalitas di kedua ujung
        n1, p1 = pts[0], pts[1]
        n2, p2 = pts[-1], pts[-2]
        if card in ("1N", "N1"):
            one_end = (n1, p1) if card == "1N" else (n2, p2)
            many_end = (n2, p2) if card == "1N" else (n1, p1)
            svg.extend(bar(*one_end, color, 22))
            svg.extend(crow(*many_end, color))
        elif card == "11":
            svg.extend(bar(n1, p1, color, 22))
            svg.extend(bar(n2, p2, color, 22))
        placed_paths.append(pts)
        labels_to_draw.append((label, color, pts))

    # label digambar setelah semua garis supaya latar putihnya menutup garis yang lewat
    for label, color, pts in labels_to_draw:
        tw = len(label) * 6.6 + 14
        mx, my, r = pick_label(pts, tw, 20, boxes, placed, placed_paths.index(pts), placed_paths)
        placed.append(r)
        svg.append(f'<rect x="{r[0]:.1f}" y="{r[1]:.1f}" width="{r[2]-r[0]:.1f}" height="{r[3]-r[1]:.1f}" rx="5" '
                   f'fill="#ffffff" stroke="{color}" stroke-width="1"/>')
        svg.append(f'<text x="{(r[0]+r[2])/2:.1f}" y="{(r[1]+r[3])/2+4:.1f}" text-anchor="middle" '
                   f'font-family="{FONT}" font-size="12" fill="{color}">{esc(label)}</text>')

    # ------------------------------------------------------------ legenda
    lx, ly, lw, lh = 60, 1730, 1260, 200
    svg.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="10" fill="#ffffff" stroke="#cbd5e1"/>')
    svg.append(f'<text x="{lx+18}" y="{ly+28}" font-family="{FONT}" font-size="15" font-weight="700" fill="#0f172a">'
               f'Legenda notasi Crow&#39;s Foot</text>')
    y1 = ly + 68
    svg.append(f'<path d="M{lx+24} {y1} L{lx+150} {y1}" stroke="#1e3a5f" stroke-width="2"/>')
    for dx in (0, 8):
        svg.append(f'<path d="M{lx+42+dx} {y1-10} L{lx+42+dx} {y1+10}" stroke="#1e3a5f" stroke-width="2.2"/>')
    svg.append(f'<text x="{lx+162}" y="{y1+5}" font-family="{FONT}" font-size="13" fill="#1f2937">'
               f'Satu / tepat satu (||)</text>')
    svg.append(f'<path d="M{lx+420} {y1} L{lx+560} {y1}" stroke="#1e3a5f" stroke-width="2"/>')
    svg.append(f'<path d="M{lx+560} {y1} L{lx+543} {y1-10} M{lx+560} {y1} L{lx+543} {y1+10} M{lx+560} {y1} L{lx+542} {y1}" '
               f'stroke="#1e3a5f" stroke-width="2.2" fill="none"/>')
    svg.append(f'<text x="{lx+574}" y="{y1+5}" font-family="{FONT}" font-size="13" fill="#1f2937">'
               f'Banyak / nol atau banyak (kaki gagak)</text>')
    svg.append(f'<path d="M{lx+880} {y1} L{lx+1030} {y1}" stroke="#0f766e" stroke-width="2"/>')
    for dx in (28, 36):
        svg.append(f'<path d="M{lx+880+dx} {y1-10} L{lx+880+dx} {y1+10}" stroke="#0f766e" stroke-width="2.2"/>')
        svg.append(f'<path d="M{lx+1030-dx} {y1-10} L{lx+1030-dx} {y1+10}" stroke="#0f766e" stroke-width="2.2"/>')
    svg.append(f'<text x="{lx+1044}" y="{y1+5}" font-family="{FONT}" font-size="13" fill="#1f2937">'
               f'Satu ke satu (1:1)</text>')
    svg.append(f'<text x="{lx+18}" y="{ly+108}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'Garis biru = relasi satu-ke-banyak (1:N) · Garis hijau = relasi satu-ke-satu (1:1)</text>')
    svg.append(f'<text x="{lx+18}" y="{ly+130}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'PK = Primary Key (_id ObjectId) · FK = Foreign Key (referensi ObjectId) · UQ = unique index</text>')
    svg.append(f'<text x="{lx+18}" y="{ly+152}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'Relasi banyak-ke-banyak (N:M) dipecah lewat koleksi penghubung, mis. event_speakers = events × speakers</text>')
    svg.append(f'<text x="{lx+18}" y="{ly+174}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'registration_id unik pada attendance, certificates, papers, payments, pending_certificates → maksimal 1 baris per pendaftaran</text>')

    # ------------------------------------------------------------ nilai enum & GridFS
    ex, ey, ew, eh = 1360, 1730, 1340, 200
    svg.append(f'<rect x="{ex}" y="{ey}" width="{ew}" height="{eh}" rx="10" fill="#ffffff" stroke="#cbd5e1"/>')
    svg.append(f'<text x="{ex+18}" y="{ey+28}" font-family="{FONT}" font-size="15" font-weight="700" fill="#0f172a">'
               f'Nilai enum &amp; referensi GridFS</text>')
    svg.append(f'<text x="{ex+18}" y="{ey+56}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'role: admin | peserta   ·   jenis: seminar | workshop | webinar | konferensi</text>')
    svg.append(f'<text x="{ex+18}" y="{ey+78}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'status: menunggu | diterima | ditolak   ·   peran: narasumber | moderator</text>')
    svg.append(f'<text x="{ex+18}" y="{ey+100}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'sumber: unggahan admin | dibuat sistem   ·   reference_id: polimorfik (event / registration)</text>')
    svg.append(f'<text x="{ex+18}" y="{ey+122}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'kind: registration | payment | registration_status | reminder | event_cancelled</text>')
    svg.append(f'<text x="{ex+18}" y="{ey+148}" font-family="{FONT}" font-size="12.5" font-weight="700" fill="#0f172a">'
               f'GridFS bucket (file_id / bukti_file_id):</text>')
    svg.append(f'<text x="{ex+18}" y="{ey+170}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'payment_files ← payments.bukti_file_id   ·   material_files ← materials.file_id</text>')
    svg.append(f'<text x="{ex+18}" y="{ey+190}" font-family="{FONT}" font-size="12.5" fill="#475569">'
               f'document_files ← papers.file_id, certificates.file_id, pending_certificates.file_id   ·   fs ← events.poster</text>')
    svg.append('</svg>')
    return "\n".join(svg)


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    svg_path = OUT.with_suffix(".svg")
    svg_path.write_text(build(), encoding="utf-8")
    print("SVG:", svg_path)

    from playwright.sync_api import sync_playwright
    png_path = OUT.with_suffix(".png")
    html = "<html><body style='margin:0'>" + svg_path.read_text(encoding="utf-8") + "</body></html>"
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1.5)
        page.set_content(html)
        page.wait_for_timeout(250)
        page.screenshot(path=str(png_path))
        b.close()
    print("PNG:", png_path)
