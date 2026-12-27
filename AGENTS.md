# AGENTS.md — autotext_component (v14)

> Global: @[AGENTS.md](../../AGENTS.md)

## 1. Stack y Arquitectura
- **Propósito:** Compositor clínico oftalmológico modular (**React 19 + TS + Vite + PWA Offline**) con **HL7 FHIR R4**, 14 catálogos `.md` (`templates/catalogs/01..14/`) y **OpenClaw (`:18799`) + MedGemma 2 (`LEGION :11434`)**.
- **SSD local (`STRAT-01`):** Cero `node_modules` sobre SMB; usar `C:\Desarrollo\autotext_component\app`.
- **Editor dev-only:** `app/dev-tools/editor.html` solo en `vite serve` (excluido de `dist/`).

## 2. Comandos Canónicos
- Auditar (0 tokens): `python .\audit_catalogs_md.py --strict --summary-json`
- Compilar v14: `python .\build_modular.py --v14-only --out-dir app\public\data`
- Tests Python: `python -m unittest discover -s tests -p "test_*.py" -v`
- UI (SSD local): `npm run typecheck; npm test; npm run build`
- Gauntlet: `pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1`

## 3. Reglas Infranqueables
- **Privacidad:** Cat. A (`02..07,09,14`) sin datos personales; `01_identificacion` Cat. B efímera.
- **Clínica:** 1:1 `vars:`↔`{{var}}`, `ojo` canónico (`_od`/`_oi` bilateral), "Tipo oración", siglas MAYÚSCULAS y RAE `posoperatorio`.
- **Contexto:** Mantener `agy_config.md` < 3 KB con `project-snapshot`.
