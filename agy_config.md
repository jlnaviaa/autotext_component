---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (CU-2 M1..M4, M5 0-EPS/3-LIO y M6 CU-7 YAG-láser completados)
- **Ultimo cambio**: 2026-12-24
- **Proximo paso**: Checklist clínico 4 puntos en PWA; siguiente micro-tarea M7: CU-8 EXCIMER-láser (LASIK/PRK) + num_predict 2048.
- **Bloqueadores**: ninguno
- **Conversacion activa**: [6fc7f1e5](conversation://6fc7f1e5-b9a2-4dbb-8456-bdb7ee280f81)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
