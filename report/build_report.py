"""
build_report.py
Builds report/TADF_BTech_Project_Report.docx and .pdf from the text in report_text.py
and the saved outputs of the TADF notebooks.

Run (from the TADF folder, with the virtual environment active):
    python report/build_report.py

It builds the document twice: the first pass finds on which PDF page every heading,
table and figure lands (using invisible markers), the second pass writes those page
numbers into the Contents, List of Tables and List of Figures, without markers.
LibreOffice (soffice) is needed for the PDF.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

# --------------------------------------------------------------------------------------
# Switches
# --------------------------------------------------------------------------------------
PAGE_NUMBER_POSITION = "top-right"     # "top-right" (DTU section 8.1) or "bottom-centre" (DTU section 6)
FONT = "Times New Roman"

REPORT = Path(__file__).resolve().parent
ROOT = REPORT.parent
FIGS = REPORT / "figures"
DOCX = REPORT / "TADF_BTech_Project_Report.docx"
PDF = REPORT / "TADF_BTech_Project_Report.pdf"
TEXT_WIDTH_CM = 21.0 - 3.8 - 2.5

sys.path.insert(0, str(REPORT))
import report_text as T  # noqa: E402


# --------------------------------------------------------------------------------------
# Low-level helpers
# --------------------------------------------------------------------------------------
def set_cell_margins_none(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for b in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{b}")
        e.set(qn("w:val"), "nil")
        borders.append(e)
    tblPr.append(borders)


def add_field(run, instr):
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = "1"
    f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
    for e in (f1, it, f2, t, f3):
        run._r.append(e)


def set_page_number_format(section, fmt, start):
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))
    sectPr.append(pg)


def font(run, size=12, bold=False, italic=False, color=None):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def pformat(p, align="justify", spacing=1.5, before=0, after=6, keep_next=False, first_indent=None, left_indent=None):
    pf = p.paragraph_format
    pf.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                    "left": WD_ALIGN_PARAGRAPH.LEFT, "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    pf.line_spacing = spacing
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = keep_next
    if first_indent is not None:
        pf.first_line_indent = Cm(first_indent)
    if left_indent is not None:
        pf.left_indent = Cm(left_indent)


TOKEN = re.compile(r"(\*\*.+?\*\*|\*.+?\*|_\{.+?\}|\^\{.+?\})")


def add_rich(p, text, size=12, bold=False, italic=False):
    """Inline markup: **bold**, *italic*, _{subscript}, ^{superscript}."""
    for part in TOKEN.split(text):
        if not part:
            continue
        b, i, sub, sup = bold, italic, False, False
        if part.startswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("*") and len(part) > 1:
            part, i = part[1:-1], True
        elif part.startswith("_{"):
            part, sub = part[2:-1], True
        elif part.startswith("^{"):
            part, sup = part[2:-1], True
        r = p.add_run(part)
        font(r, size, b, i)
        if sub:
            r.font.subscript = True
        if sup:
            r.font.superscript = True


# --------------------------------------------------------------------------------------
# Numbering pass: assign numbers to chapters, sections, figures, tables, equations, citations
# --------------------------------------------------------------------------------------
class Numbers:
    def __init__(self, blocks):
        self.labels = {}
        self.cite_order = []
        chap = None
        h2 = h3 = fig = tab = eq = 0
        for b in blocks:
            kind = b[0]
            if kind in ("chapter", "appendix"):
                chap = b[1]
                h2 = h3 = fig = tab = eq = 0
            elif kind == "h2":
                h2 += 1; h3 = 0
            elif kind == "h3":
                h3 += 1
            elif kind == "fig":
                fig += 1; self.labels["fig:" + b[1]] = f"{chap}.{fig}"
            elif kind in ("table", "tableimg"):
                tab += 1; self.labels["tab:" + b[1]] = f"{chap}.{tab}"
            elif kind == "eq":
                eq += 1; self.labels["eq:" + b[1]] = f"{chap}.{eq}"
            for s in strings_of(b):
                for m in re.finditer(r"\{cite:([^}]+)\}", s):
                    for k in m.group(1).split(","):
                        k = k.strip()
                        if k not in T.REFERENCES:
                            raise KeyError(f"unknown reference {k}")
                        if k not in self.cite_order:
                            self.cite_order.append(k)

    def resolve(self, s):
        def rep(m):
            key = m.group(1)
            if key.startswith("cite:"):
                nums = [self.cite_order.index(k.strip()) + 1 for k in key[5:].split(",")]
                return ", ".join(f"[{n}]" for n in nums)
            if key not in self.labels:
                raise KeyError(f"unknown label {key}")
            return self.labels[key]
        return re.sub(r"\{((?:cite|fig|tab|eq):[^}]+)\}", rep, s)


def strings_of(b):
    out = []
    for x in b[1:]:
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, (list, tuple)):
            for y in x:
                if isinstance(y, str):
                    out.append(y)
                elif isinstance(y, (list, tuple)):
                    out += [z for z in y if isinstance(z, str)]
    return out


# --------------------------------------------------------------------------------------
# Equation images
# --------------------------------------------------------------------------------------
def equation_image(key, latex):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    path = FIGS / f"eq_{key}.png"
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${latex}$", fontsize=14, math_fontfamily="stix")
    fig.savefig(path, dpi=300, bbox_inches="tight", pad_inches=0.03, transparent=False, facecolor="white")
    plt.close(fig)
    return path


# --------------------------------------------------------------------------------------
# Document builder
# --------------------------------------------------------------------------------------
class Builder:
    def __init__(self, blocks, pages=None, markers=False):
        self.blocks = blocks
        self.N = Numbers(blocks)
        self.pages = pages or {}
        self.markers = markers
        self.doc = Document()
        self.toc_entries = []      # (level, text, key)
        self.lot, self.lof = [], []
        self.marker_id = 0
        self._setup()

    # ---------------- setup
    def _setup(self):
        d = self.doc
        st = d.styles["Normal"]
        st.font.name = FONT
        st.font.size = Pt(12)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        for name in ("Heading 1", "Heading 2", "Heading 3"):
            s = d.styles[name]
            s.font.name = FONT
            s.font.color.rgb = RGBColor(0, 0, 0)
            s.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            s.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            s.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            for att in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                s.element.rPr.rFonts.attrib.pop(qn(att), None)
        sec = d.sections[0]
        sec.page_width, sec.page_height = Mm(210), Mm(297)
        sec.top_margin, sec.bottom_margin = Mm(25), Mm(25)
        sec.left_margin, sec.right_margin = Mm(38), Mm(25)
        sec.header_distance = sec.footer_distance = Mm(12)
        sec.different_first_page_header_footer = True     # title page: counted as i, not printed
        set_page_number_format(sec, "lowerRoman", 1)
        self._page_number_field(sec)

    def _page_number_field(self, sec):
        hf = sec.header if PAGE_NUMBER_POSITION == "top-right" else sec.footer
        p = hf.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if PAGE_NUMBER_POSITION == "top-right" else WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run()
        font(r, 12)
        add_field(r, "PAGE")

    def marker(self, p, key):
        if not self.markers:
            return
        r = p.add_run(f"QQ{key}QQ ")
        font(r, 2, color=RGBColor(255, 255, 255))

    # ---------------- text blocks
    def para(self, text, align="justify", spacing=1.5, after=6, before=0, size=12, bold=False, italic=False,
             keep_next=False, left_indent=None, first_indent=None):
        p = self.doc.add_paragraph()
        pformat(p, align, spacing, before, after, keep_next, first_indent, left_indent)
        add_rich(p, self.N.resolve(text), size, bold, italic)
        return p

    def page_break(self):
        p = self.doc.add_paragraph()
        p.add_run().add_break(WD_BREAK.PAGE)
        pformat(p, after=0)

    def prelim_heading(self, text, key, pre=None):
        if pre is not None:
            self.page_break()
            pre(self)
        p = self.doc.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = pre is None
        pformat(p, "center", 1.5, 0, 18)
        self.marker(p, key)
        r = p.add_run(text)
        font(r, 14, True)
        self.toc_entries.append((0, text, key))

    def chapter(self, num, title, key):
        p = self.doc.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = True
        pformat(p, "center", 1.5, 0, 18, keep_next=True)
        self.marker(p, key)
        r = p.add_run(f"CHAPTER {num}")
        font(r, 14, True)
        r.add_break()
        r2 = p.add_run(title.upper())
        font(r2, 14, True)
        self.toc_entries.append((0, f"CHAPTER {num}  {title.upper()}", key))

    def appendix_heading(self, num, title, key):
        p = self.doc.add_paragraph(style="Heading 1")
        p.paragraph_format.page_break_before = True
        pformat(p, "center", 1.5, 0, 18, keep_next=True)
        self.marker(p, key)
        r = p.add_run(f"APPENDIX {num}")
        font(r, 14, True)
        r.add_break()
        r2 = p.add_run(title.upper())
        font(r2, 14, True)
        self.toc_entries.append((1, f"Appendix {num}: {title}", key))

    def h2(self, label, title, key):
        p = self.doc.add_paragraph(style="Heading 2")
        pformat(p, "left", 1.5, 12, 6, keep_next=True)
        self.marker(p, key)
        r = p.add_run(f"{label} {title.upper()}")
        font(r, 12, True)
        self.toc_entries.append((1, f"{label} {title.upper()}", key))

    def h3(self, label, title, key):
        p = self.doc.add_paragraph(style="Heading 3")
        pformat(p, "left", 1.5, 8, 4, keep_next=True)
        self.marker(p, key)
        r = p.add_run(f"{label} {title}")
        font(r, 12, True)
        self.toc_entries.append((2, f"{label} {title}", key))

    def bullets(self, items, numbered=False):
        for i, it in enumerate(items, 1):
            p = self.doc.add_paragraph()
            pformat(p, "justify", 1.5, 0, 3, left_indent=0.9, first_indent=-0.6)
            lead = f"({i})\t" if numbered else "\u2022\t"
            r = p.add_run(lead)
            font(r, 12)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))
            add_rich(p, self.N.resolve(it))
        self.doc.paragraphs[-1].paragraph_format.space_after = Pt(8)

    def equation(self, key, latex):
        num = self.N.labels["eq:" + key]
        path = equation_image(key, latex)
        from PIL import Image
        w, h = Image.open(path).size
        p = self.doc.add_paragraph()
        pformat(p, "left", 1.15, 4, 8)
        ts = p.paragraph_format.tab_stops
        ts.add_tab_stop(Cm(TEXT_WIDTH_CM / 2), WD_TAB_ALIGNMENT.CENTER)
        ts.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
        p.add_run("\t")
        width_in = w / 300.0
        p.add_run().add_picture(str(path), width=Cm(min(width_in * 2.54, TEXT_WIDTH_CM - 3)))
        r = p.add_run(f"\t({num})")
        font(r, 12)

    def figure(self, key, paths, caption, width_cm, sublabels=None):
        num = self.N.labels["fig:" + key]
        paths = [Path(x) if Path(x).is_absolute() else ROOT / x for x in paths]
        for x in paths:
            if not x.exists():
                raise FileNotFoundError(x)
        if len(paths) == 1:
            p = self.doc.add_paragraph()
            pformat(p, "center", 1.0, 6, 2, keep_next=True)
            p.add_run().add_picture(str(paths[0]), width=Cm(width_cm))
        else:
            t = self.doc.add_table(rows=2 if sublabels else 1, cols=len(paths))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_cell_margins_none(t)
            for j, x in enumerate(paths):
                c = t.cell(0, j)
                cp = c.paragraphs[0]
                pformat(cp, "center", 1.0, 0, 0, keep_next=True)
                cp.add_run().add_picture(str(x), width=Cm(width_cm))
                if sublabels:
                    lp = t.cell(1, j).paragraphs[0]
                    pformat(lp, "center", 1.0, 0, 0, keep_next=True)
                    r = lp.add_run(sublabels[j]); font(r, 10)
        cp = self.doc.add_paragraph()
        pformat(cp, "center", 1.15, 4, 10)
        self.marker(cp, "F" + num)
        r = cp.add_run(f"Fig. {num} "); font(r, 11, True)
        add_rich(cp, self.N.resolve(caption), 11)
        self.lof.append((num, self.N.resolve(caption), "F" + num))

    def table(self, key, caption, header, rows, widths=None, size=10, align_first="left"):
        num = self.N.labels["tab:" + key]
        cp = self.doc.add_paragraph()
        pformat(cp, "center", 1.15, 8, 4, keep_next=True)
        self.marker(cp, "T" + num)
        r = cp.add_run(f"Table {num} "); font(r, 11, True)
        add_rich(cp, self.N.resolve(caption), 11)
        self.lot.append((num, self.N.resolve(caption), "T" + num))
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, h in enumerate(header):
            c = t.cell(0, j)
            cp2 = c.paragraphs[0]
            pformat(cp2, "center", 1.0, 1, 1)
            add_rich(cp2, self.N.resolve(str(h)), size, bold=True)
            shade = OxmlElement("w:shd"); shade.set(qn("w:val"), "clear"); shade.set(qn("w:fill"), "E7E6E6")
            c._tc.get_or_add_tcPr().append(shade)
        for i, row in enumerate(rows, 1):
            for j, v in enumerate(row):
                c = t.cell(i, j)
                cp2 = c.paragraphs[0]
                pformat(cp2, align_first if j == 0 else "center", 1.0, 1, 1)
                add_rich(cp2, self.N.resolve(str(v)), size)
        # repeat header row, keep rows together
        trPr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for row in t.rows:
            cant = OxmlElement("w:cantSplit"); cant.set(qn("w:val"), "true")
            row._tr.get_or_add_trPr().append(cant)
        if len(rows) <= 14:
            for row in t.rows[:-1]:
                for c in row.cells:
                    for pp in c.paragraphs:
                        pp.paragraph_format.keep_with_next = True
        if widths:
            for j, w in enumerate(widths):
                for row in t.rows:
                    row.cells[j].width = Cm(w)
        sp = self.doc.add_paragraph()
        pformat(sp, after=4, spacing=1.0)

    def table_image(self, key, caption, path, width_cm):
        """A table drawn as an image: numbered as a table, caption above."""
        num = self.N.labels["tab:" + key]
        cp = self.doc.add_paragraph()
        pformat(cp, "center", 1.15, 8, 4, keep_next=True)
        self.marker(cp, "T" + num)
        r = cp.add_run(f"Table {num} "); font(r, 11, True)
        add_rich(cp, self.N.resolve(caption), 11)
        self.lot.append((num, self.N.resolve(caption), "T" + num))
        p = self.doc.add_paragraph()
        pformat(p, "center", 1.0, 2, 8)
        path = Path(path) if Path(path).is_absolute() else ROOT / path
        p.add_run().add_picture(str(path), width=Cm(width_cm))

    def code(self, text):
        for line in text.rstrip("\n").split("\n"):
            p = self.doc.add_paragraph()
            pformat(p, "left", 1.0, 0, 0, left_indent=0.3)
            r = p.add_run(line if line else " ")
            r.font.name = "Courier New"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
            r.font.size = Pt(8.5)
        self.doc.paragraphs[-1].paragraph_format.space_after = Pt(8)

    # ---------------- generated lists
    def dotted_entry(self, text, page, indent=0.0, hang=0.0, size=12, bold=False, spacing=1.5):
        p = self.doc.add_paragraph()
        pformat(p, "left", spacing, 0, 2, left_indent=indent + hang, first_indent=-hang if hang else None)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if hang:
            p.paragraph_format.tab_stops.add_tab_stop(Cm(indent + hang))
        add_rich(p, text, size, bold)
        r = p.add_run(f"\t{page}")
        font(r, size, bold)

    def page_of(self, key):
        return self.pages.get(key, "")

    def write_contents(self):
        for level, text, key in self.planned_toc:
            if level == 0:
                self.dotted_entry(text, self.page_of(key), 0, bold=text.startswith("CHAPTER"))
            elif level == 1:
                self.dotted_entry(text, self.page_of(key), 0.6, size=12)
            else:
                self.dotted_entry(text, self.page_of(key), 1.4, size=11)

    def write_list(self, entries, word):
        for num, cap, key in entries:
            short = cap.split(". ")[0].rstrip(".")
            label = f"{word} {num}"
            self.dotted_entry(f"{label}\t{short}", self.page_of(key), 0, hang=2.4 if word == "Table" else 1.9, size=12,
                              spacing=1.15)
            self.doc.paragraphs[-1].paragraph_format.space_after = Pt(6)

    # ---------------- main loop
    def build(self, plan):
        """plan: (toc_entries, lot, lof) from a dry run, so the lists can be written before their items."""
        self.planned_toc, self.planned_lot, self.planned_lof = plan
        h2n = h3n = 0
        chap = None
        for b in self.blocks:
            kind = b[0]
            if kind == "title_page":
                T.title_page(self)
            elif kind == "prelim":
                self.prelim_heading(b[1], b[2], b[3] if len(b) > 3 else None)
            elif kind == "toc":
                self.prelim_heading("CONTENTS", "P_CONTENTS")
                self.write_contents()
            elif kind == "lot":
                self.prelim_heading("LIST OF TABLES", "P_LOT")
                self.write_list(self.planned_lot, "Table")
            elif kind == "lof":
                self.prelim_heading("LIST OF FIGURES", "P_LOF")
                self.write_list(self.planned_lof, "Fig.")
            elif kind == "main":
                sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
                sec.different_first_page_header_footer = False
                set_page_number_format(sec, "decimal", 1)
            elif kind == "chapter":
                chap = b[1]; h2n = h3n = 0
                self.chapter(b[1], b[2], f"C{b[1]}")
            elif kind == "appendix":
                chap = b[1]; h2n = h3n = 0
                self.appendix_heading(b[1].replace("A", ""), b[2], f"C{b[1]}")
            elif kind == "h2":
                h2n += 1; h3n = 0
                self.h2(f"{chap}.{h2n}", b[1], f"H{chap}.{h2n}")
            elif kind == "h3":
                h3n += 1
                self.h3(f"{chap}.{h2n}.{h3n}", b[1], f"H{chap}.{h2n}.{h3n}")
            elif kind == "p":
                opts = b[2] if len(b) > 2 else {}
                self.para(b[1], **opts)
            elif kind == "bullets":
                self.bullets(b[1])
            elif kind == "numbered":
                self.bullets(b[1], numbered=True)
            elif kind == "eq":
                self.equation(b[1], b[2])
            elif kind == "fig":
                self.figure(b[1], b[2], b[3], b[4], b[5] if len(b) > 5 else None)
            elif kind == "table":
                self.table(b[1], b[2], b[3], b[4], *(b[5:] if len(b) > 5 else []))
            elif kind == "code":
                self.code(b[1])
            elif kind == "tableimg":
                self.table_image(b[1], b[2], b[3], b[4])
            elif kind == "references":
                self.prelim_heading("REFERENCES", "P_REFS")
                for i, k in enumerate(self.N.cite_order, 1):
                    p = self.doc.add_paragraph()
                    pformat(p, "left", 1.15, 0, 6, left_indent=1.0, first_indent=-1.0)
                    p.paragraph_format.tab_stops.add_tab_stop(Cm(1.0))
                    r = p.add_run(f"[{i}]\t"); font(r, 12)
                    add_rich(p, T.REFERENCES[k], 12)
            elif kind == "custom":
                b[1](self)
            else:
                raise ValueError(kind)
        return self.doc


def dry_plan(blocks):
    """Collect TOC / LOT / LOF entries (text and marker keys) without page numbers."""
    b = Builder(blocks, markers=False)
    b.build(([], [], []))
    return b.toc_entries, b.lot, b.lof


# --------------------------------------------------------------------------------------
# PDF and page detection
# --------------------------------------------------------------------------------------
def soffice():
    for c in [shutil.which("soffice"), shutil.which("soffice.exe"),
              r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"]:
        if c and Path(c).exists():
            return c
    return None


def word_to_pdf(docx_path):
    """Fallback: export with Microsoft Word through PowerShell COM automation (Windows only)."""
    pdf = docx_path.with_suffix(".pdf")
    ps = (f"$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
          f"$d = $w.Documents.Open('{docx_path}', $false, $true); "
          f"$d.ExportAsFixedFormat('{pdf}', 17); $d.Close($false); $w.Quit()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True, timeout=600)
    return pdf if pdf.exists() else None


def to_pdf(docx_path):
    exe = soffice()
    if exe is None:
        if shutil.which("powershell"):
            try:
                return word_to_pdf(docx_path)
            except Exception as e:  # noqa: BLE001
                print("Word export failed:", e)
        print("No PDF converter found: open the .docx in Word and use File > Save As > PDF.")
        return None
    subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(docx_path.parent), str(docx_path)],
                   check=True, capture_output=True, timeout=600)
    return docx_path.with_suffix(".pdf")


def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s; n -= v
    return out


def find_pages(pdf_path):
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    texts = [(pg.extract_text() or "").replace("\n", "").replace(" ", "") for pg in reader.pages]
    found = {}
    for i, t in enumerate(texts):
        for m in re.finditer(r"QQ(.+?)QQ", t):
            found.setdefault(m.group(1), i)
    main0 = found["C1"]
    pages = {k: (str(i - main0 + 1) if i >= main0 else roman(i + 1)) for k, i in found.items()}
    return pages, len(texts), main0


def main():
    blocks = T.blocks()
    plan = dry_plan(blocks)
    # pass 1: markers, placeholder page numbers of the same width
    pages0 = {k: "00" for _, _, k in plan[0]} | {k: "00" for _, _, k in plan[1]} | {k: "00" for _, _, k in plan[2]}
    d1 = Builder(blocks, pages=pages0, markers=True).build(plan)
    tmp = REPORT / "_pass1.docx"
    d1.save(tmp)
    pdf1 = to_pdf(tmp)
    pages = {}
    if pdf1:
        pages, n, main0 = find_pages(pdf1)
        print(f"pass 1: {n} pages, main text starts on PDF page {main0 + 1}")
        pdf1.unlink(missing_ok=True)
    tmp.unlink(missing_ok=True)
    # pass 2: real page numbers, no markers
    d2 = Builder(blocks, pages=pages, markers=False).build(plan)
    cp = d2.core_properties
    cp.author = " and ".join(n for n, _ in T.STUDENTS)
    cp.last_modified_by = cp.author
    cp.title = T.TITLE
    cp.comments = ""
    cp.subject = "B.Tech project report, Department of Applied Physics, Delhi Technological University"
    d2.save(DOCX)
    print("saved", DOCX)
    pdf = to_pdf(DOCX)
    if pdf:
        set_pdf_metadata(pdf)
        print("saved", pdf)


def set_pdf_metadata(pdf):
    """Write the title and authors into the PDF (the Word export leaves them empty)."""
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(str(pdf)))
    w.add_metadata({"/Title": T.TITLE, "/Author": " and ".join(n for n, _ in T.STUDENTS),
                    "/Subject": "B.Tech project report, Department of Applied Physics, Delhi Technological University"})
    tmp = pdf.with_name("_meta.pdf")
    with open(tmp, "wb") as f:
        w.write(f)
    tmp.replace(pdf)


if __name__ == "__main__":
    main()
