#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
infer_vars_medgemma2.py — Motor de Inferencia Automática de Variables Clínicas
con MedGemma 2 (LEGION :11434, Structured Outputs) + Fallback Heurístico Tier 0 (HP-ENVY).

Reemplaza la necesidad de un CRUD manual de variables: el médico escribe o edita texto
clínico natural y este motor deduce `{{variables}}` tipadas (`select`, `combobox`, `number`,
`text`, `textarea`, `date`), pares bilaterales `OD | OI`, valores predeterminados inline
y valida 5 puertas deterministas (`audit_catalogs_md.py`) a 0 tokens cloud.

Modos CLI:
  --draft "<texto|ruta>" --catalog <01..14> --id <slug> --title "<título>"
  --file <ruta.md>
  --catalog <01..14>           (sin --draft: re-infiere bajo demanda fichas del catálogo)
  --refine-pending             (refina en lote fichas marcadas `varsInference: tier0_pending` / `auto`)
  --dry-run | --yes | --tier0-only | --ollama-url <url> | --model <modelo>
"""

from __future__ import annotations

import argparse
import copy
import difflib
import json
import os
import re
import sys
import tempfile
import unicodedata
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from audit_catalogs_md import (  # noqa: E402
    CATALOG_SPECS,
    CATALOGS_DIR,
    PERSONAL_DATA_RE,
    VAR_TOKEN_RE,
    audit_file,
    is_allowed_uppercase_token,
    parse_frontmatter,
    resolve_openclaw_workspace,
)
from curate_catalogs_openclaw import (  # noqa: E402
    CATALOG_PURITY_INSTRUCTIONS,
    DEFAULT_MODELS,
    deterministic_tier0_clean,
    pick_available_model,
)
from fhir_mapper import (  # noqa: E402
    ALLOWED_FHIR_RESOURCES,
    CATALOG_FHIR_SPECS,
    build_fhir_r4_bundle,
    extract_icd10_codes,
    infer_variable_fhir_descriptor,
)

CANONICAL_VARS_PATH = ROOT_DIR / "templates" / "variables_canonical.json"
GOLD_DATASET_PATH = ROOT_DIR / "training_memory" / "var_inference_gold.jsonl"
LEARNED_PREFERENCES_PATH = ROOT_DIR / "training_memory" / "learned_preferences.json"

ALLOWED_VAR_TYPES = {"text", "textarea", "select", "combobox", "number", "date"}

VARIABLE_INFERENCE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "body": {"type": "string"},
        "variables": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "label": {"type": "string"},
                    "type": {
                        "type": "string",
                        "enum": ["text", "textarea", "select", "combobox", "number", "date"],
                    },
                    "defaultValue": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "placeholder": {"type": "string"},
                    "fhirResource": {
                        "type": "string",
                        "enum": sorted(ALLOWED_FHIR_RESOURCES),
                    },
                    "fhirPath": {"type": "string"},
                },
                "required": ["id", "label", "type", "defaultValue"],
            },
        },
    },
    "required": ["body", "variables"],
}

BUILTIN_CANONICAL_FALLBACK: dict[str, dict[str, Any]] = {
    "ojo": {
        "id": "ojo",
        "label": "Lateralidad",
        "type": "select",
        "defaultValue": "ojo derecho",
        "options": ["ojo derecho", "ojo izquierdo", "ambos ojos"],
    },
    "lente_intraocular": {
        "id": "lente_intraocular",
        "label": "Lente intraocular (LIO)",
        "type": "combobox",
        "defaultValue": "monofocal",
        "options": [
            "monofocal",
            "monofocal tórico",
            "de visión extendida",
            "de visión extendida tórico",
            "de visión continua",
            "de visión continua tórico",
        ],
    },
    "poder_lio": {
        "id": "poder_lio",
        "label": "Poder del LIO (D)",
        "type": "number",
        "defaultValue": "21.0",
    },
    "seguimiento": {
        "id": "seguimiento",
        "label": "Tiempo de seguimiento",
        "type": "select",
        "defaultValue": "1 mes",
        "options": ["24 horas", "7 días", "15 días", "1 mes", "3 meses", "6 meses", "1 año"],
    },
    "dias_incapacidad": {
        "id": "dias_incapacidad",
        "label": "Días de incapacidad",
        "type": "number",
        "defaultValue": "15",
    },
    "pio_od": {
        "id": "pio_od",
        "label": "PIO OD (mmHg)",
        "type": "number",
        "defaultValue": "14",
    },
    "pio_oi": {
        "id": "pio_oi",
        "label": "PIO OI (mmHg)",
        "type": "number",
        "defaultValue": "14",
    },
    "energia_mj": {
        "id": "energia_mj",
        "label": "Energía (mJ)",
        "type": "number",
        "defaultValue": "1.5",
    },
    "cantidad_disparos": {
        "id": "cantidad_disparos",
        "label": "Cantidad de disparos",
        "type": "number",
        "defaultValue": "20",
    },
}


def resolve_ollama_url_for_inference(explicit_url: str = "") -> str | None:
    """Resuelve Ollama priorizando LEGION desde HP-ENVY (ping rápido de 2 s)."""
    candidates: list[str] = []
    if explicit_url:
        candidates.append(explicit_url.rstrip("/"))
    if os.environ.get("OLLAMA_URL"):
        candidates.append(os.environ["OLLAMA_URL"].rstrip("/"))
    candidates.extend([
        "http://LEGION:11434",
        "http://192.168.0.212:11434",
        "http://127.0.0.1:11434",
        "http://localhost:11434",
    ])
    seen: set[str] = set()
    for base in candidates:
        if base in seen:
            continue
        seen.add(base)
        try:
            req = urllib.request.Request(f"{base}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                if resp.status == 200:
                    return base
        except Exception:
            continue
    return None


def load_canonical_registry(registry_path: Path | None = None) -> dict[str, Any]:
    """Carga templates/variables_canonical.json o lo construye en memoria si aún no existe."""
    path = registry_path or CANONICAL_VARS_PATH
    data: dict[str, Any] = {"priorityPromptSummary": [], "variables": {}}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            data = {"priorityPromptSummary": [], "variables": {}}
    else:
        try:
            from scripts.build_canonical_vars import build_canonical_registry

            data = build_canonical_registry(CATALOGS_DIR)
        except Exception:
            pass

    merged_vars = copy.deepcopy(BUILTIN_CANONICAL_FALLBACK)
    for vid, vdef in (data.get("variables") or {}).items():
        if isinstance(vdef, dict):
            merged_vars[vid] = vdef

    summary = list(data.get("priorityPromptSummary") or [])
    seen_summary_ids = {str(item.get("id")) for item in summary if isinstance(item, dict) and item.get("id")}
    for core_id, core_def in BUILTIN_CANONICAL_FALLBACK.items():
        if core_id not in seen_summary_ids:
            summary.append(
                {k: v for k, v in core_def.items() if k in {"id", "label", "type", "defaultValue", "options"}}
            )
            seen_summary_ids.add(core_id)

    return {
        "priorityPromptSummary": summary[:30],
        "variables": merged_vars,
        "alias_map": dict(data.get("alias_map") or {}),
    }


def load_gold_examples(gold_path: Path | None = None) -> list[dict[str, Any]]:
    """Carga ejemplos válidos desde training_memory/var_inference_gold.jsonl."""
    path = gold_path or GOLD_DATASET_PATH
    if not path.exists():
        return []
    examples: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("input_draft") and "expected_body" in obj:
            examples.append(obj)
    return examples


def select_fewshot_examples(
    catalog_id: str,
    max_examples: int = 2,
    gold_path: Path | None = None,
    exclude_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Selecciona hasta max_examples priorizando el mismo catálogo y luego 1 positivo/1 negativo."""
    if max_examples <= 0:
        return []
    all_ex = load_gold_examples(gold_path)
    if not all_ex:
        return []
    selected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    blocked_ids = {str(x) for x in (exclude_ids or set()) if x}

    def _add(ex: dict[str, Any]) -> None:
        eid = str(ex.get("id") or "")
        if len(selected) >= max_examples or (eid and (eid in seen_ids or eid in blocked_ids)):
            return
        if eid:
            seen_ids.add(eid)
        selected.append(ex)

    for ex in all_ex:
        if str(ex.get("catalog") or "") == catalog_id:
            _add(ex)
    if len(selected) < max_examples:
        for ex in all_ex:
            if not ex.get("is_negative_control"):
                _add(ex)
                break
    if len(selected) < max_examples:
        for ex in all_ex:
            if ex.get("is_negative_control"):
                _add(ex)
                break
    return selected[:max_examples]


