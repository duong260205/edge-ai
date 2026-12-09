# -*- coding: utf-8 -*-
"""Sinh tài liệu hướng dẫn đọc code: HUONG_DAN_DOC_CODE_COMIA2025.docx."""

from __future__ import annotations

import day_a as A
import day_b as B
import day_c as C
import day_d as D
import day_e as E
import day_f as F
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from day_lib import HERE, build_doc, run_style


def add_field(paragraph, instruction, placeholder=""):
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


def header_footer(doc):
    section = doc.sections[0]
    head = section.header.paragraphs[0]
    head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run_style(head.add_run("Đọc code từng dòng — pipeline benchmark COMIA 2025"),
              size=8.8, italic=True, color=(0x59, 0x59, 0x59))

    foot = section.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_style(foot.add_run("Trang "), size=8.8, color=(0x59, 0x59, 0x59))
    add_field(foot, "PAGE", "1")
    run_style(foot.add_run(" / "), size=8.8, color=(0x59, 0x59, 0x59))
    add_field(foot, "NUMPAGES", "1")
    for run in foot.runs:
        run_style(run, size=8.8, color=(0x59, 0x59, 0x59))


def main() -> None:
    doc = build_doc()
    header_footer(doc)

    A.build(doc)
    B.build(doc)
    C.build(doc)
    D.build(doc)
    E.build(doc)
    F.build(doc)

    props = doc.core_properties
    props.title = "Đọc code từng dòng — hướng dẫn thực hành pipeline benchmark COMIA 2025"
    props.subject = ("Giải thích từng dòng và tư duy thiết kế của "
                     "run_comia2025_benchmark.py")
    props.author = "Nhóm Edge AI"
    props.keywords = "MFCC; INT8; TFLite Micro; ESP32-S3; hướng dẫn đọc code"

    settings = doc.settings.element
    flag = settings.find(qn("w:updateFields"))
    if flag is None:
        flag = OxmlElement("w:updateFields")
        settings.append(flag)
    flag.set(qn("w:val"), "true")

    out = HERE / "HUONG_DAN_DOC_CODE_COMIA2025.docx"
    doc.save(out)
    print(f"[OK] wrote {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
