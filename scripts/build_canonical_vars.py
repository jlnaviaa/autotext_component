#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_canonical_vars.py — Generador Determinista Tier 0 (0 Tokens Cloud)
del Diccionario Canónico de Variables Clínicas (`templates/variables_canonical.json`).

Recorre en modo solo-lectura todas las fichas `.md` de `templates/catalogs/01..14/`
para extraer el inventario unificado de variables (`id`, `label`, `type`, `defaultValue`,
`options`, frecuencia y catálogos) que guía la inferencia de MedGemma 2 sin crear IDs duplicados.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from audit_catalogs_md import CATALOGS_DIR, parse_frontmatter  # noqa: E402
from fhir_mapper import infer_variable_fhir_descriptor  # noqa: E402

DEFAULT_OUT_PATH = ROOT_DIR / "templates" / "variables_canonical.json"

CANONICAL_ALIAS_MAP: dict[str, str] = {
    # Lateralidad
    "ojo_intervenido": "ojo",
    "ojo_operado": "ojo",
    "ojo_intervenir": "ojo",
    "lateralidad": "ojo",
    # Examen físico bilateral OD | OI
    "cristalino_od": "cris_od",
    "cristalino_oi": "cris_oi",
    "excavacion_od": "exc_od",
    "excavacion_oi": "exc_oi",
    "avl_sc_od": "avsc_od",
    "avl_sc_oi": "avsc_oi",
    "od_av_sc_lejos": "avsc_od",
    "oi_av_sc_lejos": "avsc_oi",
    "avl_cc_od": "avcc_od",
    "avl_cc_oi": "avcc_oi",
    "od_av_cc_lejos": "avcc_od",
    "oi_av_cc_lejos": "avcc_oi",
    # Biometría y LIO
    "tipo_lente": "lente_intraocular",
    "lente": "lente_intraocular",
    "tipo_lente_consentimiento": "lente_intraocular",
    "poder_lente": "poder_lio",
    "eje_lente": "eje_torico",
    "longitud_axial": "longitud_axial_mm",
    "al_mm": "longitud_axial_mm",
    "acd": "acd_mm",
    "queratometria": "queratometria_k1_k2",
    # Formulación CU-2
    "antibiotico": "nombre_comercial_antibiotico",
    "antibiotico_topico": "nombre_comercial_antibiotico",
    "corticoide": "nombre_comercial_corticoide",
    "corticoide_topico": "nombre_comercial_corticoide",
    "aine": "nombre_comercial_aine",
    "aine_topico": "nombre_comercial_aine",
    # Control y sede
    "ubicacion_control": "sede_control",
    "consultorio_control": "sede_control",
    "hora_control": "control_hora",
    # Láser YAG
    "energia_laser": "energia_mj",
    "numero_disparos": "cantidad_disparos",
    "disparos": "cantidad_disparos",
    "fecha_control": "control_fecha_texto",
    # Superficie ocular / pterigión
    "localizacion_pterigion": "ubicacion_pterigion",
    "sutura_injerto": "fijacion_injerto",
}


def resolve_canonical_id(var_id: str) -> str:
    """Devuelve el identificador canónico para un alias conocido, o el mismo id si no aplica."""
    return CANONICAL_ALIAS_MAP.get(var_id, var_id)


