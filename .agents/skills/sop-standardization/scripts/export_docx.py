import argparse
import base64
import re
import zlib
from pathlib import Path

import requests
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image


def render_mermaid_png(mermaid_code: str, out_path: Path) -> Path | None:
    """Render Mermaid diagram to PNG via kroki.io with mermaid.ink fallback."""
    if out_path.exists() and out_path.stat().st_size > 100:
        return out_path
    compressed = zlib.compress(mermaid_code.encode("utf-8"), 9)
    encoded = base64.urlsafe_b64encode(compressed).decode("ascii")
    try:
        resp = requests.get(f"https://kroki.io/mermaid/png/{encoded}", timeout=25)
        if resp.status_code == 200 and resp.content[:8] == b"\x89PNG\r\n\x1a\n":
            out_path.write_bytes(resp.content)
            return out_path
    except Exception:
        pass
    b64 = base64.urlsafe_b64encode(mermaid_code.encode("utf-8")).decode("ascii")
    try:
        resp = requests.get(f"https://mermaid.ink/img/{b64}?type=png&bgColor=FFFFFF", timeout=25)
        if resp.status_code == 200:
            out_path.write_bytes(resp.content)
            return out_path
    except Exception:
        pass
    return None


def set_cell_shading(cell, fill_hex: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=55, bottom=55, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color="CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def prevent_row_split(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def repeat_header_row(row):
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def add_inline_formatted(paragraph, text: str, base_size: float = 9.5, base_color=RGBColor(0x1E, 0x29, 0x3B)):
    pattern = re.compile(r"(\*\*.*?\*\*|\*[^*]+?\*|`[^`]+?`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos : m.start()])
            r.font.name = "Calibri"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
        elif tok.startswith("*") and tok.endswith("*"):
            r = paragraph.add_run(tok[1:-1])
            r.italic = True
            r.font.name = "Calibri"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(max(base_size - 0.5, 8))
            r.font.color.rgb = RGBColor(0x0F, 0x4C, 0x81)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.name = "Calibri"
        r.font.size = Pt(base_size)
        r.font.color.rgb = base_color


def is_separator_row(line: str) -> bool:
    stripped = line.strip().strip("|").strip()
    if not stripped:
        return False
    return all(set(c.strip()) <= set("-:") for c in line.strip().strip("|").split("|"))


def parse_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def configure_a4_document(title_text: str, org_name: str = "SOP Maker") -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.8)
    sec.bottom_margin = Cm(1.8)
    sec.left_margin = Cm(1.8)
    sec.right_margin = Cm(1.8)
    sec.header_distance = Cm(0.9)
    sec.footer_distance = Cm(0.9)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run(f"{org_name}  |  {title_text}  |  Versão 0.1 (Preliminar)")
    hr.font.name = "Calibri"
    hr.font.size = Pt(8)
    hr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run("Documento Interno — Em Validação com a Diretoria")
    fr.font.name = "Calibri"
    fr.font.size = Pt(8)
    fr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    return doc


def add_table_to_doc(doc: Document, rows: list[list[str]], alignments: list[str], is_raci: bool = False):
    if not rows:
        return
    ncols = len(rows[0])
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    set_table_borders(table)
    font_size = 8.0 if ncols >= 9 else (8.5 if ncols >= 5 else 9.5)

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx]
        prevent_row_split(row)
        if r_idx == 0:
            repeat_header_row(row)
        for c_idx in range(ncols):
            cell_text = row_data[c_idx] if c_idx < len(row_data) else ""
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=55, bottom=55, left=(45 if ncols >= 10 else 80), right=(45 if ncols >= 10 else 80))
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (c_idx < len(alignments) and alignments[c_idx] == "center") else WD_ALIGN_PARAGRAPH.LEFT

            if r_idx == 0:
                set_cell_shading(cell, "1E293B")
                r = p.add_run(cell_text.replace("**", ""))
                r.bold = True
                r.font.name = "Calibri"
                r.font.size = Pt(font_size)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                clean_val = cell_text.replace("**", "").strip()
                if is_raci and 2 <= c_idx < ncols - 1:
                    if "?" in clean_val:
                        set_cell_shading(cell, "FEF3C7")
                    elif clean_val == "A":
                        set_cell_shading(cell, "DBEAFE")
                    elif clean_val in ("R", "R/A"):
                        set_cell_shading(cell, "DCFCE7")
                    elif r_idx % 2 == 0:
                        set_cell_shading(cell, "F8FAFC")
                elif r_idx % 2 == 0:
                    set_cell_shading(cell, "F8FAFC")
                add_inline_formatted(p, cell_text, base_size=font_size)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def convert_md_to_docx(md_path: Path, out_dir: Path, img_cache: Path, org_name: str = "SOP Maker"):
    lines = md_path.read_text(encoding="utf-8").splitlines()
    title_line = next((l[2:].strip() for l in lines if l.startswith("# ")), md_path.stem)
    doc = configure_a4_document(title_line, org_name=org_name)
    is_raci = "RACI" in md_path.name
    i = 0
    mermaid_idx = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped or stripped == "---":
            i += 1
            continue
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run(stripped[2:].strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(16)
            r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            i += 1
            continue
        if stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(stripped[3:].strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(12.5)
            r.font.color.rgb = RGBColor(0x0F, 0x4C, 0x81)
            i += 1
            continue
        if stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(stripped[4:].strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(10.5)
            r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
            i += 1
            continue
        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if m_img:
            img_file = (md_path.parent / m_img.group(2)).resolve()
            if img_file.exists():
                with Image.open(img_file) as im:
                    w_px, h_px = im.size
                target_w = 17.2
                target_h = target_w * (h_px / w_px if w_px else 1.0)
                if target_h > 19.0:
                    target_h = 19.0
                    target_w = target_h / (h_px / w_px)
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(6)
                p.add_run().add_picture(str(img_file), width=Cm(target_w))
            i += 1
            continue

        if stripped.startswith("```mermaid"):
            i += 1
            m_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                m_lines.append(lines[i])
                i += 1
            i += 1
            mermaid_idx += 1
            img_file = img_cache / f"{md_path.stem}_m{mermaid_idx}.png"
            rendered = render_mermaid_png("\n".join(m_lines), img_file)
            if rendered and rendered.exists():
                with Image.open(rendered) as im:
                    w_px, h_px = im.size
                target_w = 17.0
                target_h = target_w * (h_px / w_px if w_px else 1.0)
                if target_h > 19.0:
                    target_h = 19.0
                    target_w = target_h / (h_px / w_px)
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(6)
                p.add_run().add_picture(str(rendered), width=Cm(target_w))
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and is_separator_row(lines[i + 1]):
            header = parse_table_row(stripped)
            sep_cells = parse_table_row(lines[i + 1])
            alignments = ["center" if (c.startswith(":") and c.endswith(":")) else "left" for c in sep_cells]
            rows = [header]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(parse_table_row(lines[i]))
                i += 1
            add_table_to_doc(doc, rows, alignments, is_raci=is_raci)
            continue
        m_bul = re.match(r"^(\s*)-\s+(.*)$", line)
        if m_bul:
            indent_level = len(m_bul.group(1)) // 2
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5 + indent_level * 0.45)
            p.paragraph_format.first_line_indent = Cm(-0.25)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            add_inline_formatted(p, ("•  " if indent_level == 0 else "◦  ") + m_bul.group(2), base_size=9.5)
            i += 1
            continue
        m_num = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m_num:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            add_inline_formatted(p, f"**{m_num.group(1)}.** {m_num.group(2)}", base_size=9.5)
            i += 1
            continue
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        add_inline_formatted(p, stripped, base_size=9.5)
        i += 1

    out_docx = out_dir / f"{md_path.stem}.docx"
    doc.save(out_docx)
    print(f"Exported DOCX: {out_docx} ({out_docx.stat().st_size} bytes)")


def main():
    parser = argparse.ArgumentParser(description="Export SOP Maker Markdown docs to A4 DOCX.")
    parser.add_argument("inputs", nargs="+", help="Markdown file paths")
    parser.add_argument("--out-dir", required=True, help="Output directory for DOCX")
    parser.add_argument("--img-cache", default=".mermaid_cache", help="Cache dir for Mermaid PNGs")
    parser.add_argument("--org", default="SOP Maker", help="Organization name for document header")
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    img_cache = Path(args.img_cache).resolve()
    img_cache.mkdir(parents=True, exist_ok=True)

    for inp in args.inputs:
        convert_md_to_docx(Path(inp).resolve(), out_dir, img_cache, org_name=args.org)


if __name__ == "__main__":
    main()
