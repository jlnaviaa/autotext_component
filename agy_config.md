---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (148 .md auditados OK, catálogos 04/05/06/07 alineados y motor React v14 actualizado)
- **Ultimo cambio**: 2026-12-27
- **Proximo paso**: Recompilar `dist/` en SSD local (`npm run build`) y reconstruir `medgemma2-autotext` en `LEGION :11434`.
- **Bloqueadores**: ninguno
- **Conversacion activa**: [e4cdfc50](conversation://e4cdfc50-3967-482a-b99b-2b63b518963e)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
