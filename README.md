# SOP Maker

**SOP Maker** es un flujo de trabajo automatizado por agentes de IA que convierte documentos operativos heterogéneos y **no estructurados** en **Procedimientos Operativos Estándar (SOP / POP)**, mapas macro de procesos, matrices **SIPOC** y matrices **RACI** alineados con los principios de **Ingeniería Industrial** y la norma **ISO 9001:2015** (Cláusulas 4.4 y 7.5).

---

## Arquitectura del Proceso (Data Pipeline + ISO 9001)

El sistema combina prácticas modernas de **ingeniería y gobernanza de datos** con metodología **Top-Down** de estandarización industrial:

### 1. Zona Raw / Data Lake de Insumos (`InputFiles/`)
- Actúa como **Landing Zone** (capa *Bronze/Raw*) donde se depositan fuentes **no estructuradas** y **semi-estructuradas** en múltiples formatos (`.pdf`, `.docx`, minutas, instructivos dispersos, notas de área).
- **Inmutabilidad de origen:** los archivos originales en `InputFiles/` son de solo lectura; la extracción de texto se realiza hacia memoria/archivos temporales para preservar la integridad de la fuente.

### 2. Ingesta Incremental y Linaje Documental (ETL / ELT)
Orquestado por el skill `sop-incremental-ingestion`:
- **Detección de deltas:** compara el contenido de `InputFiles/` contra el catálogo maestro (`docs/md/governanca/01_inventario_inputs.md`) para procesar únicamente insumos nuevos o no catalogados.
- **Data Lineage & Inventario:** registra cada fuente con su área principal, alcance, resumen y puntos clave, manteniendo trazabilidad completa y matriz de cobertura vs. brechas (*coverage gaps*).
- **Calidad de datos y Cero Supuestos (*Zero Assumptions*):** las ambigüedades, reglas faltantes, SLAs no definidos o contradicciones entre áreas nunca se inventan; se registran como **hallazgos de gobernanza** (`G-XX` en `02_pontos_cinzentos_stakeholders.md` y Sección 9 del POP correspondiente) para validación de los dueños de proceso.

### 3. Transformación Top-Down (ISO 9001:2015)
Orquestado por el skill `sop-standardization`:
- **Capa 1 — Macro / Gerencial (`docs/md/macro/`):**
  - **Mapa Macro de Procesos:** arquitectura adaptada a **ISO 9001** (enfoque basado en procesos: procesos estratégicos, cadena de valor y soporte) con diagramas **Swimlane** interfuncionales (BPMN 2.0).
  - **SIPOC Macro:** definición estructurada de *Suppliers, Inputs, Process, Outputs, Customers* por cadena de valor y soporte.
  - **Matriz RACI por Fase:** asignación explícita de responsabilidades (*Responsible, Accountable, Consulted, Informed*) dividida por fases operativas y sin sobrecarga de columnas.
- **Capa 2 — Operacional / Capacitación (`docs/md/areas/`):**
  - **POPs (Procedimientos Operativos Estándar):** esquema canónico corporativo de **9 secciones** por área, con flujo operativo, reglas de negocio, controles, **checklists** verificables y alertas pendientes para cierre con el líder del área.

### 4. Capa Gold / Distribución Multiformato (`docs/`)
- **Single Source of Truth en Markdown** (`docs/md/`): contenido limpio, listo para distribución corporativa (sin meta-comentarios ni rutas internas).
- **Paridad de exportación A4:** cada `.md` creado o actualizado se compila automáticamente a:
  - **Word editable (`.docx`)** mediante `export_docx.py` (formato A4, tablas con repetición de encabezados, semaforización RACI y renderizado de diagramas Mermaid).
  - **PDF de distribución (`.pdf`)** mediante `export_pdf.py` (HTML/CSS A4 vía Edge/Chrome headless).

---

## Estructura del Repositorio

```text
├── AGENTS.md                                # Reglas obligatorias y estándares del agente
├── .agents/
│   └── skills/
│       ├── sop-incremental-ingestion/
│       │   └── SKILL.md                     # Flujo de ingesta incremental y sincronización
│       └── sop-standardization/
│           ├── SKILL.md                     # Metodología Top-Down ISO 9001 y estándares A4
│           └── scripts/
│               ├── export_docx.py           # Exportador Markdown -> DOCX A4
│               └── export_pdf.py            # Exportador Markdown -> PDF A4
├── InputFiles/                              # Zona Raw de insumos (.pdf, .docx) [gitignored]
└── docs/                                    # Entregables generados (.md, .docx, .pdf) [gitignored]
```

> **Nota de privacidad:** `InputFiles/`, `docs/` y `.mermaid_cache/` están excluidos en `.gitignore` para evitar la publicación de datos operativos internos o información sensible.

---

## Uso Rápido

1. Coloca los documentos operativos de entrada (`.pdf`, `.docx`) en `InputFiles/`.
2. Solicita al agente ejecutar la ingesta incremental siguiendo `AGENTS.md` para actualizar el inventario, los `Pontos Cinzentos`, el mapa macro y los POPs impactados.
3. Si necesitas exportar manualmente algún entregable Markdown a `.docx` o `.pdf`:

```powershell
# Exportar a Word A4 (.docx)
uv run --with python-docx --with requests --with pillow python ".agents\skills\sop-standardization\scripts\export_docx.py" <archivo.md> --out-dir "docs\docx\areas" --org "Nombre de tu Organización"

# Exportar a PDF A4 (.pdf)
uv run --with requests python ".agents\skills\sop-standardization\scripts\export_pdf.py" <archivo.md> --out-dir "docs\pdf\areas" --org "Nombre de tu Organización"
```
