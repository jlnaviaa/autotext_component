# AutoText Component (v14)

Compositor clínico oftalmológico modular (**React 19 + TypeScript + Vite + PWA Offline**), desacoplado de AutoText v13 como fuente única de verdad para los **14 catálogos clínicos `.md`**, variables interactivas `{{variable}}`, filtro rápido por las 9 secciones de Google Sites, impresión Carta con marca de agua (`Plantilla_Verum.svg`), exportación **HL7 FHIR R4 (`4.0.1`)** y curación/inferencia local con **OpenClaw + MedGemma 2**.

## Despliegue en Vivo (GitHub Pages)
- **URL:** `https://jlnaviaa.github.io/autotext_component/`
- **CI/CD:** Despliegue automático en cada push a `main` mediante [`.github/workflows/deploy-pages.yml`](.github/workflows/deploy-pages.yml) (con auditoría estricta de catálogos, tests Python, `typecheck` y `vitest`).

## Arquitectura Modular
- `templates/catalogs/01..14/`: **107** fichas clínicas `.md` depuradas (`120` `.md` auditados incluyendo `components/` y `pages/` según `training_memory/supervisor_audit_report.json`), con frontmatter YAML y correspondencia 1:1 de `{{variables}}` usando el ID canónico `ojo`.
- `build_modular.py --v14-only`: Compila `catalogs_v14.json`, `politica_datos_personales.json`, `sitios_trabajo.json` y `marca_agua/Plantilla_Verum.svg` hacia `app/public/data/`.
- `audit_catalogs_md.py --strict`: Auditor determinista Tier 0 (0 tokens cloud) de formato "Tipo oración", nomenclatura oftalmológica en MAYÚSCULAS (`OD`, `OI`, `PIO`, `LIO`, `CIE-10`), regla RAE `posoperatorio`, pureza por catálogo y política de datos personales.
- `curate_catalogs_openclaw.py` & `infer_vars_medgemma2.py`: Curador e inferencia de variables conectados a `LEGION:11434` (`medgemma2-oftalmo` / `medgemma2-autotext`, con fallback heurístico Tier 0).
- `scripts/build_canonical_vars.py`: Genera el registro canónico `templates/variables_canonical.json`.
- `fhir_mapper.py` & `app/src/utils/fhirExporter.ts`: Exportación universal **HL7 FHIR R4 (`4.0.1`)** con `LOINC`, `SNOMED CT`, `CIE-10`, `UCUM`, anonimización Categoría A y puente hacia `Master_Sheet`.
- `app/`: Interfaz React 19 + PWA offline con grilla 2 columnas OD/OI, Omnibox en 1 paso y combobox LIO editable.
- `app/dev-tools/editor.html`: Editor visual **dev-only** expuesto únicamente en `vite serve` (excluido de `dist/` y deploys de producción).
- `tests/`: Pruebas unitarias Python (`test_infer_vars_medgemma2.py`).

## Comandos Rápidos (Desarrollo Local)

```powershell
# 1. Auditar catálogos (Tier 0, 0 tokens) y correr pruebas Python
python .\audit_catalogs_md.py --strict --summary-json
python -m unittest discover -s tests -p "test_*.py" -v

# 2. Compilar datos v14 y ejecutar interfaz en desarrollo (SSD local)
cd app
npm install
npm run dev

# 3. Compilar PWA de producción y correr pruebas unitarias
npm run typecheck
npm test
npm run build

# 4. Validación de calidad y seguridad (Gauntlet 0 tokens)
pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1
```

## Repositorios Sincronizados
- **Gitea local (NAS):** `ssh://git@NAS-760025.local:2222/jlnaviaa/autotext_component.git`
- **GitHub (Pages):** `https://github.com/jlnaviaa/autotext_component.git`
