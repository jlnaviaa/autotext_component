#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
curate_catalogs_openclaw.py — Agente Curador Lingüístico y de Pureza de Catálogos (0 Tokens Cloud)
para OpenClaw (:18799 en NAS-760025) conectado a Ollama nativo en LEGION (:11434).

Funciones:
  1. Congela frontmatter YAML y enmascara tokens {{variable}} (__VAR_0__) para 0 riesgo de corrupción.
  2. Fase Tier 0 (determinista, 0 tokens): limpia ruido de Google Sites, corrige erratas mecánicas
     (NOpañuelos, alarma.Sí, Sí condicional, tildes clínicas) y normaliza líneas en MAYÚSCULAS
     sostenidas a "Tipo oración" preservando intacta la nomenclatura médica en MAYÚSCULAS.
  3. Fase Tier 2 (SLM local en LEGION :11434 — qwen2.5:14b o corrector-es, 0 tokens cloud):
     revisa ortografía, gramática y estilo médico en "Tipo oración", y poda cualquier oración
     que pertenezca a otro catálogo (p. ej. medicamentos infiltrados en recomendaciones o signos de alarma).
  4. Verifica con audit_catalogs_md.py que el resultado cumpla < 2 KB y 0 violaciones.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.request
from pathlib import Path
from typing import Any

from audit_catalogs_md import (
    ALARM_BLOCK_RE,
    CATALOG_SPECS,
    DOSING_PATTERN_RE,
    MAX_BYTES,
    MEDICAL_UPPER_ALLOWLIST,
    OUTPATIENT_DRUG_RE,
    ROOT_DIR,
    VAR_TOKEN_RE,
    audit_file,
    collect_target_files,
    is_allowed_uppercase_token,
)

DEFAULT_MODELS = [
    "medgemma2-oftalmo:latest",
    "medgemma2:latest",
    "qwen2.5:14b",
    "corrector-es:latest",
    "qwen2.5:7b",
]

CATALOG_PURITY_INSTRUCTIONS: dict[str, str] = {
    "01_identificacion": "Conserva únicamente campos de identificación y contexto de atención. Elimina diagnósticos, hallazgos físicos o medicamentos.",
    "02_anamnesis_antecedentes": "Conserva únicamente motivo de consulta, enfermedad actual y antecedentes médicos/oculares. Elimina hallazgos de examen físico o recetas.",
    "03_examen_fisico": "Conserva únicamente hallazgos objetivos del examen físico oftalmológico. Elimina diagnósticos definitivos, recomendaciones o fármacos.",
    "04_paraclinicos": "Conserva únicamente solicitud o lectura clínica breve de exámenes diagnósticos/paraclínicos. Elimina fórmulas médicas o cuidados en casa.",
    "05_analisis_diagnostico": "Conserva únicamente impresión diagnóstica CIE-10 y análisis/conducta clínica razonada. Elimina esquemas posológicos de medicamentos, bloques de signos de alarma o directorios comerciales.",
    "06_consentimiento_informado": "Conserva únicamente explicación de naturaleza, beneficios, alternativas y riesgos médico-legales del procedimiento, sin datos personales ni recetas.",
    "07_descripcion_procedimiento": "Conserva únicamente la nota técnica quirúrgica o de procedimiento láser paso a paso. Elimina recomendaciones ambulatorias para el hogar o recetas de egreso.",
    "08_formulacion_medica": "Conserva exclusivamente medicamentos, concentraciones, presentaciones, vía ocular, frecuencia, duración y cantidades.",
    "09_recomendaciones_patologia": "Conserva únicamente medidas no farmacológicas y hábitos de autocuidado por patología. ELIMINA cualquier nombre de medicamento, gotas con principio activo, dosis o bloque de signos de alarma.",
    "10_recomendaciones_previas": "Conserva únicamente preparación previa al procedimiento quirúrgico o láser. ELIMINA medicamentos posoperatorios específicos y signos de alarma postoperatorios.",
    "11_recomendaciones_posteriores": "Conserva únicamente cuidados físicos e higiénicos generales posteriores al procedimiento. ELIMINA cualquier nombre de medicamento específico, concentración o frecuencia de gotas (que pertenecen a formulación médica) y ELIMINA párrafos de signos de alarma (que pertenecen a signos de alarma).",
    "12_signos_alarma": "Conserva únicamente síntomas de alarma temprana y ruta de atención de urgencias. ELIMINA nombres de medicamentos o esquemas posológicos.",
    "13_interconsulta_remision_control": "Conserva únicamente orden clínica de interconsulta/remisión, cita de control postoperatorio o incapacidad médica. ELIMINA directorios comerciales de ópticas.",
    "14_interconsulta_convenios": "Conserva únicamente datos de direccionamiento externo, convenios, ópticas aliadas, horarios, direcciones y teléfonos.",
}


