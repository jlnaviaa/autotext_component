---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (MedGemma 2 verificado en LEGION `:11434` + exportación universal HL7 FHIR R4 en CLI y PWA)
- **Ultimo cambio**: 2026-12-20
- **Proximo paso**: Validar en consulta clínica real `autotext_component` (100 fichas + exportación `HL7 FHIR` / `Alt+F`).
- **Bloqueadores**: ninguno
- **Conversacion activa**: [94fef1d6](conversation://94fef1d6-f718-41dd-9c27-7a202488b229)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
