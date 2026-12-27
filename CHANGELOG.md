# Autotext — Historial de Cambios (CHANGELOG)

Este archivo contiene el historial completo de iteraciones del proyecto.
No es necesario leerlo a menos que el usuario pregunte por el historial.

---

## Resumen Histórico Heredado (AutoText v1–v13, congelado en `Autotext`)
- **v1–v12:** Evolución desde formularios estáticos hasta plantillas HTML autocontenidas (`Autotext_Final.html`) con layout `OD/OI`, `defaultValue`, iframe para Google Sites y subcarpeta `web/` (`v13-stable` congelado en `Autotext`).

---

## AutoText Component v14 (`autotext_component`)

### [2026-12-07 / 2026-12-10] — Desacoplamiento React 19 + PWA + 14 Catálogos `.md`
- Creación del repositorio independiente `autotext_component` (React 19 + TypeScript + Vite + CSS Modules + `vite-plugin-pwa`), build en SSD local (`STRAT-01`).
- Taxonomía de **14 catálogos clínicos `.md`**, Omnibox unificado, filtro rápido de 9 secciones de Google Sites, grilla 2 columnas `OD | OI`, combobox editable de `LIO` e impresión Carta con `Plantilla_Verum.svg`.
- Despliegue dual GitHub Pages (`.github/workflows/deploy-pages.yml`) y Amazon S3 (`scripts/deploy-s3.ps1`).

### [2026-12-20] — Inferencia con MedGemma 2 + HL7 FHIR R4 (`4.0.1`)
- `scripts/build_canonical_vars.py` (`templates/variables_canonical.json`) e `infer_vars_medgemma2.py` con Ollama Structured Outputs (`LEGION :11434`) y fallback heurístico Tier 0.
- Capa universal HL7 FHIR R4 (`fhir_mapper.py` + `app/src/utils/fhirExporter.ts`) con códigos `LOINC`/`SNOMED CT`/`CIE-10`/`UCUM`, anonimización Categoría A y puente hacia `Master_Sheet`.

### [2026-12-24 / 2026-12-26] — M1..M10: CU-2..CU-8, Editor Dev-Only, RAE `posoperatorio` y QLoRA
- Piloto `CU-2` (Catarata/RLE), paridad 0-EPS / 3 familias LIO, flujos `CU-7` (YAG-láser), `CU-8` (Excímer LASIK/PRK), `CU-3` (Glaucoma) y `CU-4/5/6` (superficie ocular, retina, párpados).
- Editor visual `app/dev-tools/editor.html` movido a modo dev-only (`vite serve`); excluido de `dist/` y `sw.js`.
- Estandarización RAE `posoperatorio/a/os/as` y migración 100 % al ID canónico **`ojo`**.
- `training_memory/var_inference_gold.jsonl` ampliado a 35 ejemplos (`qlora_var_inference_train.jsonl`) y reconstrucción de `Modelfile.medgemma2-autotext`.

---

## IDs de Conversación Históricos
- d5aee722-c5cd-4507-862e-7679fad11722 (sesion inicial)
- 69c48576-9066-4897-bdb8-ce55d221ac8d (2026-07-20)
- 2071f00e-3e26-4a4e-984b-670bae124f0e (2026-08-30 mantenimiento global)
