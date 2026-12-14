import argparse
import base64
import html
import re
import subprocess
import tempfile
import zlib
from pathlib import Path

import requests

EDGE_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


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


def inline_html(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+?)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(r"`([^`]+?)`", r"<code>\1</code>", escaped)
    return escaped


def is_separator_row(line: str) -> bool:
    stripped = line.strip().strip("|").strip()
    if not stripped:
        return False
    return all(set(c.strip()) <= set("-:") for c in line.strip().strip("|").split("|"))


def parse_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def md_to_html(md_path: Path, img_cache: Path, org_name: str = "SOP Maker") -> str:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), md_path.stem)
    is_raci = "RACI" in md_path.name
    body_parts = []
    i = 0
    m_idx = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue
        if stripped == "---":
            body_parts.append("<hr/>")
            i += 1
            continue
        if stripped.startswith("# "):
            body_parts.append(f"<h1>{inline_html(stripped[2:].strip())}</h1>")
            i += 1
            continue
        if stripped.startswith("## "):
            body_parts.append(f"<h2>{inline_html(stripped[3:].strip())}</h2>")
            i += 1
            continue
        if stripped.startswith("### "):
            body_parts.append(f"<h3>{inline_html(stripped[4:].strip())}</h3>")
            i += 1
            continue

        m_img = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if m_img:
            img_rel = m_img.group(2)
            img_file = (md_path.parent / img_rel).resolve()
            if img_file.exists():
                b64_img = base64.b64encode(img_file.read_bytes()).decode("ascii")
                body_parts.append(
                    f'<div class="diagram"><img src="data:image/png;base64,{b64_img}" alt="{html.escape(m_img.group(1))}" /></div>'
                )
            i += 1
            continue

        if stripped.startswith("```mermaid"):
            i += 1
            m_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                m_lines.append(lines[i])
                i += 1
            i += 1
            m_idx += 1
            png_path = img_cache / f"{md_path.stem}_m{m_idx}.png"
            rendered = render_mermaid_png("\n".join(m_lines), png_path)
            if rendered and rendered.exists():
                b64_img = base64.b64encode(rendered.read_bytes()).decode("ascii")
                body_parts.append(
                    f'<div class="diagram"><img src="data:image/png;base64,{b64_img}" /></div>'
                )
            else:
                body_parts.append("<p><em>[Diagrama não renderizado]</em></p>")
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and is_separator_row(lines[i + 1]):
            header = parse_table_row(stripped)
            sep = parse_table_row(lines[i + 1])
            aligns = ["center" if (c.startswith(":") and c.endswith(":")) else "left" for c in sep]
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(parse_table_row(lines[i]))
                i += 1

            ncols = len(header)
            dense_cls = "dense" if ncols >= 9 else ("medium" if ncols >= 5 else "")
            tbl = [f'<table class="{dense_cls}"><thead><tr>']
            for c_idx, h_cell in enumerate(header):
                al = aligns[c_idx] if c_idx < len(aligns) else "left"
                tbl.append(f'<th style="text-align:{al}">{inline_html(h_cell.replace("**", ""))}</th>')
            tbl.append("</tr></thead><tbody>")

            for r in rows:
                tbl.append("<tr>")
                for c_idx in range(ncols):
                    val = r[c_idx] if c_idx < len(r) else ""
                    al = aligns[c_idx] if c_idx < len(aligns) else "left"
                    cls = ""
                    clean = val.replace("**", "").strip()
                    if is_raci and 2 <= c_idx < ncols - 1:
                        if "?" in clean:
                            cls = "raci-q"
                        elif clean == "A":
                            cls = "raci-a"
                        elif clean in ("R", "R/A"):
                            cls = "raci-r"
                    tbl.append(f'<td class="{cls}" style="text-align:{al}">{inline_html(val)}</td>')
                tbl.append("</tr>")
            tbl.append("</tbody></table>")
            body_parts.append("".join(tbl))
            continue

        # Lists
        m_bul = re.match(r"^(\s*)-\s+(.*)$", line)
        if m_bul:
            ul_items = []
            while i < len(lines):
                m2 = re.match(r"^(\s*)-\s+(.*)$", lines[i])
                if not m2:
                    break
                indent = len(m2.group(1)) // 2
                pad = f' style="margin-left:{indent * 16}px"' if indent else ""
                ul_items.append(f"<li{pad}>{inline_html(m2.group(2))}</li>")
                i += 1
            body_parts.append("<ul>" + "".join(ul_items) + "</ul>")
            continue

        m_num = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m_num:
            ol_items = []
            while i < len(lines):
                m2 = re.match(r"^(\d+)\.\s+(.*)$", lines[i].strip())
                if not m2:
                    break
                ol_items.append(f"<li>{inline_html(m2.group(2))}</li>")
                i += 1
            body_parts.append("<ol>" + "".join(ol_items) + "</ol>")
            continue

        body_parts.append(f"<p>{inline_html(stripped)}</p>")
        i += 1

    css = """
    @page { size: A4 portrait; margin: 16mm 15mm 16mm 15mm; }
    * { box-sizing: border-box; }
    body { font-family: 'Segoe UI', Calibri, Arial, sans-serif; color: #1e293b; font-size: 9.5pt; line-height: 1.42; margin: 0; }
    .doc-header { display: flex; justify-content: space-between; font-size: 7.5pt; color: #64748b; border-bottom: 1px solid #cbd5e1; padding-bottom: 4px; margin-bottom: 10px; }
    h1 { font-size: 15pt; color: #0f172a; margin: 4px 0 8px 0; }
    h2 { font-size: 11.5pt; color: #0f4c81; margin: 12px 0 5px 0; border-bottom: 1px solid #e2e8f0; padding-bottom: 2px; page-break-after: avoid; }
    h3 { font-size: 10pt; color: #1e293b; margin: 9px 0 4px 0; page-break-after: avoid; }
    p { margin: 3px 0 5px 0; }
    ul, ol { margin: 3px 0 6px 0; padding-left: 18px; }
    li { margin: 2px 0; }
    hr { border: none; border-top: 1px solid #e2e8f0; margin: 8px 0; }
    code { font-family: Consolas, monospace; font-size: 8.5pt; color: #0f4c81; background: #f1f5f9; padding: 1px 3px; border-radius: 3px; }
    .diagram { text-align: center; margin: 6px 0 10px 0; page-break-inside: avoid; }
    .diagram img { max-width: 100%; max-height: 185mm; height: auto; }
    table { width: 100%; border-collapse: collapse; margin: 5px 0 10px 0; font-size: 8.5pt; page-break-inside: auto; }
    table.medium { font-size: 8pt; }
    table.dense { font-size: 7.2pt; }
    thead { display: table-header-group; }
    tr { page-break-inside: avoid; }
    th { background: #1e293b; color: #ffffff; font-weight: 600; padding: 4px 5px; border: 1px solid #334155; }
    td { padding: 4px 5px; border: 1px solid #cbd5e1; vertical-align: middle; }
    tbody tr:nth-child(even) { background: #f8fafc; }
    td.raci-a { background: #dbeafe !important; font-weight: 600; color: #1e3a8a; }
    td.raci-r { background: #dcfce7 !important; font-weight: 600; color: #14532d; }
    td.raci-q { background: #fef3c7 !important; font-weight: 600; color: #92400e; }
    """
    return (
        f"<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title><style>{css}</style></head><body>"
        f"<div class='doc-header'><span>{html.escape(org_name)}</span><span>{html.escape(title)} · Versão 0.1 (Preliminar)</span></div>"
        + "\n".join(body_parts)
        + "</body></html>"
    )


def html_to_pdf(html_content: str, out_pdf: Path):
    browser = EDGE_PATH if Path(EDGE_PATH).exists() else CHROME_PATH
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(html_content)
        tmp_path = Path(tmp.name)
    try:
        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            tmp_path.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        tmp_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Export SOP Maker Markdown docs to A4 PDF.")
    parser.add_argument("inputs", nargs="+", help="Markdown file paths")
    parser.add_argument("--out-dir", required=True, help="Output directory for PDFs")
    parser.add_argument("--img-cache", default=".mermaid_cache", help="Cache dir for Mermaid PNGs")
    parser.add_argument("--org", default="SOP Maker", help="Organization name for document header")
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    img_cache = Path(args.img_cache).resolve()
    img_cache.mkdir(parents=True, exist_ok=True)

    for inp in args.inputs:
        md_path = Path(inp).resolve()
        html_str = md_to_html(md_path, img_cache, org_name=args.org)
        out_pdf = (out_dir / f"{md_path.stem}.pdf").resolve()
        html_to_pdf(html_str, out_pdf)
        print(f"Exported PDF: {out_pdf} ({out_pdf.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