def resolve_ollama_url(explicit_url: str = "") -> str | None:
    candidates = []
    if explicit_url:
        candidates.append(explicit_url.rstrip("/"))
    if os.environ.get("OLLAMA_URL"):
        candidates.append(os.environ["OLLAMA_URL"].rstrip("/"))
    candidates.extend([
        "http://127.0.0.1:11434",
        "http://localhost:11434",
        "http://192.168.0.212:11434",
        "http://LEGION:11434",
    ])
    seen: set[str] = set()
    for base in candidates:
        if base in seen:
            continue
        seen.add(base)
        try:
            req = urllib.request.Request(f"{base}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=2.5) as resp:
                if resp.status == 200:
                    return base
        except Exception:
            continue
    return None


def pick_available_model(base_url: str, preferred: str = "") -> str | None:
    try:
        with urllib.request.urlopen(f"{base_url}/api/tags", timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            installed = [m.get("name", "") for m in data.get("models", [])]
    except Exception:
        return None

    search_order = ([preferred] if preferred else []) + DEFAULT_MODELS
    for cand in search_order:
        for inst in installed:
            if inst == cand or inst.startswith(cand.split(":")[0] + ":"):
                return inst
    return installed[0] if installed else None


def deterministic_tier0_clean(text: str, catalog_id: str) -> str:
    """Limpieza determinista (0 tokens): ortografía mecánica, Tipo oración, siglas médicas y poda obvia."""
    lines = text.replace("\r\n", "\n").splitlines()
    cleaned_lines: list[str] = []

    spec = CATALOG_SPECS.get(catalog_id, {})

    for raw_ln in lines:
        ln = raw_ln.strip()
        if not ln:
            cleaned_lines.append("")
            continue
        if ln.startswith("<!--") or ln.lower().endswith(".pdf") or ln.startswith("Jose Luis Navia Avila MD"):
            continue

        # Proteger tokens {{variable}}
        saved_vars: list[str] = []

        def _mask_var(m: re.Match[str]) -> str:
            saved_vars.append(m.group(0))
            return f"__VAR{len(saved_vars) - 1}__"

        work = VAR_TOKEN_RE.sub(_mask_var, ln)

        # Correcciones ortográficas/tipográficas mecánicas
        work = re.sub(r"\bNO([a-záéíóúñü]+)", r"no \1", work)
        work = re.sub(r"([a-záéíóúñü])\.([A-ZÁÉÍÓÚÑÜ])", r"\1. \2", work)
        work = re.sub(r"(^|[.\s])S[íi](\s+durante\b)", r"\1Si\2", work)
        work = re.sub(
            r"(^|[.!?]\s+)Sí(\s+(?:presenta|posterior|observa|nota|usted|existe|hay|tiene|persiste)\b)",
            r"\1Si\2",
            work,
        )
        work = re.sub(
            r"\bdolor\s+que\s+disminuye\s+con\s+la\s+no\s+medicaci[oó]n\b",
            "dolor ocular intenso que no cede con la analgesia indicada",
            work,
            flags=re.IGNORECASE,
        )
        typo_Fixes = [
            (r"\bcomuniquese\b", "comuníquese"),
            (r"\bdirijase\b", "diríjase"),
            (r"\bparpado\b", "párpado"),
            (r"\bparpados\b", "párpados"),
            (r"\bcornea\b", "córnea"),
            (r"\bmacula\b", "mácula"),
            (r"\bvitreo\b", "vítreo"),
            (r"\bquirurgico\b", "quirúrgico"),
            (r"\bquirurgica\b", "quirúrgica"),
            (r"\bquirurgicos\b", "quirúrgicos"),
            (r"\bquirurgicas\b", "quirúrgicas"),
            (r"\boftalmologico\b", "oftalmológico"),
            (r"\boftalmologica\b", "oftalmológica"),
            (r"\bdiagnostico\b", "diagnóstico"),
            (r"\bdiagnosticos\b", "diagnósticos"),
            (r"\besteril\b", "estéril"),
            (r"\bWhatsapp\b", "WhatsApp"),
        ]
        for pat, rep in typo_Fixes:
            work = re.sub(pat, rep, work, flags=re.IGNORECASE)

        # Convertir palabras sueltas en MAYÚSCULAS sostenidas no médicas a minúsculas
        def _fix_upper_word(m: re.Match[str]) -> str:
            tok = m.group(0)
            if tok.startswith("__VAR") and tok.endswith("__"):
                return tok
            letters = [c for c in tok if c.isalpha()]
            if len(letters) >= 2 and all(c.isupper() for c in letters):
                if is_allowed_uppercase_token(tok):
                    return tok
                return tok.lower()
            return tok

        work = re.sub(r"\b[A-ZÁÉÍÓÚÑÜ0-9_/-]{2,}\b", _fix_upper_word, work)

        # Restaurar siglas clínicas si venían en minúscula en contexto exacto de sigla (OD, OI, AO, PIO, LIO, OCT, YAG, UV)
        for strict_acr in ("OD", "OI", "PIO", "LIO", "OCT", "YAG", "SLT", "LASIK", "PRK", "EDOF", "DMRE", "GPAA"):
            work = re.sub(rf"\b{strict_acr.lower()}\b", strict_acr, work)

        # Asegurar mayúscula al inicio de línea (tras viñeta opcional) y tras punto seguido ("Tipo oración")
        work = re.sub(
            r"^((?:[-*•]|\d+[.)])\s+)?([a-záéíóúñü])",
            lambda m: (m.group(1) or "") + m.group(2).upper(),
            work,
        )
        work = re.sub(
            r"([.!?]\s+)([a-záéíóúñü])",
            lambda m: m.group(1) + m.group(2).upper(),
            work,
        )
        work = re.sub(r"[ \t]{2,}", " ", work)

        # Restaurar {{variables}}
        for idx, v in enumerate(saved_vars):
            work = work.replace(f"__VAR{idx}__", v).replace(f"__var{idx}__", v)

        # Poda determinista de oraciones que violan pureza del catálogo
        if spec:
            if not spec.get("allow_alarm_signs", False) and ALARM_BLOCK_RE.search(work):
                continue
            if (
                not spec.get("allow_drugs", False)
                and not spec.get("allow_systemic_history", False)
                and not spec.get("allow_intraop_agents", False)
            ):
                # Filtrar oraciones dentro de la línea que contengan fármacos o dosis
                sentences = re.split(r"(?<=[.!?])\s+", work)
                kept_sentences = [
                    s for s in sentences
                    if not OUTPATIENT_DRUG_RE.search(s) and not DOSING_PATTERN_RE.search(s)
                ]
                if not kept_sentences:
                    continue
                work = " ".join(kept_sentences).strip()

        cleaned_lines.append(work)

    # Colapsar múltiples líneas en blanco
    out = "\n".join(cleaned_lines)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return out


def slm_curate_body(
    body: str,
    catalog_id: str,
    title: str,
    base_url: str,
    model: str,
) -> str | None:
    """Invoca Ollama nativo en LEGION (:11434) protegiendo placeholders {{variable}}."""
    saved_vars: list[str] = []

    def _mask(m: re.Match[str]) -> str:
        saved_vars.append(m.group(0))
        return f"[[VAR_{len(saved_vars) - 1}]]"

    masked_body = VAR_TOKEN_RE.sub(_mask, body)
    purity_rule = CATALOG_PURITY_INSTRUCTIONS.get(
        catalog_id,
        "Conserva únicamente la información clínica propia de este componente.",
    )

    system_prompt = (
        "Eres el Agente Curador Clínico de AutoText (OpenClaw + LEGION) para historias clínicas de medicina general y oftalmología.\n"
        "Tu tarea es revisar y depurar el texto Markdown recibido cumpliendo ESTRICTAMENTE estas 5 reglas:\n"
        "1. ORTOGRAFÍA, GRAMÁTICA Y ESTILO: Corrige errores ortográficos, tildes, concordancia y puntuación con redacción médica clara y concisa en español.\n"
        "2. FORMATO 'TIPO ORACIÓN': Usa mayúscula únicamente al inicio de cada párrafo/oración y en nombres propios. NUNCA uses palabras comunes en MAYÚSCULAS sostenidas.\n"
        "3. NOMENCLATURA MÉDICA INTACTA: Mantén SIEMPRE en MAYÚSCULAS las siglas médicas y oftalmológicas (OD, OI, AO, AV, PIO, LIO, OCT, RNFL, YAG, SLT, LASIK, PRK, EDOF, UV, BUT, MOE, DPAR, LOCS, IFIS, DMRE, GPAA, HTA, DM2, EPS, IPS, HC, códigos CIE-10 como H251 y numerales romanos I-IV).\n"
        f"4. PUREZA DEL CATÁLOGO ({catalog_id} - {title}): {purity_rule}\n"
        "5. PLACEHOLDERS INMUTABLES: Conserva EXACTAMENTE todos los marcadores [[VAR_0]], [[VAR_1]], etc. en su posición semántica sin modificarlos, sin traducirlos y sin agregar comentarios ni bloques ```markdown```.\n"
        "Devuelve ÚNICAMENTE el texto clínico depurado."
    )

    is_thinking_arch = any(
        k in model.lower() for k in ("medgemma", "gemma4", "qwen3", "deepseek", "qwq")
    )
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": masked_body},
        ],
        "stream": False,
        "options": {
            "temperature": 0.05,
            "num_ctx": 4096,
            "num_predict": 1024,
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
        with urllib.request.urlopen(req, timeout=150) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            out = (resp_data.get("message", {}).get("content") or "").strip()
    except Exception as exc:
        print(f"  [WARN] Error invocando Ollama ({base_url}, {model}): {exc}")
        return None

    # Limpiar cercas ``` si el modelo las agregó y caracteres CJK accidentales
    out = re.sub(r"^```(?:markdown|md|text)?\s*\n?", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\n?```\s*$", "", out)
    out = re.sub(r"[\u4e00-\u9fff]+", "", out).strip()

    # Verificar que todos los [[VAR_i]] sigan presentes exactamente una vez por aparición original
    for idx, orig_var in enumerate(saved_vars):
        token = f"[[VAR_{idx}]]"
        if out.count(token) != masked_body.count(token):
            print(f"  [GUARDRAIL] SLM alteró conteo de {token} ({orig_var}); conservando salida determinista segura.")
            return None
        out = out.replace(token, orig_var)

    return out


def rebuild_markdown(raw_text: str, new_body: str) -> str:
    norm = raw_text.replace("\r\n", "\n")
    parts = norm.split("\n---\n", 1)
    if len(parts) != 2:
        return new_body + "\n"
    header = parts[0]
    return f"{header}\n---\n{new_body.strip()}\n"


def curate_single_file(
    md_path: Path,
    use_slm: bool,
    ollama_url: str | None,
    model: str | None,
    force_slm: bool = False,
) -> tuple[bool, str]:
    before_audit = audit_file(md_path)
    catalog_id = before_audit["catalog"]
    raw_text = md_path.read_text(encoding="utf-8")
    norm = raw_text.replace("\r\n", "\n")
    parts = norm.split("\n---\n", 1)
    if len(parts) != 2:
        return False, "Frontmatter inválido"

    fm_block, orig_body = parts[0], parts[1].strip()
    if not orig_body:
        return before_audit["passed"], "Sin cuerpo de texto (receta modular)"

    # Extraer título del frontmatter para contexto del SLM
    m_title = re.search(r"^title:\s*(.+)$", fm_block, flags=re.MULTILINE)
    title = m_title.group(1).strip().strip('"') if m_title else md_path.stem

    # Paso 1: Tier 0 determinista
    candidate_body = deterministic_tier0_clean(orig_body, catalog_id)

    # Paso 2: Tier 2 SLM local (si se solicita por violaciones previas o --force-slm)
    need_slm = use_slm and ollama_url and model and (force_slm or not before_audit["passed"])
    if need_slm and ollama_url and model:
        slm_out = slm_curate_body(candidate_body, catalog_id, title, ollama_url, model)
        if slm_out:
            # Pasar filtro determinista final para garantizar Tipo oración y siglas intactas
            slm_polished = deterministic_tier0_clean(slm_out, catalog_id)
            if slm_polished:
                candidate_body = slm_polished

    updated_md = rebuild_markdown(norm, candidate_body)
    if len(updated_md.encode("utf-8")) >= MAX_BYTES:
        return False, f"Resultado excedería {MAX_BYTES} bytes"

    changed = updated_md != norm
    if changed:
        md_path.write_text(updated_md, encoding="utf-8")

    after_audit = audit_file(md_path)
    status = "CURADO_OK" if (after_audit["passed"] and changed) else ("OK_SIN_CAMBIOS" if after_audit["passed"] else "PENDIENTE_REVISION")
    return after_audit["passed"], status


def main() -> int:
    parser = argparse.ArgumentParser(description="Agente Curador OpenClaw + LEGION SLM para catálogos .md de AutoText")
    parser.add_argument("--file", default="", help="Curar un archivo .md específico")
    parser.add_argument("--catalog", default="", help="Curar únicamente una carpeta de catálogo (ej. 11_recomendaciones_posteriores)")
    parser.add_argument("--catalogs-only", action="store_true", help="Procesar solo templates/catalogs/*/*.md")
    parser.add_argument("--tier0-only", action="store_true", help="Aplicar solo limpieza determinista Tier 0 (0 SLM)")
    parser.add_argument("--force-slm", action="store_true", help="Pasar todos los archivos seleccionados por Ollama SLM en LEGION")
    parser.add_argument("--ollama-url", default="", help="Endpoint nativo de Ollama (ej. http://192.168.0.212:11434)")
    parser.add_argument("--model", default="", help="Modelo Ollama preferido (default: qwen2.5:14b / corrector-es)")
    args = parser.parse_args()

    targets = collect_target_files(args.file, args.catalogs_only)
    if args.catalog:
        targets = [p for p in targets if p.parent.name == args.catalog]

    ollama_url = None
    model = None
    use_slm = not args.tier0_only
    if use_slm:
        ollama_url = resolve_ollama_url(args.ollama_url)
        if ollama_url:
            model = pick_available_model(ollama_url, args.model)
            print(f"[OPENCLAW CURATOR] Motor SLM activo: {ollama_url} -> modelo '{model}'")
        else:
            print("[OPENCLAW CURATOR] Ollama no detectado; ejecutando en modo determinista Tier 0 seguro.")
            use_slm = False

    ok_count = 0
    changed_count = 0
    failed: list[str] = []

    for p in targets:
        passed, status = curate_single_file(p, use_slm, ollama_url, model, force_slm=args.force_slm)
        rel = str(p.relative_to(ROOT_DIR)).replace("\\", "/")
        if status == "CURADO_OK":
            changed_count += 1
            print(f"  [CURADO] {rel}")
        if passed:
            ok_count += 1
        else:
            failed.append(rel)
            print(f"  [ALERTA] {rel} -> requiere supervisión puntual de AGY")

    print(f"[RESUMEN CURADURÍA] Total: {len(targets)} | Aprobados: {ok_count} | Modificados: {changed_count} | Alertas: {len(failed)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
