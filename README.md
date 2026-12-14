# SOP Maker

An AI-agent-driven workflow for transforming heterogeneous operational documents into standardized, distribution-ready Standard Operating Procedures (SOPs / POPs), macro process maps, SIPOC tables, and RACI matrices.

## Overview

**SOP Maker** uses a top-down, zero-assumption methodology:
- **Layer 1 — Macro / Governance:** Input inventory, gray-point/contradiction log (`G-XX`), macro process map with swimlanes, SIPOC, and phase-split RACI matrices.
- **Layer 2 — Operational (Per Area):** 9-section Standard Operating Procedures (`POP`), operational checklists, and area-specific pending-decision alerts.
- **Export Parity:** Automated A4 export from Markdown to `.docx` and `.pdf` (via headless Edge/Chrome) with native Mermaid diagram rendering.

## Project Structure

```text
├── AGENTS.md                        # Agent instructions and mandatory workflow rules
├── .agents/
│   └── skills/
│       ├── sop-incremental-ingestion/
│       │   └── SKILL.md             # Incremental input detection & sync workflow
│       └── sop-standardization/
│           ├── SKILL.md             # Top-down SOP standardization methodology
│           └── scripts/
│               ├── export_docx.py   # A4 Word (.docx) exporter
│               └── export_pdf.py    # A4 PDF exporter
├── InputFiles/                      # Place raw operational inputs (.pdf, .docx) here (gitignored)
└── docs/                            # Generated deliverables (.md, .docx, .pdf) (gitignored)
```

## Usage

1. Place operational input documents (`.pdf`, `.docx`) into `InputFiles/`.
2. Instruct your AI coding agent to ingest the inputs and generate or update the SOP suite following `AGENTS.md`.
3. Export Markdown deliverables manually if needed:

```powershell
# Export to A4 Word (.docx)
uv run --with python-docx --with requests --with pillow python ".agents\skills\sop-standardization\scripts\export_docx.py" <input.md> --out-dir "docs\docx\areas" --org "Your Organization"

# Export to A4 PDF
uv run --with requests python ".agents\skills\sop-standardization\scripts\export_pdf.py" <input.md> --out-dir "docs\pdf\areas" --org "Your Organization"
```
