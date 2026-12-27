# Plan Maestro — Casos de Uso Frecuente (`YAG` + `EXCIMER`) y Piloto Único `CU-2` (Catarata / RLE) con Inferencia de `{{variables}}`

> **Proyecto:** `autotext_component` (AutoText v14)
> **Fecha:** `2026-12-24`
> **Estado:** `completed (M1..M10, 2026-12-26)` — ver estado detallado en `training_memory/cu2_var_inference_roadmap.json`
> **Roadmap `token_lifesaver`:** `training_memory/cu2_var_inference_roadmap.json`
> **Conversación origen:** `[e6bebb83](conversation://e6bebb83-0103-426d-a571-3878572c345e)`

---

## 1. Catálogo Actualizado de 8 Casos de Uso Frecuente

Se incorporan explícitamente **YAG-láser (`CU-7`)** y **EXCIMER-láser (`CU-8`)** a la hoja de ruta del proyecto:

| ID | Caso de uso frecuente | Estado | Catálogos involucrados |
| :-: | :--- | :--- | :--- |
| **CU-1** | Consulta general adulto + refracción | Backlog documentado | `01 → 02 → 03 → 05 → 08 → 13` |
| **CU-2** | **Catarata y extracción de cristalino con propósito refractivo (RLE)** | **Piloto único a ejecutar (pendiente de aprobación)** | `01 → 02 → 03 → 05 → 06 → 07 → 08 → 11 → 12 → 13` |
| **CU-3** | Glaucoma (GPAA / GPAC) | Backlog documentado | `02 → 03 → 04 → 05 → 06 → 07 → 08 → 12` |
| **CU-4** | Superficie ocular (ojo seco / blefaritis / pterigión) | Backlog documentado | `02 → 05 → 06 → 07 → 08 → 09 → 11` |
| **CU-5** | Retina médica y tamizaje (DMRE / RD / HTA / DVP) | Backlog documentado | `02 → 04 → 05 → 09 → 12 → 13` |
| **CU-6** | Párpados y oculoplastia (chalazión / ptosis / entropión / blefaro) | Backlog documentado | `05 → 06 → 07 → 08 → 11 → 13` |
| **CU-7** | **Procedimientos YAG-láser (capsulotomía posterior, iridotomía periférica y vitreolisis)** | Backlog añadido *(extiende `07/proc_capsulotomia_iridotomia_laser.md` con vitreolisis YAG)* | `05 → 06 → 07 → 08 → 10 → 11 → 12 → 13` |
| **CU-8** | **Procedimientos EXCIMER-láser (LASIK / PRK / ablación refractiva corneal)** | Backlog añadido *(complementa `11/rec_post_refractiva_cuidados.md`)* | `02 → 04 → 05 → 06 → 07 → 08 → 10 → 11 → 12 → 13` |

---

## 2. Especificación del Piloto Único: `CU-2` (Catarata y Extracción de Cristalino con Propósito Refractivo)

### Bloque 1 — Consulta (`01_identificacion`, `02_anamnesis_antecedentes`, `03_examen_fisico`)
- **Reutiliza:** `01_identificacion/id_paciente_efimero.md` (`Cat. B`) y `02_anamnesis_antecedentes/antecedentes_sistemicos_oftalmologicos.md`.
- **`[NEW]` `templates/catalogs/02_anamnesis_antecedentes/anamnesis_catarata_rle.md`** (`Cat. A`, `< 2 KB`):
  - `{{ojo}}` (`select`: `ojo derecho` | `ojo izquierdo` | `ambos ojos`)
  - `{{motivo_cirugia_cristalino}}` (`select`: `disminución progresiva de la agudeza visual por catarata` | `deseo de independencia de gafas mediante extracción de cristalino con propósito refractivo`)
  - `{{sintomas_visuales}}` (`combobox`: `visión borrosa y deslumbramiento nocturno`, `dificultad para lectura y visión intermedia`, `baja visión lejana y cercana`)
- **`[NEW]` `templates/catalogs/03_examen_fisico/ef_adulto_catarata_rle.md`** (`Cat. A`, `< 2 KB`, grilla 2 columnas `OD | OI`):
  - Pares bilaterales: `{{avsc_od}}`/`{{avsc_oi}}`, `{{avcc_od}}`/`{{avcc_oi}}`, `{{rx_od}}`/`{{rx_oi}}`, `{{pio_od}}`/`{{pio_oi}}`, `{{cris_od}}`/`{{cris_oi}}` (LOCS III o cristalino claro), `{{exc_od}}`/`{{exc_oi}}`.