def format_fewshot_messages(examples: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Formatea ejemplos gold como pares user/assistant para /api/chat."""
    msgs: list[dict[str, str]] = []
    for ex in examples:
        payload = {
            "body": str(ex.get("expected_body") or ""),
            "variables": list(ex.get("expected_vars") or []),
        }
        msgs.append({"role": "user", "content": str(ex.get("input_draft") or "").strip()})
        msgs.append({"role": "assistant", "content": json.dumps(payload, ensure_ascii=False)})
    return msgs


def load_learned_preferences(prefs_path: Path | None = None) -> dict[str, Any]:
    """Carga learned_preferences.json (si existe) con defaults seguros."""
    path = prefs_path or LEARNED_PREFERENCES_PATH
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _resolve_catalog_policy(prefs: dict[str, Any], catalog_id: str) -> str:
    policies = prefs.get("catalog_variable_policies")
    if not isinstance(policies, dict):
        return ""
    num = catalog_id.split("_", 1)[0]
    if num in policies:
        return str(policies[num])
    if catalog_id in policies:
        return str(policies[catalog_id])
    if num.isdigit() and 1 <= int(num) <= 7 and "01..07" in policies:
        return str(policies["01..07"])
    return ""


def record_feedback(
    md_path: Path,
    *,
    prefs_path: Path | None = None,
    gold_path: Path | None = None,
    notes: str = "",
    append_gold: bool = False,
    source_draft: str = "",
) -> dict[str, Any]:
    """Registra mejoras curadas de una ficha .md en learned_preferences.json (y opcionalmente var_inference_gold.jsonl)."""
    if not md_path.exists():
        return {"ok": False, "error": f"Archivo no encontrado: {md_path}"}
    raw = md_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    meta, body, fm_errors = parse_frontmatter(raw, md_path.name)
    if fm_errors:
        return {"ok": False, "error": "; ".join(fm_errors)}

    catalog_id = str(meta.get("catalog") or md_path.parent.name).strip()
    title = str(meta.get("title") or md_path.stem).strip()
    category = str(meta.get("category") or "A").strip().upper()
    vars_list = [v for v in (meta.get("vars") or []) if isinstance(v, dict) and v.get("id")]

    p_path = prefs_path or LEARNED_PREFERENCES_PATH
    prefs = load_learned_preferences(p_path)
    if not prefs:
        prefs = {
            "schema_version": "2.0.0",
            "agent_name": "medgemma2-var-inference",
            "total_user_improvements_learned": 0,
            "learned_variable_defaults": {},
            "learned_select_options": {},
            "feedback_history": [],
        }

    defaults = prefs.setdefault("learned_variable_defaults", {})
    select_opts = prefs.setdefault("learned_select_options", {})
    history = prefs.setdefault("feedback_history", [])

    for v in vars_list:
        vid = str(v["id"]).strip()
        defaults[vid] = {
            "label": str(v.get("label") or _humanize_id(vid)).strip(),
            "type": str(v.get("type") or "text").strip(),
            "defaultValue": str(v.get("defaultValue") or "").strip(),
        }
        if isinstance(v.get("options"), list) and v["options"]:
            existing_o = list(select_opts.get(vid) or [])
            for opt in v["options"]:
                opt_s = str(opt).strip()
                if opt_s and opt_s not in existing_o:
                    existing_o.append(opt_s)
            select_opts[vid] = existing_o

    timestamp = datetime.now().isoformat(timespec="seconds")
    history.append(
        {
            "timestamp": timestamp,
            "file": str(md_path.name),
            "catalog": catalog_id,
            "vars_count": len(vars_list),
            "notes": notes.strip(),
            "appended_gold": bool(append_gold),
        }
    )
    prefs["total_user_improvements_learned"] = int(prefs.get("total_user_improvements_learned") or 0) + 1
    prefs["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    p_path.parent.mkdir(parents=True, exist_ok=True)
    p_path.write_text(json.dumps(prefs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    gold_id = ""
    if append_gold:
        g_path = gold_path or GOLD_DATASET_PATH
        cat_num = catalog_id.split("_", 1)[0]
        gold_id = sanitize_var_id(f"feedback_{cat_num}_{md_path.stem}")
        draft_text = source_draft.strip() or body.strip()
        new_rec = {
            "id": gold_id,
            "use_case": "FEEDBACK",
            "catalog": catalog_id,
            "category": category,
            "is_negative_control": len(vars_list) == 0,
            "title": title,
            "input_draft": draft_text,
            "expected_body": body.strip(),
            "expected_vars": vars_list,
            "must_not_create_vars": [],
            "notes": notes.strip() or "Ejemplo curado vía --record-feedback",
        }
        kept_lines: list[str] = []
        if g_path.exists():
            for ln in g_path.read_text(encoding="utf-8", errors="replace").splitlines():
                if not ln.strip():
                    continue
                try:
                    existing_obj = json.loads(ln)
                    if isinstance(existing_obj, dict) and existing_obj.get("id") == gold_id:
                        continue
                except json.JSONDecodeError:
                    pass
                kept_lines.append(ln.strip())
        kept_lines.append(json.dumps(new_rec, ensure_ascii=False))
        g_path.parent.mkdir(parents=True, exist_ok=True)
        g_path.write_text("\n".join(kept_lines) + "\n", encoding="utf-8")

    return {
        "ok": True,
        "prefs_path": str(p_path),
        "total_improvements": prefs["total_user_improvements_learned"],
        "vars_recorded": len(vars_list),
        "gold_id": gold_id,
    }


def sanitize_var_id(raw_id: str) -> str:
    """Convierte un identificador arbitrario a snake_case ASCII válido (`[a-z][a-z0-9_]*`)."""
    norm = unicodedata.normalize("NFKD", str(raw_id or "")).encode("ascii", "ignore").decode("ascii")
    norm = re.sub(r"[^a-zA-Z0-9_]+", "_", norm.lower()).strip("_")
    norm = re.sub(r"_+", "_", norm)
    if not norm:
        return "variable_clinica"
    if not norm[0].isalpha():
        norm = f"var_{norm}"
    return norm[:48]


def _humanize_id(var_id: str) -> str:
    parts = [p for p in var_id.split("_") if p]
    out: list[str] = []
    for p in parts:
        up = p.upper()
        if is_allowed_uppercase_token(up) and len(up) <= 5:
            out.append(up)
        else:
            out.append(p)
    label = " ".join(out)
    return label[0].upper() + label[1:] if label else var_id


def _normalize_inline_value(value: str) -> str:
    """Aplica regla de minúscula inline cuando el valor no es oración completa ni sigla médica."""
    val = re.sub(r"\s+", " ", str(value or "")).strip()
    if not val:
        return ""
    # Limpiar palabras en MAYÚSCULAS sostenidas no médicas dentro de la opción
    def _fix_upper(m: re.Match[str]) -> str:
        tok = m.group(0)
        letters = [c for c in tok if c.isalpha()]
        if len(letters) >= 2 and all(c.isupper() for c in letters):
            return tok if is_allowed_uppercase_token(tok) else tok.lower()
        return tok

    val = re.sub(r"\b[A-ZÁÉÍÓÚÑÜ0-9_/-]{2,}\b", _fix_upper, val)

    # Si termina en punto, es oración completa -> iniciar en mayúscula
    if val.endswith("."):
        return val[0].upper() + val[1:] if val[0].isalpha() else val

    # Fragmento inline: preservar siglas médicas al inicio (OD, OI, LIO, H250, etc.), bajar palabras comunes
    first_tok = re.split(r"[\s,;:()/-]+", val, maxsplit=1)[0]
    if first_tok and is_allowed_uppercase_token(first_tok):
        return val
    # Si inicia con mayúscula seguida de minúsculas (ej. "Ojo derecho" -> "ojo derecho"), normalizar si es término común
    common_inline_starts = (
        "ojo ", "ambos ", "lente ", "monofocal", "trifocal", "rango ", "control ",
        "cirugía", "procedimiento", "paciente ", "derecho", "izquierdo", "bilateral",
        "mañana", "tarde", "noche", "día", "días", "semana", "semanas", "mes", "meses",
        "año", "años", "hora", "horas", "gota", "gotas", "frasco", "frascos",
    )
    if val[0].isupper() and val.lower().startswith(common_inline_starts):
        return val[0].lower() + val[1:]
    return val


def _infer_single_var_from_id(
    var_id: str,
    canonical_vars: dict[str, dict[str, Any]],
    existing_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Construye una definición TemplateVariable determinista para un `var_id`."""
    if var_id in existing_map:
        return copy.deepcopy(existing_map[var_id])
    if var_id in canonical_vars:
        base = canonical_vars[var_id]
        res: dict[str, Any] = {
            "id": var_id,
            "label": str(base.get("label") or _humanize_id(var_id)),
            "type": str(base.get("type") or "text"),
            "defaultValue": str(base.get("defaultValue") or ""),
        }
        if base.get("options"):
            res["options"] = list(base["options"])
        if base.get("placeholder"):
            res["placeholder"] = str(base["placeholder"])
        return res

    vtype = "text"
    default_val = ""
    options: list[str] = []

    if var_id in {"ojo", "ojo_operado", "lateralidad"} or var_id.startswith("ojo_"):
        vtype = "select"
        default_val = "ojo derecho"
        options = ["ojo derecho", "ojo izquierdo", "ambos ojos"]
    elif "lente" in var_id or "lio" in var_id and "poder" not in var_id:
        base_lio = BUILTIN_CANONICAL_FALLBACK["lente_intraocular"]
        vtype = "combobox"
        default_val = base_lio["defaultValue"]
        options = list(base_lio["options"])
    elif any(k in var_id for k in ("pio", "poder", "energia", "disparos", "dias", "dosis_num", "medida", "cantidad", "edad")):
        vtype = "number"
        default_val = "14" if "pio" in var_id else ("15" if "dias" in var_id else "1")
    elif "fecha" in var_id:
        vtype = "date"
        default_val = ""
    elif any(k in var_id for k in ("observacion", "nota", "hallazgo", "comentario", "detalle", "antecedente")):
        vtype = "textarea"
        default_val = "sin particularidades"
    elif any(k in var_id for k in ("seguimiento", "control", "tiempo")):
        vtype = "select"
        default_val = "1 mes"
        options = ["7 días", "15 días", "1 mes", "3 meses", "6 meses", "1 año"]

    item: dict[str, Any] = {
        "id": var_id,
        "label": _humanize_id(var_id),
        "type": vtype,
        "defaultValue": default_val,
    }
    if options:
        item["options"] = options
    return item


def infer_with_medgemma2(
    body: str,
    catalog_id: str,
    title: str,
    category: str,
    canonical_registry: dict[str, Any],
    base_url: str,
    model: str,
    existing_vars: list[dict[str, Any]] | None = None,
    *,
    use_fewshot: bool = True,
    gold_path: Path | None = None,
    prefs_path: Path | None = None,
    exclude_gold_ids: set[str] | None = None,
) -> tuple[str, list[dict[str, Any]]] | None:
    """Invoca MedGemma 2 en LEGION (:11434) con Structured Outputs (JSON Schema estricto)."""
    purity_rule = CATALOG_PURITY_INSTRUCTIONS.get(
        catalog_id,
        "Conserva únicamente la información clínica propia de este componente.",
    )
    prefs = load_learned_preferences(prefs_path)
    policy_note = _resolve_catalog_policy(prefs, catalog_id)
    policy_hint = f"\nPolítica específica del catálogo ({catalog_id}): {policy_note}" if policy_note else ""
    cat_a_rule = (
        "CATEGORÍA A ESTRICTA: PROHIBIDO crear variables de datos personales "
        "(nombre, apellido, documento, cédula, identificación, fecha_actual, fecha_consulta)."
        if category == "A"
        else f"Categoría {category}: permite identificación efímera solo si el texto la requiere."
    )
    canonical_compact = json.dumps(
        canonical_registry.get("priorityPromptSummary") or [],
        ensure_ascii=False,
    )
    existing_hint = (
        f"\nVariables actuales de la ficha (consérvalas si siguen vigentes): {json.dumps(existing_vars, ensure_ascii=False)}"
        if existing_vars
        else ""
    )

    system_prompt = (
        "Eres el Motor de Inferencia de Variables Clínicas de AutoText v14 respaldado por MedGemma 2 "
        "(oftalmología en español, Colombia).\n"
        "Recibirás un borrador o ficha clínica y debes devolver ÚNICAMENTE un objeto JSON válido "
        "que cumpla el esquema `{body, variables}` siguiendo estas reglas estrictas:\n"
        "1. PARAMETRIZACIÓN INTELIGENTE Y FIDELIDAD SEMÁNTICA: Identifica todos los valores clínicos editables "
        "(lateralidad como 'ojo derecho'/'ojo izquierdo' -> `{{ojo}}`, tipo de anestesia -> `{{anestesia}}`, LIO -> `{{lente_intraocular}}`, "
        "poder dióptrico -> `{{poder_lio}}`, PIO -> `{{pio_od}}`/`{{pio_oi}}`, energía/disparos láser -> `{{energia_mj}}`/`{{cantidad_disparos}}`, "
        "tiempos de control como '24 horas'/'15 días'/'1 mes' -> `{{seguimiento}}`, días de incapacidad -> `{{dias_incapacidad}}`, "
        "huecos `___` o `[...]`) y reemplázalos en `body` por marcadores `{{id_snake_case}}`. "
        "PROHIBIDO alterar el significado del valor original: `defaultValue` debe conservar el dato exacto del texto original "
        "(nunca sustituyas un plazo de tiempo por agudeza visual ni inventes valores ajenos al borrador).\n"
        "2. DICCIONARIO CANÓNICO: Reutiliza EXACTAMENTE los `id`, `type` y `options` frecuentes cuando apliquen:\n"
        f"{canonical_compact}\n"
        "3. TIPOS DE VARIABLE: Usa `select` para opciones clínicas cerradas, `combobox` para LIO o listas abiertas editables, "
        "`number` para valores numéricos (mmHg, mJ, D, días, disparos), `textarea` para notas extensas, `date` para fechas "
        "(solo fuera de Categoría A) y `text` para texto breve.\n"
        "4. GRILLA 2 COLUMNAS OD/OI: En hallazgos bilaterales separados por ojo usa sufijos `_od` y `_oi` "
        "(ej. `pio_od`, `pio_oi`); para un solo ojo parametrizable usa `{{ojo}}`.\n"
        "5. FORMATO 'TIPO ORACIÓN' Y SIGLAS: Redacción clínica en español con mayúscula solo al inicio de oración "
        "y siglas médicas en MAYÚSCULAS (`OD`, `OI`, `AO`, `AV`, `PIO`, `LIO`, `OCT`, `YAG`, `SLT`, `CIE-10`, `EDOF`, `DMRE`, `GPAA`). "
        "Las opciones/defaults inline que van a mitad de frase inician en minúscula.\n"
        f"6. PUREZA ({catalog_id} - {title}): {purity_rule}\n"
        f"7. PRIVACIDAD: {cat_a_rule}\n"
        "8. INTEROPERABILIDAD HL7 FHIR R4: En cada variable asigna `fhirResource` "
        "(`Observation`, `Condition`, `Procedure`, `Device`, `MedicationRequest`, `ServiceRequest`, `Consent`, `CarePlan`, `AllergyIntolerance`) "
        "y `fhirPath` estándar (ej. `Observation.valueQuantity`, `Device.type.text`, `Procedure.bodySite`).\n"
        "9. CORRESPONDENCIA 1:1: Cada `{{id}}` usado en `body` DEBE estar declarado en `variables`, y ninguna variable "
        "declarada debe quedar sin usar en `body`."
        f"{policy_hint}"
        f"{existing_hint}"
    )

    fewshot_msgs: list[dict[str, str]] = []
    if use_fewshot:
        fewshot_msgs = format_fewshot_messages(
            select_fewshot_examples(
                catalog_id,
                max_examples=2,
                gold_path=gold_path,
                exclude_ids=exclude_gold_ids,
            )
        )

    is_thinking_arch = any(
        k in model.lower() for k in ("medgemma", "gemma4", "qwen3", "deepseek", "qwq")
    )
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            *fewshot_msgs,
            {"role": "user", "content": body.strip()},
        ],
        "stream": False,
        "format": VARIABLE_INFERENCE_SCHEMA,
        "options": {
            "temperature": 0.1,
            "top_p": 0.85,
            "num_ctx": 8192,
            "num_predict": 1200,
        },
    }
    if is_thinking_arch:
        payload["think"] = False

    try:
        req = urllib.request.Request(
            f"{base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=180) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            raw_content = (resp_data.get("message", {}).get("content") or "").strip()
    except Exception as exc:
        print(f"  [WARN] Error invocando MedGemma 2 en Ollama ({base_url}, {model}): {exc}")
        return None

    # Limpiar cercas accidentales si un modelo fallback ignora `format`
    raw_content = re.sub(r"^```(?:json)?\s*\n?", "", raw_content, flags=re.IGNORECASE)
    raw_content = re.sub(r"\n?```\s*$", "", raw_content).strip()

    try:
        parsed = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        print(f"  [WARN] JSON estructurado inválido devuelto por {model}: {exc}")
        return None

    out_body = str(parsed.get("body") or "").strip()
    out_vars = parsed.get("variables")
    if not out_body or not isinstance(out_vars, list):
        return None

    return out_body, [v for v in out_vars if isinstance(v, dict)]


def infer_with_tier0_heuristics(
    body: str,
    catalog_id: str,
    canonical_registry: dict[str, Any],
    existing_vars: list[dict[str, Any]] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """Fallback heurístico determinista Tier 0 (0 tokens) cuando LEGION no está en línea."""
    canonical_vars: dict[str, dict[str, Any]] = canonical_registry.get("variables") or {}
    existing_map = {
        str(v["id"]).strip(): v
        for v in (existing_vars or [])
        if isinstance(v, dict) and v.get("id")
    }

    work = deterministic_tier0_clean(body, catalog_id)
    inferred_map: dict[str, dict[str, Any]] = {}

    def _register(vid: str, override: dict[str, Any] | None = None) -> str:
        clean_id = sanitize_var_id(vid)
        if clean_id not in inferred_map:
            base = _infer_single_var_from_id(clean_id, canonical_vars, existing_map)
            if override:
                base.update(override)
            inferred_map[clean_id] = base
        return f"{{{{{clean_id}}}}}"

    # 1. Marcadores explícitos de lateralidad o mención directa de ojo único parametrizable
    work = re.sub(
        r"\[ojo(?:\s+operado|\s+afectado)?\]|\bojo\s+derecho\s*/\s*ojo\s+izquierdo\b|\bojo\s+derecho\s+o\s+izquierdo\b",
        lambda _m: _register("ojo"),
        work,
        flags=re.IGNORECASE,
    )
    if "{{ojo}}" not in work and not re.search(r"\bOD\b.*\bOI\b", work, re.DOTALL):
        if re.search(r"\b(?:en\s+)?ojo\s+(?:derecho|izquierdo)\b", work, re.IGNORECASE):
            work = re.sub(
                r"\bojo\s+(?:derecho|izquierdo)\b",
                lambda _m: _register("ojo"),
                work,
                count=1,
                flags=re.IGNORECASE,
            )

    # 2. LIO sin parametrizar (ej. "LIO ___", "[lente]", "[lio]")
    work = re.sub(
        r"\[(?:lio|lente(?:\s+intraocular)?)\]|\b(?:LIO|lente\s+intraocular)\s+(?:_{2,}|XX+)\b",
        lambda m: (
            f"LIO {_register('lente_intraocular')}"
            if m.group(0).lower().startswith("lio")
            else _register("lente_intraocular")
        ),
        work,
        flags=re.IGNORECASE,
    )

    # 3. Huecos `___` o `XX` con unidades clínicas específicas
    unit_rules: list[tuple[str, str, dict[str, Any], str]] = [
        (r"(?:_{2,}|\bXX+\b)\s*(mJ\b)", "energia_mj", {"label": "Energía (mJ)", "type": "number", "defaultValue": "1.5"}, " {unit}"),
        (r"(?:_{2,}|\bXX+\b)\s*(disparos?\b)", "cantidad_disparos", {"label": "Cantidad de disparos", "type": "number", "defaultValue": "20"}, " {unit}"),
        (r"(?:_{2,}|\bXX+\b)\s*(mmHg\b)", "pio", {"label": "PIO (mmHg)", "type": "number", "defaultValue": "14"}, " {unit}"),
        (r"(?:_{2,}|\bXX+\b)\s*(D\b|dioptr[ií]as?\b)", "poder_lio", {"label": "Poder del LIO (D)", "type": "number", "defaultValue": "21.0"}, " {unit}"),
        (r"(?:_{2,}|\bXX+\b)\s*(mm\b)", "medida_mm", {"label": "Medida (mm)", "type": "number", "defaultValue": "4.0"}, " {unit}"),
        (r"(?:_{2,}|\bXX+\b)\s*(d[ií]as?\b)", "dias_control", {"label": "Días", "type": "number", "defaultValue": "15"}, " {unit}"),
        (r"(?:_{2,}|\bXX+\b)\s*(semanas?\b)", "semanas_control", {"label": "Semanas", "type": "number", "defaultValue": "2"}, " {unit}"),
        (r"(?:_{2,}|\bXX+\b)\s*(meses?\b)", "meses_seguimiento", {"label": "Meses", "type": "number", "defaultValue": "3"}, " {unit}"),
    ]

    # Manejo bilateral OD/OI previo para PIO o hallazgos en líneas separadas
    def _replace_eye_line(m: re.Match[str]) -> str:
        eye = m.group(1).upper()
        suffix = "od" if eye == "OD" else "oi"
        unit = (m.group(2) or "").strip()
        if unit.lower() == "mmhg":
            tok = _register(f"pio_{suffix}", {"label": f"PIO {eye} (mmHg)", "type": "number", "defaultValue": "14"})
            return f"{eye}: {tok} mmHg"
        tok = _register(f"hallazgo_{suffix}", {"label": f"Hallazgo {eye}", "type": "text", "defaultValue": "sin alteraciones"})
        return f"{eye}: {tok}" + (f" {unit}" if unit else "")

    work = re.sub(r"\b(OD|OI)\s*:\s*(?:_{2,}|\bXX+\b)(?:\s*(mmHg))?", _replace_eye_line, work)

    for pattern, vid, meta_ov, tail_fmt in unit_rules:
        def _repl(m: re.Match[str], _vid: str = vid, _ov: dict[str, Any] = meta_ov, _tail: str = tail_fmt) -> str:
            tok = _register(_vid, _ov)
            return tok + _tail.format(unit=m.group(1))

        work = re.sub(pattern, _repl, work, flags=re.IGNORECASE)

    # 4. Control/seguimiento con plazo explícito (ej. "Control en 15 días" -> "Control en {{seguimiento}}")
    if "{{seguimiento}}" not in work and "{{dias_control}}" not in work:
        m_ctrl = re.search(
            r"\b(control|seguimiento)(\s+oftalmol[oó]gico)?(\s+en\s+)(\d+\s+(?:d[ií]as?|semanas?|meses?|a[ñn]os?))\b",
            work,
            flags=re.IGNORECASE,
        )
        if m_ctrl:
            orig_span = m_ctrl.group(4).lower()
            opts = list(BUILTIN_CANONICAL_FALLBACK["seguimiento"]["options"])
            if orig_span not in opts:
                opts.insert(0, orig_span)
            tok = _register(
                "seguimiento",
                {"label": "Tiempo de seguimiento", "type": "select", "defaultValue": orig_span, "options": opts},
            )
            work = work[: m_ctrl.start(4)] + tok + work[m_ctrl.end(4) :]

    # 5. Marcadores libres entre corchetes `[campo_editable]` -> `{{campo_editable}}`
    def _bracket_repl(m: re.Match[str]) -> str:
        raw_lbl = m.group(1).strip()
        if not raw_lbl or raw_lbl.startswith("VAR_"):
            return m.group(0)
        return _register(raw_lbl)

    work = re.sub(r"\[([a-zA-ZáéíóúñÁÉÍÓÚÑ0-9 _/-]{2,35})\]", _bracket_repl, work)

    # 6. Huecos `___` remanentes
    gap_counter = 0

    def _generic_gap(_m: re.Match[str]) -> str:
        nonlocal gap_counter
        gap_counter += 1
        vid = "valor_clinico" if gap_counter == 1 else f"valor_clinico_{gap_counter}"
        return _register(vid, {"label": f"Valor clínico {gap_counter}", "type": "text", "defaultValue": ""})

    work = re.sub(r"_{3,}", _generic_gap, work)

    # 7. Asegurar cualquier `{{var_id}}` que ya viniera en el texto
    for vid in VAR_TOKEN_RE.findall(work):
        if vid not in inferred_map:
            _register(vid)

    # Preservar orden de aparición en el texto
    ordered_vars: list[dict[str, Any]] = []
    seen_order: set[str] = set()
    for vid in VAR_TOKEN_RE.findall(work):
        if vid in inferred_map and vid not in seen_order:
            seen_order.add(vid)
            ordered_vars.append(inferred_map[vid])

    return work, ordered_vars


def postprocess_inferred_result(
    body: str,
    variables: list[dict[str, Any]],
    catalog_id: str,
    category: str,
    canonical_registry: dict[str, Any],
    existing_vars: list[dict[str, Any]] | None = None,
) -> tuple[str, list[dict[str, Any]], list[str]]:
    """
    Post-procesador determinista (5 Puertas):
      1. Sanitiza IDs a snake_case ASCII y deduplica.
      2. Bloquea datos personales en Categoría A (`PERSONAL_DATA_RE`).
      3. Alinea tipos/opciones con `variables_canonical.json` y normaliza minúscula inline.
      4. Garantiza correspondencia exacta 1:1 `vars:` <-> `{{var}}` y limpieza "Tipo oración".
      5. Devuelve avisos deterministas de saneamiento.
    """
    notes: list[str] = []
    canonical_vars: dict[str, dict[str, Any]] = canonical_registry.get("variables") or {}
    alias_map: dict[str, str] = canonical_registry.get("alias_map") or {}
    existing_map = {
        str(v["id"]).strip(): v
        for v in (existing_vars or [])
        if isinstance(v, dict) and v.get("id")
    }

    work_body = body.replace("\r\n", "\n").strip()
    sanitized_map: dict[str, dict[str, Any]] = {}

    for raw_v in variables:
        if not isinstance(raw_v, dict) or not raw_v.get("id"):
            continue
        orig_id = str(raw_v["id"]).strip()
        clean_id = sanitize_var_id(orig_id)
        if clean_id in alias_map:
            canon_id = str(alias_map[clean_id]).strip()
            if canon_id != clean_id:
                notes.append(f"Alias canónico aplicado: '{clean_id}' -> '{canon_id}'")
                clean_id = canon_id
        if clean_id != orig_id:
            work_body = re.sub(
                r"\{\{\s*" + re.escape(orig_id) + r"\s*\}\}",
                f"{{{{{clean_id}}}}}",
                work_body,
            )
            notes.append(f"ID sanitizado: '{orig_id}' -> '{clean_id}'")

        # Gate 2: Bloqueo de datos personales en Categoría A
        label_check = str(raw_v.get("label") or "")
        if category == "A" and (PERSONAL_DATA_RE.search(clean_id) or PERSONAL_DATA_RE.search(label_check)):
            fallback_txt = str(raw_v.get("defaultValue") or "").strip()
            replacement = "" if PERSONAL_DATA_RE.search(fallback_txt) else fallback_txt
            work_body = re.sub(r"\s*\{\{\s*" + re.escape(clean_id) + r"\s*\}\}", f" {replacement}" if replacement else "", work_body)
            work_body = re.sub(r"[ \t]{2,}", " ", work_body).strip()
            notes.append(f"Bloqueada variable personal en Categoría A: '{clean_id}'")
            continue

        vtype = str(raw_v.get("type") or "text").strip().lower()
        if vtype not in ALLOWED_VAR_TYPES:
            vtype = "text"

        # Alinear con registro canónico si falta configuración
        canon = canonical_vars.get(clean_id)
        label = str(raw_v.get("label") or (canon.get("label") if canon else "") or _humanize_id(clean_id)).strip()
        default_val = _normalize_inline_value(str(raw_v.get("defaultValue") or ""))

        raw_opts = raw_v.get("options") if isinstance(raw_v.get("options"), list) else []
        options = []
        seen_opts: set[str] = set()
        for o in raw_opts:
            norm_o = _normalize_inline_value(str(o))
            if norm_o and norm_o not in seen_opts:
                seen_opts.add(norm_o)
                options.append(norm_o)

        if canon and vtype in {"select", "combobox"} and not options and canon.get("options"):
            options = [_normalize_inline_value(str(o)) for o in canon["options"]]
            if not default_val and canon.get("defaultValue"):
                default_val = _normalize_inline_value(str(canon["defaultValue"]))

        if vtype == "select":
            if not options:
                if default_val:
                    options = [default_val]
                else:
                    vtype = "text"
            elif default_val not in options:
                if default_val:
                    options.insert(0, default_val)
                else:
                    default_val = options[0]

        var_obj: dict[str, Any] = {
            "id": clean_id,
            "label": label,
            "type": vtype,
            "defaultValue": default_val,
        }
        if options and vtype in {"select", "combobox"}:
            var_obj["options"] = options
        ph = str(raw_v.get("placeholder") or "").strip()
        if ph:
            var_obj["placeholder"] = ph

        if clean_id not in sanitized_map:
            sanitized_map[clean_id] = var_obj

    # Limpieza Tier 0 final sobre el cuerpo (Tipo oración + siglas médicas, protegiendo {{vars}})
    work_body = deterministic_tier0_clean(work_body, catalog_id)

    # Rescate determinista: si el SLM declaró una variable cuyo defaultValue literal (>= 4 chars, no numérico puro)
    # aparece en el cuerpo pero olvidó insertar {{id}}, enlazar la primera coincidencia exacta fuera de {{...}}
    already_in_body = set(VAR_TOKEN_RE.findall(work_body))
    for cand_id, cand_obj in sanitized_map.items():
        if cand_id in already_in_body:
            continue
        dv_cand = str(cand_obj.get("defaultValue") or "").strip().rstrip(".")
        if len(dv_cand) < 4 or not any(c.isalpha() for c in dv_cand):
            continue
        pattern_dv = re.compile(r"(?<!\{)\b" + re.escape(dv_cand) + r"\b(?!\})", re.IGNORECASE)
        if pattern_dv.search(work_body):
            work_body = pattern_dv.sub(f"{{{{{cand_id}}}}}", work_body, count=1)
            work_body = deterministic_tier0_clean(work_body, catalog_id)
            already_in_body.add(cand_id)
            notes.append(f"Enlazado placeholder omitido en cuerpo para variable declarada: '{{{{{cand_id}}}}}'")

    # Remapear cualquier {{alias}} residual en work_body hacia su ID canónico
    if alias_map:
        for vid in list(dict.fromkeys(VAR_TOKEN_RE.findall(work_body))):
            if vid in alias_map and alias_map[vid] != vid:
                canon_id = str(alias_map[vid]).strip()
                work_body = re.sub(
                    r"\{\{\s*" + re.escape(vid) + r"\s*\}\}",
                    f"{{{{{canon_id}}}}}",
                    work_body,
                )
                notes.append(f"Alias canónico en cuerpo: '{vid}' -> '{canon_id}'")

    # Gate 4: Correspondencia estricta 1:1 con {{vars}} presentes en work_body
    used_ordered: list[str] = []
    seen_used: set[str] = set()
    for vid in VAR_TOKEN_RE.findall(work_body):
        if category == "A" and PERSONAL_DATA_RE.search(vid):
            work_body = re.sub(r"\s*\{\{\s*" + re.escape(vid) + r"\s*\}\}", "", work_body)
            notes.append(f"Eliminado placeholder personal en Categoría A: '{vid}'")
            continue
        if vid not in seen_used:
            seen_used.add(vid)
            used_ordered.append(vid)

    final_vars: list[dict[str, Any]] = []
    for vid in used_ordered:
        if vid in sanitized_map:
            final_vars.append(sanitized_map[vid])
        else:
            synth = _infer_single_var_from_id(vid, canonical_vars, existing_map)
            final_vars.append(synth)
            notes.append(f"Auto-declarada variable faltante desde registro canónico: '{vid}'")

    pruned = sorted(set(sanitized_map.keys()) - seen_used)
    if pruned:
        notes.append(f"Podadas variables no usadas en cuerpo: {pruned}")

    return work_body, final_vars, notes


def render_md_document(meta: dict[str, Any], body: str) -> str:
    """Serializa frontmatter YAML compacto + cuerpo compatible con build_modular.py y audit_catalogs_md.py."""
    ordered_keys = [
        "id",
        "catalog",
        "title",
        "category",
        "group",
        "vars",
        "renderer",
        "siteSection",
        "source",
        "literal",
        "varsInference",
    ]
    lines = ["---"]
    written: set[str] = set()

    def _emit_kv(key: str, val: Any) -> None:
        if val is None or val == "":
            return
        if key == "vars":
            if not val:
                lines.append("vars: []")
            else:
                lines.append("vars:")
                for item in val:
                    lines.append(f"  - {json.dumps(item, ensure_ascii=False, separators=(',', ':'))}")
            return
        if key in {"title", "group"}:
            lines.append(f"{key}: {json.dumps(str(val), ensure_ascii=False)}")
        elif isinstance(val, (dict, list)):
            lines.append(f"{key}: {json.dumps(val, ensure_ascii=False)}")
        else:
            lines.append(f"{key}: {val}")

    for k in ordered_keys:
        if k in meta:
            _emit_kv(k, meta[k])
            written.add(k)
    for k, v in meta.items():
        if k not in written:
            _emit_kv(k, v)

    lines.append("---")
    return "\n".join(lines) + "\n" + body.strip() + "\n"


def validate_rendered_markdown(rendered_md: str, filename: str, catalog_id: str) -> dict[str, Any]:
    """Ejecuta audit_file() en un archivo temporal ubicado bajo una carpeta con el nombre del catálogo."""
    with tempfile.TemporaryDirectory() as tmpdir:
        cat_dir = Path(tmpdir) / catalog_id
        cat_dir.mkdir(parents=True, exist_ok=True)
        tmp_file = cat_dir / filename
        tmp_file.write_text(rendered_md, encoding="utf-8")
        return audit_file(tmp_file, base_dir=Path(tmpdir))


def infer_document(
    body: str,
    catalog_id: str,
    title: str,
    category: str = "A",
    existing_vars: list[dict[str, Any]] | None = None,
    *,
    tier0_only: bool = False,
    ollama_url: str = "",
    preferred_model: str = "",
    canonical_registry: dict[str, Any] | None = None,
    use_fewshot: bool = True,
    exclude_gold_ids: set[str] | None = None,
) -> dict[str, Any]:
    """
    Infere variables para un cuerpo clínico usando MedGemma 2 (LEGION :11434) si está disponible,
    o fallback heurístico Tier 0 encolado (`tier0_pending`) cuando LEGION está apagado.
    """
    registry = canonical_registry or load_canonical_registry()
    engine = "tier0_pending"
    model_used = ""
    raw_body = body
    raw_vars: list[dict[str, Any]] = []

    if not tier0_only:
        resolved_url = resolve_ollama_url_for_inference(ollama_url)
        if resolved_url:
            model = pick_available_model(resolved_url, preferred_model)
            if model:
                slm_res = infer_with_medgemma2(
                    body=body,
                    catalog_id=catalog_id,
                    title=title,
                    category=category,
                    canonical_registry=registry,
                    base_url=resolved_url,
                    model=model,
                    existing_vars=existing_vars,
                    use_fewshot=use_fewshot,
                    exclude_gold_ids=exclude_gold_ids,
                )
                if slm_res is not None:
                    raw_body, raw_vars = slm_res
                    engine = "medgemma2"
                    model_used = model

    if engine != "medgemma2":
        raw_body, raw_vars = infer_with_tier0_heuristics(
            body=body,
            catalog_id=catalog_id,
            canonical_registry=registry,
            existing_vars=existing_vars,
        )

    final_body, final_vars, notes = postprocess_inferred_result(
        body=raw_body,
        variables=raw_vars,
        catalog_id=catalog_id,
        category=category,
        canonical_registry=registry,
        existing_vars=existing_vars,
    )

    hint_by_id = {
        sanitize_var_id(str(v.get("id") or "")): v
        for v in raw_vars
        if isinstance(v, dict) and v.get("id")
    }
    fhir_variables: dict[str, dict[str, Any]] = {}
    enriched_vars_for_fhir: list[dict[str, Any]] = []
    for fv in final_vars:
        vid = fv["id"]
        raw_hint = hint_by_id.get(vid) or {}
        fdesc = infer_variable_fhir_descriptor(
            var_id=vid,
            label=str(fv.get("label") or ""),
            var_type=str(fv.get("type") or "text"),
            catalog_id=catalog_id,
            hint_resource=str(raw_hint.get("fhirResource") or ""),
            hint_path=str(raw_hint.get("fhirPath") or ""),
        )
        fhir_variables[vid] = fdesc
        v_copy = copy.deepcopy(fv)
        v_copy["fhir"] = fdesc
        enriched_vars_for_fhir.append(v_copy)

    cat_fhir = CATALOG_FHIR_SPECS.get(catalog_id, CATALOG_FHIR_SPECS["03_examen_fisico"])
    icd10_codes = extract_icd10_codes(f"{title}\n{final_body}")
    fhir_bundle = build_fhir_r4_bundle(
        [
            {
                "id": sanitize_var_id(title),
                "catalog": catalog_id,
                "title": title,
                "category": category,
                "body": final_body,
                "variables": enriched_vars_for_fhir,
            }
        ],
        bundle_id=f"autotext-{sanitize_var_id(title)}",
    )

    return {
        "body": final_body,
        "variables": final_vars,
        "fhirVariables": fhir_variables,
        "fhirResourceType": cat_fhir["resourceType"],
        "icd10Codes": icd10_codes,
        "fhirBundle": fhir_bundle,
        "varsInference": engine,
        "model": model_used,
        "notes": notes,
    }


def infer_file(
    md_path: Path,
    *,
    tier0_only: bool = False,
    ollama_url: str = "",
    preferred_model: str = "",
    dry_run: bool = False,
    auto_confirm: bool = True,
    canonical_registry: dict[str, Any] | None = None,
    use_fewshot: bool = True,
) -> dict[str, Any]:
    """Infiere o refina variables sobre un archivo `.md` existente preservando sus metadatos."""
    original_raw = md_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    meta, body, fm_errors = parse_frontmatter(original_raw, md_path.name)
    if fm_errors:
        return {"file": str(md_path), "updated": False, "error": "; ".join(fm_errors)}

    catalog_id = str(meta.get("catalog") or md_path.parent.name).strip()
    title = str(meta.get("title") or md_path.stem).strip()
    category = str(meta.get("category") or "A").strip().upper()
    existing_vars = meta.get("vars") if isinstance(meta.get("vars"), list) else []

    res = infer_document(
        body=body,
        catalog_id=catalog_id,
        title=title,
        category=category,
        existing_vars=existing_vars,
        tier0_only=tier0_only,
        ollama_url=ollama_url,
        preferred_model=preferred_model,
        canonical_registry=canonical_registry,
        use_fewshot=use_fewshot,
    )

    new_meta = copy.deepcopy(meta)
    new_meta["id"] = str(meta.get("id") or md_path.stem).strip()
    new_meta["catalog"] = catalog_id
    new_meta["title"] = title
    new_meta["category"] = category
    new_meta["vars"] = res["variables"]
    new_meta["varsInference"] = res["varsInference"]

    rendered = render_md_document(new_meta, res["body"])
    audit_res = validate_rendered_markdown(rendered, md_path.name, catalog_id)

    diff_lines = list(
        difflib.unified_diff(
            original_raw.splitlines(),
            rendered.splitlines(),
            fromfile=f"antes/{md_path.name}",
            tofile=f"despues/{md_path.name}",
            lineterm="",
        )
    )

    changed = rendered != original_raw
    written = False
    if changed and not dry_run and audit_res["passed"]:
        should_write = auto_confirm
        if not auto_confirm:
            print_preview(md_path.name, res, audit_res, diff_lines)
            ans = input("¿Aplicar cambios en disco? [S/n]: ").strip().lower()
            should_write = ans in {"", "s", "si", "sí", "y", "yes"}
        if should_write:
            md_path.write_text(rendered, encoding="utf-8")
            written = True

    return {
        "file": str(md_path),
        "catalog": catalog_id,
        "varsInference": res["varsInference"],
        "model": res["model"],
        "variables_count": len(res["variables"]),
        "variables": res["variables"],
        "fhirVariables": res["fhirVariables"],
        "fhirResourceType": res["fhirResourceType"],
        "icd10Codes": res["icd10Codes"],
        "fhirBundle": res["fhirBundle"],
        "notes": res["notes"],
        "audit_passed": audit_res["passed"],
        "audit_violations": audit_res["violations"],
        "changed": changed,
        "updated": written,
        "diff": diff_lines,
        "rendered": rendered,
    }


def print_preview(
    label: str,
    res: dict[str, Any],
    audit_res: dict[str, Any],
    diff_lines: list[str] | None = None,
) -> None:
    engine_lbl = f"{res['varsInference']} ({res['model']})" if res.get("model") else res["varsInference"]
    fhir_res_lbl = res.get("fhirResourceType") or "Observation"
    icd_lbl = f" | CIE-10: {', '.join(res['icd10Codes'])}" if res.get("icd10Codes") else ""
    print(
        f"\n=== {label} | Motor: {engine_lbl} | HL7 FHIR R4: {fhir_res_lbl}{icd_lbl} | "
        f"Auditoría: {'PASS' if audit_res['passed'] else 'FAIL'} ==="
    )
    vars_list = res.get("variables") or []
    fhir_map = res.get("fhirVariables") or {}
    if not vars_list:
        print("  (Sin variables inferidas)")
    else:
        print(f"  {'ID':<22} {'TIPO':<10} {'DEFAULT':<26} {'FHIR R4 (RECURSO / CODIGO)':<34} OPCIONES")
        print(f"  {'-'*22} {'-'*10} {'-'*26} {'-'*34} {'-'*24}")
        for v in vars_list:
            opts = ", ".join((v.get("options") or [])[:3])
            if len(v.get("options") or []) > 3:
                opts += ", ..."
            fdesc = fhir_map.get(v["id"]) or {}
            f_tag = fdesc.get("fhirPath") or fdesc.get("resourceType") or "-"
            if fdesc.get("code"):
                f_tag = f"{fdesc.get('resourceType')}[{fdesc['code']}]"
            print(
                f"  {v['id']:<22} {v.get('type','text'):<10} "
                f"{str(v.get('defaultValue',''))[:25]:<26} {f_tag[:33]:<34} {opts}"
            )
    for note in res.get("notes") or []:
        print(f"  [NOTA] {note}")
    for viol in audit_res.get("violations") or []:
        print(f"  [VIOLACIÓN] [{viol['type']}] ({viol['loc']}) {viol['detail']}")
    if diff_lines:
        print("  --- Diff ---")
        for dl in diff_lines[:35]:
            print(f"  {dl}")


def find_pending_files(include_openclaw: bool = True) -> list[Path]:
    """Busca fichas marcadas `varsInference: tier0_pending` o `varsInference: auto`."""
    roots = [CATALOGS_DIR]
    if include_openclaw:
        oc_ws = resolve_openclaw_workspace()
        if oc_ws and (oc_ws / "catalogs").exists():
            roots.append(oc_ws / "catalogs")

    pending: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        for md_path in sorted(root.rglob("*.md")):
            if md_path.name.startswith("_"):
                continue
            raw = md_path.read_text(encoding="utf-8", errors="replace")
            meta, _body, _err = parse_frontmatter(raw, md_path.name)
            state = str(meta.get("varsInference") or "").strip().lower()
            if state in {"tier0_pending", "auto"}:
                pending.append(md_path)
    return pending


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inferencia automática de variables clínicas con MedGemma 2 (LEGION :11434) + fallback Tier 0."
    )
    parser.add_argument("--draft", default="", help="Texto clínico natural o ruta de archivo .txt/.md para crear ficha nueva.")
    parser.add_argument("--file", default="", help="Re-inferir variables bajo demanda en una ficha .md específica.")
    parser.add_argument("--catalog", default="", help="Catálogo destino (01..14) para --draft o re-inferencia bajo demanda.")
    parser.add_argument("--id", default="", help="ID (slug) de la ficha nueva en modo --draft.")
    parser.add_argument("--title", default="", help="Título clínico en modo --draft.")
    parser.add_argument("--category", default="A", choices=["A", "B", "C"], help="Categoría de privacidad (por defecto: A).")
    parser.add_argument("--group", default="", help="Subgrupo opcional en modo --draft.")
    parser.add_argument("--site-section", default="", help="Sección de Google Sites opcional en modo --draft.")
    parser.add_argument("--out", default="", help="Ruta de salida opcional en modo --draft.")
    parser.add_argument(
        "--refine-pending",
        action="store_true",
        help="Refinar en lote todas las fichas marcadas varsInference: tier0_pending/auto usando MedGemma 2.",
    )
    parser.add_argument("--tier0-only", action="store_true", help="Forzar fallback heurístico Tier 0 (sin llamar a LEGION).")
    parser.add_argument("--ollama-url", default="", help="URL explícita de Ollama (ej. http://192.168.0.212:11434).")
    parser.add_argument("--model", default="", help="Modelo preferido en Ollama (por defecto: medgemma2-oftalmo).")
    parser.add_argument("--dry-run", action="store_true", help="Solo vista previa de variables y diff, sin escribir en disco.")
    parser.add_argument("--yes", action="store_true", help="Aplicar cambios sin pedir confirmación interactiva.")
    parser.add_argument("--json-summary", action="store_true", help="Imprimir resumen JSON compacto al final.")
    parser.add_argument("--fhir-out", default="", help="Ruta opcional para exportar Bundle HL7 FHIR R4 (.json).")
    parser.add_argument("--print-fhir", action="store_true", help="Imprimir Bundle HL7 FHIR R4 generado en consola.")
    parser.add_argument("--record-feedback", default="", help="Registrar ficha .md curada en learned_preferences.json.")
    parser.add_argument("--feedback-note", default="", help="Nota breve de mejora para --record-feedback.")
    parser.add_argument("--append-gold", action="store_true", help="Agregar/reemplazar ejemplo en var_inference_gold.jsonl.")
    parser.add_argument("--draft-source", default="", help="Texto borrador original opcional para --append-gold.")
    parser.add_argument("--no-fewshot", action="store_true", help="Desactivar inyección de ejemplos few-shot.")
    args = parser.parse_args()

    if args.record_feedback:
        fb_path = Path(args.record_feedback)
        if not fb_path.is_absolute():
            fb_path = (ROOT_DIR / fb_path).resolve()
        fb_res = record_feedback(
            fb_path,
            notes=args.feedback_note,
            append_gold=args.append_gold,
            source_draft=args.draft_source,
        )
        if not fb_res.get("ok"):
            print(f"[ERROR] {fb_res.get('error')}", file=sys.stderr)
            return 1
        gold_tag = f" | gold={fb_res['gold_id']}" if fb_res.get("gold_id") else ""
        print(
            f"[FEEDBACK] Registrado {fb_path.name} ({fb_res['vars_recorded']} vars, "
            f"total={fb_res['total_improvements']}{gold_tag})"
        )
        return 0

    registry = load_canonical_registry()
    use_fewshot = not args.no_fewshot

    # Modo 1: Crear ficha nueva desde texto natural (--draft)
    if args.draft:
        if not args.catalog or args.catalog not in CATALOG_SPECS:
            print(f"[ERROR] --catalog debe ser uno de los 14 catálogos oficiales: {sorted(CATALOG_SPECS.keys())}", file=sys.stderr)
            return 1
        draft_path = Path(args.draft)
        raw_text = draft_path.read_text(encoding="utf-8", errors="replace") if draft_path.exists() else args.draft
        fid = sanitize_var_id(args.id or (draft_path.stem if draft_path.exists() else "nueva_ficha"))
        title = args.title.strip() or _humanize_id(fid)

        res = infer_document(
            body=raw_text,
            catalog_id=args.catalog,
            title=title,
            category=args.category,
            tier0_only=args.tier0_only,
            ollama_url=args.ollama_url,
            preferred_model=args.model,
            canonical_registry=registry,
            use_fewshot=use_fewshot,
        )
        meta: dict[str, Any] = {
            "id": fid,
            "catalog": args.catalog,
            "title": title,
            "category": args.category,
            "group": args.group.strip(),
            "vars": res["variables"],
            "siteSection": args.site_section.strip(),
            "varsInference": res["varsInference"],
        }
        rendered = render_md_document(meta, res["body"])
        out_path = Path(args.out) if args.out else (CATALOGS_DIR / args.catalog / f"{fid}.md")
        audit_res = validate_rendered_markdown(rendered, out_path.name, args.catalog)

        print_preview(out_path.name, res, audit_res)
        if args.fhir_out:
            fhir_path = Path(args.fhir_out)
            fhir_path.parent.mkdir(parents=True, exist_ok=True)
            fhir_path.write_text(json.dumps(res["fhirBundle"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"[FHIR R4] Bundle exportado -> {fhir_path} ({len(res['fhirBundle']['entry'])} recursos)")
        if args.print_fhir:
            print("\n--- Bundle HL7 FHIR R4 ---")
            print(json.dumps(res["fhirBundle"], indent=2, ensure_ascii=False))
        if args.dry_run:
            print("\n--- Vista previa .md generado ---")
            print(rendered)
            return 0 if audit_res["passed"] else 1

        if not audit_res["passed"]:
            print("[BLOQUEADO] La ficha no superó audit_catalogs_md.py; no se escribió en disco.", file=sys.stderr)
            return 1

        should_write = args.yes
        if not args.yes:
            ans = input(f"¿Guardar ficha en {out_path}? [S/n]: ").strip().lower()
            should_write = ans in {"", "s", "si", "sí", "y", "yes"}
        if should_write:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(rendered, encoding="utf-8")
            print(f"[OK] Ficha guardada en {out_path} ({out_path.stat().st_size} bytes)")
        return 0

    # Modo 2: Refinar cola pendiente (--refine-pending)
    if args.refine_pending:
        pending = find_pending_files(include_openclaw=True)
        if not pending:
            print("[REFINE-PENDING] No hay fichas pendientes (varsInference: tier0_pending / auto).")
            return 0
        if not args.tier0_only and not resolve_ollama_url_for_inference(args.ollama_url):
            print(
                f"[OFFLINE] LEGION (:11434) no responde. Hay {len(pending)} ficha(s) en cola pendientes de MedGemma 2."
            )
            return 2
        targets = pending
    elif args.file:
        p = Path(args.file)
        if not p.is_absolute():
            p = (ROOT_DIR / p).resolve()
        if not p.exists():
            print(f"[ERROR] Archivo no encontrado: {p}", file=sys.stderr)
            return 1
        targets = [p]
    elif args.catalog:
        cat_dir = CATALOGS_DIR / args.catalog
        if not cat_dir.exists():
            print(f"[ERROR] Catálogo no encontrado: {cat_dir}", file=sys.stderr)
            return 1
        targets = sorted(f for f in cat_dir.glob("*.md") if not f.name.startswith("_"))
    else:
        parser.print_help()
        return 0

    summary_rows: list[dict[str, Any]] = []
    failures = 0
    for target in targets:
        info = infer_file(
            target,
            tier0_only=args.tier0_only,
            ollama_url=args.ollama_url,
            preferred_model=args.model,
            dry_run=args.dry_run,
            auto_confirm=args.yes,
            canonical_registry=registry,
            use_fewshot=use_fewshot,
        )
        if info.get("error"):
            failures += 1
            print(f"[ERROR] {target.name}: {info['error']}", file=sys.stderr)
            continue
        if args.dry_run or args.yes:
            print_preview(
                target.name,
                info,
                {"passed": info["audit_passed"], "violations": info["audit_violations"]},
                info["diff"] if args.dry_run else None,
            )
        if not info["audit_passed"]:
            failures += 1
        summary_rows.append({
            "file": info["file"],
            "varsInference": info["varsInference"],
            "model": info["model"],
            "fhirResourceType": info["fhirResourceType"],
            "icd10Codes": info["icd10Codes"],
            "variables_count": info["variables_count"],
            "audit_passed": info["audit_passed"],
            "updated": info["updated"],
        })
        if args.fhir_out and len(targets) == 1:
            fhir_path = Path(args.fhir_out)
            fhir_path.parent.mkdir(parents=True, exist_ok=True)
            fhir_path.write_text(json.dumps(info["fhirBundle"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"[FHIR R4] Bundle exportado -> {fhir_path} ({len(info['fhirBundle']['entry'])} recursos)")
        if args.print_fhir and len(targets) == 1:
            print("\n--- Bundle HL7 FHIR R4 ---")
            print(json.dumps(info["fhirBundle"], indent=2, ensure_ascii=False))

    if args.json_summary:
        print(json.dumps({"processed": len(summary_rows), "failures": failures, "items": summary_rows}, indent=2, ensure_ascii=False))
    return 1 if failures > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
