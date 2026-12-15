#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
seed_14_catalogs_md.py — Generador Modular Determinista (Tier 0, 0 Tokens Cloud)
de los 14 Catálogos Clínicos Independientes de AutoText (Historia Clínica General + Oftalmología).

Crea ficheros atómicos .md (< 2 KB cada uno) bajo templates/catalogs/<01..14>_<slug>/,
separando dominios sin contaminación cruzada (0 medicamentos en recomendaciones,
0 signos de alarma repetidos fuera de 12_signos_alarma, 0 datos personales en Categoría A,
combobox editable de LIO en catarata, y extracción limpia desde borradores_sites/).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from curate_catalogs_openclaw import deterministic_tier0_clean

ROOT_DIR = Path(__file__).resolve().parent
CATALOGS_ROOT = ROOT_DIR / "templates" / "catalogs"
BORRADORES_DIR = ROOT_DIR / "borradores_sites"

LIO_OPTIONS = [
    "monofocal asférica plegable de una pieza",
    "monofocal tórica plegable",
    "de rango extendido (EDOF)",
    "de rango extendido (EDOF) tórica",
    "trifocal difractiva",
    "trifocal tórica",
    "acrílica de tres piezas en surco ciliar",
    "rígida de PMMA de tres piezas",
]

OJO_VAR = {
    "id": "ojo_intervenido",
    "label": "Ojo",
    "type": "select",
    "defaultValue": "ojo derecho",
    "options": ["ojo derecho", "ojo izquierdo", "ambos ojos"],
}

OJO_LATERALIDAD_VAR = {
    "id": "lateralidad",
    "label": "Lateralidad",
    "type": "select",
    "defaultValue": "ambos ojos",
    "options": ["ojo derecho", "ojo izquierdo", "ambos ojos"],
}


def write_catalog_md(
    catalog: str,
    item_id: str,
    title: str,
    category: str,
    group: str,
    body: str,
    vars_list: list[dict[str, Any]] | None = None,
    renderer: str = "template",
) -> Path:
    cat_dir = CATALOGS_ROOT / catalog
    cat_dir.mkdir(parents=True, exist_ok=True)
    vars_list = vars_list or []

    clean_body = deterministic_tier0_clean(body, catalog) if body else ""
    lines = [
        "---",
        f"id: {item_id}",
        f"catalog: {catalog}",
        f'title: "{title}"',
        f"category: {category}",
        f'group: "{group}"',
    ]
    if renderer != "template":
        lines.append(f"renderer: {renderer}")
    if vars_list:
        lines.append("vars:")
        for v in vars_list:
            lines.append(f"  - {json.dumps(v, ensure_ascii=False, separators=(',', ':'))}")
    else:
        lines.append("vars: []")
    lines.append("---")
    if clean_body:
        lines.append(clean_body)

    content = "\n".join(lines) + "\n"
    out_path = cat_dir / f"{item_id}.md"
    out_path.write_text(content, encoding="utf-8")
    return out_path


