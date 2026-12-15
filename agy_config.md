---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (desacoplado de Autotext v13 en main limpio; 123/123 catalogos M1-M5 + OpenClaw + MedGemma 2)
- **Ultimo cambio**: 2026-12-14
- **Proximo paso**: Validar en consulta clinica real y ampliar fichas .md (<2 KB) curadas con medgemma2-oftalmo
- **Bloqueadores**: ninguno
- **Conversacion activa**: [74722537](conversation://74722537-908d-4284-ba44-49307c5eb0d4)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