### Bloque 2 — Análisis con Información de Procedimiento, Riesgos y Tipos de LIO (`05` + enlace `06`)
- **`[MODIFY]` `templates/catalogs/05_analisis_diagnostico/analisis_preconsulta_lio_premium.md`** (`Cat. A`, `< 2048 B`):
  - Unifica catarata y RLE mediante `{{indicacion_cristalino}}` (`select`: `catarata que compromete la agudeza visual` | `extracción de cristalino con propósito refractivo`).
  - Incluye: (1) descripción del procedimiento, (2) riesgos y expectativas realistas (no excluye totalmente el uso de gafas; resultado depende de estructuras oculares y paraclínicos; disfotopsias, opacidad capsular posterior/YAG, complicaciones intra/posoperatorias y recambio excepcional de LIO), y (3) tipos de LIO (`{{lio_recomendado}}` en `combobox`).
- **Enlaza sin duplicar:** `06_consentimiento_informado/consentimiento_catarata_fiel.md` (`Cat. A` estricta, 0 datos personales).

### Bloque 3 — Descripción Quirúrgica con Datos de Biometría y Especificaciones del LIO (`07`)
- **`[MODIFY]` `templates/catalogs/07_descripcion_procedimiento/proc_faco_lio.md`** (`Cat. A`, `< 2048 B`, HL7 FHIR R4 / `Master_Sheet`):
  - **Contexto quirúrgico:** `{{ojo}}` (normalizado), `{{proposito_qx}}` (`select`: `cirugía de catarata` | `extracción de cristalino con propósito refractivo`), `{{anestesia_faco}}` (`combobox`).
  - **Biometría (`Observation` FHIR):** `{{longitud_axial_mm}}`, `{{queratometria_k1_k2}}`, `{{acd_mm}}`, `{{formula_biometria}}` (`select`: `Barrett Universal II` | `Barrett Toric` | `Kane` | `SRK/T` | `Haigis`), `{{refraccion_objetivo}}`.
  - **Especificaciones del LIO implantado (`Device` FHIR):** `{{lente_intraocular}}` (`combobox`), `{{marca_modelo_lio}}` (`combobox` editable), `{{poder_lio}}`, `{{constante_a}}`, `{{eje_torico}}` (default `no aplica`).

### Bloque 4 — Prescripción Médica (`08_formulacion_medica` + ID básico `01_identificacion` Cat. B)
- **`[NEW]` `templates/catalogs/08_formulacion_medica/rx_posop_catarata_rle.md`** (`Cat. B`, `< 2048 B`, único catálogo autorizado para fármacos):
  - Enlazable con `01_identificacion/id_paciente_efimero.md` para el ID básico (nombre, documento, fecha, entidad) sin contaminar fichas `Cat. A`.
  - **Horarios fijos estandarizados**; solo cambian `{{ojo}}` y las **3 variables `combobox` de nombre comercial**:
    1. **Antibiótico (`{{nombre_comercial_antibiotico}}`):** default **`OFTAMOX (moxifloxacino 0.5% solución oftálmica)`** — horario fijo (`7:00, 10:00, 13:00, 16:00, 19:00 y 22:00` durante 15 días).
    2. **Corticoide tópico (`{{nombre_comercial_corticoide}}`):** default **`CORTIOFTAL (prednisolona 1% suspensión oftálmica)`** — agitar antes de usar, horario fijo (`6:30, 9:30, 12:30, 15:30, 18:30 y 21:30` hasta terminar el frasco).
    3. **AINEs (`{{nombre_comercial_aine}}`):** default **`NEPAOFTAL (nepafenaco 0.1% suspensión oftálmica)`** — horario fijo (`6:00 y 18:00`, iniciando 10 días después de la cirugía hasta terminar el frasco).
  - Nota fija: si dos gotas coinciden en horario, separarlas 10 minutos; no requiere despertarse en la madrugada.

### Bloque 5 — Recomendaciones Postoperatorias Completas (`11` + enlace `12`)
- **Verifica/refina:** `11_recomendaciones_posteriores/rec_post_catarata_cuidados.md` (`Cat. B`, `< 2048 B`; **0 fármacos y 0 signos de alarma** dentro de `11`).
- **Enlaza sin mezclar:** `12_signos_alarma/alarma_posoperatoria_eps.md` y `12_signos_alarma/alarma_posoperatoria_particular.md`.

### Bloque 6 — Próximo Control (`DD de MM de AAAA`) y Ubicación de Consultorios (`13`)
- **`[MODIFY]` `templates/catalogs/13_interconsulta_remision_control/control_posoperatorio_sede.md`** (`Cat. C`, `< 2048 B`):
  - Fecha explícita en formato **`{{control_dia}} de {{control_mes}} de {{control_anio}}`** (y `{{control_hora}}` opcional).
  - `{{sede_control}}` (`select`) con las 2 sedes vigentes:
    - **Cali:** Centro Profesional Edificio Vida (Edificio de Colores), torre 1, consultorio 1122; calle 5D # 38A-35, Santiago de Cali, Valle del Cauca.
    - **Palmira:** Clínica Nuestra Señora del Palmar, consultorio 104; calle 31 # 31-63, Palmira, Valle del Cauca (WhatsApp 316 4499355 / Cel. 304 2502027).