def seed_core_clinical_catalogs() -> int:
    count = 0
    stale_polo = CATALOGS_ROOT / "03_examen_fisico" / "ef_polo_anterior.md"
    if stale_polo.exists():
        stale_polo.unlink()

    # =========================================================================
    # 01_identificacion — Identificación y contexto de atención
    # =========================================================================
    sitios_path = ROOT_DIR / "web" / "sitios_trabajo.json"
    sitios_opts = [
        "Centro Profesional Edificio Vida, torre 1, consultorio 1122, Santiago de Cali.",
        "Clínica Nuestra Señora del Palmar, consultorio 104, Palmira.",
    ]
    if sitios_path.exists():
        try:
            s_data = json.loads(sitios_path.read_text(encoding="utf-8"))
            loaded = [s["full_text"] for s in s_data.get("sitios", []) if s.get("full_text")]
            if loaded:
                sitios_opts = loaded
        except Exception:
            pass

    write_catalog_md(
        catalog="01_identificacion",
        item_id="id_paciente_efimero",
        title="Identificación básica del paciente (efímera)",
        category="B",
        group="Identificación",
        vars_list=[
            {"id": "nombre_paciente", "label": "Nombre del paciente", "type": "text", "defaultValue": "", "placeholder": "Nombre y apellidos"},
            {"id": "documento_paciente", "label": "Documento de identidad", "type": "text", "defaultValue": "", "placeholder": "CC / TI / CE / RC"},
            {"id": "fecha_atencion", "label": "Fecha de atención", "type": "date", "defaultValue": ""},
            {"id": "entidad_aseguradora", "label": "Entidad o convenio", "type": "combobox", "defaultValue": "consulta particular", "options": ["consulta particular", "EPS régimen contributivo", "EPS régimen subsidiado", "medicina prepagada", "póliza de salud"]},
        ],
        body=(
            "Paciente: {{nombre_paciente}}.\n"
            "Documento de identificación: {{documento_paciente}}.\n"
            "Fecha de atención: {{fecha_atencion}}.\n"
            "Modalidad o aseguradora: {{entidad_aseguradora}}."
        ),
    ); count += 1

    write_catalog_md(
        catalog="01_identificacion",
        item_id="contexto_atencion_anonimo",
        title="Contexto clínico de atención (sin datos personales)",
        category="A",
        group="Contexto clínico",
        vars_list=[
            {"id": "tipo_consulta", "label": "Tipo de atención", "type": "select", "defaultValue": "consulta externa de primera vez", "options": ["consulta externa de primera vez", "control de oftalmología", "control posoperatorio", "valoración prioritaria"]},
            {"id": "acompanante_estado", "label": "Condición de ingreso", "type": "select", "defaultValue": "ingresa por sus propios medios, alerta y orientado", "options": ["ingresa por sus propios medios, alerta y orientado", "ingresa en compañía de familiar responsable", "ingresa en silla de ruedas con acompañante"]},
            {"id": "sede_consulta", "label": "Sede de atención", "type": "select", "defaultValue": sitios_opts[0], "options": sitios_opts},
        ],
        body=(
            "Modalidad de atención: {{tipo_consulta}}.\n"
            "Condición de ingreso: Paciente quien {{acompanante_estado}}.\n"
            "Sede: {{sede_consulta}}"
        ),
    ); count += 1

    # =========================================================================
    # 02_anamnesis_antecedentes — Motivo de consulta, enfermedad actual y antecedentes
    # =========================================================================
    write_catalog_md(
        catalog="02_anamnesis_antecedentes",
        item_id="motivo_enfermedad_actual",
        title="Motivo de consulta y enfermedad actual oftalmológica",
        category="A",
        group="Anamnesis",
        vars_list=[
            {"id": "sintoma_principal", "label": "Síntoma cardinal", "type": "combobox", "defaultValue": "disminución progresiva de la agudeza visual lejana y cercana", "options": ["disminución progresiva de la agudeza visual lejana y cercana", "sensación de cuerpo extraño, ardor y lagrimeo intermitente", "aparición de miodesopsias y fotopsias recientes", "crecimiento fibrovascular nasal con hiperemia ocasional", "control periódico de patología ocular crónica"]},
            OJO_LATERALIDAD_VAR,
            {"id": "tiempo_evolucion", "label": "Tiempo de evolución", "type": "combobox", "defaultValue": "6 meses", "options": ["48 horas", "1 semana", "1 mes", "3 meses", "6 meses", "más de 1 año"]},
            {"id": "sintomas_negativos", "label": "Síntomas negativos relevantes", "type": "text", "defaultValue": "Niega trauma ocular reciente, diplopía, dolor ocular agudo o pérdida súbita de la visión."},
        ],
        body=(
            "Enfermedad actual: Cuadro clínico de {{tiempo_evolucion}} de evolución consistente en {{sintoma_principal}} en {{lateralidad}}. {{sintomas_negativos}}"
        ),
    ); count += 1

    write_catalog_md(
        catalog="02_anamnesis_antecedentes",
        item_id="antecedentes_sistemicos_oftalmologicos",
        title="Antecedentes sistémicos y oftalmológicos relevantes",
        category="A",
        group="Antecedentes",
        vars_list=[
            {"id": "ant_sistemicos", "label": "Patológicos sistémicos", "type": "text", "defaultValue": "Niega HTA, DM2, cardiopatías o enfermedades autoinmunes."},
            {"id": "ant_riesgo_quirurgico", "label": "Fármacos sistémicos de riesgo ocular", "type": "text", "defaultValue": "Niega uso de anticoagulantes, antiagregantes o antagonistas alfa-1 (tamsulosina / riesgo de IFIS)."},
            {"id": "ant_alergicos", "label": "Alérgicos", "type": "text", "defaultValue": "Niega alergias medicamentosas o alimentarias conocidas."},
            {"id": "ant_oculares", "label": "Oftalmológicos y familiares", "type": "text", "defaultValue": "Niega cirugías oculares previas, procedimientos láser, trauma ocular o antecedente familiar de glaucoma."},
        ],
        body=(
            "Antecedentes personales y oculares:\n"
            "- Sistémicos: {{ant_sistemicos}}\n"
            "- Riesgo farmacológico quirúrgico: {{ant_riesgo_quirurgico}}\n"
            "- Alérgicos: {{ant_alergicos}}\n"
            "- Oftalmológicos y familiares: {{ant_oculares}}"
        ),
    ); count += 1

    # =========================================================================
    # 03_examen_fisico — Examen físico oftalmológico (componentes + grupos etarios)
    # =========================================================================
    comp_dir = ROOT_DIR / "templates" / "components"
    skip_comp = {"datos_paciente_efimeros", "control_postoperatorio", "polo_anterior"}
    if comp_dir.exists():
        for cf in sorted(comp_dir.glob("*.md")):
            if cf.stem in skip_comp:
                continue
            raw = cf.read_text(encoding="utf-8").replace("\r\n", "\n")
            parts = raw.split("\n---\n", 1)
            if len(parts) != 2:
                continue
            fm_lines = parts[0][4:].splitlines()
            body_txt = parts[1].strip()
            m_title = re.search(r"^title:\s*(.+)$", parts[0], re.M)
            c_title = m_title.group(1).strip().strip('"') if m_title else cf.stem
            c_vars: list[dict[str, Any]] = []
            for ln in fm_lines:
                s = ln.strip()
                if s.startswith("- {"):
                    try:
                        c_vars.append(json.loads(s[2:].strip()))
                    except Exception:
                        pass
            write_catalog_md(
                catalog="03_examen_fisico",
                item_id=f"ef_{cf.stem}",
                title=f"Examen físico — {c_title}",
                category="A",
                group="Componentes modulares",
                vars_list=c_vars,
                body=body_txt,
            ); count += 1

    write_catalog_md(
        catalog="03_examen_fisico",
        item_id="ef_superficie_cornea",
        title="Examen físico — Película lagrimal, conjuntiva y córnea",
        category="A",
        group="Componentes modulares",
        vars_list=[
            {"id": "but_od", "label": "BUT OD (seg)", "type": "text", "defaultValue": "10"},
            {"id": "but_oi", "label": "BUT OI (seg)", "type": "text", "defaultValue": "10"},
            {"id": "conjuntiva_od", "label": "Conjuntiva OD", "type": "text", "defaultValue": "Conjuntiva sana."},
            {"id": "conjuntiva_oi", "label": "Conjuntiva OI", "type": "text", "defaultValue": "Conjuntiva sana."},
            {"id": "cornea_od", "label": "Córnea y epitelio OD", "type": "text", "defaultValue": "Epitelio intacto, endotelio normal y córnea transparente."},
            {"id": "cornea_oi", "label": "Córnea y epitelio OI", "type": "text", "defaultValue": "Epitelio intacto, endotelio normal y córnea transparente."},
        ],
        body=(
            "Biomicroscopía de superficie ocular y córnea:\n"
            "- Ojo derecho: Tiempo de ruptura lagrimal (BUT) {{but_od}} segundos. {{conjuntiva_od}} {{cornea_od}}\n"
            "- Ojo izquierdo: Tiempo de ruptura lagrimal (BUT) {{but_oi}} segundos. {{conjuntiva_oi}} {{cornea_oi}}"
        ),
    ); count += 1

    write_catalog_md(
        catalog="03_examen_fisico",
        item_id="ef_camara_iris_cristalino",
        title="Examen físico — Cámara anterior, iris y cristalino (LOCS III)",
        category="A",
        group="Componentes modulares",
        vars_list=[
            {"id": "camara_od", "label": "Cámara anterior OD", "type": "text", "defaultValue": "Cámara anterior amplia y limpia."},
            {"id": "camara_oi", "label": "Cámara anterior OI", "type": "text", "defaultValue": "Cámara anterior amplia y limpia."},
            {"id": "iris_od", "label": "Iris OD", "type": "text", "defaultValue": "Iris normal sin sinequias."},
            {"id": "iris_oi", "label": "Iris OI", "type": "text", "defaultValue": "Iris normal sin sinequias."},
            {"id": "cristalino_od", "label": "Cristalino / LIO OD", "type": "combobox", "defaultValue": "Cristalino transparente N0C0P0 en posición.", "options": ["Cristalino transparente N0C0P0 en posición.", "Opacidad cristaliniana N2C1P0.", "Pseudofaquia con LIO centrado en saco capsular."]},
            {"id": "cristalino_oi", "label": "Cristalino / LIO OI", "type": "combobox", "defaultValue": "Cristalino transparente N0C0P0 en posición.", "options": ["Cristalino transparente N0C0P0 en posición.", "Opacidad cristaliniana N2C1P0.", "Pseudofaquia con LIO centrado en saco capsular."]},
        ],
        body=(
            "Biomicroscopía de cámara anterior y cristalino:\n"
            "- Ojo derecho: {{camara_od}} {{iris_od}} {{cristalino_od}}\n"
            "- Ojo izquierdo: {{camara_oi}} {{iris_oi}} {{cristalino_oi}}"
        ),
    ); count += 1

    # Perfiles etarios compactos (< 2 KB)
    write_catalog_md(
        catalog="03_examen_fisico",
        item_id="ef_perfil_neonato",
        title="Examen físico oftalmológico — Neonato (0 a 28 días)",
        category="A",
        group="Perfiles por edad",
        vars_list=[
            {"id": "reflejo_luz_ao", "label": "Respuesta a la luz AO", "type": "text", "defaultValue": "Cierre palpebral reflejo simétrico ante estímulo luminoso."},
            {"id": "anexos_neo", "label": "Párpados y vía lagrimal", "type": "text", "defaultValue": "Párpados íntegros, sin secreción ni epífora; saco lagrimal sin reflujo."},
            {"id": "seg_ant_neo", "label": "Segmento anterior AO", "type": "text", "defaultValue": "Córneas claras de diámetro normal, cámaras anteriores formadas, iris íntegros y cristalinos transparentes."},
            {"id": "reflejo_rojo_ao", "label": "Reflejo rojo (Bruckner) AO", "type": "text", "defaultValue": "Reflejo rojo presente, simétrico y brillante en ambos ojos."},
            {"id": "fondo_neo", "label": "Fondo de ojo AO", "type": "text", "defaultValue": "Discos ópticos rosados con bordes definidos, máculas en desarrollo normal y vascularización retiniana acorde a edad."},
        ],
        body=(
            "Examen oftalmológico neonatal:\n"
            "- Respuesta visual: {{reflejo_luz_ao}}\n"
            "- Anexos y vía lagrimal: {{anexos_neo}}\n"
            "- Biomicroscopía portátil: {{seg_ant_neo}}\n"
            "- Prueba de Bruckner: {{reflejo_rojo_ao}}\n"
            "- Fondo de ojo: {{fondo_neo}}"
        ),
    ); count += 1

    write_catalog_md(
        catalog="03_examen_fisico",
        item_id="ef_perfil_lactante",
        title="Examen físico oftalmológico — Lactante (1 a 23 meses)",
        category="A",
        group="Perfiles por edad",
        vars_list=[
            {"id": "fijacion_lactante", "label": "Fijación y seguimiento AO", "type": "text", "defaultValue": "Fija, centra y mantiene en ambos ojos; sigue objetos luminosos y rostros."},
            {"id": "hirschberg_lactante", "label": "Balance muscular (Hirschberg)", "type": "text", "defaultValue": "Ortotropía con reflejo corneal centrado y MOE conservados."},
            {"id": "seg_ant_lactante", "label": "Segmento anterior y anexos AO", "type": "text", "defaultValue": "Anexos sanos, menisco lagrimal normal, córneas transparentes y cristalinos claros."},
            {"id": "retinoscopia_lactante", "label": "Retinoscopía bajo cicloplejía AO", "type": "text", "defaultValue": "OD +1.50 esfera / OI +1.50 esfera."},
            {"id": "fondo_lactante", "label": "Fondo de ojo AO", "type": "text", "defaultValue": "Medios claros, papilas normales con excavación 0.2, máculas con brillo foveolar presente y retinas aplicadas."},
        ],
        body=(
            "Examen oftalmológico del lactante:\n"
            "- Comportamiento visual: {{fijacion_lactante}}\n"
            "- Motilidad ocular: {{hirschberg_lactante}}\n"
            "- Segmento anterior: {{seg_ant_lactante}}\n"
            "- Retinoscopía: {{retinoscopia_lactante}}\n"
            "- Polo posterior: {{fondo_lactante}}"
        ),
    ); count += 1

    write_catalog_md(
        catalog="03_examen_fisico",
        item_id="ef_perfil_pediatrico",
        title="Examen físico oftalmológico — Pediátrico / Escolar",
        category="A",
        group="Perfiles por edad",
        vars_list=[
            {"id": "av_ped_od", "label": "AV OD (optotipos)", "type": "text", "defaultValue": "20/20"},
            {"id": "av_ped_oi", "label": "AV OI (optotipos)", "type": "text", "defaultValue": "20/20"},
            {"id": "cover_test_ped", "label": "Cover test lejos/cerca y estereopsis", "type": "text", "defaultValue": "Ortoforia lejos y cerca, MOE completos sin endotropía ni exotropía."},
            {"id": "cicloplejia_ped", "label": "Refracción ciclopléjica OD / OI", "type": "text", "defaultValue": "OD +0.75 esfera / OI +0.75 esfera."},
            {"id": "bio_fondo_ped", "label": "Biomicroscopía y fondo de ojo AO", "type": "text", "defaultValue": "Segmento anterior sano, cristalinos transparentes, papilas excavación 0.2, máculas y periferia normales."},
        ],
        body=(
            "Examen oftalmológico pediátrico:\n"
            "- Agudeza visual: OD {{av_ped_od}}, OI {{av_ped_oi}}.\n"
            "- Alineación y motilidad: {{cover_test_ped}}\n"
            "- Refracción: {{cicloplejia_ped}}\n"
            "- Segmento anterior y fondo de ojo: {{bio_fondo_ped}}"
        ),
    ); count += 1

    # =========================================================================
    # 04_paraclinicos — Solicitud y lectura de paraclínicos
    # =========================================================================
    paraclinicos_items = [
        (
            "orden_biometria_lio",
            "Solicitud de biometría óptica interferométrica (cálculo de LIO)",
            "Órdenes diagnósticas",
            [
                OJO_LATERALIDAD_VAR,
                {"id": "formula_biometria", "label": "Fórmula / meta refractiva", "type": "combobox", "defaultValue": "Barrett Universal II con meta de emetropía", "options": ["Barrett Universal II con meta de emetropía", "Barrett Toric Calculator con queratometría total", "SRK/T y Haigis comparadas", "Barrett True-K poscirugía refractiva"]},
            ],
            "Solicitud de paraclínicos: Se ordena biometría óptica interferométrica de {{lateralidad}} con cálculo de poder de LIO mediante fórmula {{formula_biometria}}.",
        ),
        (
            "orden_oct_macula_nervio",
            "Solicitud de OCT macular y de nervio óptico (RNFL / células ganglionares)",
            "Órdenes diagnósticas",
            [
                {"id": "protocolo_oct", "label": "Protocolo de OCT", "type": "select", "defaultValue": "nervio óptico (RNFL) y complejo de células ganglionares maculares", "options": ["nervio óptico (RNFL) y complejo de células ganglionares maculares", "mácula de alta definición (cubo macular y cortes radiales)", "segmento anterior y ángulo camerular", "angiografía por tomografía de coherencia óptica (OCTA) macular"]},
                OJO_LATERALIDAD_VAR,
            ],
            "Solicitud de paraclínicos: Se ordena tomografía de coherencia óptica (OCT) de {{protocolo_oct}} en {{lateralidad}}.",
        ),
        (
            "orden_campo_visual",
            "Solicitud de campo visual computarizado",
            "Órdenes diagnósticas",
            [
                {"id": "estrategia_cv", "label": "Estrategia campimétrica", "type": "combobox", "defaultValue": "umbral blanco-blanco 24-2 SITA Standard", "options": ["umbral blanco-blanco 24-2 SITA Standard", "umbral central 10-2 SITA Standard", "umbral 30-2 SITA Fast", "campo visual cinético / baja visión"]},
                OJO_LATERALIDAD_VAR,
            ],
            "Solicitud de paraclínicos: Se ordena campimetría computarizada estrategia {{estrategia_cv}} de {{lateralidad}} con estímulo tamaño III.",
        ),
        (
            "orden_cornea_endotelio",
            "Solicitud de topografía/tomografía corneal y recuento endotelial",
            "Órdenes diagnósticas",
            [
                {"id": "estudio_corneal", "label": "Estudio corneal", "type": "select", "defaultValue": "tomografía corneal de Scheimpflug (Pentacam) y microscopía especular (recuento endotelial)", "options": ["tomografía corneal de Scheimpflug (Pentacam) y microscopía especular (recuento endotelial)", "microscopía especular para recuento de células endoteliales", "topografía corneal computarizada y paquimetría ultrasónica"]},
                OJO_LATERALIDAD_VAR,
            ],
            "Solicitud de paraclínicos: Se ordena {{estudio_corneal}} en {{lateralidad}}.",
        ),
        (
            "orden_ecografia_preanestesicos",
            "Solicitud de ecografía ocular A/B y laboratorios prequirúrgicos",
            "Órdenes prequirúrgicas",
            [
                {"id": "estudios_preqx", "label": "Estudios solicitados", "type": "combobox", "defaultValue": "hemograma completo, glicemia en ayunas, creatinina, tiempos de coagulación (PT/INR), EKG y valoración preanestésica", "options": ["hemograma completo, glicemia en ayunas, creatinina, tiempos de coagulación (PT/INR), EKG y valoración preanestésica", "ecografía ocular modo B por opacidad de medios", "HbA1c, perfil renal y concepto de medicina interna para cirugía ocular"]},
            ],
            "Solicitud de paraclínicos prequirúrgicos: Se ordenan {{estudios_preqx}}.",
        ),
        (
            "lectura_paraclinicos_aportados",
            "Reporte e interpretación clínica de paraclínicos aportados",
            "Lectura de resultados",
            [
                {"id": "examen_revisado", "label": "Estudio evaluado", "type": "combobox", "defaultValue": "biometría óptica interferométrica", "options": ["biometría óptica interferométrica", "OCT de nervio óptico (RNFL) y células ganglionares", "OCT macular", "campo visual computarizado 24-2", "microscopía especular endotelial", "tomografía corneal Pentacam"]},
                {"id": "hallazgos_paraclinico", "label": "Interpretación clínica", "type": "textarea", "defaultValue": "Buena confiabilidad técnica; parámetros biométricos consistentes entre ambos ojos sin alertas ectásicas."},
            ],
            "Lectura de paraclínicos ({{examen_revisado}}): {{hallazgos_paraclinico}}",
        ),
    ]
    for iid, tit, grp, vlist, btxt in paraclinicos_items:
        write_catalog_md("04_paraclinicos", iid, tit, "A", grp, btxt, vlist); count += 1

    # =========================================================================
    # 05_analisis_diagnostico — Impresión diagnóstica y análisis (Consulta / Láser / Catarata LIO editable)
    # =========================================================================
    write_catalog_md(
        catalog="05_analisis_diagnostico",
        item_id="analisis_cirugia_catarata_lio",
        title="Análisis e indicación de cirugía de catarata (con LIO editable)",
        category="A",
        group="Cirugía de catarata",
        vars_list=[
            {"id": "cie10_catarata", "label": "Diagnóstico CIE-10", "type": "select", "defaultValue": "H251 Catarata senil nuclear", "options": ["H251 Catarata senil nuclear", "H250 Catarata senil incipiente / evolutiva", "H259 Catarata senil no especificada", "H269 Catarata no especificada"]},
            OJO_VAR,
            {"id": "lente_intraocular", "label": "Tipo o referencia de LIO (editable)", "type": "combobox", "defaultValue": LIO_OPTIONS[0], "options": LIO_OPTIONS},
            {"id": "pronostico_visual", "label": "Pronóstico visual", "type": "select", "defaultValue": "favorable sujeto al estado macular y del nervio óptico", "options": ["favorable sujeto al estado macular y del nervio óptico", "reservado por comorbilidad ocular asociada", "reservado por densidad avanzada de catarata"]},
        ],
        body=(
            "Impresión diagnóstica: {{cie10_catarata}} en {{ojo_intervenido}}.\n"
            "Análisis clínico: Paciente con opacidad cristaliniana sintomática que compromete la calidad visual funcional para sus actividades cotidianas. Se indica manejo quirúrgico mediante facoemulsificación de catarata más implante de lente intraocular (LIO) {{lente_intraocular}} en {{ojo_intervenido}}, con pronóstico visual {{pronostico_visual}}."
        ),
    ); count += 1

    write_catalog_md(
        catalog="05_analisis_diagnostico",
        item_id="analisis_procedimiento_laser",
        title="Análisis e indicación de procedimiento láser oftalmológico",
        category="A",
        group="Procedimientos láser",
        vars_list=[
            {"id": "cie10_laser", "label": "Diagnóstico CIE-10", "type": "combobox", "defaultValue": "H264 Opacidad de cápsula posterior (catarata secundaria)", "options": ["H264 Opacidad de cápsula posterior (catarata secundaria)", "H402 Ángulo camerular estrecho / sospecha de cierre angular", "H401 Glaucoma primario de ángulo abierto"]},
            {"id": "tipo_laser_indicado", "label": "Procedimiento láser", "type": "combobox", "defaultValue": "capsulotomía posterior con láser YAG", "options": ["capsulotomía posterior con láser YAG", "iridotomía periférica con láser YAG", "trabeculoplastia selectiva con láser (SLT)", "iridoplastia periférica con láser"]},
            OJO_VAR,
        ],
        body=(
            "Impresión diagnóstica: {{cie10_laser}} en {{ojo_intervenido}}.\n"
            "Análisis clínico: Por correlación entre síntomas visuales y hallazgos biomicroscópicos, se indica realización ambulatoria de {{tipo_laser_indicado}} en {{ojo_intervenido}} para restablecer la transparencia del eje visual o la dinámica del humor acuoso."
        ),
    ); count += 1

    write_catalog_md(
        catalog="05_analisis_diagnostico",
        item_id="analisis_consulta_seguimiento",
        title="Análisis clínico general de consulta externa / seguimiento",
        category="A",
        group="Consulta externa",
        vars_list=[
            {"id": "diagnostico_principal", "label": "Impresión diagnóstica CIE-10", "type": "combobox", "defaultValue": "H401 Glaucoma primario de ángulo abierto", "options": ["H010 Blefaritis anterior y disfunción de glándulas de Meibomio", "H110 Pterigión nasal", "H118 Síndrome de disfunción lagrimal (ojo seco)", "H401 Glaucoma primario de ángulo abierto", "H353 Degeneración macular relacionada con la edad (DMRE)", "H438 Desprendimiento de vítreo posterior sin desgarro"]},
            OJO_LATERALIDAD_VAR,
            {"id": "conducta_clinica", "label": "Juicio clínico y conducta", "type": "textarea", "defaultValue": "Cuadro clínico estable con adecuada respuesta al manejo instaurado y PIO dentro de meta terapéutica; se mantiene vigilancia periódica."},
        ],
        body=(
            "Impresión diagnóstica: {{diagnostico_principal}} en {{lateralidad}}.\n"
            "Análisis clínico: {{conducta_clinica}}"
        ),
    ); count += 1

    write_catalog_md(
        catalog="05_analisis_diagnostico",
        item_id="analisis_cirugia_superficie_anexos",
        title="Análisis e indicación quirúrgica de pterigión / párpados / chalazión",
        category="A",
        group="Cirugía de superficie y anexos",
        vars_list=[
            {"id": "dx_superficie", "label": "Diagnóstico CIE-10", "type": "select", "defaultValue": "H110 Pterigión con compromiso del eje o inducción astigmática", "options": ["H110 Pterigión con compromiso del eje o inducción astigmática", "H001 Chalazión persistente refractario a manejo conservador", "H023 Dermatocalasia / blefarocalasia superior con compromiso funcional", "H020 Entropión / ectropión involutivo sintomático"]},
            {"id": "cirugia_superficie", "label": "Cirugía indicada", "type": "combobox", "defaultValue": "resección de pterigión más plastia libre con autoinjerto conjuntival", "options": ["resección de pterigión más plastia libre con autoinjerto conjuntival", "incisión, drenaje y curetaje de chalazión bajo anestesia local", "blefaroplastia funcional superior", "corrección quirúrgica de malposición palpebral"]},
            OJO_VAR,
        ],
        body=(
            "Impresión diagnóstica: {{dx_superficie}} en {{ojo_intervenido}}.\n"
            "Análisis clínico: Dada la persistencia sintomática y el compromiso anatómico o funcional, se indica manejo quirúrgico ambulatorio mediante {{cirugia_superficie}} en {{ojo_intervenido}}."
        ),
    ); count += 1

    cie10_clinical_items = [
        ("dx_h000_orzuelo", "H000 Orzuelo externo / interno agudo", "Párpados", "Impresión diagnóstica: H000 Orzuelo agudo en {{lateralidad}}.\nAnálisis clínico: Proceso inflamatorio agudo focal de glándulas palpebrales sin signos de celulitis preseptal ni orbitaria; se instaura manejo local conservador y seguimiento ambulatorio."),
        ("dx_h001_chalazion", "H001 Chalazión", "Párpados", "Impresión diagnóstica: H001 Chalazión en {{lateralidad}}.\nAnálisis clínico: Lesión lipogranulomatosa tarsal crónica bien delimitada de glándula de Meibomio; se evalúa respuesta a manejo médico local antes de definir drenaje quirúrgico."),
        ("dx_h010_blefaritis", "H010 Blefaritis crónica y DGM", "Párpados", "Impresión diagnóstica: H010 Blefaritis anterior/posterior y disfunción de glándulas de Meibomio (DGM) en {{lateralidad}}.\nAnálisis clínico: Compromiso inflamatorio crónico del margen palpebral con inestabilidad secundaria de la película lagrimal evaporativa; requiere constancia en medidas locales."),
        ("dx_h100_conjuntivitis", "H100 / H101 Conjuntivitis aguda o alérgica", "Conjuntiva", "Impresión diagnóstica: Conjuntivitis (H100 aguda / H101 alérgica) en {{lateralidad}}.\nAnálisis clínico: Reacción inflamatoria conjuntival sin infiltrado estromal corneal ni compromiso intraocular; se orientan medidas de control ambiental y manejo tópico."),
        ("dx_h113_hiposfagma", "H113 Hemorragia subconjuntival espontánea", "Conjuntiva", "Impresión diagnóstica: H113 Hemorragia subconjuntival en {{lateralidad}}.\nAnálisis clínico: Cuadro benigno y autolimitado con reabsorción espontánea esperada en 10 a 21 días, sin compromiso de agudeza visual ni estructuras internas; se recomienda control de cifras de presión arterial."),
        ("dx_h118_ojo_seco", "H118 Síndrome de disfunción lagrimal (ojo seco)", "Superficie ocular", "Impresión diagnóstica: H118 Disfunción de la película lagrimal en {{lateralidad}}.\nAnálisis clínico: Deficiencia acuosa/evaporativa con tiempo de ruptura lagrimal reducido y epiteliopatía punteada leve; se indica soporte lubricante y ajuste ergonómico."),
        ("dx_h401_gpaa", "H401 Glaucoma primario de ángulo abierto (GPAA)", "Glaucoma", "Impresión diagnóstica: H401 Glaucoma primario de ángulo abierto en {{lateralidad}}.\nAnálisis clínico: Neuropatía óptica glaucomatosa crónica con ángulo abierto en gonioscopía; se correlaciona PIO actual frente a meta individualizada junto con estabilidad en OCT de RNFL y campo visual."),
        ("dx_h402_gpac", "H402 Sospecha de cierre angular / glaucoma de ángulo estrecho", "Glaucoma", "Impresión diagnóstica: H402 Ángulo camerular estrecho / glaucoma crónico de ángulo cerrado en {{lateralidad}}.\nAnálisis clínico: Configuración angular estrecha en gonioscopía con riesgo aposicional o sinequial; se define profilaxis láser o control tensional estrecho."),
        ("dx_h353_dmre", "H353 Degeneración macular relacionada con la edad (DMRE)", "Retina y mácula", "Impresión diagnóstica: H353 Degeneración macular relacionada con la edad en {{lateralidad}}.\nAnálisis clínico: Cambios degenerativos maculares evaluados por biomicroscopía de fondo; se correlaciona con OCT macular para descartar actividad neovascular exudativa."),
        ("dx_h360_retinopatia", "H360 / H350 Retinopatía diabética o hipertensiva", "Retina y mácula", "Impresión diagnóstica: Retinopatía vascular (H360 diabética / H350 hipertensiva) en {{lateralidad}}.\nAnálisis clínico: Microangiopatía retiniana secundaria a patología metabólica/vascular sistémica; se enfatiza control metabólico estricto multidisciplinario y seguimiento de fondo de ojo."),
        ("dx_h438_dvp", "H438 Desprendimiento de vítreo posterior (miodesopsias)", "Vítreo", "Impresión diagnóstica: H438 Desprendimiento de vítreo posterior sin lesiones regmatógenas en {{lateralidad}}.\nAnálisis clínico: Sinéresis y separación hialoidea posterior sin desgarros ni hemorragia vítrea actual al examen de periferia retiniana; se mantiene observación clínica."),
    ]
    for iid, tit, grp, btxt in cie10_clinical_items:
        write_catalog_md("05_analisis_diagnostico", iid, f"Diagnóstico y análisis — {tit}", "A", grp, btxt, [OJO_LATERALIDAD_VAR]); count += 1

    # =========================================================================
    # 06_consentimiento_informado — Categoría A estricta (0 datos personales)
    # =========================================================================
    consents = [
        (
            "consentimiento_catarata",
            "Información de riesgos y consentimiento — Cirugía de catarata",
            "Catarata",
            [OJO_VAR],
            "Información de consentimiento informado (cirugía de catarata en {{ojo_intervenido}}): Se explica en lenguaje claro que el procedimiento consiste en extraer el cristalino opacificado mediante ultrasonido e implantar un lente intraocular. Se advierten riesgos potenciales aunque infrecuentes, incluyendo infección intraocular (endoftalmitis), inflamación, edema corneal, hipertensión ocular, ruptura capsular, desprendimiento de retina, sorpresa refractiva, necesidad de gafas complementarias para visión cercana o lejana y eventual opacidad de cápsula posterior tratable con láser YAG. El paciente manifiesta comprensión y aceptación.",
        ),
        (
            "consentimiento_pterigion",
            "Información de riesgos y consentimiento — Cirugía de pterigión",
            "Superficie ocular",
            [OJO_VAR],
            "Información de consentimiento informado (cirugía de pterigión en {{ojo_intervenido}}): Se explica que la intervención consiste en resecar el tejido fibrovascular anormal y cubrir el lecho escleral mediante autoinjerto conjuntival fijado con sutura o adhesivo. Se informan riesgos inherentes como hiperemia prolongada, sensación de cuerpo extraño por suturas, hemorragia subconjuntival, granuloma, infección, edema o desplazamiento del injerto y recidiva del pterigión a pesar de la técnica quirúrgica y protección UV. El paciente comprende y acepta.",
        ),
        (
            "consentimiento_chalazion_parpados",
            "Información de riesgos y consentimiento — Chalazión y cirugía palpebral",
            "Oculoplástica y anexos",
            [OJO_VAR],
            "Información de consentimiento informado (procedimiento palpebral en {{ojo_intervenido}}): Se explica la realización bajo anestesia local de drenaje/resección de lesión o corrección palpebral. Se detallan riesgos como hematoma o equimosis transitoria, infección local, cicatrización fibrosa, asimetría palpebral y recidiva de la lesión; en caso de recurrencia atípica se requerirá estudio histopatológico para descartar patología neoplásica. El paciente comprende y acepta.",
        ),
        (
            "consentimiento_laser_oftalmico",
            "Información de riesgos y consentimiento — Capsulotomía / Iridotomía láser YAG",
            "Procedimientos láser",
            [
                {"id": "proc_laser_consent", "label": "Procedimiento láser", "type": "select", "defaultValue": "capsulotomía posterior con láser YAG", "options": ["capsulotomía posterior con láser YAG", "iridotomía periférica con láser YAG", "trabeculoplastia selectiva con láser (SLT)"]},
                OJO_VAR,
            ],
            "Información de consentimiento informado ({{proc_laser_consent}} en {{ojo_intervenido}}): Se explica el objetivo óptico o hipotensor del tratamiento con láser ambulatorio. Se advierten posibles eventos adversos como elevación transitoria de la PIO, inflamación intraocular leve, miodesopsias temporales, microhemorragia iridiana, marcas en el LIO, edema macular cistoide o bajo riesgo de desgarro/desprendimiento de retina. El paciente comprende y autoriza.",
        ),
        (
            "consentimiento_glaucoma_estrabismo",
            "Información de riesgos y consentimiento — Cirugía de glaucoma o estrabismo",
            "Subespecialidades quirúrgicas",
            [
                {"id": "tipo_cirugia_sub", "label": "Intervención", "type": "select", "defaultValue": "cirugía filtrante / implante valvular de glaucoma", "options": ["cirugía filtrante / implante valvular de glaucoma", "cirugía de músculos extraoculares para corrección de estrabismo"]},
                OJO_VAR,
            ],
            "Información de consentimiento informado ({{tipo_cirugia_sub}} en {{ojo_intervenido}}): Se explica que el objetivo funcional es controlar la PIO para frenar daño adicional del nervio óptico (sin recuperar campo visual ya perdido) o mejorar la alineación ocular, respectivamente. Se informan riesgos de hipotonía o hipertensión ocular, sangrado, infección, diplopía, hipocorrección o hipercorrección y posible requerimiento de reintervención. El paciente manifiesta comprensión y aceptación.",
        ),
    ]
    for iid, tit, grp, vlist, btxt in consents:
        write_catalog_md("06_consentimiento_informado", iid, tit, "A", grp, btxt, vlist); count += 1

    # =========================================================================
    # 07_descripcion_procedimiento — Notas operatorias y procedimientos láser
    # =========================================================================
    write_catalog_md(
        catalog="07_descripcion_procedimiento",
        item_id="proc_faco_lio",
        title="Descripción quirúrgica — Facoemulsificación más implante de LIO",
        category="A",
        group="Cirugía de catarata",
        vars_list=[
            OJO_VAR,
            {"id": "anestesia_faco", "label": "Anestesia", "type": "combobox", "defaultValue": "tópica más sedoanalgesia intravenosa", "options": ["tópica más sedoanalgesia intravenosa", "bloqueo subtenoniano más sedación", "bloqueo peribulbar"]},
            {"id": "lente_intraocular", "label": "LIO implantado (editable)", "type": "combobox", "defaultValue": LIO_OPTIONS[0], "options": LIO_OPTIONS},
            {"id": "poder_lio", "label": "Poder y constante A", "type": "text", "defaultValue": "+21.0 D (constante A 119.0)"},
        ],
        body=(
            "Descripción quirúrgica — Facoemulsificación con implante de LIO ({{ojo_intervenido}}):\n"
            "Previa asepsia y antisepsia con iodopovidona al 5 %, aislamiento de pestañas, campos estériles y blefarostato en {{ojo_intervenido}} bajo anestesia {{anestesia_faco}}. Se realizan paracentesis en meridianos 3 y 9, inyección de viscoelástico en cámara anterior, capsulorrexis circular continua (CCC) centrada e incisión corneal principal de 2.75 mm en meridiano 12. Hidrodisección e hidrodelineación, facoemulsificación del núcleo mediante técnica quick-chop, aspiración bimanual de restos corticales y llenado capsular con viscoelástico. Se implanta en saco capsular lente intraocular {{lente_intraocular}} poder {{poder_lio}} bien centrado. Aspiración completa de viscoelástico, hidratación estromal de incisiones verificando hermeticidad y protección ocular sin complicaciones."
        ),
    ); count += 1

    write_catalog_md(
        catalog="07_descripcion_procedimiento",
        item_id="proc_msics_extracapsular",
        title="Descripción quirúrgica — Extracción extracapsular (MSICS) más LIO",
        category="A",
        group="Cirugía de catarata",
        vars_list=[
            OJO_VAR,
            {"id": "lente_intraocular", "label": "LIO implantado (editable)", "type": "combobox", "defaultValue": "rígida de PMMA de tres piezas", "options": LIO_OPTIONS},
            {"id": "poder_lio", "label": "Poder del LIO", "type": "text", "defaultValue": "+21.0 D"},
        ],
        body=(
            "Descripción quirúrgica — Extracción extracapsular por pequeña incisión ({{ojo_intervenido}}):\n"
            "Asepsia con iodopovidona al 5 %, campos estériles, blefarostato en {{ojo_intervenido}} y bloqueo subtenoniano. Peritomía conjuntival superior, hemostasia y túnel esclerocorneal autosellante de 6.5 a 7.0 mm a 2 mm del limbo. Paracentesis accesoria, viscoelástico en cámara anterior, capsulorrexis circular continua amplia, apertura interna del túnel, hidrodisección y luxación/extracción íntegra del núcleo y epinúcleo. Irrigación y aspiración cortical con cánula de Simcoe, implante de lente intraocular {{lente_intraocular}} poder {{poder_lio}} centrado, lavado de viscoelástico, verificación de hermeticidad y oclusión protectora sin complicaciones."
        ),
    ); count += 1

    write_catalog_md(
        catalog="07_descripcion_procedimiento",
        item_id="proc_pterigion_autoinjerto",
        title="Descripción quirúrgica — Resección de pterigión con autoinjerto",
        category="A",
        group="Superficie ocular",
        vars_list=[
            OJO_VAR,
            {"id": "ubicacion_pterigion", "label": "Localización", "type": "select", "defaultValue": "nasal", "options": ["nasal", "temporal", "bipolar nasal y temporal"]},
            {"id": "fijacion_injerto", "label": "Fijación del injerto", "type": "combobox", "defaultValue": "puntos separados de nylon 10-0", "options": ["puntos separados de nylon 10-0", "adhesivo tisular de fibrina", "sutura continua de poliglactina 8-0"]},
        ],
        body=(
            "Descripción quirúrgica — Resección de pterigión con plastia libre ({{ojo_intervenido}}):\n"
            "Asepsia, campos estériles, blefarostato en {{ojo_intervenido}} e infiltración subconjuntival de anestesia local. Disección y resección de cabeza y cuerpo de pterigión {{ubicacion_pterigion}}, tenonectomía subyacente controlada y queratectomía laminar superficial dejando lecho corneal regular. Diseño y toma de autoinjerto conjuntival libre del cuadrante bulbar superior libre de cápsula de Tenon y fijación al lecho receptor mediante {{fijacion_injerto}}. Hemostasia conservadora y oclusión ocular sin complicaciones."
        ),
    ); count += 1

    write_catalog_md(
        catalog="07_descripcion_procedimiento",
        item_id="proc_capsulotomia_iridotomia_laser",
        title="Nota de procedimiento — Capsulotomía o iridotomía con láser YAG",
        category="A",
        group="Procedimientos láser",
        vars_list=[
            {"id": "modalidad_laser", "label": "Procedimiento realizado", "type": "select", "defaultValue": "Capsulotomía posterior con láser YAG", "options": ["Capsulotomía posterior con láser YAG", "Iridotomía periférica con láser YAG", "Iridoplastia periférica con láser"]},
            OJO_VAR,
            {"id": "energia_laser", "label": "Energía por pulso", "type": "text", "defaultValue": "1.6 mJ"},
            {"id": "numero_disparos", "label": "Número de disparos", "type": "text", "defaultValue": "18 disparos"},
            {"id": "resultado_laser", "label": "Resultado inmediato", "type": "combobox", "defaultValue": "eje visual central libre y transparente sin marcas en el LIO", "options": ["eje visual central libre y transparente sin marcas en el LIO", "iridotomía permeable con paso franco de humor acuoso y pigmento desde cámara posterior", "contracción estromal periférica con ampliación del ángulo camerular"]},
        ],
        body=(
            "Nota de procedimiento — {{modalidad_laser}} ({{ojo_intervenido}}):\n"
            "Previa instilación de anestesia tópica y colocación de lente de contacto específico en {{ojo_intervenido}}, se aplican {{numero_disparos}} con energía de {{energia_laser}}, logrando {{resultado_laser}}. Procedimiento bien tolerado y sin complicaciones inmediatas."
        ),
    ); count += 1

    write_catalog_md(
        catalog="07_descripcion_procedimiento",
        item_id="proc_chalazion_parpados",
        title="Descripción quirúrgica — Drenaje de chalazión / cirugía menor palpebral",
        category="A",
        group="Oculoplástica y anexos",
        vars_list=[
            OJO_VAR,
            {"id": "parpado_comprometido", "label": "Párpado", "type": "select", "defaultValue": "párpado superior", "options": ["párpado superior", "párpado inferior", "párpado superior e inferior"]},
        ],
        body=(
            "Descripción quirúrgica — Incisión, drenaje y curetaje de chalazión ({{ojo_intervenido}}, {{parpado_comprometido}}):\n"
            "Asepsia periocular, infiltración palpebral de anestesia local con vasoconstrictor y colocación de pinza de chalazión con eversión tarsal en {{parpado_comprometido}} de {{ojo_intervenido}}. Incisión tarsal vertical transconjuntival, drenaje de contenido lipogranulomatoso, curetaje completo de la pseudocápsula, retiro de pinza con hemostasia por compresión y oclusión compresiva temporal sin complicaciones."
        ),
    ); count += 1

    # =========================================================================
    # 08_formulacion_medica — ÚNICO catálogo autorizado para fármacos y posología
    # =========================================================================
    write_catalog_md(
        catalog="08_formulacion_medica",
        item_id="rx_constructor_parametrizado",
        title="Constructor interactivo de fórmula médica parametrizada",
        category="B",
        group="Constructor de fórmula",
        renderer="prescription",
        vars_list=[
            {"id": "nombre_medicamento", "label": "Medicamento", "type": "combobox", "defaultValue": "Hialuronato de sodio", "options": ["Hialuronato de sodio", "Carboximetilcelulosa", "Moxifloxacino", "Prednisolona", "Nepafenaco", "Timolol", "Latanoprost"]},
            {"id": "concentracion", "label": "Concentración", "type": "combobox", "defaultValue": "0.4 %", "options": ["0.4 %", "0.5 %", "1 %", "0.1 %", "0.005 %"]},
            {"id": "forma_farmaceutica", "label": "Forma", "type": "select", "defaultValue": "solución oftálmica", "options": ["solución oftálmica", "suspensión oftálmica", "gel oftálmico", "ungüento oftálmico", "tableta"]},
            {"id": "presentacion", "label": "Presentación", "type": "select", "defaultValue": "frasco gotero", "options": ["frasco gotero", "vial", "tubo", "caja"]},
            {"id": "cantidad", "label": "Cantidad", "type": "number", "defaultValue": "1"},
            {"id": "dosis", "label": "Dosis", "type": "text", "defaultValue": "Aplicar 1 gota"},
            {"id": "frecuencia", "label": "Cada", "type": "number", "defaultValue": "6"},
            {"id": "tipo_frecuencia", "label": "Unidad", "type": "select", "defaultValue": "horas", "options": ["horas", "día", "días"]},
            {"id": "via_ojo", "label": "Vía / ojo", "type": "select", "defaultValue": "en ambos ojos", "options": ["en ambos ojos", "en ojo derecho", "en ojo izquierdo", "en ojo operado", "vía oral"]},
            {"id": "duracion", "label": "Duración", "type": "combobox", "defaultValue": "durante 3 meses", "options": ["durante 7 días", "durante 15 días", "durante 1 mes", "durante 3 meses"]},
            {"id": "nota_uso", "label": "Nota", "type": "text", "defaultValue": "Espaciar 10 minutos si coinciden colirios."},
        ],
        body=(
            "{{nombre_medicamento}} {{concentracion}}, {{forma_farmaceutica}}, {{presentacion}}, cantidad {{cantidad}}. {{dosis}} cada {{frecuencia}} {{tipo_frecuencia}} {{via_ojo}} {{duracion}}. {{nota_uso}}"
        ),
    ); count += 1

    rx_presets = [
        (
            "rx_esquema_posop_catarata_combinado",
            "Esquema posoperatorio — Cirugía de catarata (combinado + AINE)",
            "Esquemas posoperatorios",
            [OJO_VAR],
            "Fórmula médica posoperatoria ({{ojo_intervenido}}):\n"
            "1. Moxifloxacino 0.5 % + dexametasona 0.1 % solución oftálmica, frasco gotero #1. Aplicar 1 gota en {{ojo_intervenido}} en horario 7:00, 10:00, 13:00, 16:00, 19:00 y 22:00 durante 15 días.\n"
            "2. Nepafenaco 0.1 % suspensión oftálmica, frasco gotero #1. Iniciar 10 días después de la cirugía aplicando 1 gota en {{ojo_intervenido}} a las 6:00 y 18:00 hasta terminar el frasco.\n"
            "Nota: Si dos gotas coinciden en horario, aplicarlas con 10 minutos de diferencia; no requiere despertarse en la madrugada.",
        ),
        (
            "rx_esquema_posop_catarata_separado",
            "Esquema posoperatorio — Cirugía de catarata (antibiótico y corticoide separados)",
            "Esquemas posoperatorios",
            [OJO_VAR],
            "Fórmula médica posoperatoria ({{ojo_intervenido}}):\n"
            "1. Moxifloxacino 0.5 % solución oftálmica, frasco gotero #1. Aplicar 1 gota en {{ojo_intervenido}} a las 7:00, 10:00, 13:00, 16:00, 19:00 y 22:00 durante 15 días.\n"
            "2. Prednisolona acetato 1 % suspensión oftálmica, frasco gotero #1. Agitar antes de usar y aplicar 1 gota en {{ojo_intervenido}} a las 6:30, 9:30, 12:30, 15:30, 18:30 y 21:30 hasta terminar el frasco.",
        ),
        (
            "rx_esquema_posop_pterigion",
            "Esquema posoperatorio — Cirugía de pterigión",
            "Esquemas posoperatorios",
            [OJO_VAR],
            "Fórmula médica posoperatoria ({{ojo_intervenido}}):\n"
            "1. Tobramicina 0.3 % + dexametasona 0.1 % solución oftálmica, frasco gotero #1. Aplicar 1 gota en {{ojo_intervenido}} a las 7:00, 10:00, 13:00, 16:00, 19:00 y 22:00 durante 15 días.\n"
            "2. Carboximetilcelulosa 0.5 % solución oftálmica, frascos #3. Aplicar 1 gota en {{ojo_intervenido}} a las 7:30, 11:30, 15:30 y 19:30 durante 3 meses.",
        ),
        (
            "rx_esquema_posop_parpados",
            "Esquema posoperatorio — Blefaroplastia y cirugía de párpados",
            "Esquemas posoperatorios",
            [OJO_VAR],
            "Fórmula médica posoperatoria ({{ojo_intervenido}}):\n"
            "1. Tobramicina 0.3 % + dexametasona 0.1 % ungüento oftálmico, tubo #1. Aplicar capa fina sobre la herida palpebral de {{ojo_intervenido}} a las 7:00, 11:00, 15:00, 19:00 y 22:00 durante 15 a 20 días.\n"
            "2. Polietilenglicol + propilenglicol solución oftálmica, frascos #3. Aplicar 1 gota en {{ojo_intervenido}} a las 7:30, 11:30, 15:30 y 19:30 durante 3 meses.",
        ),
        (
            "rx_esquema_poslaser",
            "Esquema farmacológico — Posterior a procedimiento láser (YAG / SLT)",
            "Procedimientos láser",
            [OJO_VAR],
            "Fórmula médica posláser ({{ojo_intervenido}}):\n"
            "1. Prednisolona acetato 1 % o nepafenaco 0.1 % suspensión oftálmica, frasco gotero #1. Aplicar 1 gota cada 6 horas en {{ojo_intervenido}} durante 7 días.",
        ),
        (
            "rx_lubricantes_superficie",
            "Formulación — Lubricación ocular crónica (ojo seco / disfunción lagrimal)",
            "Superficie ocular",
            [
                {"id": "lubricante_elegido", "label": "Lubricante ocular", "type": "combobox", "defaultValue": "Hialuronato de sodio 0.4 % solución oftálmica libre de conservantes", "options": ["Hialuronato de sodio 0.4 % solución oftálmica libre de conservantes", "Carboximetilcelulosa 0.5 % solución oftálmica", "Carboximetilcelulosa 1 % gel oftálmico", "Carboximetilcelulosa 0.5 % + glicerina 0.9 % solución oftálmica", "Trehalosa 3 % + hialuronato de sodio 0.15 % solución oftálmica"]},
                OJO_LATERALIDAD_VAR,
            ],
            "Fórmula médica: {{lubricante_elegido}}, cantidad 6 frascos. Aplicar 1 gota cada 6 horas en {{lateralidad}} durante 6 meses.",
        ),
        (
            "rx_blefaritis_chalazion",
            "Formulación — Ungüento antibiótico-esteroideo e higiene palpebral",
            "Párpados y anexos",
            [
                {"id": "unguento_palpebral", "label": "Ungüento oftálmico", "type": "select", "defaultValue": "Gentamicina 0.3 % + dexametasona 0.1 % ungüento oftálmico, tubo #1", "options": ["Gentamicina 0.3 % + dexametasona 0.1 % ungüento oftálmico, tubo #1", "Ciprofloxacino 0.3 % + dexametasona 0.1 % ungüento oftálmico, tubo #1", "Tobramicina 0.3 % + dexametasona 0.1 % ungüento oftálmico, tubo #1"]},
                {"id": "jabon_palpebral", "label": "Limpiador palpebral", "type": "combobox", "defaultValue": "Espuma o gel limpiador palpebral oftálmico, frasco #1", "options": ["Espuma o gel limpiador palpebral oftálmico, frasco #1", "Gel oftálmico limpiador hipoalergénico para párpados, tubo #1"]},
            ],
            "Fórmula médica:\n"
            "1. {{unguento_palpebral}}. Aplicar en la noche por vía tópica sobre el borde palpebral y base de las pestañas en ambos ojos durante 10 días.\n"
            "2. {{jabon_palpebral}}. Realizar lavado suave de párpados y pestañas de ambos ojos 2 a 3 veces por semana.",
        ),
        (
            "rx_hipotensores_glaucoma",
            "Formulación — Hipotensores oculares (manejo médico de glaucoma)",
            "Glaucoma",
            [
                {"id": "hipotensor_ocular", "label": "Hipotensor ocular", "type": "combobox", "defaultValue": "Latanoprost 0.005 % solución oftálmica (1 gota cada 24 horas a las 21:00)", "options": ["Latanoprost 0.005 % solución oftálmica (1 gota cada 24 horas a las 21:00)", "Timolol 0.5 % solución oftálmica (1 gota cada 12 horas a las 8:00 y 20:00)", "Dorzolamida 2 % + timolol 0.5 % solución oftálmica (1 gota cada 12 horas)", "Brimonidina 0.2 % solución oftálmica (1 gota cada 12 horas)", "Brinzolamida 1 % + timolol 0.5 % suspensión oftálmica (1 gota cada 12 horas)"]},
                OJO_LATERALIDAD_VAR,
                {"id": "frascos_glaucoma", "label": "Cantidad de frascos", "type": "number", "defaultValue": "3"},
            ],
            "Fórmula médica crónica: {{hipotensor_ocular}} en {{lateralidad}}, uso continuo durante 3 meses. Cantidad: {{frascos_glaucoma}} frascos.",
        ),
    ]
    for iid, tit, grp, vlist, btxt in rx_presets:
        write_catalog_md("08_formulacion_medica", iid, tit, "B", grp, btxt, vlist); count += 1

    # =========================================================================
    # 09_recomendaciones_patologia — Estrictamente NO farmacológicas (0 medicamentos, 0 alarmas)
    # =========================================================================
    rec_pat = [
        (
            "rec_pat_blefaritis_dgm",
            "Medidas no farmacológicas — Blefaritis y disfunción de glándulas de Meibomio",
            "Párpados y superficie",
            "Recomendaciones de autocuidado palpebral:\n"
            "- Aplicar compresas tibias limpias sobre los párpados cerrados durante 5 a 8 minutos para fluidificar la secreción meibomiana.\n"
            "- Realizar masaje palpebral suave vertical hacia el borde libre de las pestañas e higiene de párpados de forma constante 2 a 3 veces por semana.\n"
            "- Evitar frotarse los ojos, retirar completamente cualquier cosmético ocular antes de dormir y renovar maquillaje de pestañas periódicamente.",
        ),
        (
            "rec_pat_ojo_seco_ergonomia",
            "Medidas no farmacológicas — Ojo seco y ergonomía visual en pantallas",
            "Superficie ocular",
            "Recomendaciones de higiene visual y ambiental:\n"
            "- Aplicar la regla 20-20-20 durante el trabajo en pantallas: cada 20 minutos enfocar a 6 metros de distancia durante 20 segundos realizando parpadeo completo consciente.\n"
            "- Ubicar el borde superior del monitor ligeramente por debajo del nivel horizontal de los ojos para disminuir la evaporación lagrimal.\n"
            "- Evitar corrientes directas de aire acondicionado o ventiladores hacia el rostro, mantener adecuada hidratación oral y usar gafas con filtro UV en exteriores.",
        ),
        (
            "rec_pat_dmre_macula",
            "Medidas no farmacológicas — Salud macular (DMRE) y rejilla de Amsler",
            "Retina y mácula",
            "Recomendaciones de cuidado macular:\n"
            "- Realizar autoevaluación semanal monocular (cubriendo primero un ojo y luego el otro con sus gafas de cerca) frente a la rejilla de Amsler en buena iluminación.\n"
            "- Mantener alimentación rica en vegetales de hoja verde oscura, frutas frescas y pescado azul, suspender por completo el hábito tabáquico y controlar estrictamente sus cifras de presión arterial.\n"
            "- Utilizar gafas de sol con protección UV certificada en ambientes exteriores.",
        ),
        (
            "rec_pat_miodesopsias_glaucoma",
            "Medidas no farmacológicas — Hábitos saludables en glaucoma y miodesopsias crónicas",
            "Glaucoma y vítreo",
            "Recomendaciones generales de seguimiento crónico:\n"
            "- Mantener actividad física aeróbica moderada y regular, evitando maniobras de Valsalva prolongadas o posturas invertidas sostenidas.\n"
            "- Conservar horarios fijos en su rutina diaria de cuidado ocular y asistir puntualmente a sus controles periódicos con estudios estructurales y funcionales comparativos.",
        ),
    ]
    for iid, tit, grp, btxt in rec_pat:
        write_catalog_md("09_recomendaciones_patologia", iid, tit, "A", grp, btxt); count += 1

    # =========================================================================
    # 10_recomendaciones_previas — Preparación prequirúrgica / pre-láser (0 fármacos posop)
    # =========================================================================
    rec_prev = [
        (
            "rec_previa_cirugia_ocular",
            "Recomendaciones previas a cirugía oftalmológica ambulatoria",
            "Prequirúrgicas",
            [OJO_VAR],
            "Recomendaciones previas a su cirugía ocular ({{ojo_intervenido}}):\n"
            "- Asistir en ayuno completo según la indicación del servicio de anestesiología y presentarse con un adulto responsable disponible durante toda la jornada.\n"
            "- Tomar su medicación habitual para HTA o patología tiroidea con un sorbo mínimo de agua, salvo instrucción diferente de anestesiología o medicina interna.\n"
            "- Realizar baño corporal general el día del procedimiento; asistir con rostro completamente limpio sin maquillaje, cremas, lociones, pestañas postizas, joyas ni esmalte en uñas.\n"
            "- Traer documento de identidad, autorizaciones vigentes y estudios prequirúrgicos (incluyendo biometría ocular cuando aplique).",
        ),
        (
            "rec_previa_laser_dilatacion",
            "Recomendaciones previas a procedimiento láser o examen con dilatación pupilar",
            "Pre-procedimiento láser",
            [OJO_VAR],
            "Recomendaciones previas al procedimiento láser ({{ojo_intervenido}}):\n"
            "- No requiere ayuno; puede ingerir sus alimentos habituales antes de la cita.\n"
            "- Asistir acompañado y abstenerse de conducir vehículos o motocicletas al salir, dado que la dilatación o el deslumbramiento producen visión borrosa temporal durante varias horas.\n"
            "- Traer gafas oscuras con filtro UV para mayor comodidad al regresar a casa.",
        ),
    ]
    for iid, tit, grp, vlist, btxt in rec_prev:
        write_catalog_md("10_recomendaciones_previas", iid, tit, "B", grp, btxt, vlist); count += 1

    # =========================================================================
    # 11_recomendaciones_posteriores — Cuidados posprocedimiento PUROS (0 medicamentos, 0 alarmas)
    # =========================================================================
    rec_post = [
        (
            "rec_post_catarata_cuidados",
            "Cuidados generales posteriores a cirugía de catarata",
            "Postoperatorias catarata",
            [OJO_VAR],
            "Recomendaciones posteriores a cirugía de catarata ({{ojo_intervenido}}):\n"
            "- Traer al control posoperatorio los documentos entregados el día de la cirugía y asegurarse de que todo colirio que inicie sea nuevo (sin abrir previamente), previo lavado estricto de manos.\n"
            "- Cuatro (4) horas después de la intervención retire el apósito conservando la concha protectora rígida; limpie suavemente los párpados externos con gasa estéril humedecida en agua previamente hervida y fría sin presionar el globo ocular.\n"
            "- Utilice la concha protectora rígida para dormir durante quince (15) noches, durmiendo boca arriba o sobre el lado contrario a {{ojo_intervenido}}.\n"
            "- No frote el ojo operado ni coloque parches de tela; utilice únicamente pañuelos desechables secos en el contorno externo y gafas oscuras con filtro UV al salir al exterior durante noventa (90) días (no son necesarias dentro de casa).\n"
            "- Suspenda por quince (15) días esfuerzos físicos, agacharse bruscamente, levantar peso, cocinar frente a vapores calientes, ejercicio intenso o actividad sexual; puede retomar conducción a los veinte (20) días y evitar piscina, río, mar, maquillaje y tintes capilares según evolución (30 a 90 días).\n"
            "- Lave el cabello inclinando la cabeza hacia atrás durante los primeros cinco (5) días; puede mantener alimentación normal sin restricciones y usar pantallas haciendo pausas de 10 minutos cada hora.",
        ),
        (
            "rec_post_pterigion_cuidados",
            "Cuidados generales posteriores a cirugía de pterigión",
            "Postoperatorias superficie",
            [OJO_VAR],
            "Recomendaciones posteriores a cirugía de pterigión ({{ojo_intervenido}}):\n"
            "- Mantener higiene estricta de manos antes de instilar su tratamiento tópico formulado, evitando que la punta del frasco toque las pestañas o los párpados.\n"
            "- Es esperable percibir sensación moderada de cuerpo extraño, lagrimeo o enrojecimiento localizado sobre la zona del autoinjerto durante los primeros días mientras cicatrizan los tejidos.\n"
            "- No frotar el ojo intervenido; utilizar gafas con filtro UV al salir a exteriores y evitar exposición directa a sol intenso, polvo, humo, viento, maquillaje periocular y baños en piscina o mar durante treinta (30) días.",
        ),
        (
            "rec_post_parpados_chalazion",
            "Cuidados generales posteriores a cirugía de párpados o chalazión",
            "Postoperatorias párpados",
            [OJO_VAR],
            "Recomendaciones posteriores a cirugía palpebral ({{ojo_intervenido}}):\n"
            "- Aplicar frío local indirecto (envuelto en paño limpio y seco, sin presionar el globo ocular) durante 10 minutos varias veces al día en las primeras 48 horas para reducir edema y equimosis.\n"
            "- Dormir con la cabecera ligeramente elevada durante los primeros cinco (5) días, evitar exposición solar directa sobre las cicatrices, no frotar los párpados y suspender maquillaje ocular por treinta (30) días.",
        ),
        (
            "rec_post_laser_cuidados",
            "Cuidados generales posteriores a procedimiento láser oftalmológico",
            "Postoperatorias láser",
            [OJO_VAR],
            "Recomendaciones posteriores a procedimiento láser ({{ojo_intervenido}}):\n"
            "- Durante las primeras 24 a 48 horas puede notar visión levemente borrosa por deslumbramiento o pequeñas manchas móviles transitorias que disminuyen progresivamente.\n"
            "- Puede retomar sus actividades cotidianas habituales evitando frotar {{ojo_intervenido}} y cumpliendo estrictamente el esquema tópico indicado en su fórmula médica.",
        ),
    ]
    for iid, tit, grp, vlist, btxt in rec_post:
        write_catalog_md("11_recomendaciones_posteriores", iid, tit, "B", grp, btxt, vlist); count += 1

    # =========================================================================
    # 12_signos_alarma — Catálogo exclusivo de signos de alarma (EPS / Particular / Retina)
    # =========================================================================
    alarmas = [
        (
            "alarma_posoperatoria_eps",
            "Signos de alarma posoperatorios — Ruta urgencias EPS",
            "Posoperatorio EPS",
            [],
            "Signos de alarma: Si durante los primeros quince (15) días posteriores al procedimiento presenta dolor ocular intenso que no cede, secreción espesa amarillenta o verdosa, disminución brusca de la agudeza visual, aumento marcado del enrojecimiento o edema palpebral, aparición súbita de miodesopsias abundantes (moscas flotantes) o fotopsias (destellos luminosos), acuda de inmediato al servicio de urgencias de su EPS para valoración prioritaria por oftalmología.",
        ),
        (
            "alarma_posoperatoria_particular",
            "Signos de alarma posoperatorios — Ruta consulta particular",
            "Posoperatorio particular",
            [
                {"id": "canal_urgencia_particular", "label": "Canal de contacto prioritario", "type": "text", "defaultValue": "WhatsApp 316-4499355 o servicio de urgencias oftalmológicas"},
            ],
            "Signos de alarma: Si durante los primeros quince (15) días posteriores al procedimiento presenta dolor ocular intenso persistente, secreción purulenta verdosa, disminución súbita de la visión, fotopsias, aumento brusco de miodesopsias o inflamación palpebral progresiva, comuníquese de inmediato al canal {{canal_urgencia_particular}}.",
        ),
        (
            "alarma_retina_glaucoma_laser",
            "Signos de alarma en retina, vítreo, glaucoma o posláser",
            "Consulta y láser",
            [],
            "Signos de alarma ocular: Consulte de manera urgente por oftalmología si percibe aparición súbita de una sombra o cortina oscura en el campo visual, lluvia nueva de miodesopsias acompañada de destellos luminosos (fotopsias), metamorfopsias (líneas torcidas en visión central), o dolor ocular severo acompañado de ojo rojo, visión de halos de colores, cefalea y náuseas.",
        ),
    ]
    for iid, tit, grp, vlist, btxt in alarmas:
        write_catalog_md("12_signos_alarma", iid, tit, "A", grp, btxt, vlist); count += 1

    # =========================================================================
    # 13_interconsulta_remision_control — Remisión, control posop Cat. C e incapacidad
    # =========================================================================
    write_catalog_md(
        catalog="13_interconsulta_remision_control",
        item_id="control_posoperatorio_sede",
        title="Cita de control posoperatorio y sede de atención",
        category="C",
        group="Control y seguimiento",
        vars_list=[
            {"id": "control_fecha_texto", "label": "Fecha y hora o lapso de control", "type": "combobox", "defaultValue": "24 horas posteriores al procedimiento", "options": ["24 horas posteriores al procedimiento", "7 días por consulta externa", "1 mes con exámenes solicitados", "3 meses para control de seguimiento", "6 meses por consulta externa"]},
            {"id": "sede_control", "label": "Sede de control", "type": "select", "defaultValue": sitios_opts[0], "options": sitios_opts},
        ],
        body=(
            "Control por oftalmología: Asistir en {{control_fecha_texto}}.\n"
            "Sede de atención: {{sede_control}}"
        ),
    ); count += 1

    write_catalog_md(
        catalog="13_interconsulta_remision_control",
        item_id="remision_subespecialidad",
        title="Orden clínica de interconsulta / remisión a subespecialidad",
        category="A",
        group="Remisiones clínicas",
        vars_list=[
            {"id": "especialidad_destino", "label": "Especialidad destino", "type": "combobox", "defaultValue": "supraespecialidad de retina y vítreo", "options": ["supraespecialidad de retina y vítreo", "supraespecialidad de glaucoma", "supraespecialidad de córnea y segmento anterior", "supraespecialidad de oculoplástica y órbita", "oftalmología pediátrica y estrabismo", "optometría clínica y refracción final", "rehabilitación visual y baja visión", "medicina interna / anestesiología prequirúrgica"]},
            {"id": "prioridad_remision", "label": "Prioridad", "type": "select", "defaultValue": "prioritaria ambulatoria", "options": ["prioritaria ambulatoria", "programada por consulta externa", "urgente"]},
            {"id": "motivo_remision", "label": "Resumen y objetivo clínico", "type": "textarea", "defaultValue": "Se remite con hallazgos descritos e imágenes diagnósticas para concepto especializado y definición de conducta integral."},
        ],
        body=(
            "Interconsulta / remisión ({{prioridad_remision}}): Se solicita valoración por {{especialidad_destino}}. {{motivo_remision}}"
        ),
    ); count += 1

    write_catalog_md(
        catalog="13_interconsulta_remision_control",
        item_id="nota_incapacidad_entidad",
        title="Nota de incapacidad médica y gestión de citas por entidad",
        category="A",
        group="Incapacidad y trámites clínicos",
        vars_list=[
            {"id": "dias_incapacidad", "label": "Días de incapacidad", "type": "combobox", "defaultValue": "cinco (5) días", "options": ["tres (3) días", "cinco (5) días", "siete (7) días", " diez (10) días", "quince (15) días", "no requiere incapacidad laboral (régimen subsidiado / beneficiario)"]},
        ],
        body=(
            "Incapacidad médica y seguimiento administrativo: Se expide incapacidad por {{dias_incapacidad}} (aplica exclusivamente para afiliados cotizantes activos según normativa vigente). Gestionar asignación de citas de control y optometría a través de su entidad aseguradora."
        ),
    ); count += 1

    # =========================================================================
    # 14_interconsulta_convenios — Directorio externo desde sites_convenios.md
    # =========================================================================
    conv_file = BORRADORES_DIR / "sites_convenios.md"
    if conv_file.exists():
        raw_blocks = [
            b.strip()
            for b in conv_file.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n\n")
            if b.strip() and not b.strip().startswith("<!--") and not b.strip().startswith("Jose Luis Navia")
        ]
        idxs = [i for i, b in enumerate(raw_blocks) if "REFERENCIA Y CONTRARREFERENCIA" in b.upper()]
        content = raw_blocks[idxs[-1] + 1 :] if idxs else raw_blocks
        field_prefixes = (
            "Servicio:", "Horarios", "Horario", "Sábado", "Lunes", "Dirección:", "Teléfono",
            "Celular:", "WhatsApp:", "Whatsapp:", "Correo", "OPTOMETRA", "PBX", "Tel:", "Web:",
        )
        cur_name: str | None = None
        cur_lines: list[str] = []
        entries: list[tuple[str, list[str]]] = []

        for b in content:
            is_field = any(b.startswith(p) for p in field_prefixes) or ":" in b[:24]
            is_heading = (not is_field) and (
                b == b.upper()
                or b.startswith(("DOCTOR", "ÓPTICA", "OPTICA", "CALL CENTER"))
            )
            if is_heading and len(b) > 3:
                if cur_name and cur_lines:
                    entries.append((cur_name, cur_lines))
                cur_name = b
                cur_lines = []
            elif cur_name:
                cur_lines.append(b)
        if cur_name and cur_lines:
            entries.append((cur_name, cur_lines))

        for raw_name, lines_list in entries:
            slug = "conv_" + re.sub(r"[^a-z0-9]+", "_", raw_name.lower()).strip("_")[:40]
            # Formatear nombre en Tipo oración / Nombre propio limpio
            nice_name = raw_name.title().replace(" Md", " MD").replace(" Dr ", " Dr. ")
            if nice_name:
                nice_name = nice_name[0].upper() + nice_name[1:]
            grp = "Especialistas aliados" if "doctor" in raw_name.lower() else (
                "Ópticas en convenio" if "ptica" in raw_name.lower() else "Centros y líneas de atención"
            )
            body_conv = f"Convenio / direccionamiento — {nice_name}:\n" + "\n".join(f"- {ln}" for ln in lines_list)
            write_catalog_md("14_interconsulta_convenios", slug, f"Convenio — {nice_name}", "A", grp, body_conv); count += 1

    print(f"[SEED 14 CATALOGS] Generados {count} ficheros .md modulares (< 2 KB) en {CATALOGS_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(seed_core_clinical_catalogs())
