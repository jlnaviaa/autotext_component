#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fhir_mapper.py — Motor Determinista de Interoperabilidad Universal HL7 FHIR R4 (0 Tokens Cloud)
para AutoText v14 (autotext_component), MedGemma 2 (LEGION :11434), OpenClaw (:18799) y Master_Sheet.

Funciones principales:
  1. Clasifica cada variable clínica (`{{id}}`) y cada uno de los 14 catálogos en recursos
     estándar HL7 FHIR R4 (`Observation`, `Condition`, `Procedure`, `Device`, `MedicationRequest`,
     `ServiceRequest`, `Consent`, `CarePlan`, `AllergyIntolerance`, `Communication`, `Patient`,
     `Encounter`, `Organization`, `Composition`).
  2. Asigna codificación internacional interoperable:
     - LOINC (`http://loinc.org`) para mediciones oftalmológicas (PIO, AV, excavación, biometría, K1/K2, LIO).
     - SNOMED CT (`http://snomed.info/sct`) para lateralidad ocular (`OD`, `OI`, `AO`), vías y procedimientos.
     - ICD-10 / CIE-10 (`http://hl7.org/fhir/sid/icd-10`) extraído determinísticamente de diagnósticos.
     - UCUM (`http://unitsofmeasure.org`) para unidades cuantitativas (`mm[Hg]`, `diop`, `mm`, `mJ`, `d`).
  3. Mantiene puente 1:1 (`masterSheetColumn`) con `Master_Sheet/Config_Mapeo.csv`.
  4. Genera Bundles HL7 FHIR R4 (`resourceType: "Bundle"`, `type: "collection"`) respetando
     estrictamente la anonimización de Categoría A (cero PII en recursos `Patient` anónimos).
