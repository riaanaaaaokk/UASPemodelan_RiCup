"""Bangun Modul_Projek_Draf.docx dari modul/PENJELASAN_TEKNIS_MODUL.md.

- Markdown sederhana: # / ## / ###, paragraf, bullet (- / *), tabel pipa,
  blok kode ``````, baris `[SCREENSHOT: ...]`.
- Menghasilkan: halaman judul, kata pengantar, TOC/DAFTAR TABEL/DAFTAR GAMBAR
  (field Word), isi bab bernomor, header/footer dengan nomor halaman.

Jalankan: .venv\\Scripts\\python.exe modul\\build_docx.py
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).resolve().parent
SRC = BASE / "PENJELASAN_TEKNIS_MODUL.md"
OUT = BASE / "Modul_Projek_Draf.docx"
OUT_TMP = BASE / "Modul_Projek_Draf.build.docx"

BAB_TITLES = {
    "BAB I PENDAHULUAN": "BAB I\nPENDAHULUAN",
}

# ---------------------------------------------------------------------------
# util XML
# ---------------------------------------------------------------------------

def _field(paragraph, instr, dirty=True):
    """Sisipkan field Word (TOC, PAGE, ...) ke sebuah paragraf."""
    r = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText"); instr_el.set(qn("xml:space"), "preserve"); instr_el.text = instr
    fld_sep = OxmlElement("w:fldChar"); fld_sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "Klik kanan > Update Field untuk mengisi daftar ini."
    fld_end = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")
    if dirty:
        fld_begin.set(qn("w:dirty"), "true")
    r._r.append(fld_begin); r._r.append(instr_el); r._r.append(fld_sep); r._r.append(t); r._r.append(fld_end)


def _shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def _cell_borders(cell, color="BFBFBF", sz="4", sides=("top", "left", "bottom", "right")):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for side in sides:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0"); el.set(qn("w:color"), color)
        borders.append(el)
    tcPr.append(borders)


def _page_number_footer(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    for tag, attr in (("w:fldChar", "begin"),):
        el = OxmlElement(tag); el.set(qn("w:fldCharType"), attr); run._r.append(el)
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    run._r.append(instr)
    el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), "end"); run._r.append(el)


# ---------------------------------------------------------------------------
# dokumen dasar
# ---------------------------------------------------------------------------

def new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_height = Cm(29.7); sec.page_width = Cm(21.0)
    sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(3.0); sec.right_margin = Cm(2.5)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"; normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)

    for name, size, color in (("Heading 1", 16, "000000"), ("Heading 2", 13, "000000"), ("Heading 3", 12, "000000")):
        st = styles[name]
        st.font.name = "Times New Roman"; st.font.size = Pt(size); st.font.bold = True
        st.font.color.rgb = RGBColor.from_string(color)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = True

    for name in ("TableCaption", "FigureCaption"):
        from docx.enum.style import WD_STYLE_TYPE
        st = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = styles["Normal"]
        st.font.name = "Times New Roman"; st.font.size = Pt(10.5); st.font.bold = True
        st.font.color.rgb = RGBColor.from_string("000000")
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st.paragraph_format.line_spacing = 1.0
        st.paragraph_format.space_before = Pt(2)
        st.paragraph_format.space_after = Pt(10)

    footer = sec.footer.paragraphs[0]
    _page_number_footer(footer)

    # Word: perbarui field (TOC) saat dokumen dibuka
    settings = doc.settings.element
    uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true")
    settings.append(uf)
    return doc


def add_page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------------------
# halaman judul, kata pengantar, daftar
# ---------------------------------------------------------------------------

def build_front_matter(doc):
    def para(text, size=14, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=6, italic=False):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        r.font.size = Pt(size); r.bold = bold; r.italic = italic
        return p

    para("MODUL TUTORIAL", 14, True, space_before=90)
    para("PEMBUATAN APLIKASI WEB", 13, True)
    para("SEMINAR & CONFERENCE MANAGEMENT SYSTEM (RiCup)", 18, True, space_after=24)
    para("PROYEK AKHIR MATA KULIAH PEMROGRAMAN BERBASIS PLATFORM", 12, True, space_after=60)

    para("Disusun oleh:", 12, space_after=4)
    for line in ("<Nama Penyusun 1>  (<NIM 1>)", "<Nama Penyusun 2>  (<NIM 2>)", "<Nama Penyusun 3>  (<NIM 3>)"):
        para(line, 12, space_after=2)
    para("", 12)
    para("PROGRAM STUDI TEKNIK INFORMATIKA", 13, True, space_before=80, space_after=2)
    para("FAKULTAS SAINS DAN TEKNOLOGI", 13, True, space_after=2)
    para("UNIVERSITAS ISLAM NEGERI SYARIF HIDAYATULLAH", 13, True, space_after=2)
    para("JAKARTA", 13, True, space_after=2)
    para("2026", 13, True)

    add_page_break(doc)

    # KATA PENGANTAR
    h = doc.add_heading("KATA PENGANTAR", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for text in (
        "Puji syukur ke hadirat Tuhan Yang Maha Esa, modul ini disusun sebagai tutorial lengkap pembuatan "
        "aplikasi web Seminar & Conference Management System (RiCup) untuk Proyek Akhir Mata Kuliah "
        "Pemrograman Berbasis Platform. Aplikasi ini memungkinkan peserta mengikuti seminar, workshop, "
        "webinar, dan konferensi akademik — mulai dari pendaftaran, verifikasi pembayaran, kehadiran, "
        "makalah, hingga penerbitan sertifikat digital yang dapat diverifikasi publik lewat QR code.",
        "Pembahasan disusun berurutan dari awal sampai akhir: persiapan lingkungan kerja, perancangan "
        "database, pembuatan backend dengan Flask, pembuatan frontend dengan Jinja2, implementasi setiap "
        "fitur, pengujian, hingga panduan penggunaan aplikasi untuk setiap role pengguna. Potongan kode "
        "pada modul ini diambil langsung dari kode sumber aplikasi.",
        "Semoga modul ini bermanfaat sebagai dokumentasi proyek sekaligus bahan belajar pengembangan "
        "aplikasi web.",
    ):
        p = doc.add_paragraph(text)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(1)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.add_run("Jakarta, Desember 2026\nPenyusun").italic = True

    add_page_break(doc)

    # ringkasan struktur modul (agar daftar langsung terbaca sebelum field diperbarui)
    doc.add_heading("RINGKASAN STRUKTUR MODUL", level=2)
    for line in (
        "BAB I PENDAHULUAN — latar belakang, tujuan, ruang lingkup fitur, teknologi, arsitektur, hak akses.",
        "BAB II PERSIAPAN LINGKUNGAN KERJA — perangkat lunak, struktur folder, MongoDB Atlas, virtual environment.",
        "BAB III PERANCANGAN DATABASE — koleksi, ERD, kamus data, init_db.py, data demo, alur status.",
        "BAB IV MEMBANGUN BACKEND (FLASK) — app factory, middleware, model, 11 blueprint, routing, i18n, keamanan, pengujian.",
        "BAB V MEMBANGUN FRONTEND (JINJA2 + CSS + JS) — base layout, token CSS, halaman publik/peserta/admin, i18n, pagination, JavaScript.",
        "BAB VI MENJALANKAN DAN MENGUJI APLIKASI — langkah menjalankan, black box, 148 test otomatis, pemetaan spesifikasi, troubleshooting.",
        "BAB VII PANDUAN PENGGUNAAN APLIKASI — panduan peserta & admin + FAQ.",
        "BAB VIII PENUTUP + DAFTAR PUSTAKA.",
    ):
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(2)
        p.add_run(line)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    doc.add_paragraph("Keterangan: kotak bergaris pada bab V dan VII adalah posisi gambar [SISIPKAN GAMBAR] yang diambil dari aplikasi yang berjalan.").italic = True

    # DAFTAR ISI / TABEL / GAMBAR — field Word
    for title, instr in (
        ("DAFTAR ISI", 'TOC \\o "1-3" \\h \\z \\u'),
        ("DAFTAR TABEL", 'TOC \\h \\z \\t "TableCaption;1"'),
        ("DAFTAR GAMBAR", 'TOC \\h \\z \\t "FigureCaption;1"'),
    ):
        h = doc.add_heading(title, level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p = doc.add_paragraph()
        _field(p, instr)
        p.add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------------------
# penanda tabel & gambar
# ---------------------------------------------------------------------------

def add_table(doc, rows):
    """rows: list[list[str]] — baris pertama header.

    Sel kosong pada baris data dianggap lanjutan sel di atasnya (digabung
    vertikal / rowspan) supaya kolom tidak pernah tampil kosong.
    """
    ncols = max(len(r) for r in rows)
    norm = [[(r[j].strip() if j < len(r) else "") for j in range(ncols)] for r in rows]

    # kelompokkan: baris awal grup -> jumlah baris yang ditutup (rowspan)
    span_start = {}   # (row, col) -> rowspan
    covered = set()   # (row, col) yang ditutup sel di atasnya
    for j in range(ncols):
        i = 1
        while i < len(norm):
            if norm[i][j] == "" and i - 1 >= 1:
                # cari awal grup
                s = i - 1
                while (s, j) in covered:
                    s -= 1
                if (s, j) in span_start:
                    span_start[(s, j)] += 1
                else:
                    span_start[(s, j)] = 2
                covered.add((i, j))
            i += 1

    table = doc.add_table(rows=0, cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(norm):
        table.add_row()
    for i, row in enumerate(norm):
        for j in range(ncols):
            if (i, j) in covered:
                continue
            text = row[j]
            cell = table.cell(i, j)
            if (i, j) in span_start:
                cell = cell.merge(table.cell(i + span_start[(i, j)] - 1, j))
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(text.replace("**", ""))
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor.from_string("000000")
            if i == 0:
                r.bold = True
                _shade(cell, "E8EEF7")
            _cell_borders(cell)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_code_block(doc, lines):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    _shade(cell, "F4F6F8")
    _cell_borders(cell, color="CBD5E1", sz="6")
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(0)
    for i, line in enumerate(lines):
        if i:
            p = cell.add_paragraph()
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"; r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor.from_string("000000")
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# Gambar yang sudah tersedia di repositori: label -> path relatif terhadap root proyek
ASSETS = {
    "Gambar 3.1": "../docs/erd_crowsfoot.png",
    "docs/erd_crowsfoot.png": "../docs/erd_crowsfoot.png",
}


def add_screenshot_box(doc, label, caption):
    table = doc.add_table(rows=2, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    top = table.rows[0].cells[0]
    _cell_borders(top, color="9CA3AF", sz="12")
    top.text = ""
    p = top.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(28); p.paragraph_format.space_after = Pt(28)
    asset = None
    for key, rel in ASSETS.items():
        if key in label or key in caption:
            cand = (BASE / rel).resolve()
            if cand.is_file():
                asset = cand
                break
    if asset:
        p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(6)
        run = p.add_run()
        run.add_picture(str(asset), width=Cm(15.5))
        cap = table.rows[1].cells[0]
        _cell_borders(cap, color="FFFFFF", sz="2")
        cap.text = ""
        cp = cap.paragraphs[0]
        cp.style = "FigureCaption"
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.add_run(f"{label}. {caption}")
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return
    r = p.add_run(f"[ {label} — SISIPKAN GAMBAR DI SINI ]")
    r.bold = True; r.font.size = Pt(10); r.font.color.rgb = RGBColor.from_string("000000")
    cap = table.rows[1].cells[0]
    _cell_borders(cap, color="FFFFFF", sz="2")
    cap.text = ""
    cp = cap.paragraphs[0]
    cp.style = "FigureCaption"
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cr = cp.add_run(f"{label}. {caption}")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_caption_paragraph(doc, text):
    p = doc.add_paragraph(style="TableCaption")
    add_inline_runs(p, text)
    return p


# ---------------------------------------------------------------------------
# parser markdown sederhana
# ---------------------------------------------------------------------------

SCREEN_RE = re.compile(r"^`?\[SCREENSHOT:\s*(Gambar [0-9.]+)\s*—\s*(.*?)\]`?$")
TABLE_CAPTION_RE = re.compile(r"^\*\*(Tabel [0-9.]+.*?)\*\*$")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


CODE_RE = re.compile(r"`([^`]+)`")


def inline_text(s):
    s = s.replace("**", "")
    s = s.replace("✅", "v")
    s = LINK_RE.sub(lambda m: m.group(1), s)
    s = s.replace("`", "")
    return s


ITALIC_RE = re.compile(r"\*([^*\n]+)\*")


def _add_plain(paragraph, text):
    pos = 0
    for m in ITALIC_RE.finditer(text):
        if m.start() > pos:
            paragraph.add_run(text[pos:m.start()])
        r = paragraph.add_run(m.group(1)); r.italic = True
        pos = m.end()
    if pos < len(text):
        paragraph.add_run(text[pos:])


def add_inline_runs(paragraph, text, size=None):
    """Tambahkan runs: `kode` → Consolas, *miring* → italic."""
    text = text.replace("**", "").replace("✅", "v")
    text = LINK_RE.sub(lambda m: m.group(1), text)
    pos = 0
    for m in CODE_RE.finditer(text):
        if m.start() > pos:
            _add_plain(paragraph, text[pos:m.start()])
        r = paragraph.add_run(m.group(1))
        r.font.name = "Consolas"; r.font.size = Pt(size - 1.5 if size else 10.5)
        pos = m.end()
    if pos < len(text):
        _add_plain(paragraph, text[pos:])


def parse_blocks(md_text):
    lines = md_text.split("\n")
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            j = i + 1
            code = []
            while j < len(lines) and not lines[j].startswith("```"):
                code.append(lines[j]); j += 1
            blocks.append(("code", code, lines[i][3:].strip()))
            i = j + 1
            continue
        if not line.strip() or set(line.strip()) == {"-"}:
            i += 1; continue
        if line.startswith("### "):
            blocks.append(("h3", line[4:].strip())); i += 1; continue
        if line.startswith("## "):
            blocks.append(("h2", line[3:].strip())); i += 1; continue
        if line.startswith("# "):
            blocks.append(("h1", line[2:].strip())); i += 1; continue
        m = SCREEN_RE.match(line.strip())
        if m:
            blocks.append(("screenshot", m.group(1), m.group(2).strip())); i += 1; continue
        if line.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                raw = lines[i].strip()
                if raw.startswith("|"): raw = raw[1:]
                if raw.endswith("|"): raw = raw[:-1]
                # pisah pada '|' yang tidak didahului backslash (\| = pipa literal)
                cells = [re.sub(r"\\\|", "\x00", c).strip().replace("\x00", "|")
                         for c in re.split(r"(?<!\\)\|", raw)]
                if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in cells):
                    rows.append(cells)
                i += 1
            # ratakan: semua baris punya jumlah kolom yang sama (= header)
            ncols = len(rows[0]) if rows else 0
            fixed = []
            for k, r in enumerate(rows):
                if len(r) < ncols:
                    r = r + [""] * (ncols - len(r))
                elif len(r) > ncols:
                    r = r[:ncols - 1] + [" | ".join(r[ncols - 1:])]
                fixed.append(r)
            blocks.append(("table", fixed)); continue
        if line.lstrip().startswith("> "):
            blocks.append(("quote", line.lstrip()[2:].strip())); i += 1; continue
        if line.lstrip().startswith(("- ", "* ")):
            items = []
            while i < len(lines) and lines[i].lstrip().startswith(("- ", "* ")):
                item = lines[i].lstrip()[2:].strip()
                i += 1
                # lanjutan item yang menjorok (nested code / numbered sub-steps)
                cont = []
                while i < len(lines) and lines[i].strip() and (lines[i].startswith("   ") or lines[i].startswith("  ")):
                    cont.append(lines[i].strip()); i += 1
                if cont:
                    item += "\n" + "\n".join(cont)
                items.append(item)
            blocks.append(("ul", items)); continue
        if re.match(r"^\d+\.\s", line.strip()):
            items = []
            while i < len(lines):
                cur = lines[i]
                if re.match(r"^\d+\.\s", cur.strip()):
                    entry = {"text": re.sub(r"^\d+\.\s+", "", cur.strip()), "code": []}
                    i += 1
                    items.append(entry)
                elif items and cur.startswith("   ") and cur.strip().startswith("```"):
                    i += 1
                    while i < len(lines) and not lines[i].strip().startswith("```"):
                        items[-1]["code"].append(lines[i].strip()); i += 1
                    i += 1  # closing fence
                elif items and cur.startswith("   ") and cur.strip():
                    items[-1]["code"].append(cur.strip()); i += 1
                elif not cur.strip():
                    break
                else:
                    break
            blocks.append(("ol", items)); continue
        # paragraf (kumpulkan baris; blok kode berpagar di dalamnya jadi code block)
        para = []
        while i < len(lines) and lines[i].strip() and set(lines[i].strip()) != {"-"} \
                and not lines[i].startswith(("#", "```", "|", "- ", "* ")) \
                and not SCREEN_RE.match(lines[i].strip()) and not re.match(r"^\d+\.\s", lines[i].strip()) \
                and not TABLE_CAPTION_RE.match(lines[i].strip()):
            para.append(lines[i].strip()); i += 1
        if not para:
            i += 1; continue
        text = " ".join(para)
        # ekstrak ```blok``` di dalam paragraf
        pieces = []
        while "```" in text:
            before, _, rest = text.partition("```")
            lang, _, rest2 = rest.partition("```")
            code_line = lang.strip()
            if before.strip():
                pieces.append(("p", before.strip()))
            if code_line:
                pieces.append(("code", [code_line]))
            text = rest2.strip()
        if text.strip():
            pieces.append(("p", text.strip()))
        for piece in pieces:
            blocks.append(piece)
            # sub-langkah bernomor di dalam ol item dilanjutkan dengan blockquote '>'
            nested = re.findall(r"> \d+\. ([^>]+)", " ".join(p[1] for p in pieces if p[0] == "p"))
        # baris '>   isi' setelah paragraf bernomor
        continue
    return blocks


def build_body(doc, blocks):
    i = 0
    table_no = {}
    while i < len(blocks):
        b = blocks[i]
        kind = b[0]
        if kind == "h1":
            title = b[1]
            if title == "DAFTAR PUSTAKA":
                add_page_break(doc)
                h = doc.add_heading("DAFTAR PUSTAKA", level=1)
                h.alignment = WD_ALIGN_PARAGRAPH.CENTER
                doc.add_paragraph()
                i += 1
                continue
            if not title.startswith("BAB "):
                i += 1
                continue
            if i:
                add_page_break(doc)
            if title.startswith("BAB "):
                parts = title.split(" ", 2)
                h = doc.add_heading(parts[0] + " " + parts[1] + "\n" + parts[2] if len(parts) > 2 else title, level=1)
            else:
                h = doc.add_heading(title, level=1)
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if i:
                doc.add_paragraph()
        elif kind == "h2":
            doc.add_heading(b[1].replace("`", ""), level=2)
        elif kind == "h3":
            doc.add_heading(b[1].replace("`", ""), level=3)
        elif kind == "p":
            text = b[1]
            if TABLE_CAPTION_RE.match(text):
                add_caption_paragraph(doc, TABLE_CAPTION_RE.match(text).group(1))
            else:
                p = doc.add_paragraph()
                add_inline_runs(p, text)
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.first_line_indent = Cm(0.75)
        elif kind == "ul":
            for item in b[1]:
                head, _, rest = item.partition("\n")
                if re.match(r"^[A-Z][A-Za-z\- ]+\. \(n\.d\.\)|^[A-Z][a-z]+, [A-Z]\.", head) and "http" in head:
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Cm(1.0)
                    p.paragraph_format.first_line_indent = Cm(-1.0)
                    p.paragraph_format.space_after = Pt(4)
                    p.paragraph_format.line_spacing = 1.15
                    add_inline_runs(p, head)
                    continue
                p = doc.add_paragraph(style="List Bullet")
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_after = Pt(2)
                add_inline_runs(p, head)
                if rest:
                    extra = [ln for ln in rest.split("\n")]
                    # sub-langkah bernomor & kode
                    code_lines, text_lines = [], []
                    for ln in extra:
                        if re.match(r"^\d+\.\s", ln):
                            text_lines.append(ln)
                        else:
                            code_lines.append(ln)
                    if code_lines:
                        add_code_block(doc, [ln.replace("`", "") for ln in code_lines])
                    for ln in text_lines:
                        p2 = doc.add_paragraph()
                        p2.paragraph_format.left_indent = Cm(1.6)
                        p2.paragraph_format.line_spacing = 1.15
                        p2.paragraph_format.space_after = Pt(2)
                        add_inline_runs(p2, ln)
        elif kind == "ol":
            for n, entry in enumerate(b[1], 1):
                item = entry["text"] if isinstance(entry, dict) else entry
                code = entry.get("code", []) if isinstance(entry, dict) else []
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.9)
                p.paragraph_format.first_line_indent = Cm(-0.6)
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_after = Pt(4)
                p.add_run(f"{n}. ")
                add_inline_runs(p, item)
                if code:
                    add_code_block(doc, [c.replace("`", "") for c in code])
        elif kind == "table":
            rows = b[1]
            if rows:
                add_table(doc, [[inline_text(c) for c in r] for r in rows])
        elif kind == "code":
            doc.add_paragraph()  # ruang
            add_code_block(doc, b[1])
        elif kind == "screenshot":
            add_screenshot_box(doc, b[1], b[2])
        elif kind == "quote":
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.9)
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.15
            add_inline_runs(p, b[1])
            for r in p.runs:
                r.italic = True
            pPr = p._p.get_or_add_pPr()
            bar = OxmlElement("w:pBdr")
            left = OxmlElement("w:left")
            left.set(qn("w:val"), "single"); left.set(qn("w:sz"), "18")
            left.set(qn("w:space"), "8"); left.set(qn("w:color"), "2563EB")
            bar.append(left); pPr.append(bar)
        i += 1



def parse_md(md_text):
    """Hanya bagian isi bab (dari baris '# BAB I ...')."""
    idx = md_text.find("\n# BAB ")
    return md_text[idx:] if idx >= 0 else md_text


def force_black_runs(doc):
    """Semua teks hitam: warna karakter diatur di seluruh run, plus style."""
    from docx.text.run import Run
    def txt_of(el):
        t = el.find(qn("w:t"))
        return (t.text or "") if t is not None else ""
    def fix(container):
        for r in container.findall(qn("w:r")):
            if not txt_of(r).strip() and r.find(qn("w:drawing")) is None:
                continue
            run = Run(r, None)
            run.font.color.rgb = RGBColor.from_string("000000")
    for p in doc.paragraphs:
        fix(p._p)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    fix(p._p)
    for sec in doc.sections:
        for part in (sec.header, sec.footer):
            for p in part.paragraphs:
                fix(p._p)


def main():
    md = parse_md(SRC.read_text(encoding="utf-8"))
    blocks = parse_blocks(md)
    doc = new_document()
    build_front_matter(doc)
    build_body(doc, blocks)
    force_black_runs(doc)
    import os, time
    doc.save(OUT_TMP)
    try:
        os.replace(OUT_TMP, OUT)
        print(f"OK: {OUT} ({OUT.stat().st_size/1024:.0f} KB)")
    except PermissionError:
        print(f"OK: {OUT_TMP} ({OUT_TMP.stat().st_size/1024:.0f} KB)")
        print(f"PERINGATAN: {OUT.name} sedang dibuka Word. Tutup Word lalu jalankan ulang, "
              f"atau salin {OUT_TMP.name} ke {OUT.name}.")


if __name__ == "__main__":
    main()
