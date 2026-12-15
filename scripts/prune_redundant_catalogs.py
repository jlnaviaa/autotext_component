#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prune_redundant_catalogs.py — Depuracion determinista Tier 0 (0 tokens cloud)
Elimina fichas SEED redundantes en templates/catalogs/ y JSONs legacy v13 en app/public/data/,
conservando las 86 fichas importadas de Google Sites (source: google_sites) y sus {{variables}}.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOGS_DIR = ROOT / "templates" / "catalogs"
PUBLIC_DATA_DIR = ROOT / "app" / "public" / "data"

SMART_REDUNDANT_CATS = {"02_anamnesis_antecedentes", "03_examen_fisico"}
KEEP_PUBLIC_JSON = {
    "catalogs_v14.json",
    "politica_datos_personales.json",
    "sitios_trabajo.json",
}

VAR_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")
SOURCE_RE = re.compile(r"^source:\s*(.+)$", re.M)
ID_IN_VARS_RE = re.compile(r'"id"\s*:\s*"([^"]+)"')


def is_url_catalog(raw: str) -> bool:
    fm = raw.split("\n---\n", 1)[0] if raw.startswith("---\n") else ""
    m = SOURCE_RE.search(fm)
    return bool(m and "google_sites" in m.group(1).lower())


def check_vars_parity(raw: str) -> list[str]:
    if not raw.startswith("---\n") or "\n---\n" not in raw:
        return ["missing_frontmatter"]
    fm, body = raw.split("\n---\n", 1)
    declared = set(ID_IN_VARS_RE.findall(fm))
    used = set(VAR_RE.findall(body))
    issues: list[str] = []
    missing = sorted(used - declared)
    if missing:
        issues.append(f"undeclared_vars:{','.join(missing)}")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Poda determinista de catalogos redundantes (Tier 0)")
    parser.add_argument("--mode", choices=["smart", "strict-urls"], default="smart")
    parser.add_argument("--apply", action="store_true", help="Ejecutar eliminacion real (por defecto dry-run)")
    args = parser.parse_args()

    removed_md: list[str] = []
    kept_url = 0
    kept_seed = 0
    var_issues: dict[str, list[str]] = {}

    for md in sorted(CATALOGS_DIR.rglob("*.md")):
        raw = md.read_text(encoding="utf-8").replace("\r\n", "\n")
        cat = md.parent.name
        from_url = is_url_catalog(raw)
        should_remove = False
        if not from_url:
            if args.mode == "strict-urls":
                should_remove = True
            elif args.mode == "smart" and cat in SMART_REDUNDANT_CATS:
                should_remove = True

        if should_remove:
            removed_md.append(str(md.relative_to(ROOT)).replace("\\", "/"))
            if args.apply:
                md.unlink()
        else:
            if from_url:
                kept_url += 1
            else:
                kept_seed += 1
            issues = check_vars_parity(raw)
            if issues:
                var_issues[str(md.relative_to(ROOT)).replace("\\", "/")] = issues

    removed_json: list[str] = []
    if PUBLIC_DATA_DIR.exists():
        for jf in sorted(PUBLIC_DATA_DIR.glob("*.json")):
            if jf.name not in KEEP_PUBLIC_JSON:
                removed_json.append(str(jf.relative_to(ROOT)).replace("\\", "/"))
                if args.apply:
                    jf.unlink()

    summary = {
        "mode": args.mode,
        "applied": args.apply,
        "kept_url_catalogs": kept_url,
        "kept_functional_seed_catalogs": kept_seed,
        "total_kept_catalogs": kept_url + kept_seed,
        "removed_md_count": len(removed_md),
        "removed_md": removed_md,
        "removed_public_json_count": len(removed_json),
        "removed_public_json": removed_json,
        "var_parity_issues": var_issues,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 1 if var_issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