"""

from __future__ import annotations

import html
import re
import uuid
from datetime import datetime, timezone
from typing import Any

FHIR_VERSION = "4.0.1"
LOINC_SYSTEM = "http://loinc.org"
SNOMED_SYSTEM = "http://snomed.info/sct"
ICD10_SYSTEM = "http://hl7.org/fhir/sid/icd-10"
UCUM_SYSTEM = "http://unitsofmeasure.org"
MASTER_SHEET_EXT_URL = "https://jlnaviaa.github.io/autotext_component/StructureDefinition/master-sheet-column"

# Lateralidad ocular estándar SNOMED CT
BODY_SITE_OD = {
    "code": "244486005",
    "display": "Entire right eye",
    "text": "OD (ojo derecho)",
}
BODY_SITE_OI = {
    "code": "244487001",
    "display": "Entire left eye",
    "text": "OI (ojo izquierdo)",
}
BODY_SITE_AO = {
    "code": "51440002",
    "display": "Structure of right and left eye",
    "text": "AO (ambos ojos)",
}

# Mapeo de los 14 catálogos clínicos de AutoText v14 a recursos y secciones LOINC HL7 FHIR R4
CATALOG_FHIR_SPECS: dict[str, dict[str, str]] = {
    "01_identificacion": {
        "resourceType": "Encounter",
        "sectionLoinc": "46240-8",
        "sectionDisplay": "Encounter and patient context",
    },
    "02_anamnesis_antecedentes": {
        "resourceType": "Condition",
        "sectionLoinc": "10164-2",
        "sectionDisplay": "History of Present illness Narrative",
    },
    "03_examen_fisico": {
        "resourceType": "Observation",
        "sectionLoinc": "70948-5",
        "sectionDisplay": "Ophthalmology physical exam",
    },
    "04_paraclinicos": {
        "resourceType": "ServiceRequest",
        "sectionLoinc": "30954-2",
        "sectionDisplay": "Relevant diagnostic tests/laboratory data Narrative",
    },
    "05_analisis_diagnostico": {
        "resourceType": "Condition",
        "sectionLoinc": "29548-5",
        "sectionDisplay": "Diagnosis Narrative",
    },
    "06_consentimiento_informado": {
        "resourceType": "Consent",
        "sectionLoinc": "59284-0",
        "sectionDisplay": "Consent Document",
    },
    "07_descripcion_procedimiento": {
        "resourceType": "Procedure",
        "sectionLoinc": "29554-3",
        "sectionDisplay": "Procedure Narrative",
    },
    "08_formulacion_medica": {
        "resourceType": "MedicationRequest",
        "sectionLoinc": "57833-6",
        "sectionDisplay": "Prescription for medication",
    },
    "09_recomendaciones_patologia": {
        "resourceType": "CarePlan",
        "sectionLoinc": "18776-5",
        "sectionDisplay": "Plan of care note",
    },
    "10_recomendaciones_previas": {
        "resourceType": "CarePlan",
        "sectionLoinc": "69730-0",
        "sectionDisplay": "Pre-procedure instructions",
    },
    "11_recomendaciones_posteriores": {
        "resourceType": "CarePlan",
        "sectionLoinc": "8653-8",
        "sectionDisplay": "Post-procedure instructions",
    },
    "12_signos_alarma": {
        "resourceType": "Communication",
        "sectionLoinc": "69730-0",
        "sectionDisplay": "Warning signs and emergency instructions",
    },
    "13_interconsulta_remision_control": {
        "resourceType": "ServiceRequest",
        "sectionLoinc": "57133-1",
        "sectionDisplay": "Referral and follow-up plan",
    },
    "14_interconsulta_convenios": {
        "resourceType": "Organization",
        "sectionLoinc": "69730-0",
        "sectionDisplay": "Allied healthcare provider directory",
    },
}

ALLOWED_FHIR_RESOURCES = {
    "Patient",
    "Encounter",
    "Condition",
    "Observation",
    "Procedure",
    "Device",
    "MedicationRequest",
    "ServiceRequest",
    "Consent",
    "CarePlan",
    "AllergyIntolerance",
    "Communication",
    "Organization",
    "Coverage",
}

# Expresión regular para códigos CIE-10 oftalmológicos y sistémicos frecuentes (ej. H251, H401, H000, E113, Z961, H25.1)
ICD10_TOKEN_RE = re.compile(r"\b([HEZ]\d{2}(?:\.?\d{1,2})?)\b")
NUMERIC_EXTRACT_RE = re.compile(r"[-+]?\d+(?:[.,]\d+)?")


def detect_eye_laterality(var_id: str, label: str = "", value: str = "") -> dict[str, str] | None:
    """Detecta lateralidad ocular SNOMED CT desde el ID, etiqueta o valor actual."""
    vid = var_id.strip().lower()
    lbl = label.strip().lower()
    val = value.strip().lower()

    if vid in {"ojo", "ojo_intervenido", "ojo_operado", "lateralidad", "via_ojo"}:
        if "ambos" in val or val == "ao":
            return BODY_SITE_AO
        if "izquierdo" in val or val == "oi":
            return BODY_SITE_OI
        if "derecho" in val or val == "od":
            return BODY_SITE_OD

    has_ao = bool(re.search(r"(^|_)(ao)($|_)", vid)) or "ambos ojos" in lbl or bool(re.search(r"\bao\b", lbl))
    has_od = bool(re.search(r"(^|_)(od)($|_)", vid)) or "ojo derecho" in lbl or bool(re.search(r"\bod\b", lbl))
    has_oi = bool(re.search(r"(^|_)(oi)($|_)", vid)) or "ojo izquierdo" in lbl or bool(re.search(r"\boi\b", lbl))

    if has_ao or (has_od and has_oi):
        return BODY_SITE_AO
    if has_od:
        return BODY_SITE_OD
    if has_oi:
        return BODY_SITE_OI
    return None


def format_icd10_code(raw_code: str) -> str:
    """Normaliza un código CIE-10 compacto (ej. H251 -> H25.1, H000 -> H00.0)."""
    clean = raw_code.strip().upper().replace(".", "")
    if len(clean) >= 4 and clean[0].isalpha() and clean[1:].isdigit():
        return f"{clean[:3]}.{clean[3:]}"
    return clean


def extract_icd10_codes(text: str) -> list[str]:
    """Extrae códigos CIE-10 únicos normalizados en notación internacional OMS (Hxx.x)."""
    found: list[str] = []
    seen: set[str] = set()
    for match in ICD10_TOKEN_RE.finditer(text or ""):
        raw = match.group(1)
        # Evitar falsos positivos cortos si no son códigos CIE válidos
        digits = re.sub(r"[^0-9]", "", raw)
        if len(digits) < 2:
            continue
        formatted = format_icd10_code(raw)
        if formatted not in seen:
            seen.add(formatted)
            found.append(formatted)
    return found


def infer_variable_fhir_descriptor(
    var_id: str,
    label: str = "",
    var_type: str = "text",
    catalog_id: str = "",
    hint_resource: str = "",
    hint_path: str = "",
) -> dict[str, Any]:
    """
    Deduce de manera determinista el descriptor semántico HL7 FHIR R4 de una variable clínica,
    incluyendo codificación LOINC/SNOMED, unidad UCUM, lateralidad y columna Master_Sheet.
    """
    vid = var_id.strip().lower()
    lbl = label.strip()
    eye = detect_eye_laterality(vid, lbl)
    is_od = eye == BODY_SITE_OD
    is_oi = eye == BODY_SITE_OI

    cat_default_res = CATALOG_FHIR_SPECS.get(catalog_id, {}).get("resourceType", "Observation")

    desc: dict[str, Any] = {
        "resourceType": cat_default_res,
        "fhirPath": f"{cat_default_res}.valueString",
    }

    # 1. Identificación / Paciente / Encuentro (Categorías B/C)
    if any(k in vid for k in ("nombre_paciente", "nombres", "paciente_nombre")):
        desc.update({
            "resourceType": "Patient",
            "fhirPath": "Patient.name.text",
            "masterSheetColumn": "Patient.name.given",
        })
    elif "apellido" in vid:
        desc.update({
            "resourceType": "Patient",
            "fhirPath": "Patient.name.family",
            "masterSheetColumn": "Patient.name.family",
        })
    elif any(k in vid for k in ("tipo_documento", "tipo_identificacion")):
        desc.update({
            "resourceType": "Patient",
            "fhirPath": "Patient.identifier.type.text",
            "masterSheetColumn": "Patient.identifier.type",
        })
    elif any(k in vid for k in ("documento", "cedula", "identificacion", "hc", "historia")):
        desc.update({
            "resourceType": "Patient",
            "fhirPath": "Patient.identifier.value",
            "masterSheetColumn": "Patient.identifier.value",
        })
    elif "nacimiento" in vid:
        desc.update({
            "resourceType": "Patient",
            "fhirPath": "Patient.birthDate",
            "masterSheetColumn": "Patient.birthDate",
        })
    elif any(k in vid for k in ("telefono", "celular")):
        desc.update({
            "resourceType": "Patient",
            "fhirPath": "Patient.telecom.value",
            "masterSheetColumn": "Patient.telecom.phone",
        })
    elif "ciudad" in vid:
        desc.update({
            "resourceType": "Patient",
            "fhirPath": "Patient.address.city",
            "masterSheetColumn": "Patient.address.city",
        })
    elif any(k in vid for k in ("aseguradora", "eps", "convenio")):
        desc.update({
            "resourceType": "Coverage",
            "fhirPath": "Coverage.payor.display",
            "masterSheetColumn": "Coverage.payor",
        })
    elif any(k in vid for k in ("sede_", "sitio_atencion", "institucion")):
        desc.update({
            "resourceType": "Organization",
            "fhirPath": "Organization.name",
            "masterSheetColumn": "Organization.name",
        })
    elif "acompanante" in vid:
        desc.update({
            "resourceType": "Encounter",
            "fhirPath": "Encounter.participant.type.text",
            "system": LOINC_SYSTEM,
            "code": "75520-7",
            "display": "Arrival condition",
        })

    # 2. Lateralidad ocular parametrizable
    elif vid in {"ojo", "ojo_intervenido", "ojo_operado", "lateralidad"}:
        res_t = "Procedure" if catalog_id in {"06_consentimiento_informado", "07_descripcion_procedimiento"} else cat_default_res
        path_t = "Procedure.bodySite" if res_t == "Procedure" else f"{res_t}.bodySite"
        desc.update({
            "resourceType": res_t,
            "fhirPath": path_t,
            "system": SNOMED_SYSTEM,
            "code": "272741003",
            "display": "Laterality",
            "masterSheetColumn": "Procedure.bodySite",
        })

    # 3. Presión Intraocular (PIO)
    elif "pio" in vid:
        loinc_code = "79893-4" if is_od else ("79892-6" if is_oi else "56844-4")
        loinc_disp = (
            "Intraocular pressure of Right eye"
            if is_od
            else ("Intraocular pressure of Left eye" if is_oi else "Intraocular pressure of Eye")
        )
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": loinc_code,
            "display": loinc_disp,
            "unit": "mmHg",
            "ucumCode": "mm[Hg]",
        })

    # 4. Agudeza Visual (AV)
    elif re.search(r"(^|_)(av|avsc|avcc|ph)($|_)", vid):
        loinc_code = "79880-1" if is_od else ("79881-9" if is_oi else "70936-0")
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueString",
            "system": LOINC_SYSTEM,
            "code": loinc_code,
            "display": "Visual acuity",
        })

    # 5. Lente Intraocular (LIO) y Biometría (100% compatible con Master_Sheet)
    elif ("lente" in vid or "lio" in vid) and "poder" not in vid:
        desc.update({
            "resourceType": "Device",
            "fhirPath": "Device.type.text",
            "system": SNOMED_SYSTEM,
            "code": "313236002",
            "display": "Intraocular lens implant",
            "masterSheetColumn": "Device.implant.type",
        })
    elif "poder_lio" in vid or ("poder" in vid and "lio" in vid):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "79901-5",
            "display": "Intraocular lens power predicted",
            "unit": "D",
            "ucumCode": "diop",
            "masterSheetColumn": "Observation.lensPower",
        })
    elif "constante_a" in vid:
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "79900-7",
            "display": "Intraocular lens A-constant",
            "masterSheetColumn": "Observation.constantA",
        })
    elif re.search(r"(^|_)(la|longitud_axial)($|_)", vid):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "79895-9",
            "display": "Axial length of Eye",
            "unit": "mm",
            "ucumCode": "mm",
            "masterSheetColumn": "Observation.axialLength",
        })
    elif re.search(r"(^|_)(k1)($|_)", vid):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "79884-3",
            "display": "Corneal curvature K1",
            "unit": "D",
            "ucumCode": "diop",
            "masterSheetColumn": "Observation.k1",
        })
    elif re.search(r"(^|_)(k2)($|_)", vid):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "79885-0",
            "display": "Corneal curvature K2",
            "unit": "D",
            "ucumCode": "diop",
            "masterSheetColumn": "Observation.k2",
        })
    elif re.search(r"(^|_)(acd)($|_)", vid):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "79894-2",
            "display": "Anterior chamber depth of Eye",
            "unit": "mm",
            "ucumCode": "mm",
            "masterSheetColumn": "Observation.anteriorChamberDepth",
        })
    elif re.search(r"(^|_)(cct|paquimetria)($|_)", vid):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "79896-7",
            "display": "Central corneal thickness",
            "unit": "um",
            "ucumCode": "um",
            "masterSheetColumn": "Observation.cornealThickness",
        })

    # 6. Refracción, Excavación, Biomicroscopía y Fondo de Ojo
    elif "esfera" in vid:
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "70937-8",
            "display": "Sphere refraction",
            "unit": "D",
            "ucumCode": "diop",
            "masterSheetColumn": "Observation.residualDefect" if "residual" in vid else "",
        })
    elif "cilindro" in vid:
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "70938-6",
            "display": "Cylinder refraction",
            "unit": "D",
            "ucumCode": "diop",
            "masterSheetColumn": "Observation.cylinder",
        })
    elif re.search(r"(^|_)(eje)($|_)", vid):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": "70939-4",
            "display": "Axis refraction",
            "unit": "deg",
            "ucumCode": "deg",
        })
    elif re.search(r"(^|_)(exc|excavacion)($|_)", vid):
        loinc_code = "79898-3" if is_od else ("79899-1" if is_oi else "79898-3")
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": LOINC_SYSTEM,
            "code": loinc_code,
            "display": "Cup-to-disc ratio",
            "unit": "{ratio}",
            "ucumCode": "{ratio}",
        })
    elif any(k in vid for k in ("cris_", "cristalino")):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueString",
            "system": LOINC_SYSTEM,
            "code": "29069-2",
            "display": "Eye lens physical findings",
        })
    elif any(k in vid for k in ("cornea", "conjuntiva", "camara", "iris", "ext_", "parpado", "but", "gonio")):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueString",
            "system": LOINC_SYSTEM,
            "code": "29067-6",
            "display": "Anterior segment physical findings",
        })
    elif any(k in vid for k in ("retina", "macula", "vitreo", "nervio", "papila", "polo_post", "fondo")):
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueString",
            "system": LOINC_SYSTEM,
            "code": "32451-7",
            "display": "Ophthalmoscopic posterior segment findings",
        })

    # 7. Parámetros Quirúrgicos y Láser (YAG / SLT / Faco / Estrabismo / Oculoplastia)
    elif "energia" in vid:
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": SNOMED_SYSTEM,
            "code": "426413004",
            "display": "Laser pulse energy",
            "unit": "mJ",
            "ucumCode": "mJ",
        })
    elif "disparos" in vid:
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": SNOMED_SYSTEM,
            "code": "258104002",
            "display": "Laser pulse count",
            "unit": "shots",
            "ucumCode": "{shots}",
        })
    elif "anestesia" in vid:
        desc.update({
            "resourceType": "Procedure",
            "fhirPath": "Procedure.note.text",
            "system": SNOMED_SYSTEM,
            "code": "398234005",
            "display": "Anesthesia method",
        })
    elif "complicacion" in vid:
        desc.update({
            "resourceType": "Procedure",
            "fhirPath": "Procedure.complication.text",
            "masterSheetColumn": "Procedure.complication",
        })
    elif "medida_mm" in vid or "incision" in vid:
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueQuantity",
            "system": SNOMED_SYSTEM,
            "code": "246115007",
            "display": "Surgical measurement (mm)",
            "unit": "mm",
            "ucumCode": "mm",
            "masterSheetColumn": "Procedure.incisionSize" if "incision" in vid else "",
        })

    # 8. Formulación Médica (`MedicationRequest`)
    elif vid == "nombre_medicamento" or "medicamento" in vid or "farmaco" in vid:
        desc.update({
            "resourceType": "MedicationRequest",
            "fhirPath": "MedicationRequest.medicationCodeableConcept.text",
        })
    elif any(k in vid for k in ("concentracion", "forma_farmaceutica", "presentacion")):
        desc.update({
            "resourceType": "MedicationRequest",
            "fhirPath": "MedicationRequest.medicationCodeableConcept.text",
        })
    elif any(k in vid for k in ("dosis", "frecuencia", "tipo_frecuencia", "duracion", "via_ojo", "nota_uso")):
        desc.update({
            "resourceType": "MedicationRequest",
            "fhirPath": "MedicationRequest.dosageInstruction.text",
        })
    elif vid == "cantidad" or (catalog_id == "08_formulacion_medica" and "cantidad" in vid):
        desc.update({
            "resourceType": "MedicationRequest",
            "fhirPath": "MedicationRequest.dispenseRequest.quantity.value",
            "unit": "{unit}",
            "ucumCode": "{unit}",
        })

    # 9. Alergias, Antecedentes, Conducta, Seguimiento e Incapacidad
    elif "alergi" in vid:
        desc.update({
            "resourceType": "AllergyIntolerance",
            "fhirPath": "AllergyIntolerance.code.text",
            "system": LOINC_SYSTEM,
            "code": "48765-2",
            "display": "Allergies and adverse reactions",
        })
    elif "antecedente" in vid:
        desc.update({
            "resourceType": "Condition",
            "fhirPath": "Condition.note.text",
            "masterSheetColumn": "Condition.history",
        })
    elif "hallazgo" in vid:
        desc.update({
            "resourceType": "Observation",
            "fhirPath": "Observation.valueString",
            "masterSheetColumn": "Condition.findings",
        })
    elif any(k in vid for k in ("conducta", "plan")):
        desc.update({
            "resourceType": "CarePlan",
            "fhirPath": "CarePlan.description",
            "system": LOINC_SYSTEM,
            "code": "18776-5",
            "display": "Plan of care note",
        })
    elif any(k in vid for k in ("seguimiento", "control", "meses_seguimiento", "semanas_control", "dias_control")):
        desc.update({
            "resourceType": "ServiceRequest",
            "fhirPath": "ServiceRequest.occurrenceTiming.code.text",
            "system": SNOMED_SYSTEM,
            "code": "390906007",
            "display": "Follow-up encounter",
        })
    elif "incapacidad" in vid:
        desc.update({
            "resourceType": "Communication",
            "fhirPath": "Communication.payload.contentString",
            "system": LOINC_SYSTEM,
            "code": "47420-5",
            "display": "Functional status / Medical leave days",
            "unit": "d",
            "ucumCode": "d",
        })
    else:
        # Si MedGemma 2 sugirió un recurso/ruta HL7 FHIR válido para una variable nueva, aprovecharlo
        clean_hint_res = hint_resource.strip()
        if clean_hint_res in ALLOWED_FHIR_RESOURCES:
            desc["resourceType"] = clean_hint_res
            default_leaf = "valueQuantity" if var_type == "number" else "valueString"
            desc["fhirPath"] = hint_path.strip() or f"{clean_hint_res}.{default_leaf}"
        elif var_type == "number":
            desc["resourceType"] = "Observation"
            desc["fhirPath"] = "Observation.valueQuantity"

    if eye:
        desc["bodySiteCode"] = eye["code"]
        desc["bodySiteDisplay"] = eye["display"]

    # Limpiar claves vacías
    return {k: v for k, v in desc.items() if v != "" and v is not None}


def _deterministic_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://jlnaviaa.github.io/autotext_component/{seed}"))


def _parse_number(raw: str) -> float | int | None:
    m = NUMERIC_EXTRACT_RE.search(str(raw or "").replace(",", "."))
    if not m:
        return None
    val_f = float(m.group(0))
    return int(val_f) if val_f.is_integer() and "." not in m.group(0) else val_f


def _build_body_site_cc(eye: dict[str, str]) -> dict[str, Any]:
    return {
        "coding": [
            {
                "system": SNOMED_SYSTEM,
                "code": eye["code"],
                "display": eye["display"],
            }
        ],
        "text": eye["text"],
    }


def build_fhir_r4_bundle(
    blocks: list[dict[str, Any]],
    *,
    bundle_id: str = "",
    timestamp: str = "",
) -> dict[str, Any]:
    """
    Construye un Bundle HL7 FHIR R4 (`type: "collection"`) universalmente interoperable
    a partir de uno o más bloques clínicos de AutoText v14 (o borradores de `infer_vars_medgemma2.py`).

    Cada bloque acepta:
      - `id` o `catalogId`: slug de la ficha
      - `catalog` o `catalogType`: uno de los 14 catálogos (`01..14`)
      - `title` o `label`: título clínico
      - `category`: `"A"` | `"B"` | `"C"` (por defecto `"A"` — anonimización estricta)
      - `body`: texto plantilla o texto clínico renderizado
      - `renderedText` (opcional): texto final con variables interpoladas
      - `variables`: lista de `TemplateVariable`
      - `values` (opcional): mapa `{var_id: valor}` (usa `defaultValue` si no se provee)
    """
    now_iso = timestamp or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    b_id = bundle_id or f"autotext-fhir-{uuid.uuid4().hex[:12]}"

    entries: list[dict[str, Any]] = []
    master_sheet_row: dict[str, str] = {}

    # 1. Determinar si hay datos efímeros de paciente (solo permitido fuera de Categoría A)
    patient_fields: dict[str, str] = {}
    has_non_cat_a = False
    for blk in blocks:
        cat = str(blk.get("category") or "A").upper()
        if cat in {"B", "C"}:
            has_non_cat_a = True
        vals = blk.get("values") or {}
        for v in blk.get("variables") or []:
            if not isinstance(v, dict) or not v.get("id"):
                continue
            vid = str(v["id"])
            cur_val = str(vals.get(vid, v.get("defaultValue") or "")).strip()
            if not cur_val:
                continue
            fdesc = v.get("fhir") or infer_variable_fhir_descriptor(
                vid,
                str(v.get("label") or ""),
                str(v.get("type") or "text"),
                str(blk.get("catalog") or blk.get("catalogType") or ""),
            )
            ms_col = fdesc.get("masterSheetColumn")
            if ms_col and (cat in {"B", "C"} or not ms_col.startswith("Patient.")):
                master_sheet_row[ms_col] = cur_val
            if cat in {"B", "C"} and fdesc.get("resourceType") == "Patient":
                patient_fields[fdesc.get("fhirPath", vid)] = cur_val

    patient_uuid = _deterministic_uuid(f"{b_id}:patient")
    patient_ref = f"urn:uuid:{patient_uuid}"
    patient_res: dict[str, Any] = {
        "resourceType": "Patient",
        "id": "patient-ephemeral" if (has_non_cat_a and patient_fields) else "patient-anonymous",
    }
    if has_non_cat_a and patient_fields:
        if "Patient.name.text" in patient_fields or "Patient.name.family" in patient_fields:
            name_entry: dict[str, Any] = {}
            if "Patient.name.text" in patient_fields:
                name_entry["text"] = patient_fields["Patient.name.text"]
            if "Patient.name.family" in patient_fields:
                name_entry["family"] = patient_fields["Patient.name.family"]
            patient_res["name"] = [name_entry]
        if "Patient.identifier.value" in patient_fields:
            ident: dict[str, Any] = {"value": patient_fields["Patient.identifier.value"]}
            if "Patient.identifier.type.text" in patient_fields:
                ident["type"] = {"text": patient_fields["Patient.identifier.type.text"]}
            patient_res["identifier"] = [ident]
        if "Patient.birthDate" in patient_fields:
            patient_res["birthDate"] = patient_fields["Patient.birthDate"]
        if "Patient.telecom.value" in patient_fields:
            patient_res["telecom"] = [{"system": "phone", "value": patient_fields["Patient.telecom.value"]}]
        if "Patient.address.city" in patient_fields:
            patient_res["address"] = [{"city": patient_fields["Patient.address.city"]}]
    else:
        patient_res["meta"] = {
            "security": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationValue",
                    "code": "ANONYED",
                    "display": "anonymized",
                }
            ]
        }

    entries.append({"fullUrl": patient_ref, "resource": patient_res})

    composition_sections: list[dict[str, Any]] = []

    # 2. Convertir cada bloque clínico y sus variables tipadas en recursos HL7 FHIR R4
    for idx, blk in enumerate(blocks, start=1):
        item_id = str(blk.get("id") or blk.get("catalogId") or f"block_{idx}")
        catalog_id = str(blk.get("catalog") or blk.get("catalogType") or "03_examen_fisico")
        title = str(blk.get("title") or blk.get("label") or item_id)
        raw_body = str(blk.get("body") or "")
        vars_list = [v for v in (blk.get("variables") or []) if isinstance(v, dict) and v.get("id")]
        values_map: dict[str, str] = {
            str(v["id"]): str((blk.get("values") or {}).get(v["id"], v.get("defaultValue") or ""))
            for v in vars_list
        }

        rendered_text = str(blk.get("renderedText") or "").strip()
        if not rendered_text:
            rendered_text = re.sub(
                r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}",
                lambda m: values_map.get(m.group(1), m.group(0)),
                raw_body,
            ).strip()

        cat_spec = CATALOG_FHIR_SPECS.get(catalog_id, CATALOG_FHIR_SPECS["03_examen_fisico"])
        primary_type = cat_spec["resourceType"]
        section_refs: list[dict[str, str]] = []

        # Detectar lateralidad global del bloque si tiene {{ojo}} / {{ojo_intervenido}} / {{lateralidad}}
        block_eye: dict[str, str] | None = None
        for lat_key in ("ojo", "ojo_intervenido", "ojo_operado", "lateralidad", "via_ojo"):
            if lat_key in values_map and values_map[lat_key]:
                block_eye = detect_eye_laterality(lat_key, "", values_map[lat_key])
                if block_eye:
                    break

        icd10_codes = extract_icd10_codes(f"{title}\n{rendered_text}")

        # 2a. Recurso primario del bloque clínico
        prim_uuid = _deterministic_uuid(f"{b_id}:block:{idx}:{item_id}")
        prim_url = f"urn:uuid:{prim_uuid}"

        if primary_type == "Condition":
            cond_codings = [
                {"system": ICD10_SYSTEM, "code": c, "display": title}
                for c in icd10_codes
            ]
            prim_res: dict[str, Any] = {
                "resourceType": "Condition",
                "id": f"cond-{idx}-{item_id}",
                "clinicalStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                            "code": "active",
                        }
                    ]
                },
                "verificationStatus": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                            "code": "confirmed",
                        }
                    ]
                },
                "code": {
                    "coding": cond_codings,
                    "text": title,
                } if cond_codings else {"text": title},
                "subject": {"reference": patient_ref},
                "recordedDate": now_iso,
                "note": [{"text": rendered_text}] if rendered_text else [],
            }
            if block_eye:
                prim_res["bodySite"] = [_build_body_site_cc(block_eye)]
            entries.append({"fullUrl": prim_url, "resource": prim_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "Procedure":
            proc_res: dict[str, Any] = {
                "resourceType": "Procedure",
                "id": f"proc-{idx}-{item_id}",
                "status": "completed",
                "code": {"text": title},
                "subject": {"reference": patient_ref},
                "performedDateTime": now_iso,
                "note": [{"text": rendered_text}] if rendered_text else [],
            }
            if block_eye:
                proc_res["bodySite"] = [_build_body_site_cc(block_eye)]
            master_sheet_row.setdefault("Procedure.code", title)
            entries.append({"fullUrl": prim_url, "resource": proc_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "MedicationRequest":
            med_name = (
                values_map.get("nombre_medicamento")
                or title
            )
            conc = values_map.get("concentracion", "").strip()
            forma = values_map.get("forma_farmaceutica", "").strip()
            med_display = " ".join(p for p in (med_name, conc, forma) if p).strip() or title

            med_res: dict[str, Any] = {
                "resourceType": "MedicationRequest",
                "id": f"medreq-{idx}-{item_id}",
                "status": "active",
                "intent": "order",
                "medicationCodeableConcept": {"text": med_display},
                "subject": {"reference": patient_ref},
                "authoredOn": now_iso,
                "dosageInstruction": [
                    {
                        "text": rendered_text or title,
                        "route": {
                            "coding": [
                                {
                                    "system": SNOMED_SYSTEM,
                                    "code": "54485002",
                                    "display": "Ophthalmic route",
                                }
                            ]
                        },
                    }
                ],
            }
            if block_eye:
                med_res["dosageInstruction"][0]["site"] = _build_body_site_cc(block_eye)
            qty_num = _parse_number(values_map.get("cantidad", ""))
            if qty_num is not None:
                med_res["dispenseRequest"] = {
                    "quantity": {
                        "value": qty_num,
                        "unit": values_map.get("presentacion") or "unit",
                    }
                }
            entries.append({"fullUrl": prim_url, "resource": med_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "Consent":
            consent_res: dict[str, Any] = {
                "resourceType": "Consent",
                "id": f"consent-{idx}-{item_id}",
                "status": "active",
                "scope": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/consentscope",
                            "code": "treatment",
                            "display": "Treatment",
                        }
                    ]
                },
                "category": [
                    {
                        "coding": [
                            {
                                "system": LOINC_SYSTEM,
                                "code": "59284-0",
                                "display": "Consent Document",
                            }
                        ]
                    }
                ],
                "patient": {"reference": patient_ref},
                "dateTime": now_iso,
            }
            entries.append({"fullUrl": prim_url, "resource": consent_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "CarePlan":
            cp_res: dict[str, Any] = {
                "resourceType": "CarePlan",
                "id": f"careplan-{idx}-{item_id}",
                "status": "active",
                "intent": "plan",
                "title": title,
                "description": rendered_text or title,
                "subject": {"reference": patient_ref},
                "created": now_iso,
            }
            entries.append({"fullUrl": prim_url, "resource": cp_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "ServiceRequest":
            sr_res: dict[str, Any] = {
                "resourceType": "ServiceRequest",
                "id": f"srvreq-{idx}-{item_id}",
                "status": "active",
                "intent": "order",
                "code": {"text": title},
                "subject": {"reference": patient_ref},
                "authoredOn": now_iso,
                "note": [{"text": rendered_text}] if rendered_text else [],
            }
            if block_eye:
                sr_res["bodySite"] = [_build_body_site_cc(block_eye)]
            entries.append({"fullUrl": prim_url, "resource": sr_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "Communication":
            comm_res: dict[str, Any] = {
                "resourceType": "Communication",
                "id": f"comm-{idx}-{item_id}",
                "status": "completed",
                "subject": {"reference": patient_ref},
                "sent": now_iso,
                "payload": [{"contentString": rendered_text or title}],
            }
            entries.append({"fullUrl": prim_url, "resource": comm_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "Organization":
            org_res: dict[str, Any] = {
                "resourceType": "Organization",
                "id": f"org-{idx}-{item_id}",
                "active": True,
                "name": title,
            }
            entries.append({"fullUrl": prim_url, "resource": org_res})
            section_refs.append({"reference": prim_url})

        elif primary_type == "Encounter":
            enc_res: dict[str, Any] = {
                "resourceType": "Encounter",
                "id": f"enc-{idx}-{item_id}",
                "status": "finished",
                "class": {
                    "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                    "code": "AMB",
                    "display": "ambulatory",
                },
                "subject": {"reference": patient_ref},
            }
            entries.append({"fullUrl": prim_url, "resource": enc_res})
            section_refs.append({"reference": prim_url})

        else:
            # Observation narrativa base del bloque (ej. examen físico sin variables o resumen)
            obs_base: dict[str, Any] = {
                "resourceType": "Observation",
                "id": f"obs-block-{idx}-{item_id}",
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "exam",
                                "display": "Exam",
                            }
                        ]
                    }
                ],
                "code": {
                    "coding": [
                        {
                            "system": LOINC_SYSTEM,
                            "code": "70948-5",
                            "display": "Ophthalmology physical exam",
                        }
                    ],
                    "text": title,
                },
                "subject": {"reference": patient_ref},
                "effectiveDateTime": now_iso,
                "valueString": rendered_text or title,
            }
            if block_eye:
                obs_base["bodySite"] = _build_body_site_cc(block_eye)
            entries.append({"fullUrl": prim_url, "resource": obs_base})
            section_refs.append({"reference": prim_url})

        # 2b. Recursos granulares por variable (`Observation`, `Device`, `AllergyIntolerance`)
        for v in vars_list:
            vid = str(v["id"])
            val_str = values_map.get(vid, "").strip()
            if not val_str:
                continue
            fdesc = v.get("fhir") or infer_variable_fhir_descriptor(
                vid,
                str(v.get("label") or ""),
                str(v.get("type") or "text"),
                catalog_id,
            )
            v_res_type = fdesc.get("resourceType")
            v_uuid = _deterministic_uuid(f"{b_id}:var:{idx}:{item_id}:{vid}")
            v_url = f"urn:uuid:{v_uuid}"

            if v_res_type == "Device":
                dev_res: dict[str, Any] = {
                    "resourceType": "Device",
                    "id": f"dev-{idx}-{vid}",
                    "status": "active",
                    "type": {
                        "coding": [
                            {
                                "system": fdesc.get("system", SNOMED_SYSTEM),
                                "code": fdesc.get("code", "313236002"),
                                "display": fdesc.get("display", "Intraocular lens implant"),
                            }
                        ],
                        "text": val_str,
                    },
                    "patient": {"reference": patient_ref},
                }
                if fdesc.get("masterSheetColumn"):
                    dev_res["extension"] = [{"url": MASTER_SHEET_EXT_URL, "valueString": fdesc["masterSheetColumn"]}]
                entries.append({"fullUrl": v_url, "resource": dev_res})
                section_refs.append({"reference": v_url})

            elif v_res_type == "AllergyIntolerance":
                alg_res: dict[str, Any] = {
                    "resourceType": "AllergyIntolerance",
                    "id": f"allergy-{idx}-{vid}",
                    "clinicalStatus": {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical",
                                "code": "active",
                            }
                        ]
                    },
                    "code": {"text": val_str},
                    "patient": {"reference": patient_ref},
                    "recordedDate": now_iso,
                }
                entries.append({"fullUrl": v_url, "resource": alg_res})
                section_refs.append({"reference": v_url})

            elif v_res_type == "Observation":
                coding_list = []
                if fdesc.get("code") and fdesc.get("system"):
                    coding_list.append({
                        "system": fdesc["system"],
                        "code": fdesc["code"],
                        "display": fdesc.get("display") or str(v.get("label") or vid),
                    })
                obs_var: dict[str, Any] = {
                    "resourceType": "Observation",
                    "id": f"obs-{idx}-{vid}",
                    "status": "final",
                    "category": [
                        {
                            "coding": [
                                {
                                    "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                    "code": "exam",
                                    "display": "Exam",
                                }
                            ]
                        }
                    ],
                    "code": {
                        "coding": coding_list,
                        "text": str(v.get("label") or vid),
                    } if coding_list else {"text": str(v.get("label") or vid)},
                    "subject": {"reference": patient_ref},
                    "effectiveDateTime": now_iso,
                }
                v_eye = detect_eye_laterality(vid, str(v.get("label") or ""), val_str) or block_eye
                if v_eye:
                    obs_var["bodySite"] = _build_body_site_cc(v_eye)

                num_val = _parse_number(val_str)
                if fdesc.get("fhirPath") == "Observation.valueQuantity" and num_val is not None:
                    qty: dict[str, Any] = {"value": num_val}
                    if fdesc.get("unit"):
                        qty["unit"] = fdesc["unit"]
                    if fdesc.get("ucumCode"):
                        qty["system"] = UCUM_SYSTEM
                        qty["code"] = fdesc["ucumCode"]
                    obs_var["valueQuantity"] = qty
                else:
                    obs_var["valueString"] = val_str

                if fdesc.get("masterSheetColumn"):
                    obs_var["extension"] = [{"url": MASTER_SHEET_EXT_URL, "valueString": fdesc["masterSheetColumn"]}]
                entries.append({"fullUrl": v_url, "resource": obs_var})
                section_refs.append({"reference": v_url})

        safe_div = html.escape(rendered_text or title).replace("\n", "<br/>")
        composition_sections.append({
            "title": title,
            "code": {
                "coding": [
                    {
                        "system": LOINC_SYSTEM,
                        "code": cat_spec["sectionLoinc"],
                        "display": cat_spec["sectionDisplay"],
                    }
                ]
            },
            "text": {
                "status": "generated",
                "div": f'<div xmlns="http://www.w3.org/1999/xhtml"><p>{safe_div}</p></div>',
            },
            "entry": section_refs,
        })

    # 3. Recurso Composition (Documento Clínico Oftalmológico estructurado en la cabecera del Bundle)
    comp_uuid = _deterministic_uuid(f"{b_id}:composition")
    composition_res: dict[str, Any] = {
        "resourceType": "Composition",
        "id": f"comp-{b_id}",
        "status": "final",
        "type": {
            "coding": [
                {
                    "system": LOINC_SYSTEM,
                    "code": "34817-7",
                    "display": "Otorhinolaryngology+Ophthalmology Note",
                }
            ],
            "text": "Historia Clínica Oftalmológica Estructurada — AutoText v14 (HL7 FHIR R4)",
        },
        "subject": {"reference": patient_ref},
        "date": now_iso,
        "author": [{"display": "AutoText v14 Clinical Ophthalmology Composer"}],
        "title": "Nota Clínica Oftalmológica Interoperable (HL7 FHIR R4)",
        "section": composition_sections,
    }
    if master_sheet_row:
        composition_res["extension"] = [
            {
                "url": f"{MASTER_SHEET_EXT_URL}/row-json",
                "valueString": _compact_json(master_sheet_row),
            }
        ]

    # Insertar Composition justo después de Patient
    entries.insert(1, {"fullUrl": f"urn:uuid:{comp_uuid}", "resource": composition_res})

    return {
        "resourceType": "Bundle",
        "id": b_id,
        "meta": {
            "versionId": "1",
            "lastUpdated": now_iso,
            "profile": ["http://hl7.org/fhir/StructureDefinition/Bundle"],
            "tag": [
                {
                    "system": "https://jlnaviaa.github.io/autotext_component/fhir",
                    "code": f"fhir-r4-{FHIR_VERSION}",
                    "display": "Universal HL7 FHIR R4 Interoperable Clinical Bundle",
                }
            ],
        },
        "type": "collection",
        "timestamp": now_iso,
        "entry": entries,
    }


def _compact_json(obj: Any) -> str:
    import json

    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
