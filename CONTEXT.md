---
name: autotext-component-context
description: >
  Contexto técnico profundo de autotext_component (AutoText v14): compositor
  clínico modular React 19 + PWA, 14 catálogos .md, HL7 FHIR R4 y pipeline
  OpenClaw + MedGemma 2.
---

# autotext_component — Contexto Técnico (Capa 2)

## Arquitectura General (v14)
`autotext_component` está desacoplado de `Autotext` (v13 congelado en `maintenance`). Es la fuente única de verdad para:
- **`templates/catalogs/01..14/`**: 14 catálogos clínicos en Markdown con frontmatter YAML (`107` fichas de catálogo + `10` componentes + `3` páginas = `120` `.md` auditados al `2026-12-26`).
- **`build_modular.py --v14-only`**: compila `catalogs_v14.json`, `politica_datos_personales.json`, `sitios_trabajo.json` y `marca_agua/Plantilla_Verum.svg` hacia `app/public/data/`.
- **`app/`**: React 19 + TypeScript + Vite 6 + CSS Modules + `vite-plugin-pwa` (offline-first). Se compila y prueba en SSD local (`C:\Desarrollo\autotext_component\app`, `STRAT-01`).
- **`app/dev-tools/editor.html`**: editor visual dev-only montado solo en `vite serve` mediante `devOnlyEditorPlugin` (`apply: 'serve'`); excluido de `dist/`, `sw.js` y GitHub Pages.

## Flujo de Datos y Calidad
1. **Autoría / curado:** OpenClaw (`:18799`, modo `Zero-Exec`) o edición directa en `templates/catalogs/01..14/`.
2. **Inferencia de variables:** `infer_vars_medgemma2.py` (`LEGION :11434`, `medgemma2-oftalmo` / `medgemma2-autotext`, con fallback heurístico Tier 0 y `--refine-pending`).
3. **Auditoría determinista (0 tokens):** `audit_catalogs_md.py --strict --summary-json` valida 5 puertas (tamaño, formato "Tipo oración", siglas médicas, pureza por catálogo y privacidad Categoría A/B).
4. **Diccionario canónico:** `scripts/build_canonical_vars.py` genera `templates/variables_canonical.json`.
5. **Compilación y pruebas:** `build_modular.py --v14-only` → `npm run typecheck` → `npm test` (`vitest`) → `npm run build`.
6. **Impresión Carta:** `Plantilla_Verum.svg` al 100 % de hoja Carta (`21.59 × 27.94 cm`) con márgenes `3.0 cm` sup., `2.0 cm` izq./der., `2.5 cm` inf.

## Convenciones de Variables Clínicas
- IDs en `snake_case` ASCII.
- **Formato inline en fichas:** soporta `**negrilla**`, `__subrayado__` y `*cursiva*` en pantalla e impresión (escapando HTML antes de formatear; `Copiar` a HC entrega 100 % texto plano vía `innerText`).
- **Variables compartidas vinculadas:** cualquier variable con el mismo `id` presente en 2 o más bloques insertados (ej. `{{ojo}}`) se sincroniza automáticamente en tiempo real (respetando `options` en campos `select`), y los bloques nuevos heredan el valor activo.
- **Lateralidad única:** usar siempre el ID canónico **`ojo`** (nunca `lateralidad` ni `ojo_intervenido`).
- **Examen bilateral (grilla 2 columnas OD | OI):** usar sufijos `_od` y `_oi` (ej. `avsc_od`/`avsc_oi`, `pio_od`/`pio_oi`, `cris_od`/`cris_oi`). Variables bilaterales (`AO`, `OD / OI`) o generales ocupan ambas columnas.
- **Ortografía clínica:** "Tipo oración", tildes exactas, siglas en MAYÚSCULAS (`OD`, `OI`, `AO`, `PIO`, `LIO`, `OCT`, `LASIK`, `PRK`, `YAG`, `CIE-10`, etc.) y regla RAE **`posoperatorio/a/os/as`** (preservando IDs internos legacy).
- **Privacidad:**
  - **Categoría A** (`02..07, 09, 14` y fichas genéricas): cero datos personales.
  - **Categoría B efímera** (`01_identificacion`, `08_formulacion_medica`, `10/11` vinculables): datos básicos efímeros sin persistencia.

## Interoperabilidad HL7 FHIR R4 (`4.0.1`)
- `fhir_mapper.py` (Python stdlib) y `app/src/utils/fhirExporter.ts` (React PWA, botón `HL7 FHIR` / `Alt+F` / `Shift+Clic` para `.fhir.json`).
- Genera `Bundle` (`collection`) con `Patient` (anonimizado en Categoría A), `Composition`, `Condition` (`CIE-10`), `Observation` (`LOINC` + `UCUM` + `SNOMED CT`), `Procedure`, `Device` (`LIO`), `MedicationRequest`, `ServiceRequest`, `Consent` y `CarePlan`, con puente hacia `Master_Sheet`.

## Catálogos Clínicos (`01..14`)
1. `01_identificacion` — ID efímera (Categoría B)
2. `02_anamnesis_antecedentes`
3. `03_examen_fisico`
4. `04_paraclinicos`
5. `05_analisis_diagnostico`
6. `06_consentimiento_informado` (Categoría A estricta)
7. `07_descripcion_procedimiento`
8. `08_formulacion_medica` (único catálogo con fármacos/posologías)
9. `09_recomendaciones_patologia`
10. `10_recomendaciones_previas`
11. `11_recomendaciones_posteriores` (sin fármacos ni signos de alarma)
12. `12_signos_alarma`
13. `13_interconsulta_remision_control`
14. `14_interconsulta_convenios` (directorios y convenios)
