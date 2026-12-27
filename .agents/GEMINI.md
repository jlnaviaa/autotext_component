## Bitácora de Decisiones

### [2026-08-30] - Activación de skills y actualización de proyectos
- **Conversación**: [ID](conversation://2071f00e-3e26-4a4e-984b-670bae124f0e)
- **Decisiones**: Se leyeron las skills globales, se revisaron todos los repositorios y se unificaron las bitácoras (GEMINI.md y agy_config.md) para todos los proyectos bajo Desarrollo/Proyectos.


### [2026-11-02] - Auditoría Integral y Actualización de Validador Gauntlet
- **Conversación**: [558346d9](conversation://558346d9-155f-43d7-a0a1-b19e5a07962a)
- **Decisiones**: Se actualizó `AGENTS.md` apuntando a `Autotext_Final.html`, se renovó el bloque `project-snapshot` y se sincronizó `test-quality.ps1`.

### [2026-11-08] - Unificación del motor v12+, mejoras de consulta (Restablecer/atajos) e impresión con marca de agua Verum
- **Conversación**: [78558019](conversation://78558019-8235-4e95-be17-12f73ca6bc1d)
- **Decisiones**: Se unificó el motor v12+ en todas las plantillas de raíz y `web/` con `Plantilla_Verum.svg` incrustada, se añadió el botón `🔄 Restablecer` (`Alt+R`) y atajos (`Alt+C`, `Alt+M`, `Alt+P`), se implementó `formatTextForPrint()` para estructurar secciones/medicamentos/firma al imprimir manteniendo texto 100% plano al copiar a Historia Clínica, se depuraron las 8 plantillas en `build_autotext.py` y se configuró `.nojekyll` y el remoto `github` para GitHub Pages.

### [2026-11-21] - Vista 2 Columnas con Separadores Clínicos, Emparejamiento OD/OI, Edición Exclusiva en AutoText y Flujo Híbrido Móvil → PC via URL (`#s=...`)
- **Conversación**: [42609aa9](conversation://42609aa9-6e21-4c95-bc82-00b507701799)
- **Decisiones**:
  - Se estandarizaron todas las plantillas clínicas (`web/*.html` y raíz salvo `Autotext_Final.html`) a **2 columnas** (Izquierda: Variables con separadores clínicos automáticos por sección, ancho completo para toda variable no diferenciada en par OD vs OI, mitad izquierda para OD y mitad derecha para OI | Derecha: Texto Editado con botones `"📋 Copiar minúscula"`, `"🔠 Copiar MAYÚSCULA"`, `"🖨️ Imprimir Documento"`).
  - Se restringió la edición de la plantilla exclusivamente a `Autotext_Final.html` (incorporando un selector para cargar cualquiera de las 8 plantillas existentes).
  - Se implementó el flujo de trabajo híbrido sin servidor (`#s=<base64_delta>` en la URL con `history.replaceState` en tiempo real y botón `📲 Enlace Híbrido` / `Alt+L`) para editar variables en un dispositivo móvil sobre GitHub Pages y abrir exactamente la misma URL con las variables ya editadas en un portátil o equipo de escritorio.


### [2026-11-26] - Agente interactivo `template-agent`, política de datos personales y validación Gauntlet `[6/6]`
- **Conversación**: [3aa52be1](conversation://3aa52be1-3610-48d8-9942-e5b73c1b3870)
- **Decisiones**:
  - Se creó `template_agent.py` (CLI interactivo + modo 2 pasos `--analyze`/`--select` para WebUI OpenClaw) fijo en `es | local | export html+json`, generando `web/<STEM>.html`, `web/<STEM>.json` (solo variables usadas) y `web/variables_globales.json`.
  - Se integró la skill `template-agent` y la política global de datos personales en `\\NAS-760025\Desarrollo\Agent\OpenClaw\AGENTS.md` y `TEMPLATE_AGENT.md` (datos personales de pacientes restringidos únicamente a `Master_Sheet` y `AppsScript`).
  - Se implementó `web/politica_datos_personales.json`: excluye nombre/ID/fecha de plantillas genéricas (`ADULTO`, `CONSENTIMIENTO`, `LACTANTE`, `NEONATO`, `PEDIATRICO`) y los restringe a plantillas con receta o recomendaciones.
  - Se eliminaron `nombre_paciente` y `documento_paciente` de `CONSENTIMIENTO_CATARATA`, `CONSENTIMIENTO_CHALAZION` y `CONSENTIMIENTO_PTERIGION` (raíz y `web/`).
  - Se añadió el paso `[6/6]` a `test-quality.ps1` para validar consistencia de `{{variables}}` y cumplimiento de la política de datos personales en `web/*.html`, y se verificó `python3` (`3.11.2`) en el NAS.


### [2026-12-07] - Arquitectura AutoText v14 (React + Vite + CSS Modules + PWA Offline) en rama aislada `feature/react-v14`
- **Conversación**: [795daf54](conversation://795daf54-acbc-456c-9fdf-e979879e82fd)
- **Decisiones**:
  - Se congeló `main` (GitHub Pages v13 en producción intacto) con tag `v13-stable` y se creó la rama aislada `feature/react-v14` clonada en SSD local (`C:\Desarrollo\Autotext-v14`) cumpliendo `STRAT-01` (cero `node_modules` sobre SMB).
  - Se construyó el compositor de **2 columnas** (`50%/50%`) sobre lienzo en blanco + catálogos clínicos (`ID`, `Examen Físico` con 4 rangos de edad, `Análisis`, `Plan/Convenios`, `Prescripción parametrizada` y `Procedimientos/LIO`), sin autoedición ni exportación `.md`/`.json`, con Git estrictamente local-only, PWA Offline (`vite-plugin-pwa`) y despliegue dual GitHub Pages (`deploy-pages-v14.yml`) + Amazon S3 (`scripts/deploy-s3.ps1`).
  - Se aprobó el plan de la próxima sesión para `feature/react-v14`: (1) corregir marca de agua `Plantilla_Verum.svg` al imprimir (`@page margin:0` + `background: transparent !important` + precarga SVG) y (2) separar el selector en **11 catálogos clínicos independientes** (incluyendo `lente_intraocular` combobox editable en cirugía de catarata, signos de alarma y catálogo `Paraclínicos` por construir).


### [2026-12-08] - Taxonomía de 14 Catálogos Clínicos (`.md < 2 KB`), Curador OpenClaw ("Tipo oración" + Pureza) Supervisado por AGY y Marca de Agua v14
- **Conversación**: [c2a2c10a](conversation://c2a2c10a-1f9e-4d98-bbf4-f58bde8b9b87)
- **Decisiones**:
  - Se diseñaron y poblaron **14 catálogos clínicos independientes** (`templates/catalogs/01_identificacion` a `14_interconsulta_convenios`, 89 ficheros `.md < 2 KB`) según Historia Clínica General y Oftalmología, sin mezcla de dominios (medicamentos exclusivos en `08_formulacion_medica`, signos de alarma en `12_signos_alarma`, consentimientos Categoría A en `06_consentimiento_informado`, paraclínicos en `04_paraclinicos` y combobox editable de `LIO` en `05_analisis_diagnostico` y `07_descripcion_procedimiento`).
  - Se crearon `audit_catalogs_md.py` (Tier 0, 0 tokens, emite `training_memory/supervisor_audit_report.json` para supervisión ultraligera de AGY) y `curate_catalogs_openclaw.py` (`LEGION :11434` con `qwen2.5:14b` / `corrector-es`), actualizando `TEMPLATE_AGENT.md` y `AGENTS.md` de OpenClaw (`:18799`) para exigir ortografía/gramática en **"Tipo oración"** respetando nomenclatura médica en MAYÚSCULAS (`OD`, `OI`, `AO`, `PIO`, `LIO`, `OCT`, `LASIK`, `PRK`, `CIE-10`, etc.) y poda automática de contaminación entre catálogos.
  - Se integraron los 14 catálogos (`catalogs_v14.json`), el soporte `combobox` (`<datalist>` editable) y el fix de impresión de `Plantilla_Verum.svg` (`@page margin: 0`, `background: transparent !important`, `z-index: 0/1` y precarga `img.decode()`) en `C:\Desarrollo\Autotext-v14` (`feature/react-v14`), superando `vitest` (`5/5`) y `vite build` PWA.
  - **Refinamiento UX e Impresión Carta (misma sesión)**:
    1. Impresión configurada a **Tamaño Carta exacto (`letter portrait`, `21.59 × 27.94 cm`)** con `Plantilla_Verum.svg` (`viewBox 0 0 612 792`) ocupando el 100 % del área de la hoja y márgenes clínicos exactos: **superior `3.0 cm`**, **derecho `2.0 cm`**, **izquierdo `2.0 cm`** e **inferior `2.5 cm`**.
    2. Se eliminó el `<select>` de 14 catálogos en la UI en favor de un **Buscador Global Unificado (*Omnibox* activo en `Todos` por defecto, insensible a tildes, inserción con `Enter` o `1 clic` en toda la fila)** más **5 píldoras rápidas de etapa clínica** (`Examen`, `Diagnóstico`, `Cirugía`, `Fórmula`, `Cuidados / Control`), manteniendo internamente las 14 carpetas `.md` para la pureza semántica de OpenClaw.
    3. El panel de variables pasó a una **grilla estricta de 2 columnas (`OD` izquierda | `OI` derecha)** donde cualquier variable que incluya ambos ojos (`AO`, `OD / OI`) o sea general ocupa automáticamente el ancho completo de ambas columnas (`grid-column: 1 / -1`).
  - **Modo `Zero-Exec` en OpenClaw + Scroll en Variables (misma sesión)**:
    1. Se sincronizaron los 14 catálogos `.md` (`89` ficheros) y el índice automático `CATALOGS_INDEX.md` dentro del propio Workspace nativo de OpenClaw (`/volume1/Desarrollo/Agent/OpenClaw/catalogs/`), actualizando `AGENTS.md`, `TEMPLATE_AGENT.md` y `OPENCLAW_PROMPT_CURADOR.md` para operar solo con `read`/`write`/`edit` (**0 comandos `exec`**, eliminando de raíz los bloqueos `/approve`).
    2. Se conectó `--sync-from-openclaw` en `build_modular.py` (`predev` y `prebuild` en `app/package.json`) para auditar y sincronizar automáticamente los `.md` editados por OpenClaw hacia `Proyectos\Autotext` y `C:\Desarrollo\Autotext-v14`.
    3. Se habilitó **scroll vertical permanente** en `ActiveVariablesPane.module.css` (`overflow-y: scroll`, `scrollbar-gutter: stable`, `.card { flex-shrink: 0; overflow: visible; }`) y `App.module.css` (`minmax(0, 1fr)`).


### [2026-12-20] - Inferencia Automática de Variables con MedGemma 2 (Sin CRUD Manual) + Fallback Heurístico Tier 0
- **Conversación**: [52f32e45](conversation://52f32e45-d539-4fc2-b26e-b18fecbab9d7)
- **Decisiones**:
  - Se descartó implementar un CRUD manual de variables en la UI React (`C4`), manteniendo la PWA de `autotext_component` 100 % estática y offline en GitHub Pages.
  - Se creó `scripts/build_canonical_vars.py` para generar el diccionario canónico `templates/variables_canonical.json` en modo solo-lectura sobre los 14 catálogos existentes (sin alterar las 100 fichas activas).
  - Se creó `infer_vars_medgemma2.py` (CLI + librería compartida con `MedText_Audit/medtext_agent.py`): usa Ollama *Structured Outputs* (`format: JSON Schema`) con `medgemma2-oftalmo` en `LEGION :11434` y fallback heurístico Tier 0 (`varsInference: tier0_pending` + `--refine-pending`) cuando se trabaja desde `HP-ENVY` con `LEGION` apagado, protegido por 5 puertas deterministas (Categoría A, 1:1 `vars:` ↔ `{{var}}`, minúscula inline, "Tipo oración" + siglas médicas).
  - Se integró la inferencia automática en `build_modular.py --sync-from-openclaw`, el seguimiento de cola `pending_medgemma2_count` en `audit_catalogs_md.py` y `watch_openclaw_supervisor.py` (corregido para monitorear LEGION de forma remota desde HP-ENVY), y se documentó el flujo Zero-Exec en `OPENCLAW_PROMPT_AUTOR.md` y `Agent/OpenClaw/TEMPLATE_AGENT.md`.


### [2026-12-20] - Verificación Real de MedGemma 2 en LEGION (:11434) + Estructuración Universal HL7 FHIR R4 (LOINC / SNOMED / CIE-10 / Master_Sheet)
- **Conversación**: [94fef1d6](conversation://94fef1d6-f718-41dd-9c27-7a202488b229)
- **Decisiones**:
  - Se activaron y verificaron en tiempo real `ollama serve` en `LEGION` (`[::]:11434`, `medgemma2-oftalmo:latest` en VRAM RTX 5070 a ~76 tok/s) y `OpenClaw` (`http://192.168.0.21:18799`, `HTTP 200 OK`), desactivando el modo `thinking` por defecto de arquitectura `gemma4` (`"think": False`) en `infer_vars_medgemma2.py` y `curate_catalogs_openclaw.py` para reducir la latencia de Structured Outputs a ~4–10 s y añadiendo enlace automático de placeholders omitidos en cuerpo.
  - Se implementó la capa universal de interoperabilidad **HL7 FHIR R4 (`4.0.1`)** sin inflar el tamaño `< 2 KB` de las fichas `.md`: `fhir_mapper.py` (Python stdlib) y `app/src/utils/fhirExporter.ts` (React PWA + botón `HL7 FHIR` / `Alt+F` / `Shift+Clic` para `.fhir.json`), generando recursos `Bundle` (`collection`), `Patient` (anonimizado `ANONYED` en Categoría A), `Composition`, `Condition` (`CIE-10`), `Observation` (`LOINC` + `UCUM` + `SNOMED CT` `OD`/`OI`/`AO`), `Procedure`, `Device` (`LIO`), `MedicationRequest`, `ServiceRequest`, `Consent` y `CarePlan`, con puente 1:1 hacia `Master_Sheet/Config_Mapeo.csv`.
  - Se depuraron los 10 ficheros SEED obsoletos que permanecían residuales en `Agent/OpenClaw/catalogs`, dejando `OpenClaw` y `autotext_component` alineados exactamente en `100/100` fichas activas (`0` violaciones).

### [2026-12-24] - Auditoría Visual de 14 Catálogos y Plan Maestro Piloto `CU-2` (Catarata/RLE + Inferencia `{{variables}}` + Láser YAG/EXCIMER)
- **Conversación**: [e6bebb83](conversation://e6bebb83-0103-426d-a571-3878572c345e)
- **Decisiones**:
  - Se auditó el inventario activo (`100` fichas `.md` en `01..14`, `10` componentes, `3` páginas = `113/113 PASS`; `102` variables canónicas; `78` parametrizadas / `22` estáticas) e identificaron brechas de entrenamiento para inferencia de `{{variables}}` en `LEGION`.
  - Se incorporaron **YAG-láser** (`capsulotomía posterior`, `iridotomía periférica`, `vitreolisis`) y **EXCIMER-láser** (`LASIK`/`PRK`) al mapa de 8 casos de uso clínico frecuente (`CU-1..CU-8`).
  - Se guardó el plan maestro `docs/plan_cu2_catarata_rle_var_inference.md` y el roadmap `token_lifesaver` `training_memory/cu2_var_inference_roadmap.json` para el piloto único `CU-2` (Catarata y extracción de cristalino con propósito refractivo / RLE en 6 bloques clínicos, con `OFTAMOX`, `CORTIOFTAL`, `NEPAOFTAL`, control `DD de MM de AAAA` y sedes Cali/Palmira), dividido en 4 micro-tareas atómicas (`M1..M4`) bloqueadas hasta aprobación explícita del usuario.

### [2026-12-25] - Piloto CU-2, Paridad 0-EPS/3-LIO, Flujos YAG/Excímer/Glaucoma, Editor HTML y Benchmark LOO (M1..M8)
- **Conversación**: [6fc7f1e5](conversation://6fc7f1e5-b9a2-4dbb-8456-bdb7ee280f81)
- **Decisiones**:
  - Se completaron `M1..M4` (`CU-2` Catarata/RLE, 0 `EPS`, 3 familias LIO con/sin toricidad = 6 opciones, 20 recomendaciones numeradas), `M5` (paridad global 0-EPS/3-LIO y evaluación out-of-sample `leave-one-out`), `M6` (`CU-7` YAG-láser), `M7` (`CU-8` Excímer LASIK/PRK + `num_predict: 2048` eliminando truncamientos JSON) y `M8` (pureza total Cat. `11`, migración `ojo_intervenido -> ojo` en 12 fichas, `CU-3` Glaucoma y `Modelfile.medgemma2-autotext` reconstruido).
  - Se diseñó y publicó `app/public/editor.html` (`https://jlnaviaa.github.io/autotext_component/editor.html`) integrado con `catalogOverrides.ts` (`localStorage['autotext_v14_custom_overrides']`, escritura `.md` opcional en disco y auditoría `MedText_Audit` en vivo).
  - Verificación final: `120/120` fichas `.md` OK (`0` violaciones), `EPS=0`, `ojo_intervenido=0`, `Cat. 11` alarma/control=`0`, `unittest 13/13 OK`, `vitest 8/8 OK`, benchmark LOO `23 ej.` (`medgemma2-oftalmo F1=0.648 / audit=1.00`, `medgemma2-autotext F1=0.645 / forb=0`, `0` truncamientos), publicado en Gitea y GitHub Pages (`b6cead9`).

### [2026-12-25] - Cierre M9 (4/4 OK), Editor Dev-Only y Estandarización RAE `posoperatorio`
- **Conversación**: [a4ced05e](conversation://a4ced05e-e5d5-464e-bf67-f869478f4882)
- **Decisiones**:
  - Se validó **M9** en vivo (`4/4 OK`) en la PWA (`https://jlnaviaa.github.io/autotext_component/`).
  - Se movió `app/public/editor.html` → `app/dev-tools/editor.html` y se expuso únicamente en `vite serve` mediante `devOnlyEditorPlugin` (`apply: 'serve'`); en producción (`import.meta.env.DEV === false`) se oculta el botón `Editar`, no se cargan overrides de `localStorage` y `dist/` no contiene `editor.html` ni referencias en `sw.js` o JS.
  - Se unificó la forma preferida por la RAE (`posoperatorio/a/os/as`) en `11` `.md`, `clinicalCatalogs.ts` (`Posop.`), `curate_catalogs_openclaw.py` y se añadió regla permanente en `audit_catalogs_md.py` (`title`, `group`, `body`, `defaultValue`, `options`), preservando IDs internos (`consulta_postoperatorio`, `control_postoperatorio`).

### [2026-12-26] - Cierre M10 (CU-4/5/6, 35 ej. QLoRA, 100% `ojo` canónico y `medgemma2-autotext` reconstruido)
- **Conversación**: [a4ced05e](conversation://a4ced05e-e5d5-464e-bf67-f869478f4882)
- **Decisiones**:
  - Se unificó `lateralidad` → `ojo` en los `17` `.md` legados (`0` remanentes, `ojo.usageCount=71`, `131` vars únicas) y se añadieron los alias `localizacion_pterigion -> ubicacion_pterigion` y `sutura_injerto -> fijacion_injerto` en `scripts/build_canonical_vars.py`.
  - Se expandió `training_memory/var_inference_gold.jsonl` de `23` a `35` ejemplos (CU-4 superficie ocular, CU-5 retina médica, CU-6 párpados/oculoplastia + 2.º control negativo Cat. `14` `gold_neg_14_convenio_optha`) exportados a `training_memory/qlora_var_inference_train.jsonl` (`0` `postoperatorio`, `0` `EPS` en contenido, `0` IDs prohibidos).
  - Se actualizó y reconstruyó `Modelfile.medgemma2-autotext` en `LEGION :11434`. Benchmark `leave-one-out` M8 (`23 ej.`) vs M10 (`35 ej.`): `tier0_heuristics` `F1 0.394 → 0.454`, `medgemma2-oftalmo:latest` `F1 0.648 → 0.684` (`forb=0`, `audit=0.94`, `5.83s`), `medgemma2-autotext:latest` `F1 0.645 → 0.652` (`forb=0`, `audit=1.00`, `3.97s`).


### [2026-12-27] - Auditoría integral, motor formato/fechas/variables vinculadas, paraclínicos CUPS, info adicional y alineación fiel con Google Sites (`patologia` y `procedimientos`)
- **Conversación**: [e4cdfc50](conversation://e4cdfc50-3967-482a-b99b-2b63b518963e)
- **Decisiones**:
  - Se depuraron `AGENTS.md` (`1276 bytes`), `CONTEXT.md`, `CHANGELOG.md`, `README.md`, `test-quality.ps1`, CI/CD y `Modelfile.medgemma2-autotext` (Regla 5 Categoría B/A); `Autotext` v13 quedó marcado en mantenimiento (`f31eeba`).
  - En UI/motor React v14 (`C:\Desarrollo\autotext_component\app`): se dejaron solo 6 píldoras clínicas de búsqueda (sin `Sites:`), se habilitó el motor de formato inline (`**negrilla**`, `__subrayado__`, `*cursiva*`), sincronización automática de variables compartidas (`{{ojo}}` y demás) y selectores nativos `date`/`time` (`"DD de <mes> de AAAA"` y formato 12 h). `vitest 11/11 OK`.
  - **Catálogos `.md`:** perfiles `neonato`/`lactante`/`pediátrico` sin viñetas; `04_paraclinicos` dividido en 28 fichas individuales CUPS (incl. ERG/EOG/PEV solicitudes y lecturas); `06_consentimiento_informado` consolidado en `info_adicional_procedimientos_laser_quirurgicos.md` (sin el párrafo de declaración de consentimiento); `05_analisis_diagnostico` alineado fielmente a `consulta/patologia` sin viñetas (eliminando `dx_h100_conjuntivitis`, `analisis_preconsulta_lio_premium` y `analisis_procedimiento_yag_laser`, creando `dx_h100_conjuntivitis_aguda`, `dx_h101_conjuntivitis_alergica` y `dx_h269_catarata`); `07_descripcion_procedimiento` desacoplado y alineado a las 6 subpáginas de `procedimientos` (excluyendo `castellana`) sin viñetas ni listas numeradas (`proc_capsulotomia_yag`, `proc_iridotomia_yag`, `proc_vitreolisis_yag`, `proc_blefaroplastia_superior/inferior`, `proc_entropion`, `proc_ectropion`, `proc_estrabismo_endotropia_ao/uni`, `proc_estrabismo_exotropia_ao/uni`).
  - Validación final: `audit_catalogs_md.py --strict` **`148/148 OK`** (`0` violaciones), `unittest 13/13 OK` y `test-quality.ps1` **`0 Errores | 0 Advertencias`**.
