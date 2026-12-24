---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (plan CU-2 Catarata/RLE + inferencia `{{vars}}` guardado; E2E/FHIR/PWA verificados)
- **Ultimo cambio**: 2026-12-24
- **Proximo paso**: Al aprobar, ejecutar `M1_cu2_clinical_catalog_cards` (`docs/plan_cu2_catarata_rle_var_inference.md`, 4 micro-tareas `M1..M4`); checklist clínico 4 puntos en PWA.
- **Bloqueadores**: ninguno (ejecución `M1..M4` en espera de aprobación explícita)
- **Conversacion activa**: [e6bebb83](conversation://e6bebb83-0103-426d-a571-3878572c345e)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
