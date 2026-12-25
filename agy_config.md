---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (CU-2 M1..M4, M5 0-EPS/3-LIO, M6 CU-7 YAG, M7 CU-8 Excímer + editor.html, M8 pureza Cat. 11/ojo/CU-3 completados)
- **Ultimo cambio**: 2026-12-25
- **Proximo paso**: M9 validación clínica 4 puntos en PWA + editor.html; opcional M10 CU-4/5/6 (~30 ej. QLoRA).
- **Bloqueadores**: ninguno
- **Conversacion activa**: [6fc7f1e5](conversation://6fc7f1e5-b9a2-4dbb-8456-bdb7ee280f81)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
