---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (M1..M9 completados: validación clínica 4/4 OK, editor dev-only, RAE posoperatorio)
- **Ultimo cambio**: 2026-12-25
- **Proximo paso**: Opcional M10 CU-4/5/6 (~30 ej. QLoRA).
- **Bloqueadores**: ninguno
- **Conversacion activa**: [a4ced05e](conversation://a4ced05e-e5d5-464e-bf67-f869478f4882)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
