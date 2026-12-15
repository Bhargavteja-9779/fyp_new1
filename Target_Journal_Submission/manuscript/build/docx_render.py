"""Small python-docx rendering layer: US Letter, styled headings, real tables, embedded figures, captions,
numbered pages and continuous line numbers.  Inline markup: <i>, <b>, <sup>, <sub>."""
import re
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Emu

BODY_FONT = "Times New Roman"
HEAD_FONT = "Arial"
TAG_RE = re.compile(r"(</?(?:i|b|sup|sub)>)")


def _set_font(run, name=None, size=None, bold=None, italic=None, color=None):
    if name:
        run.font.name = name
        rpr = run._element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), name)
    if size: run.font.size = Pt(size)
    if bold is not None: run.font.bold = bold
    if italic is not None: run.font.italic = italic
    if color: run.font.color.rgb = RGBColor.from_string(color)


def add_runs(par, text, size=None, font=None, bold=False, italic=False):
    """Add text with inline tags to a paragraph."""
    st = {"i": italic, "b": bold, "sup": False, "sub": False}
    for tok in TAG_RE.split(text):
        if not tok: continue
        m = re.fullmatch(r"<(/?)(i|b|sup|sub)>", tok)
        if m:
            st[m.group(2)] = (m.group(1) == "")
            continue
        r = par.add_run(tok)
        _set_font(r, font or BODY_FONT, size, st["b"], st["i"])
        if st["sup"]: r.font.superscript = True
        if st["sub"]: r.font.subscript = True


def _style(doc, name, font, size, bold=False, before=0, after=6, keep_next=False, italic=False, color=None, line=None):
    s = doc.styles[name]
    s.font.name = font; s.font.size = Pt(size); s.font.bold = bold; s.font.italic = italic
    rpr = s.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), font)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    if color: s.font.color.rgb = RGBColor.from_string(color)
    else: s.font.color.rgb = RGBColor(0, 0, 0)
    pf = s.paragraph_format
    pf.space_before = Pt(before); pf.space_after = Pt(after); pf.keep_with_next = keep_next
    if line: pf.line_spacing = line
    return s


