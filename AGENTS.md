# SOP Maker — Agent Instructions

## Mandatory Workflows

1. **Incremental Input Ingestion:**
   Whenever new files are added to `InputFiles/`, or the user pastes operational feedback/conversations (WhatsApp, Slack, e-mail) or asks to ingest new data, you **MUST** read and follow:
   - `.agents/skills/sop-incremental-ingestion/SKILL.md`
   - `.agents/skills/sop-standardization/SKILL.md`

2. **Core Standards (Non-Negotiable):**
   - **Zero Assumptions:** Never invent missing owners, financial limits, SLAs, or rules. Log ambiguities and contradictions in `docs/md/governanca/02_pontos_cinzentos_stakeholders.md` (`G-XX`) and in Section 9 (`Alertas e Pontos para Definição da Área`) of the corresponding POP.
   - **Distribution-Ready Deliverables (PT-BR):** All documents in `docs/` must be written in clean corporate Portuguese (Brasil). Never include AI meta-comments, change annotations, or internal `InputFiles/` path references inside generated files.
   - **Export Parity:** Every created or modified `.md` deliverable must be exported to both `.docx` and `.pdf` using `export_docx.py` and `export_pdf.py` from `.agents/skills/sop-standardization/scripts/`.
   - **Process Audit Report:** At the end of every ingestion run, list **all** processes (Macro + all Area POPs) in the chat response and confirm for each whether it stayed unchanged, what changed, or if it is newly generated.