---

## 3. Análisis `token_lifesaver` — Puerta de Autorización de Cuota y 4 Micro-tareas (`M1..M4`)

### Desglose de Micro-tareas Atómicas (todas pendientes de aprobación)

| Micro-tarea | Alcance máximo | Archivos clave | Verificación Tier 0 / Tier 2 (0 tokens cloud) |
| :--- | :--- | :--- | :--- |
| **`M1_cu2_clinical_catalog_cards`** | `<= 7` archivos | 6 fichas del piloto `CU-2` (`anamnesis_catarata_rle.md`, `ef_adulto_catarata_rle.md`, `analisis_preconsulta_lio_premium.md`, `proc_faco_lio.md`, `rx_posop_catarata_rle.md`, `control_posoperatorio_sede.md`) + `MEDICAL_UPPER_ALLOWLIST` en `audit_catalogs_md.py` | `python .\audit_catalogs_md.py --strict --summary-json` + `python .\build_modular.py --v14-only` |
| **`M2_canonical_aliases_and_gold_dataset`** | `4` archivos | `alias_map` en `scripts/build_canonical_vars.py`, regenerar `templates/variables_canonical.json`, crear `training_memory/var_inference_gold.jsonl` (6 pares `CU-2` + 2 controles negativos `09`/`14`), migrar `training_memory/learned_preferences.json` a v2.0 | `python .\scripts\build_canonical_vars.py` + `ConvertFrom-Json` |
| **`M3_fewshot_and_feedback_loop`** | `2` archivos | Inyección *few-shot* por catálogo + `--record-feedback` en `infer_vars_medgemma2.py` y pruebas en `tests/test_infer_vars_medgemma2.py` | `python -m unittest discover -s tests -p "test_*.py" -v` |
| **`M4_legion_benchmark_and_modelfile`** | `3` archivos (~90% Tier 0/2 en `LEGION :11434`) | `scripts/eval_var_inference.py`, reporte de benchmark (`medgemma2-oftalmo` vs `medgemma2-26b-oftalmo` vs `qwen2.5:14b`), `Modelfile.medgemma2-autotext` + export JSONL para QLoRA futuro | `python .\scripts\eval_var_inference.py --ollama-url http://LEGION:11434 --models medgemma2-oftalmo,qwen2.5:14b` + `test-quality.ps1` |

### Veredicto de la Puerta de Autorización de Cuota

| Factor | Guardado del Plan (ahora) | Ejecución `M1..M4` |
| :--- | :--- | :--- |
| **Longitud del chat actual** | Verde/Amarillo (cierre documental) | **Rojo** (> 30 turnos / 2 compactaciones acumuladas) |
| **Volumen de escritura cloud** | Verde (5 archivos cortos) | Amarillo (16 archivos en total si se hiciera en bloque) |
| **Delegación local disponible** | Verde (validación PowerShell / Gauntlet 0 tokens) | Verde (`M1..M4` delegables por micro-tarea + `LEGION :11434`) |
| **Estado de `session-init`** | Verde (se actualiza en este turno) | Pendiente de aprobación explícita del usuario |

- **Guardado del plan + roadmap + `session-init` (ahora):** **`[AUTORIZADO]`**
- **Ejecución de `M1..M4`:** **`[PAUSAR — TRANSFERIR A session-init]`** — iniciar `M1_cu2_clinical_catalog_cards` solo tras aprobación explícita del usuario, idealmente después de `/compact` o en un chat fresco con `inicio`.

---

## 4. Riesgo Técnico Detectado (Para Resolver en `M1`)

En `audit_catalogs_md.py`, los tokens **`OFTAMOX`**, **`CORTIOFTAL`**, **`NEPAOFTAL`** y **`RLE`** no están aún en `MEDICAL_UPPER_ALLOWLIST`. Cuando se ejecute `M1`, se deben añadir de forma controlada a dicha lista para mantener `audit_catalogs_md.py --strict` en `0` violaciones sin desactivar la regla "Tipo oración".

---

## 5. Comandos de Verificación (Al Aprobar y Ejecutar)

```powershell
python .\audit_catalogs_md.py --strict --summary-json
python .\scripts\build_canonical_vars.py
python -m unittest discover -s tests -p "test_*.py" -v
python .\scripts\eval_var_inference.py --ollama-url http://LEGION:11434 --models medgemma2-oftalmo,qwen2.5:14b
python .\build_modular.py --v14-only
pwsh -ExecutionPolicy Bypass -File .\test-quality.ps1
```
