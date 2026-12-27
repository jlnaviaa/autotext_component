#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_catalogs_md.py — Auditor Determinista Tier 0 (0 Tokens Cloud / 0 Tokens SLM)
para Supervisión Ultraligera de AGY sobre los 14 Catálogos Clínicos de AutoText.

Verifica en cada fichero .md (templates/catalogs/*/*.md, templates/components/*.md, templates/pages/*.md):
  1. Tamaño < 2048 bytes (< 2 KB) y frontmatter YAML válido con correspondencia 1:1 de {{variables}}.
  2. Formato estricto "Tipo oración" sin palabras en MAYÚSCULAS sostenidas no autorizadas.
  3. Inmutabilidad de nomenclatura médica/oftalmológica en MAYÚSCULAS (OD, OI, AO, PIO, LIO, OCT, CIE-10, etc.).
  4. Ortografía/tipografía clínica frecuente (alarma.Sí, NOpañuelos, Sí condicional sin tilde, tildes médicas).
  5. Pureza semántica exclusiva por catálogo (ej. 0 medicamentos fuera de 08_formulacion_medica,
     0 bloques de signos de alarma fuera de 12_signos_alarma, política A/B/C de datos personales).

Emite training_memory/supervisor_audit_report.json (< 60 líneas) para que AGY supervise al mínimo costo de tokens.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
CATALOGS_DIR = ROOT_DIR / "templates" / "catalogs"
COMPONENTS_DIR = ROOT_DIR / "templates" / "components"
PAGES_DIR = ROOT_DIR / "templates" / "pages"
REPORT_PATH = ROOT_DIR / "training_memory" / "supervisor_audit_report.json"

MAX_BYTES = 2048
MAX_BYTES_LITERAL = 16384

CATALOG_SPECS: dict[str, dict[str, Any]] = {
    "01_identificacion": {
        "order": 1,
        "title": "Identificación y contexto de atención",
        "allowed_categories": {"A", "B"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "02_anamnesis_antecedentes": {
        "order": 2,
        "title": "Motivo de consulta, enfermedad actual y antecedentes",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": True,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "03_examen_fisico": {
        "order": 3,
        "title": "Examen físico oftalmológico",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "04_paraclinicos": {
        "order": 4,
        "title": "Solicitud y lectura de paraclínicos",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "05_analisis_diagnostico": {
        "order": 5,
        "title": "Impresión diagnóstica y análisis clínico",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "06_consentimiento_informado": {
        "order": 6,
        "title": "Información de riesgos y consentimiento informado",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "07_descripcion_procedimiento": {
        "order": 7,
        "title": "Descripción quirúrgica y notas de procedimiento",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": True,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "08_formulacion_medica": {
        "order": 8,
        "title": "Formulación médica y prescripción farmacológica",
        "allowed_categories": {"A", "B"},
        "allow_drugs": True,
        "allow_intraop_agents": True,
        "allow_systemic_history": True,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "09_recomendaciones_patologia": {
        "order": 9,
        "title": "Medidas no farmacológicas y autocuidado por patología",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "10_recomendaciones_previas": {
        "order": 10,
        "title": "Recomendaciones prequirúrgicas y pre-procedimiento",
        "allowed_categories": {"A", "B"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": True,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "11_recomendaciones_posteriores": {
        "order": 11,
        "title": "Cuidados generales posoperatorios y posláser",
        "allowed_categories": {"A", "B"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "12_signos_alarma": {
        "order": 12,
        "title": "Signos de alarma y ruta de urgencias",
        "allowed_categories": {"A", "B"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": True,
        "allow_commercial_dir": False,
    },
    "13_interconsulta_remision_control": {
        "order": 13,
        "title": "Remisión, contrarreferencia, control e incapacidad",
        "allowed_categories": {"A", "B", "C"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": False,
    },
    "14_interconsulta_convenios": {
        "order": 14,
        "title": "Directorio de convenios, ópticas y rutas administrativas",
        "allowed_categories": {"A"},
        "allow_drugs": False,
        "allow_intraop_agents": False,
        "allow_systemic_history": False,
        "allow_alarm_signs": False,
        "allow_commercial_dir": True,
    },
}

MEDICAL_UPPER_ALLOWLIST = {
    # Oftalmología y óptica clínica
    "OD", "OI", "AO", "AV", "AVSC", "AVCC", "PH", "PIO", "LIO", "OCT", "OCTA",
    "RNFL", "RGC", "CCG", "CV", "YAG", "SLT", "ALT", "PRP", "LASIK", "PRK",
    "SMILE", "PTK", "EDOF", "ICL", "UV", "UVA", "UVB", "UI", "BUT", "MOE",
    "PPC", "DPAR", "PIRRLA", "LOCS", "IFIS", "DMRE", "DMAE", "GPAA", "GPAC", "GPN",
    "HTO", "OACR", "OVCR", "DR", "DVP", "EMQ", "RDP", "RDNP", "ROP", "DGM",
    "OSDI", "BSS", "OVD", "CCC", "CD", "MM", "PL", "NPL", "D", "K1", "K2",
    "PMMA", "MSICS", "SICS", "EPR", "MEM", "NOIA", "FAZ", "SRK", "SITA", "RLE", "ACD",
    "ERG", "EOG", "PEV",
    # Medicina general y farmacología clínica
    "HTA", "DM", "DM1", "DM2", "EPOC", "ERC", "IAM", "ACV", "VIH", "ASA",
    "INR", "PT", "PTT", "AINE", "VO", "IV", "IM", "SC", "PRN", "CIE", "SOAP",
    "HL7", "FHIR", "LOINC", "SNOMED", "UCUM", "CUPS", "UCI", "ECG", "EKG", "TC", "RMN", "RM", "RX", "BUN",
    "TSH", "PCR", "VSG", "TORCH", "EPA", "OFTAMOX", "CORTIOFTAL", "NEPAOFTAL",
    # Administrativos / identificación médica / estándares
    "EPS", "IPS", "ARL", "SOAT", "ADRES", "MIPRES", "PBS", "HC", "EHR",
    "MD", "PBX", "NIT", "CC", "TI", "CE", "RC", "PA", "AM", "PM", "SAS", "ID",
    # Numerales romanos
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
}

CLINICAL_CODE_PATTERNS = [
    re.compile(r"^[A-Z]\d{2,4}[A-Z0-9]?$"),          # CIE-10 (ej. H251, H000, E113, Z961)
    re.compile(r"^N\d+C\d+P\d+$"),                   # LOCS III (ej. N0C0P0, N2C1P0)
    re.compile(r"^J\d+$"),                           # Jaeger (J1..J10)
]

VAR_TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")
PERSONAL_DATA_RE = re.compile(
    r"(^|[\s_\-])(nombres?|apellidos?|paciente|documento|c[eé]dula|identificaci[oó]n|"
    r"fecha_actual|fecha_consulta|fecha_atencion)($|[\s_\-])",
    re.IGNORECASE,
)

# Fármacos ambulatorios y esquemas posológicos exclusivos de 08_formulacion_medica
OUTPATIENT_DRUG_RE = re.compile(
    r"\b(prednisolona|moxifloxacino|gatifloxacino|ciprofloxacino|tobramicina|gentamicina|"
    r"dexametasona|fluorometolona|loteprednol|nepafenaco|ketorolaco|bromfenaco|diclofenaco|"
    r"hialuronato|carboximetilcelulosa|hidroxipropilmetilcelulosa|trehalosa|polietilenglicol|"
    r"timolol|dorzolamida|brinzolamida|brimonidina|latanoprost|travoprost|bimatoprost|"
    r"tropicamida|ciclopentolato|fenilefrina|atropina|pilocarpina|ciclosporina|olopatadina|"
    r"ketotifeno|epinastina|azelastina|acetaminof[eé]n|ibuprofeno|naproxeno|meloxicam)\b",
    re.IGNORECASE,
)
DOSING_PATTERN_RE = re.compile(
    r"(\b\d+\s+gotas?\s+cada\s+\d+\s+horas?\b|\bcada\s+\d+\s+horas?\s+por\s+\d+\s+d[ií]as?\b|"
    r"\bfrascos?\s*#\s*\d+\b|\b\d+(?:[.,]\d+)?\s*%\s+soluci[oó]n\s+oft[aá]lmica\b)",
    re.IGNORECASE,
)
ALARM_BLOCK_RE = re.compile(
    r"(\bsignos\s+de\s+alarma\b|\basista\s+al\s+servicio\s+de\s+urgencias\b|"
    r"\bacudir\s+(?:de\s+inmediato\s+)?a\s+urgencias\s+si\b)",
    re.IGNORECASE,
)
COMMERCIAL_DIR_RE = re.compile(
    r"(\b[ÓO]ptica\s+(?!interferom[eé]trica|cl[ií]nica|fisiol[oó]gica)[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{2,}|\bcall\s+center\b|\bPBX\s*:)",
)

TYPO_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"[a-záéíóúñü]\.[A-ZÁÉÍÓÚÑÜ]"), "Falta espacio después de punto"),
    (re.compile(r"\bNO[a-záéíóúñü]+"), "Palabra pegada al prefijo 'NO' (ej. NOpañuelos)"),
    (re.compile(r"(?:^|[.\s])Sí\s+durante\b"), "Condicional debe escribirse 'Si' sin tilde"),
    (re.compile(r"(?:^|[.!?]\s+)Sí\s+(?:presenta|posterior|observa|nota|usted|existe|hay|tiene|persiste)\b"), "'Sí' condicional con tilde en lugar de 'Si'"),
    (re.compile(r"\bdisminuye\s+con\s+la\s+no\s+medicaci[oó]n\b", re.IGNORECASE), "Sintaxis errónea: 'disminuye con la no medicación'"),
    (re.compile(r"\bcomuniquese\b", re.IGNORECASE), "Falta tilde en 'comuníquese'"),
    (re.compile(r"\bdirijase\b", re.IGNORECASE), "Falta tilde en 'diríjase'"),
    (re.compile(r"\bparpados?\b", re.IGNORECASE), "Falta tilde en 'párpado/párpados'"),
    (re.compile(r"\bcornea\b", re.IGNORECASE), "Falta tilde en 'córnea'"),
    (re.compile(r"\bmacula\b", re.IGNORECASE), "Falta tilde en 'mácula'"),
    (re.compile(r"\bvitreo\b", re.IGNORECASE), "Falta tilde en 'vítreo'"),
    (re.compile(r"\bquirurgic[oa]s?\b", re.IGNORECASE), "Falta tilde en 'quirúrgico/a'"),
    (re.compile(r"\boftalmologic[oa]s?\b", re.IGNORECASE), "Falta tilde en 'oftalmológico/a'"),
    (re.compile(r"\bdiagnosticos?\b", re.IGNORECASE), "Falta tilde en 'diagnóstico/s'"),
    (re.compile(r"\besteril\b", re.IGNORECASE), "Falta tilde en 'estéril'"),
    (re.compile(r"\bpost-?operatori[oa]s?\b", re.IGNORECASE), "Usar forma preferida por la RAE: 'posoperatorio/a/os/as'"),
    (re.compile(r"<!--\s*Source:", re.IGNORECASE), "Comentario residual de Google Sites"),
    (re.compile(r"\.pdf\s*$", re.IGNORECASE | re.MULTILINE), "Pie residual '.pdf' de Google Sites"),
]


def parse_frontmatter(raw: str, filename: str) -> tuple[dict[str, Any], str, list[str]]:
    errors: list[str] = []
    text = raw.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return {}, text, [f"{filename}: falta bloque frontmatter YAML '---' al inicio"]

    parts = text.split("\n---\n", 1)
    if len(parts) != 2:
        if text.endswith("\n---"):
            fm_text, body = text[4:-4], ""
        else:
            return {}, text, [f"{filename}: bloque frontmatter YAML sin cierre '---'"]
    else:
        fm_text, body = parts[0][4:], parts[1].strip()

    meta: dict[str, Any] = {}
    current_list_key: str | None = None
    for lineno, line in enumerate(fm_text.splitlines(), start=2):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            if current_list_key is None:
                errors.append(f"L{lineno}: lista YAML sin clave padre")
                continue
            item_raw = stripped[2:].strip()
            if item_raw.startswith(("{", "[", '"')):
                try:
                    meta[current_list_key].append(json.loads(item_raw))
                except json.JSONDecodeError as exc:
                    errors.append(f"L{lineno}: JSON inválido en vars/sections ({exc})")
            else:
                meta[current_list_key].append(item_raw)
            continue
        if ":" in stripped:
            key, val = stripped.split(":", 1)
            key, val = key.strip(), val.strip()
            if val == "":
                meta[key] = []
                current_list_key = key
            elif val == "[]":
                meta[key] = []
                current_list_key = None
            elif val.startswith(("{", "[", '"')):
                try:
                    meta[key] = json.loads(val)
                except json.JSONDecodeError as exc:
                    errors.append(f"L{lineno}: JSON inválido en '{key}' ({exc})")
                current_list_key = None
            else:
                meta[key] = val
                current_list_key = None
        else:
            errors.append(f"L{lineno}: línea YAML no reconocida")

    return meta, body, errors


def is_allowed_uppercase_token(token: str) -> bool:
    clean = token.strip(".,;:!?()[]{}\"'«»—–-/\\%+")
    if not clean:
        return True
    # Manejar plurales de siglas como RGCs o AINEs
    if clean.endswith("s") and len(clean) >= 3 and clean[:-1] in MEDICAL_UPPER_ALLOWLIST:
        return True
    if clean in MEDICAL_UPPER_ALLOWLIST:
        return True
    for pat in CLINICAL_CODE_PATTERNS:
        if pat.match(clean):
            return True
    return False


def check_sentence_case_and_uppercase(
    text: str,
    context_label: str,
    require_sentence_start_upper: bool = True,
) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    # Quitar tokens {{variable}} para inspección léxica
    stripped_vars = VAR_TOKEN_RE.sub("{{var}}", text)

    for idx, raw_line in enumerate(stripped_vars.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        # Quitar viñeta inicial o numeral de lista
        content = re.sub(r"^([-*•]|\d+[.)])\s+", "", line).strip()
        if not content:
            continue

        # 1. Verificar inicio en mayúscula (Tipo oración), salvo fragmentos inline sin punto final o {{var}}
        if require_sentence_start_upper and not content.startswith("{{var}}"):
            first_non_punct = content.lstrip("¿¡\"'(«")
            if first_non_punct and first_non_punct[0].isalpha() and first_non_punct[0].islower():
                issues.append({
                    "type": "SENTENCE_START_LOWERCASE",
                    "loc": f"{context_label}:L{idx}",
                    "detail": f"Debe iniciar en mayúscula ('Tipo oración'): '{content[:55]}'",
                })

        # 2. Verificar palabras en MAYÚSCULAS sostenidas (>= 2 letras todas mayúsculas)
        raw_tokens = re.findall(r"\b[A-ZÁÉÍÓÚÑÜ0-9][A-ZÁÉÍÓÚÑÜa-záéíóúñü0-9/-]*\b", content)
        bad_upper: list[str] = []
        for tok in raw_tokens:
            # Dividir tokens con slash (ej. OD/OI, YAG/SLT, HTA/DM2)
            sub_tokens = [st for st in re.split(r"[/-]", tok) if st]
            for st in sub_tokens:
                letters = [c for c in st if c.isalpha()]
                if len(letters) >= 2 and all(c.isupper() for c in letters):
                    if not is_allowed_uppercase_token(st):
                        bad_upper.append(st)
        if bad_upper:
            issues.append({
                "type": "UNAUTHORIZED_UPPERCASE",
                "loc": f"{context_label}:L{idx}",
                "detail": f"Mayúsculas fuera de nomenclatura médica permitida: {sorted(set(bad_upper))}",
            })

    return issues


def resolve_openclaw_workspace() -> Path | None:
    candidates = [
        Path(r"\\NAS-760025.local\Desarrollo\Agent\OpenClaw"),
        Path(r"\\NAS-760025\Desarrollo\Agent\OpenClaw"),
        Path("/volume1/Desarrollo/Agent/OpenClaw"),
    ]
    for c in candidates:
        try:
            if c.exists():
                return c
        except Exception:
            continue
    return None


def generate_openclaw_index(openclaw_ws: Path) -> Path:
    cat_root = openclaw_ws / "catalogs"
    container_root = "/root/.openclaw/workspace"
    lines = [
        "# CATALOGS_INDEX.md — Índice de los 14 Catálogos Clínicos (Modo Zero-Exec)",
        "",
        f"Ruta base real dentro del contenedor OpenClaw: `{container_root}`",
        "Usa `read` y `write`/`edit` directamente sobre estas rutas exactas (PROHIBIDO usar `exec`):",
        "",
    ]
    total = 0
    if cat_root.exists():
        for folder in sorted(p for p in cat_root.iterdir() if p.is_dir()):
            spec = CATALOG_SPECS.get(folder.name, {})
            files = sorted(f for f in folder.glob("*.md") if not f.name.startswith("_"))
            total += len(files)
            lines.append(f"## {folder.name} — {spec.get('title', folder.name)} ({len(files)} ficheros)")
            for f in files:
                raw = f.read_text(encoding="utf-8", errors="replace")
                m_t = re.search(r'^title:\s*"?([^"\n]+)"?\s*$', raw, re.M)
                title = m_t.group(1).strip() if m_t else f.stem
                lines.append(f"- `{container_root}/catalogs/{folder.name}/{f.name}` — {title}")
            lines.append("")
    lines.insert(4, f"- **Total de ficheros `.md` activos:** {total}")
    idx_path = openclaw_ws / "CATALOGS_INDEX.md"
    idx_path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return idx_path


def audit_file(md_path: Path, base_dir: Path = ROOT_DIR) -> dict[str, Any]:
    try:
        rel = str(md_path.relative_to(base_dir)).replace("\\", "/")
    except ValueError:
        rel = str(md_path).replace("\\", "/")
    raw_bytes = md_path.read_bytes()
    size_bytes = len(raw_bytes)
    raw_text = raw_bytes.decode("utf-8", errors="replace")

    violations: list[dict[str, Any]] = []
    meta, body, fm_errors = parse_frontmatter(raw_text, md_path.name)
    for err in fm_errors:
        violations.append({"type": "FRONTMATTER_ERROR", "loc": "yaml", "detail": err})

    is_literal_source = (
        str(meta.get("source") or "").strip().lower() == "google_sites"
        or str(meta.get("literal") or "").strip().lower() == "true"
    )
    effective_max = MAX_BYTES_LITERAL if is_literal_source else MAX_BYTES
    if size_bytes >= effective_max:
        violations.append({
            "type": "MAX_SIZE_EXCEEDED",
            "loc": "file",
            "detail": f"Tamaño {size_bytes} B supera el límite de {effective_max} B",
        })

    is_page_recipe = PAGES_DIR in md_path.parents
    is_catalog_item = (CATALOGS_DIR in md_path.parents) or (md_path.parent.name in CATALOG_SPECS)
    catalog_folder = md_path.parent.name if is_catalog_item else str(meta.get("catalog") or "")

    if not meta.get("id"):
        violations.append({"type": "MISSING_META", "loc": "yaml", "detail": "Falta 'id' en frontmatter"})
    if not meta.get("title"):
        violations.append({"type": "MISSING_META", "loc": "yaml", "detail": "Falta 'title' en frontmatter"})

    category = str(meta.get("category") or "A").upper()
    if category not in {"A", "B", "C"}:
        violations.append({"type": "INVALID_CATEGORY", "loc": "yaml", "detail": f"Categoría inválida: {category}"})

    # Validar correspondencia 1:1 de variables si no es receta de página sin body
    declared_vars = meta.get("vars") or []
    declared_ids: set[str] = set()
    for v in declared_vars:
        if isinstance(v, dict) and "id" in v:
            vid = str(v["id"])
            declared_ids.add(vid)
            # Revisar defaultValue en Tipo oración si termina en punto (oración completa);
            # si es fragmento inline (sin punto final), solo validar ausencia de MAYÚSCULAS no médicas
            dv = str(v.get("defaultValue") or "").strip()
            if dv and any(c.isalpha() for c in dv):
                violations.extend(
                    check_sentence_case_and_uppercase(
                        dv,
                        f"var:{vid}",
                        require_sentence_start_upper=dv.endswith("."),
                    )
                )
            # Revisar opciones si es select/combobox (pueden ser fragmentos inline en medio de oración)
            for opt in v.get("options") or []:
                opt_s = str(opt).strip()
                if opt_s and any(c.isalpha() for c in opt_s):
                    violations.extend(
                        check_sentence_case_and_uppercase(
                            opt_s,
                            f"opt:{vid}",
                            require_sentence_start_upper=opt_s.endswith("."),
                        )
                    )

    used_ids = set(VAR_TOKEN_RE.findall(body))
    if not is_page_recipe:
        missing_decl = sorted(used_ids - declared_ids)
        unused_decl = sorted(declared_ids - used_ids)
        if missing_decl:
            violations.append({
                "type": "UNDECLARED_VARIABLES",
                "loc": "vars",
                "detail": f"Variables usadas en texto pero no declaradas en vars: {missing_decl}",
            })
        if unused_decl:
            violations.append({
                "type": "UNUSED_VARIABLES",
                "loc": "vars",
                "detail": f"Variables declaradas en vars pero no usadas en texto: {unused_decl}",
            })

    # Política de datos personales (Categoría A prohíbe nombre/documento/fecha_actual)
    if category == "A":
        for vid in (declared_ids | used_ids):
            if PERSONAL_DATA_RE.search(vid):
                violations.append({
                    "type": "PERSONAL_DATA_POLICY_VIOLATION",
                    "loc": f"var:{vid}",
                    "detail": f"Categoría A prohíbe variables de datos personales ('{vid}')",
                })

    # Validar título y cuerpo en Tipo oración + siglas médicas
    title_str = str(meta.get("title") or "").strip()
    group_str = str(meta.get("group") or "").strip()
    if title_str:
        violations.extend(check_sentence_case_and_uppercase(title_str, "title"))
    if body:
        violations.extend(check_sentence_case_and_uppercase(body, "body"))

    # Validar preferencia RAE 'posoperatorio/a/os/as' en título, grupo y opciones
    postop_re = re.compile(r"\bpost-?operatori[oa]s?\b", re.IGNORECASE)
    for label, txt in (("title", title_str), ("group", group_str)):
        m_po = postop_re.search(txt)
        if m_po:
            violations.append({
                "type": "ORTHOGRAPHY_OR_STYLE",
                "loc": label,
                "detail": f"Usar forma preferida por la RAE: 'posoperatorio/a/os/as' -> '{m_po.group(0)}'",
            })
    for v in declared_vars:
        if isinstance(v, dict):
            vid = str(v.get("id") or "")
            for opt in v.get("options") or []:
                m_po = postop_re.search(str(opt))
                if m_po:
                    violations.append({
                        "type": "ORTHOGRAPHY_OR_STYLE",
                        "loc": f"opt:{vid}",
                        "detail": f"Usar forma preferida por la RAE: 'posoperatorio/a/os/as' -> '{m_po.group(0)}'",
                    })

    # Validar erratas ortográficas/tipográficas en cuerpo y defaultValues
    combined_check_text = body + "\n" + "\n".join(
        str(v.get("defaultValue") or "") for v in declared_vars if isinstance(v, dict)
    )
    for pat, msg in TYPO_PATTERNS:
        m = pat.search(combined_check_text)
        if m:
            violations.append({
                "type": "ORTHOGRAPHY_OR_STYLE",
                "loc": "text",
                "detail": f"{msg} -> '{m.group(0)}'",
            })

    # Validar fronteras de pureza por catálogo
    if is_catalog_item:
        if catalog_folder not in CATALOG_SPECS:
            violations.append({
                "type": "UNKNOWN_CATALOG_FOLDER",
                "loc": "folder",
                "detail": f"Carpeta '{catalog_folder}' no pertenece a los 14 catálogos oficiales",
            })
        else:
            spec = CATALOG_SPECS[catalog_folder]
            meta_cat = str(meta.get("catalog") or "").strip()
            if meta_cat != catalog_folder:
                violations.append({
                    "type": "CATALOG_META_MISMATCH",
                    "loc": "yaml",
                    "detail": f"Frontmatter catalog='{meta_cat}' no coincide con carpeta '{catalog_folder}'",
                })
            if category not in spec["allowed_categories"]:
                violations.append({
                    "type": "CATALOG_CATEGORY_MISMATCH",
                    "loc": "yaml",
                    "detail": f"Categoría '{category}' no permitida en {catalog_folder} ({sorted(spec['allowed_categories'])})",
                })

            # 1. Contaminación de medicamentos fuera de 08_formulacion_medica
            if not spec["allow_drugs"]:
                m_dose = DOSING_PATTERN_RE.search(combined_check_text)
                if m_dose:
                    violations.append({
                        "type": "CROSS_CATALOG_DRUG_DOSING",
                        "loc": "purity",
                        "detail": f"Esquema posológico detectado fuera de 08_formulacion_medica: '{m_dose.group(0)}'",
                    })
                if not spec["allow_systemic_history"] and not spec["allow_intraop_agents"]:
                    m_drug = OUTPATIENT_DRUG_RE.search(combined_check_text)
                    if m_drug:
                        violations.append({
                            "type": "CROSS_CATALOG_DRUG_NAME",
                            "loc": "purity",
                            "detail": f"Medicamento '{m_drug.group(0)}' detectado fuera de 08_formulacion_medica",
                        })

            # 2. Contaminación de signos de alarma fuera de 12_signos_alarma
            if not spec["allow_alarm_signs"]:
                m_alarm = ALARM_BLOCK_RE.search(combined_check_text)
                if m_alarm:
                    violations.append({
                        "type": "CROSS_CATALOG_ALARM_SIGNS",
                        "loc": "purity",
                        "detail": f"Bloque de signos de alarma fuera de 12_signos_alarma: '{m_alarm.group(0)}'",
                    })

            # 3. Contaminación de directorio comercial fuera de 14_interconsulta_convenios
            if not spec["allow_commercial_dir"]:
                m_comm = COMMERCIAL_DIR_RE.search(combined_check_text)
                if m_comm:
                    violations.append({
                        "type": "CROSS_CATALOG_COMMERCIAL_DIR",
                        "loc": "purity",
                        "detail": f"Directorio comercial fuera de 14_interconsulta_convenios: '{m_comm.group(0)}'",
                    })

    vars_inference = str(meta.get("varsInference") or "").strip().lower()
    return {
        "file": rel,
        "catalog": catalog_folder or ("pages" if is_page_recipe else "components"),
        "size_bytes": size_bytes,
        "vars_inference": vars_inference,
        "passed": len(violations) == 0,
        "violations": violations,
    }


def collect_target_files(single_file: str = "", catalogs_only: bool = False) -> list[Path]:
    if single_file:
        p = Path(single_file)
        if not p.is_absolute():
            p = (ROOT_DIR / p).resolve()
        return [p] if p.exists() else []

    files: list[Path] = []
    if CATALOGS_DIR.exists():
        files.extend(sorted(CATALOGS_DIR.rglob("*.md")))
    if not catalogs_only:
        if COMPONENTS_DIR.exists():
            files.extend(sorted(COMPONENTS_DIR.glob("*.md")))
        if PAGES_DIR.exists():
            files.extend(sorted(PAGES_DIR.glob("*.md")))
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditor Tier 0 (0 tokens) para catálogos .md de AutoText")
    parser.add_argument("--file", default="", help="Auditar únicamente un archivo .md específico")
    parser.add_argument("--catalogs-only", action="store_true", help="Auditar solo templates/catalogs/*/*.md")
    parser.add_argument("--openclaw", action="store_true", help="Auditar Agent/OpenClaw/catalogs/ y regenerar CATALOGS_INDEX.md")
    parser.add_argument("--strict", action="store_true", help="Devolver exit code 1 si hay cualquier violación")
    parser.add_argument("--summary-json", action="store_true", help="Guardar reporte compacto para AGY Supervisor")
    args = parser.parse_args()

    base_dir = ROOT_DIR
    if args.openclaw:
        oc_ws = resolve_openclaw_workspace()
        if not oc_ws or not (oc_ws / "catalogs").exists():
            print("[WARN] Workspace OpenClaw/catalogs no accesible en este momento.")
            return 1 if args.strict else 0
        base_dir = oc_ws
        targets = sorted((oc_ws / "catalogs").rglob("*.md"))
        idx_file = generate_openclaw_index(oc_ws)
        print(f"[OPENCLAW INDEX] Actualizado -> {idx_file}")
    else:
        targets = collect_target_files(args.file, args.catalogs_only)

    results = [audit_file(p, base_dir=base_dir) for p in targets]

    failed_files = [r for r in results if not r["passed"]]
    total_violations = sum(len(r["violations"]) for r in results)

    catalog_counts: dict[str, int] = {}
    for r in results:
        catalog_counts[r["catalog"]] = catalog_counts.get(r["catalog"], 0) + 1

    pending_medgemma2 = [
        r["file"]
        for r in results
        if r.get("vars_inference") in {"tier0_pending", "auto"}
    ]

    summary = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_files_audited": len(results),
        "passed_files": len(results) - len(failed_files),
        "failed_files_count": len(failed_files),
        "violations_count": total_violations,
        "pending_medgemma2_count": len(pending_medgemma2),
        "pending_medgemma2_files": pending_medgemma2[:25],
        "max_size_bytes_observed": max((r["size_bytes"] for r in results), default=0),
        "catalog_distribution": catalog_counts,
        "failing_files": failed_files[:25],
    }

    if args.summary_json or not args.file:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"[AUDIT TIER-0] Archivos: {summary['total_files_audited']} | "
        f"OK: {summary['passed_files']} | "
        f"Fallidos: {summary['failed_files_count']} | "
        f"Violaciones: {summary['violations_count']} | "
        f"Max bytes: {summary['max_size_bytes_observed']}/{MAX_BYTES}"
    )
    for ff in failed_files[:15]:
        print(f"  [FAIL] {ff['file']} ({len(ff['violations'])} hallazgos):")
        for v in ff["violations"][:5]:
            print(f"    - [{v['type']}] ({v['loc']}) {v['detail']}")

    if args.strict and total_violations > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
