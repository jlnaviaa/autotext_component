#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
migrate_canonical_ojo.py — Migrador determinista Tier 0 (0 tokens cloud)
de `ojo_intervenido` -> `ojo` en los 14 catálogos clínicos .md.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOGS_DIR = ROOT_DIR / "templates" / "catalogs"

DECL_OJO_RE = re.compile(r'"id"\s*:\s*"ojo"')
DECL_LEGACY_RE = re.compile(r'"id"\s*:\s*"ojo_intervenido"')
TOKEN_LEGACY_RE = re.compile(r"\{\{\s*ojo_intervenido\s*\}\}")


def migrate(dry_run: bool = False) -> tuple[int, int]:
    scanned = 0
    updated = 0
    for md_path in sorted(CATALOGS_DIR.rglob("*.md")):
        if md_path.name.startswith("_"):
            continue
        scanned += 1
        raw = md_path.read_text(encoding="utf-8")
        if "ojo_intervenido" not in raw:
            continue
        if DECL_OJO_RE.search(raw):
            print(f"[SKIP] {md_path.relative_to(ROOT_DIR)}: ya declara 'ojo'")
            continue
        new_text = DECL_LEGACY_RE.sub('"id":"ojo"', raw)
        new_text = TOKEN_LEGACY_RE.sub("{{ojo}}", new_text)
        if new_text != raw:
            updated += 1
            if not dry_run:
                md_path.write_text(new_text, encoding="utf-8")
            print(f"[{'DRY' if dry_run else 'UPD'}] {md_path.relative_to(ROOT_DIR)}")
    print(f"[MIGRATE OJO] Revisados: {scanned} | Actualizados: {updated}")
    return scanned, updated


def main() -> int:
    parser = argparse.ArgumentParser(description="Migra ojo_intervenido -> ojo en templates/catalogs/*.md")
    parser.add_argument("--dry-run", action="store_true", help="Solo muestra los cambios sin escribir.")
    args = parser.parse_args()
    migrate(dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
