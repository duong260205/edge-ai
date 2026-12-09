# -*- coding: utf-8 -*-
"""Hàm dựng tài liệu Word cho báo cáo đối chứng COMIA 2025."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
FONT = "Times New Roman"
MONO = "Consolas"
NAVY = (0x1F, 0x38, 0x64)
GREY = (0x59, 0x59, 0x59)

METRICS = json.loads((HERE / "metrics.json").read_text(encoding="utf-8"))
ONDEV = json.loads((HERE / "ondevice_benchmark_results.json").read_text(encoding="utf-8"))
BRANCHES = ("nhanh1_paper", "nhanh2_ei13", "nhanh3_esp_dsp")
BRANCH_LABEL = {
    "nhanh1_paper": "Nhánh 1\n(20 MFCC, Conv1D)",
    "nhanh2_ei13": "Nhánh 2\n(13 MFCC, Conv1D)",
    "nhanh3_esp_dsp": "Nhánh 3\n(13 log-energy, Conv2D)",
}
PARAMS = {"nhanh1_paper": 22582, "nhanh2_ei13": 1398, "nhanh3_esp_dsp": 13766}
TRAIN_ACC = {"nhanh1_paper": 90.21, "nhanh2_ei13": 83.81, "nhanh3_esp_dsp": 15.11}
PC_DSP_MS = {"nhanh1_paper": 2.414, "nhanh2_ei13": 1.597, "nhanh3_esp_dsp": 0.560}


def vn(x: float, digits: int = 2) -> str:
    """Định dạng số theo quy ước Việt Nam (dấu phẩy thập phân)."""
    return f"{x:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def style_run(run, size: float = 13, bold: bool = False, italic: bool = False,
              color=None, font: str = FONT) -> None:
    run.font.name = font
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), font)


def shade(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    flag = OxmlElement("w:tblHeader")
    flag.set(qn("w:val"), "true")
    tr_pr.append(flag)


def add_field(paragraph, instruction: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(sep)
    if placeholder:
        node = OxmlElement("w:t")
        node.text = placeholder
        run._r.append(node)
    run._r.append(end)


def bottom_border(paragraph, size: int = 8, color: str = "1F3864") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    line = OxmlElement("w:bottom")
    line.set(qn("w:val"), "single")
    line.set(qn("w:sz"), str(size))
    line.set(qn("w:space"), "4")
    line.set(qn("w:color"), color)
    borders.append(line)
    p_pr.append(borders)


def enable_field_update(doc) -> None:
    settings = doc.settings.element
    flag = settings.find(qn("w:updateFields"))
    if flag is None:
        flag = OxmlElement("w:updateFields")
        settings.append(flag)
    flag.set(qn("w:val"), "true")


def build_document() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(1.2)
    section.footer_distance = Cm(1.2)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(13)
    normal.paragraph_format.line_spacing = 1.35
    normal.paragraph_format.space_after = Pt(6)
    nfonts = normal.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        nfonts.set(qn(attr), FONT)

    for name, size in (("Heading 1", 16), ("Heading 2", 13.5), ("Heading 3", 13)):
        style = doc.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = RGBColor(*NAVY)
        style.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(attr), FONT)
    return doc


def add_header_footer(doc) -> None:
    section = doc.sections[0]
    head = section.header.paragraphs[0]
    head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = head.add_run("Báo cáo đối chứng COMIA 2025 — Speech Commands 6 lớp trên ESP32-S3")
    style_run(run, size=9, italic=True, color=GREY)
    bottom_border(head, size=4, color="BFBFBF")

    foot = section.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = foot.add_run("Trang ")
    style_run(run, size=9.5, color=GREY)
    add_field(foot, "PAGE", "1")
    run = foot.add_run(" / ")
    style_run(run, size=9.5, color=GREY)
    add_field(foot, "NUMPAGES", "1")
    for run in foot.runs:
        style_run(run, size=9.5, color=GREY)


def para(doc, text: str = "", *, size: float = 13, bold: bool = False,
         italic: bool = False, align: str = "just", indent: float = 1.0,
         space_after: float = 6, space_before: float = 0,
         color=None, font: str = FONT, line_spacing: float = 1.35):
    p = doc.add_paragraph()
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    pf = p.paragraph_format
    pf.first_line_indent = Cm(indent)
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = line_spacing
    if text:
        run = p.add_run(text)
        style_run(run, size=size, bold=bold, italic=italic, color=color, font=font)
    return p


def rich(doc, parts, *, align: str = "just", indent: float = 1.0,
         space_after: float = 6, size: float = 13):
    """parts: list of (text, bold, italic) hoặc (text, bold, italic, font)."""
    p = doc.add_paragraph()
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    pf = p.paragraph_format
    pf.first_line_indent = Cm(indent)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.35
    for item in parts:
        text, bold, italic = item[0], item[1], item[2]
        font = item[3] if len(item) > 3 else FONT
        style_run(p.add_run(text), size=size, bold=bold, italic=italic, font=font)
    return p


def heading(doc, text: str, level: int = 1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        style_run(run, size={1: 16, 2: 13.5, 3: 13}[level], bold=True,
                  color=NAVY)
    return h


def bullet(doc, text: str, *, bold_lead: str | None = None, size: float = 13):
    p = doc.add_paragraph(style="List Bullet")
    pf = p.paragraph_format
    pf.space_after = Pt(4)
    pf.line_spacing = 1.3
    pf.left_indent = Cm(1.0)
    if bold_lead:
        style_run(p.add_run(bold_lead), size=size, bold=True)
    style_run(p.add_run(text), size=size)
    return p


def caption(doc, text: str, *, above: bool = False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(4 if above else 2)
    pf.space_after = Pt(4 if above else 10)
    pf.line_spacing = 1.15
    pf.keep_with_next = above
    style_run(p.add_run(text), size=11, italic=True, color=(0x26, 0x26, 0x26))
    return p


def no_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    cant.set(qn("w:val"), "true")
    tr_pr.insert(0, cant)


def table(doc, headers, rows, widths, *,
          cap: str | None = None, font_size: float = 10.5,
          note: str | None = None, first_col_left: bool = True,
          keep_together: bool = False):
    if cap:
        caption(doc, cap, above=True)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tbl_pr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    header = t.rows[0]
    repeat_header(header)
    for i, text in enumerate(headers):
        cell = header.cells[i]
        cell.width = Cm(widths[i])
        shade(cell, "D9E2F3")
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cell.paragraphs[0].paragraph_format.space_after = Pt(2)
        cell.paragraphs[0].paragraph_format.space_before = Pt(2)
        style_run(cell.paragraphs[0].add_run(text), size=font_size, bold=True,
                  color=NAVY)

    for row_values in rows:
        row = t.add_row()
        for i, value in enumerate(row_values):
            cell = row.cells[i]
            cell.width = Cm(widths[i])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            p.alignment = (WD_ALIGN_PARAGRAPH.LEFT
                           if (i == 0 and first_col_left) else WD_ALIGN_PARAGRAPH.CENTER)
            lines = str(value).split("\n")
            for j, line in enumerate(lines):
                if j:
                    p.add_run().add_break()
                style_run(p.add_run(line), size=font_size)
    for row in t.rows:
        no_split(row)
    if keep_together:
        for row in t.rows[:-1]:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True
    if note:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(9)
        p.paragraph_format.left_indent = Cm(0.3)
        style_run(p.add_run(note), size=10, italic=True, color=GREY)
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


def figure(doc, filename: str, width_cm: float, cap: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(HERE / filename), width=Cm(width_cm))
    caption(doc, cap)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def code_block(doc, lines):
    for line in lines:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.8)
        pf.space_after = Pt(2)
        pf.space_before = Pt(2)
        pf.line_spacing = 1.0
        style_run(p.add_run(line), size=9.5, font=MONO)
