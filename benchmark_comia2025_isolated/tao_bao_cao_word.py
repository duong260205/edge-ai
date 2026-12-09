# -*- coding: utf-8 -*-
"""Sinh báo cáo Word (BAO_CAO_DOI_CHUNG_COMIA2025.docx) từ số liệu trong thư mục này."""

from __future__ import annotations

import bc_sec_a as A
import bc_sec_b as B
import bc_sec_c as C
from bc_lib import (HERE, add_header_footer, build_document,
                    enable_field_update, heading)


def main() -> None:
    doc = build_document()
    add_header_footer(doc)

    A.cover(doc)
    A.toc(doc)
    A.section_summary(doc)
    A.section_context(doc)
    A.section_method(doc)
    A.section_parseval(doc)
    A.section_results_pc(doc)
    B.section_confusion(doc)
    B.section_ondevice(doc)
    B.section_paper(doc)
    B.section_discussion(doc)
    C.section_conclusion(doc)
    C.section_appendix(doc)

    props = doc.core_properties
    props.title = "Báo cáo đối chứng COMIA 2025 — pipeline nhận dạng từ khoá 6 lớp trên ESP32-S3"
    props.subject = "Speech Commands v0.02, 9.000 mẫu, ba nhánh DSP/CNN, đo trên ESP32-S3"
    props.author = "Nhóm Edge AI"
    props.keywords = "COMIA 2025; MFCC; INT8; TFLite Micro; ESP32-S3; keyword spotting"

    enable_field_update(doc)
    out = HERE / "BAO_CAO_DOI_CHUNG_COMIA2025.docx"
    doc.save(out)
    print(f"[OK] wrote {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