def build_canonical_registry(catalogs_dir: Path | None = None) -> dict[str, Any]:
    """Construye el diccionario canónico en memoria sin modificar ningún fichero `.md`."""
    target_dir = catalogs_dir or CATALOGS_DIR
    buckets: dict[str, dict[str, Any]] = {}
    scanned_files = 0

    if target_dir.exists():
        for md_path in sorted(target_dir.rglob("*.md")):
            if md_path.name.startswith("_"):
                continue
            scanned_files += 1
            raw = md_path.read_text(encoding="utf-8", errors="replace")
            meta, _body, _errors = parse_frontmatter(raw, md_path.name)
            cat_name = md_path.parent.name
            for raw_var in meta.get("vars") or []:
                if not isinstance(raw_var, dict) or not raw_var.get("id"):
                    continue
                vid = str(raw_var["id"]).strip()
                entry = buckets.setdefault(
                    vid,
                    {
                        "count": 0,
                        "catalogs": set(),
                        "labels": Counter(),
                        "types": Counter(),
                        "defaults": Counter(),
                        "placeholders": Counter(),
                        "options_ordered": [],
                        "options_seen": set(),
                    },
                )
                entry["count"] += 1
                entry["catalogs"].add(cat_name)

                label = str(raw_var.get("label") or vid).strip()
                if label:
                    entry["labels"][label] += 1

                vtype = str(raw_var.get("type") or "text").strip().lower()
                entry["types"][vtype] += 1

                dv = str(raw_var.get("defaultValue") or "").strip()
                entry["defaults"][dv] += 1

                ph = str(raw_var.get("placeholder") or "").strip()
                if ph:
                    entry["placeholders"][ph] += 1

                for opt in raw_var.get("options") or []:
                    opt_s = str(opt).strip()
                    if opt_s and opt_s not in entry["options_seen"]:
                        entry["options_seen"].add(opt_s)
                        entry["options_ordered"].append(opt_s)

    aliases_by_canonical: dict[str, list[str]] = {}
    for alias_id, canon_id in CANONICAL_ALIAS_MAP.items():
        aliases_by_canonical.setdefault(canon_id, []).append(alias_id)

    variables_map: dict[str, dict[str, Any]] = {}
    ranked_ids = sorted(buckets.keys(), key=lambda k: (-buckets[k]["count"], k))

    for vid in ranked_ids:
        b = buckets[vid]
        best_label = b["labels"].most_common(1)[0][0] if b["labels"] else vid
        best_type = b["types"].most_common(1)[0][0] if b["types"] else "text"
        best_default = b["defaults"].most_common(1)[0][0] if b["defaults"] else ""
        primary_cat = sorted(b["catalogs"])[0] if b["catalogs"] else ""
        rec: dict[str, Any] = {
            "id": vid,
            "label": best_label,
            "type": best_type,
            "defaultValue": best_default,
            "usageCount": b["count"],
            "catalogs": sorted(b["catalogs"]),
            "fhir": infer_variable_fhir_descriptor(
                var_id=vid,
                label=best_label,
                var_type=best_type,
                catalog_id=primary_cat,
            ),
        }
        if b["options_ordered"]:
            rec["options"] = b["options_ordered"]
        if b["placeholders"]:
            rec["placeholder"] = b["placeholders"].most_common(1)[0][0]
        if vid in aliases_by_canonical:
            rec["aliases"] = sorted(aliases_by_canonical[vid])
        variables_map[vid] = rec

    priority_summary: list[dict[str, Any]] = []
    for vid in ranked_ids[:25]:
        v = variables_map[vid]
        compact: dict[str, Any] = {
            "id": v["id"],
            "label": v["label"],
            "type": v["type"],
            "defaultValue": v["defaultValue"],
            "fhirResource": v["fhir"]["resourceType"],
            "fhirPath": v["fhir"]["fhirPath"],
        }
        if v.get("options"):
            compact["options"] = v["options"][:6]
        priority_summary.append(compact)

    return {
        "schemaVersion": "1.2.0",
        "fhirVersion": "4.0.1",
        "generatedAt": datetime.now().isoformat(timespec="seconds"),
        "scannedFiles": scanned_files,
        "uniqueVariables": len(variables_map),
        "alias_map": dict(CANONICAL_ALIAS_MAP),
        "priorityPromptSummary": priority_summary,
        "variables": variables_map,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera templates/variables_canonical.json desde los 14 catálogos .md (Tier 0, 0 tokens)."
    )
    parser.add_argument(
        "--catalogs-dir",
        default="",
        help="Carpeta alternativa de catálogos (por defecto: templates/catalogs).",
    )
    parser.add_argument(
        "--out",
        default=str(DEFAULT_OUT_PATH),
        help="Ruta de salida para variables_canonical.json.",
    )
    args = parser.parse_args()

    cat_dir = Path(args.catalogs_dir).resolve() if args.catalogs_dir else CATALOGS_DIR
    registry = build_canonical_registry(cat_dir)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"[CANONICAL VARS] Escaneados: {registry['scannedFiles']} .md | "
        f"Variables únicas: {registry['uniqueVariables']} | "
        f"Salida -> {out_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
