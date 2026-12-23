---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (E2E MedGemma 2 + HL7 FHIR R4 + PWA `200 OK` verificados; listo para validación en consulta real)
- **Ultimo cambio**: 2026-12-21
- **Proximo paso**: Confirmar checklist de 4 puntos en consulta clínica real (`https://jlnaviaa.github.io/autotext_component/`).
- **Bloqueadores**: ninguno
- **Conversacion activa**: [0c78bad0](conversation://0c78bad0-099d-49d6-bfeb-1b29cb59e40a)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
