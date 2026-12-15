---
name: sop-incremental-ingestion
description: |
  Incremental data ingestion workflow for SOP Maker. Use whenever new files are added to InputFiles/
  or new operational inputs are provided: detects uncataloged inputs against docs/md/governanca/01_inventario_inputs.md,
  summarizes them in the exact inventory format, updates docs/md/governanca/02_pontos_cinzentos_stakeholders.md,
  updates impacted macro/area processes or creates new 9-section POPs without internal meta-comments,
  exports A4 .docx and .pdf deliverables, and reports the status of every process (unchanged, changed, or newly generated).
---

# SOP Maker — Incremental Input Ingestion & Process Sync

## When to Use
Activate this skill (alongside `sop-standardization`) whenever new files are placed in `InputFiles/` or the user requests ingesting new operational documents into the SOP Maker process suite.

## Step-by-Step Procedure

### 1. Capture Raw Text Inputs & Detect Uncataloged Inputs
- **Raw text inputs (WhatsApp, Slack, E-mail, meeting notes):** Whenever the user pastes operational feedback or conversations directly in chat, save the verbatim text first into a new file in `InputFiles/` named `YYYY-MM-DD_Titulo_Corto_Descriptivo.md` (using the date of the feedback/conversation).
- List all files in `InputFiles/`.
- Read `docs/md/governanca/01_inventario_inputs.md` and compare filenames against `1. Matriz Resumo dos Arquivos`.
- Isolate only the files not yet cataloged.

### 2. Extract & Read New Inputs (Read-Only on Originals)
- Never modify original files in `InputFiles/`.
- Extract text from new `.pdf` or `.docx` files into temporary scratch files (e.g., via `uv run --with pypdf` or `python-docx`).
- Read the full extracted content to capture all channels, SLAs, roles, checklists, rules, and contradictions.

### 3. Update `docs/md/governanca/01_inventario_inputs.md`
Append each new file in the **exact** existing PT-BR format:
1. Add numbered rows to `1. Matriz Resumo dos Arquivos` (`# | Arquivo | Tipo | Área Principal | Papel Atual`).
2. Add numbered subsections to `2. Detalhamento por Documento` (`Área`, `Resumo`, `Alcance`, `Pontos-chave`).
3. Update `3. Mapa de Cobertura Atual vs. Lacunas` if previously missing areas now have documentation.

### 4. Update `docs/md/governanca/02_pontos_cinzentos_stakeholders.md`
- Compare the new inputs against existing rules, channels, SLAs, and RACI definitions.
- Add new contradictions or ambiguities as `G-XX` entries (never invent or silently resolve conflicting rules).
- Update existing `G-XX` items (e.g., `G-01`, `G-04`, `G-14`, `G-16`) if new documents narrow a gap or add a new variant.

### 5. Update Existing Processes & Create New POPs
Review every document in `docs/md/macro/` and `docs/md/areas/`:
- **Keep unchanged** any process not affected by the new inputs.
- **Update** only impacted macro docs (`docs/md/macro/01_Mapa_Macro_Processos.md`, `docs/md/macro/02_SIPOC_Macro_Areas.md`, `docs/md/macro/03_Matriz_RACI_Macro.md`) and impacted area POPs (`docs/md/areas/POP-*.md`).
- **Create new POPs** (`docs/md/areas/POP-<AREA>-001_<Nome>.md`) following the 9-section corporate template when new inputs cover a previously undocumented area/process.

> [!IMPORTANT]
> **Clean Deliverable Rule:** Never write internal meta-comments, changelog annotations (e.g., *"actualizado según archivo X"*, *"nueva generación"*), or references to `InputFiles/` inside generated `.md` files. All generated files must be clean, distribution-ready corporate PT-BR.

### 6. Export Deliverables (`.docx` & `.pdf`)
Run the bundled export scripts from `.agents/skills/sop-standardization/scripts/` for every created or modified `.md` file:

```powershell
# Governance docs (01_inventario_inputs.md, 02_pontos_cinzentos_stakeholders.md)
uv run --with python-docx --with requests --with pillow python ".agents\skills\sop-standardization\scripts\export_docx.py" <files> --out-dir "docs\docx\governanca"
uv run --with requests python ".agents\skills\sop-standardization\scripts\export_pdf.py" <files> --out-dir "docs\pdf\governanca"

# Macro docs
uv run --with python-docx --with requests --with pillow python ".agents\skills\sop-standardization\scripts\export_docx.py" <files> --out-dir "docs\docx\macro"
uv run --with requests python ".agents\skills\sop-standardization\scripts\export_pdf.py" <files> --out-dir "docs\pdf\macro"

# Area POPs
uv run --with python-docx --with requests --with pillow python ".agents\skills\sop-standardization\scripts\export_docx.py" <files> --out-dir "docs\docx\areas"
uv run --with requests python ".agents\skills\sop-standardization\scripts\export_pdf.py" <files> --out-dir "docs\pdf\areas"
```

### 7. Sync Deliverables to Google Drive (`Gaia360 / POP`)
When the user confirms syncing updated deliverables to Google Drive (using the `gdrive` plugin CLI):
- Target the `Gaia360 / POP` folder tree (`md/`, `docx/`, `pdf/`, each with `governanca/`, `macro/`, `areas/`).
- List each target folder first with `gdrive --json readonly ls <FOLDER_ID>`.
- For files that already exist by exact name, update **in-place** (`gdrive mutate update <FILE_ID> <local_path>`) to preserve Drive IDs, links, and permissions; for brand-new files, use `gdrive mutate upload <local_path> --parent <FOLDER_ID>`.
- If the Drive API returns `RATE_LIMIT_EXCEEDED` during bulk updates, retry with backoff (e.g., `15s` increments) until all modified `.md`, `.docx`, and `.pdf` files are synced.

### 8. Final Report to the User
In your final chat response (not inside the files), list:
1. Summary of the new inputs added to `docs/md/governanca/01_inventario_inputs.md`.
2. **Every** process in the repository (Macro + all Area POPs) explicitly classified as:
   - **Maintained unchanged** (*se mantuvo igual*)
   - **Updated** (bullet summary of what changed)
   - **Newly generated** (scope of the new POP)