class Doc:
    def __init__(self, line_numbers=True, body_size=11, line_spacing=1.3):
        self.d = Document()
        self.body_size = body_size
        sec = self.d.sections[0]
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        sec.left_margin = sec.right_margin = Inches(1)
        sec.top_margin = sec.bottom_margin = Inches(1)
        _style(self.d, "Normal", BODY_FONT, body_size, after=6, line=line_spacing)
        _style(self.d, "Title", HEAD_FONT, 17, bold=True, before=0, after=10, keep_next=True, line=1.1)
        _style(self.d, "Heading 1", HEAD_FONT, 13, bold=True, before=16, after=6, keep_next=True, line=1.1)
        _style(self.d, "Heading 2", HEAD_FONT, 11, bold=True, before=11, after=4, keep_next=True, line=1.1)
        _style(self.d, "Heading 3", HEAD_FONT, 10.5, bold=True, italic=True, before=8, after=3, keep_next=True, line=1.1)
        _style(self.d, "Caption", HEAD_FONT, 9.5, before=3, after=10, line=1.1)
        for n in ("Title",):
            ppr = self.d.styles[n].element.get_or_add_pPr()
            for b in ppr.findall(qn("w:pBdr")): ppr.remove(b)
        # list bullet style uses the document's real numbering definition
        _style(self.d, "List Bullet", BODY_FONT, body_size, after=3, line=line_spacing)
        if line_numbers:
            ln = OxmlElement("w:lnNumType")
            ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous"); ln.set(qn("w:distance"), "360")
            sec._sectPr.append(ln)
        self._footer(sec)
        self.fig_n = 0

    def _footer(self, sec):
        p = sec.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            r = p.add_run(); _set_font(r, HEAD_FONT, 9)
            if t:
                fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), t); r._r.append(fc)
            else:
                it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)

    # ---- block helpers --------------------------------------------------
    def title(self, text):
        p = self.d.add_paragraph(style="Title"); add_runs(p, text, size=17, font=HEAD_FONT, bold=True); return p

    def h1(self, text):
        p = self.d.add_paragraph(style="Heading 1"); add_runs(p, text, size=13, font=HEAD_FONT, bold=True); return p

    def h2(self, text):
        p = self.d.add_paragraph(style="Heading 2"); add_runs(p, text, size=11, font=HEAD_FONT, bold=True); return p

    def h3(self, text):
        p = self.d.add_paragraph(style="Heading 3"); add_runs(p, text, size=10.5, font=HEAD_FONT, bold=True, italic=True); return p

    def para(self, text, align=None, size=None, space_after=None, keep_next=False, italic=False, indent=None):
        p = self.d.add_paragraph()
        add_runs(p, text, size=size or self.body_size, italic=italic)
        if align == "center": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif align == "justify": p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if space_after is not None: p.paragraph_format.space_after = Pt(space_after)
        if keep_next: p.paragraph_format.keep_with_next = True
        if indent: p.paragraph_format.left_indent = Inches(indent)
        return p

    def equation(self, text, number):
        """Display equation: centred expression, right-aligned number (tab stops), inline tags allowed."""
        from docx.enum.text import WD_TAB_ALIGNMENT
        p = self.d.add_paragraph(); pf = p.paragraph_format
        pf.tab_stops.add_tab_stop(Inches(3.25), WD_TAB_ALIGNMENT.CENTER); pf.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
        pf.space_before = Pt(4); pf.space_after = Pt(8); pf.keep_together = True
        p.add_run("\t"); add_runs(p, text, size=self.body_size); p.add_run("\t(" + str(number) + ")")
        return p

    def bullet(self, text):
        p = self.d.add_paragraph(style="List Bullet"); add_runs(p, text, size=self.body_size); return p

    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def figure(self, path, caption, width=6.5, label=None):
        p = self.d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(path), width=Inches(width))
        c = self.d.add_paragraph(style="Caption")
        if label:
            add_runs(c, f"<b>{label}.</b> ", size=9.5, font=HEAD_FONT)
        add_runs(c, caption, size=9.5, font=HEAD_FONT)
        return c

    def table(self, header, rows, caption=None, label=None, col_widths=None, font_size=8.5, align=None, note=None,
              bold_last_row=False):
        """header: list[str]; rows: list[list[str]]; col_widths in inches (sum <= 6.5)."""
        if caption:
            c = self.d.add_paragraph(style="Caption"); c.paragraph_format.keep_with_next = True
            c.paragraph_format.space_after = Pt(3)
            if label: add_runs(c, f"<b>{label}.</b> ", size=9.5, font=HEAD_FONT)
            add_runs(c, caption, size=9.5, font=HEAD_FONT)
        n = len(header)
        if col_widths is None: col_widths = [6.5 / n] * n
        t = self.d.add_table(rows=1 + len(rows), cols=n)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        tblPr = t._tbl.tblPr
        lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
        tw = tblPr.find(qn("w:tblW"))
        if tw is None:
            tw = OxmlElement("w:tblW"); tblPr.append(tw)
        tw.set(qn("w:type"), "dxa"); tw.set(qn("w:w"), str(int(sum(col_widths) * 1440)))
        grid = t._tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), col_widths):
            gc.set(qn("w:w"), str(int(w * 1440)))
        # cell margins
        mar = OxmlElement("w:tblCellMar")
        for side in ("top", "bottom"):
            e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "30"); e.set(qn("w:type"), "dxa"); mar.append(e)
        for side in ("left", "right"):
            e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "60"); e.set(qn("w:type"), "dxa"); mar.append(e)
        tblPr.append(mar)
        align = align or (["l"] + ["c"] * (n - 1))
        for ri, row in enumerate([header] + rows):
            tr = t.rows[ri]
            if ri == 0:
                trPr = tr._tr.get_or_add_trPr()
                h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)
            cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); tr._tr.get_or_add_trPr().append(cs)
            for ci, val in enumerate(row):
                cell = tr.cells[ci]
                cell.width = Inches(col_widths[ci])
                tcPr = cell._tc.get_or_add_tcPr()
                if ri == 0:
                    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "E7ECF2")
                    tcPr.append(shd)
                borders = OxmlElement("w:tcBorders")
                if ri == 0:
                    for side in ("top", "bottom"):
                        b = OxmlElement(f"w:{side}"); b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "8"); b.set(qn("w:color"), "000000"); borders.append(b)
                if ri == len(rows):
                    b = OxmlElement("w:bottom"); b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "8"); b.set(qn("w:color"), "000000"); borders.append(b)
                tcPr.append(borders)
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0); p.paragraph_format.line_spacing = 1.0
                a = align[ci]
                p.alignment = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER, "r": WD_ALIGN_PARAGRAPH.RIGHT}[a]
                is_bold = (ri == 0) or (bold_last_row and ri == len(rows))
                add_runs(p, str(val), size=font_size, font=HEAD_FONT, bold=is_bold)
        if note:
            q = self.d.add_paragraph(); q.paragraph_format.space_before = Pt(3); q.paragraph_format.space_after = Pt(10)
            add_runs(q, note, size=8.5, font=HEAD_FONT)
        else:
            sp = self.d.add_paragraph(); sp.paragraph_format.space_after = Pt(4)
        return t

    def landscape_section(self):
        from docx.enum.section import WD_SECTION
        sec = self.d.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Inches(11), Inches(8.5)
        sec.left_margin = sec.right_margin = Inches(0.8)
        return sec

    def portrait_section(self):
        from docx.enum.section import WD_SECTION
        sec = self.d.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width, sec.page_height = Inches(8.5), Inches(11)
        sec.left_margin = sec.right_margin = Inches(1)
        return sec

    def save(self, path):
        self.d.core_properties.author = ""
        self.d.core_properties.title = ""
        self.d.save(str(path))
