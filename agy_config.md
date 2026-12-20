---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (inferencia automática de variables MedGemma 2 + fallback Tier 0 implementada; PWA 100% estática y offline)
- **Ultimo cambio**: 2026-12-20
- **Proximo paso**: Probar `infer_vars_medgemma2.py` desde HP-ENVY contra LEGION (`:11434`, `medgemma2-oftalmo`) y hacer push via `checkpoint`/`session-close`.
- **Bloqueadores**: ninguno
- **Conversacion activa**: [52f32e45](conversation://52f32e45-d539-4fc2-b26e-b18fecbab9d7)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
