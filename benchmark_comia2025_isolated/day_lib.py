# -*- coding: utf-8 -*-
"""Khung trình bày cho tài liệu hướng dẫn đọc code (code box, bảng từng dòng, hộp tư duy)."""

from __future__ import annotations

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from bc_lib import FONT, GREY, HERE, MONO, NAVY, bottom_border  # noqa: F401

CODE_FILL = "F7F7F7"
WHY_FILL = "EAF1FB"
WARN_FILL = "FDF1E7"
OK_FILL = "EDF6EC"


def build_doc() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(1.8)
    section.header_distance = Cm(1.1)
    section.footer_distance = Cm(1.1)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12.5)
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(6)
    rfonts = normal.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)

    for name, size in (("Heading 1", 15), ("Heading 2", 12.8), ("Heading 3", 12.2)):
        style = doc.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = RGBColor(*NAVY)
        style.paragraph_format.space_before = Pt(13 if name == "Heading 1" else 9)
        style.paragraph_format.space_after = Pt(5)
        style.paragraph_format.keep_with_next = True
        rpr = style.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.append(rf)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rf.set(qn(attr), FONT)
    return doc


def run_style(run, size=12.5, bold=False, italic=False, color=None, font=FONT):
    run.font.name = font
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(attr), font)


def heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run_style(run, size={1: 15, 2: 12.8, 3: 12.2}[level], bold=True, color=NAVY)
    return h


def para(doc, text="", *, size=12.5, bold=False, italic=False, align="just",
         indent=0.8, space_after=6, space_before=0, color=None, font=FONT,
         line_spacing=1.3):
    p = doc.add_paragraph()
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    pf = p.paragraph_format
    pf.first_line_indent = Cm(indent)
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = line_spacing
    if text:
        run_style(p.add_run(text), size=size, bold=bold, italic=italic, color=color, font=font)
    return p


def bullet(doc, text, *, lead=None, size=12.5):
    p = doc.add_paragraph(style="List Bullet")
    pf = p.paragraph_format
    pf.space_after = Pt(3)
    pf.line_spacing = 1.25
    pf.left_indent = Cm(0.9)
    if lead:
        run_style(p.add_run(lead), size=size, bold=True)
    run_style(p.add_run(text), size=size)
    return p


def _no_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    cant.set(qn("w:val"), "true")
    tr_pr.insert(0, cant)


def _cell_box(doc, fill, border_color="BFBFBF"):
    t = doc.add_table(rows=1, cols=1)
    _no_split(t.rows[0])
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tbl_pr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right"):
        line = OxmlElement(f"w:{edge}")
        line.set(qn("w:val"), "single")
        line.set(qn("w:sz"), "4")
        line.set(qn("w:space"), "0")
        line.set(qn("w:color"), border_color)
        borders.append(line)
    tbl_pr.append(borders)
    cell = t.rows[0].cells[0]
    cell.width = Cm(16.4)
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)
    mar = OxmlElement("w:tcMar")
    for edge, value in (("top", 90), ("bottom", 90), ("left", 130), ("right", 110)):
        node = OxmlElement(f"w:{edge}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tc_pr.append(mar)
    return cell


def code_box(doc, lines, start_line=None, caption=None):
    """lines: danh sách dòng code (đã có indentation). start_line: số dòng đầu tiên."""
    if caption:
        cap_par = para(doc, caption, size=10, italic=True, color=GREY, align="left",
                       indent=0, space_after=2, space_before=4)
        cap_par.paragraph_format.keep_with_next = True
    cell = _cell_box(doc, CODE_FILL)
    first = cell.paragraphs[0]
    for index, text in enumerate(lines):
        p = first if index == 0 else cell.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(0)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-1.0)
        if start_line is not None:
            run_style(p.add_run(f"{start_line + index:>3} │ "), size=7.9,
                      color=(0x8C, 0x8C, 0x8C), font=MONO)
        run_style(p.add_run(text if text else " "), size=7.9, font=MONO)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def expl(doc, rows, header=("Dòng", "Việc gì — và vì sao phải như vậy")):
    """rows: list[(dòng, giải thích)]; giải thích có thể chứa \n để xuống dòng."""
    t = doc.add_table(rows=1, cols=2)
    t.style = "Table Grid"
    t.autofit = False
    tbl_pr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    widths = (2.4, 14.0)
    head = t.rows[0]
    tr_pr = head._tr.get_or_add_trPr()
    flag = OxmlElement("w:tblHeader")
    flag.set(qn("w:val"), "true")
    tr_pr.append(flag)
    for i, text in enumerate(header):
        cell = head.cells[i]
        cell.width = Cm(widths[i])
        tc_pr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "D9E2F3")
        tc_pr.append(shd)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.space_before = Pt(2)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
        run_style(p.add_run(text), size=9.3, bold=True, color=NAVY)
    for cell in head.cells:
        for item in cell.paragraphs:
            item.paragraph_format.keep_with_next = True
    for number, text in rows:
        row = t.add_row()
        _no_split(row)
        for i, value in enumerate((number, text)):
            cell = row.cells[i]
            cell.width = Cm(widths[i])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.line_spacing = 1.12
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
            for j, line in enumerate(str(value).split("\n")):
                if j:
                    p.add_run().add_break()
                run_style(p.add_run(line), size=9.3,
                          font=MONO if i == 0 else FONT)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def callout(doc, label, text, kind="why"):
    fill, color = {"why": (WHY_FILL, (0x1F, 0x38, 0x64)),
                   "warn": (WARN_FILL, (0x9C, 0x3B, 0x00)),
                   "ok": (OK_FILL, (0x1E, 0x5B, 0x2E))}[kind]
    cell = _cell_box(doc, fill, border_color="D0D0D0")
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.28
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run_style(p.add_run(f"{label} "), size=11.2, bold=True, color=color)
    run_style(p.add_run(text), size=11.2)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)


def figure(doc, path, width_cm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    para(doc, caption, size=10, italic=True, align="center", indent=0, space_after=8)


def table(doc, headers, rows, widths, *, caption=None, font_size=9.6, note=None):
    if caption:
        cap_par = para(doc, caption, size=10, italic=True, color=GREY, align="left",
                       indent=0, space_before=4, space_after=2)
        cap_par.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.autofit = False
    tbl_pr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    head = t.rows[0]
    tr_pr = head._tr.get_or_add_trPr()
    flag = OxmlElement("w:tblHeader")
    flag.set(qn("w:val"), "true")
    tr_pr.append(flag)
    for i, text in enumerate(headers):
        cell = head.cells[i]
        cell.width = Cm(widths[i])
        tc_pr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "D9E2F3")
        tc_pr.append(shd)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.space_before = Pt(2)
        run_style(p.add_run(text), size=font_size, bold=True, color=NAVY)
    for values in rows:
        row = t.add_row()
        _no_split(row)
        for i, value in enumerate(values):
            cell = row.cells[i]
            cell.width = Cm(widths[i])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.line_spacing = 1.1
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            for j, line in enumerate(str(value).split("\n")):
                if j:
                    p.add_run().add_break()
                run_style(p.add_run(line), size=font_size)
    for cell in head.cells:
        for item in cell.paragraphs:
            item.paragraph_format.keep_with_next = True
    if len(rows) <= 6:
        for row in t.rows[:-1]:
            for cell in row.cells:
                for item in cell.paragraphs:
                    item.paragraph_format.keep_with_next = True
    if note:
        para(doc, note, size=9.5, italic=True, color=GREY, indent=0, space_before=2,
             space_after=8)
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(3)


def page_break(doc):
    from docx.enum.text import WD_BREAK
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
