---
name: sop-standardization
description: |
  End-to-end top-down process standardization workflow for SOP Maker in PT-BR.
  Use when analyzing area inputs, producing executive macro maps (Process Map + Swimlanes, SIPOC, RACI),
  documenting per-area POPs/checklists, flagging gray points/contradictions without assumptions,
  and exporting A4-ready Word (.docx) and PDF deliverables.
---

# SOP Maker — Process Standardization & Deliverable Workflow

## Overview
Repeatable **top-down** methodology to transform heterogeneous area inputs into executive, A4-formatted process documentation in **PT-BR** (`Versão 0.1 — Preliminar`), while isolating contradictions, RACI gaps, and undefined rules (`Pontos Cinzentos`) for stakeholder resolution.

## Core Principles (Zero Assumptions)
1. **Never assume missing rules, owners, or limits:** Whenever an input has an ambiguity, contradiction across areas, or missing `Accountable (A)`, mark it explicitly (`?`, `A definir`, or `G-XX` reference) instead of inventing a rule.
2. **Executive tone in PT-BR:** Write all deliverables in clean corporate Portuguese (Brasil) using standard local terminology (`POP`, `RRT`, `NF`, `Alçada`, `Romaneio`). Never include internal AI/backend commentary, file-path references to `InputFiles`, or ASCII art boxes.
3. **Two-tier architecture (Top-Down):**
   - **Layer 1 — Macro / Gerencial:** Mapa Macro + Swimlanes por Área, SIPOC Macro, Matriz RACI por Fase, Inventário de Insumos, Pontos Cinzentos.
   - **Layer 2 — Operacional / Capacitação (per area):** POP detalhado (9-section corporate POP structure) + Checklist operacional + Alertas de pontos pendentes para retorno à área.

## A4 Formatting & Visual Standards
- **Page target:** A4 Portrait (`21.0 × 29.7 cm`, `1.8 cm` / `15–18 mm` margins).
- **Mermaid diagrams:**
  - Use `%%{init: {'theme': 'base', ...}}%%` with modern rounded cards (`rx:8,ry:8`) and phase color coding (Fase A: blue `#eff6ff`/`#3b82f6`, Fase B: teal `#f0fdfa`/`#14b8a6`, Fase C: green `#f0fdf4`/`#22c55e`, Alerts/RRT: amber dashed `#fffbeb`/`#f59e0b`).
- **Swimlanes:** Follow the `swimlane-diagram-standard` skill. For formal separated-area swimlanes (1 area = 1 full-width horizontal lane with Start/End events and Decision Gateways), render crisp PNGs via `render_swimlane.py` and embed them as `![Swimlane](./img/...)` (both `export_docx.py` and `export_pdf.py` embed local PNGs natively).
- **Tables:**
  - Keep SIPOC to **6 compact columns**; move open points to a dedicated 2-column table below.
  - Split RACI by **Fase** (max 9–12 columns per table, showing only participating areas) and replace wide text notes with numbered references (`[1]`, `[2]`) explained below.

## Step-by-Step Workflow

### 1. Ingest & Inventory (`InputFiles/`)
- Extract text from `.docx` and `.pdf` inputs without altering originals.
- Produce `docs/md/governanca/01_inventario_inputs.md` (PT-BR) with file name, area, summary, scope, key points, and coverage gaps.
- Produce `docs/md/governanca/02_pontos_cinzentos_stakeholders.md` (PT-BR) grouping contradictions, RACI gaps, missing areas, and pending business rules (`G-01`..`G-NN`).

### 2. Macro Layer (`docs/md/macro/`)
- `01_Mapa_Macro_Processos.md`: ISO-9001-adapted architecture + Mermaid Swimlanes by area + Official tools + Alignment points.
- `02_SIPOC_Macro_Areas.md`: 6-column SIPOC for Value Chain + Support Processes + Open points.
- `03_Matriz_RACI_Macro.md`: Phase-split RACI tables + numbered open definitions.

### 3. Per-Area Standardization (`docs/md/areas/`)
For each area, before generating final static PDFs:
1. Map the area's current inputs against the validated Macro RACI & SIPOC.
2. Draft the area **POP** (9 sections) + **Checklist** in PT-BR.
3. Generate an **Alertas e Pendências da Área** section/table listing every gray point, missing SLA, or handoff conflict to return to that area's leader for resolution.

### 4. Export Deliverables (`.docx` & `.pdf`)
Run the bundled scripts from workspace root:

```powershell
# Export to A4 Word (.docx)
uv run --with python-docx --with requests --with pillow python ".agents\skills\sop-standardization\scripts\export_docx.py" <input1.md> <input2.md> --out-dir <out_docx_dir>

# Export to A4 PDF (via headless Edge/Chrome)
uv run --with requests python ".agents\skills\sop-standardization\scripts\export_pdf.py" <input1.md> <input2.md> --out-dir <out_pdf_dir>
```

## Common Pitfalls
- **Word COM hangs:** Never use `Word.Application` COM automation on OneDrive-synced folders (can hang silently on lock/dialog). Always use `export_pdf.py` (HTML + headless Edge/Chrome `--print-to-pdf` with absolute paths).
- **Wide tables in A4:** Never put >12 columns in a single Markdown table; split by phase and use numbered footnotes.
