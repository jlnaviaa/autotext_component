---
name: autotext_component
description: Compositor clinico oftalmologico modular React 19 + PWA (AutoText v14), fuente unica de los 14 catalogos .md y pipeline OpenClaw + MedGemma 2.
---

## Estado Actual (snapshot)
- **Fase**: activo (desplegado en Gitea :2222 y GitHub Pages `jlnaviaa.github.io/autotext_component`; 100 fichas activas limpias / 113 auditadas 0 violaciones; OpenClaw + MedGemma 2)
- **Ultimo cambio**: 2026-12-14
- **Proximo paso**: Ejecutar plan aprobado CRUD OpenClaw (`C1..C3`: `CATALOGS_INDEX.md` 2 niveles, `OPENCLAW_PROMPT_CRUD.md`, `sync_openclaw_crud.py` con expander inline `{{var:[tipo:predeterminado]}}`) + `C4` Editor de variables estilo v13 en UI React (push via `checkpoint`/`session-close`).
- **Bloqueadores**: ninguno
- **Conversacion activa**: [74722537](conversation://74722537-908d-4284-ba44-49307c5eb0d4)

## Flujo de Trabajo
1. Editar o ingestar fichas en `templates/catalogs/01..14/` (o via OpenClaw `:18799`).
2. Curar con `python curate_catalogs_openclaw.py --catalogs-only` (LEGION `:11434`, `medgemma2-oftalmo`).
3. Auditar Tier 0 (0 tokens): `python audit_catalogs_md.py --strict --summary-json`.
4. Compilar y probar UI en SSD local (`C:\Desarrollo\autotext_component\app`): `npm run build` y `npm test`.
5. Validar Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`.
