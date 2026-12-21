import type {
  CatalogTypeId,
  FhirVariableDescriptor,
  InsertedBlock,
  TemplateVariable,
} from '../types/autotext';
import { escapeHtml, renderBlockText } from './templateEngine';

export const FHIR_R4_VERSION = '4.0.1';
const LOINC_SYSTEM = 'http://loinc.org';
const SNOMED_SYSTEM = 'http://snomed.info/sct';
const ICD10_SYSTEM = 'http://hl7.org/fhir/sid/icd-10';
const UCUM_SYSTEM = 'http://unitsofmeasure.org';
const MASTER_SHEET_EXT_URL =
  'https://jlnaviaa.github.io/autotext_component/StructureDefinition/master-sheet-column';

interface EyeSiteSpec {
  code: string;
  display: string;
  text: string;
}

const BODY_SITE_OD: EyeSiteSpec = {
  code: '244486005',
  display: 'Entire right eye',
  text: 'OD (ojo derecho)',
};

const BODY_SITE_OI: EyeSiteSpec = {
  code: '244487001',
  display: 'Entire left eye',
  text: 'OI (ojo izquierdo)',
};

const BODY_SITE_AO: EyeSiteSpec = {
  code: '51440002',
  display: 'Structure of right and left eye',
  text: 'AO (ambos ojos)',
};

const CATALOG_FHIR_SPECS: Record<
  CatalogTypeId,
  { resourceType: string; sectionLoinc: string; sectionDisplay: string }
> = {
  '01_identificacion': {
    resourceType: 'Encounter',
    sectionLoinc: '46240-8',
    sectionDisplay: 'Encounter and patient context',
  },
  '02_anamnesis_antecedentes': {
    resourceType: 'Condition',
    sectionLoinc: '10164-2',
    sectionDisplay: 'History of Present illness Narrative',
  },
  '03_examen_fisico': {
    resourceType: 'Observation',
    sectionLoinc: '70948-5',
    sectionDisplay: 'Ophthalmology physical exam',
  },
  '04_paraclinicos': {
    resourceType: 'ServiceRequest',
    sectionLoinc: '30954-2',
    sectionDisplay: 'Relevant diagnostic tests/laboratory data Narrative',
  },
  '05_analisis_diagnostico': {
    resourceType: 'Condition',
    sectionLoinc: '29548-5',
    sectionDisplay: 'Diagnosis Narrative',
  },
  '06_consentimiento_informado': {
    resourceType: 'Consent',
    sectionLoinc: '59284-0',
    sectionDisplay: 'Consent Document',
  },
  '07_descripcion_procedimiento': {
    resourceType: 'Procedure',
    sectionLoinc: '29554-3',
    sectionDisplay: 'Procedure Narrative',
  },
  '08_formulacion_medica': {
    resourceType: 'MedicationRequest',
    sectionLoinc: '57833-6',
    sectionDisplay: 'Prescription for medication',
  },
  '09_recomendaciones_patologia': {
    resourceType: 'CarePlan',
    sectionLoinc: '18776-5',
    sectionDisplay: 'Plan of care note',
  },
  '10_recomendaciones_previas': {
    resourceType: 'CarePlan',
    sectionLoinc: '69730-0',
    sectionDisplay: 'Pre-procedure instructions',
  },
  '11_recomendaciones_posteriores': {
    resourceType: 'CarePlan',
    sectionLoinc: '8653-8',
    sectionDisplay: 'Post-procedure instructions',
  },
  '12_signos_alarma': {
    resourceType: 'Communication',
    sectionLoinc: '69730-0',
    sectionDisplay: 'Warning signs and emergency instructions',
  },
  '13_interconsulta_remision_control': {
    resourceType: 'ServiceRequest',
    sectionLoinc: '57133-1',
    sectionDisplay: 'Referral and follow-up plan',
  },
  '14_interconsulta_convenios': {
    resourceType: 'Organization',
    sectionLoinc: '69730-0',
    sectionDisplay: 'Allied healthcare provider directory',
  },
};

export interface FhirBundleEntry {
  fullUrl: string;
  resource: Record<string, unknown>;
}

export interface FhirR4Bundle {
  resourceType: 'Bundle';
  id: string;
  meta: Record<string, unknown>;
  type: 'collection';
  timestamp: string;
  entry: FhirBundleEntry[];
}

export function detectEyeLaterality(
  varId: string,
  label = '',
  value = ''
): EyeSiteSpec | null {
  const vid = varId.trim().toLowerCase();
  const lbl = label.trim().toLowerCase();
  const val = value.trim().toLowerCase();

  if (['ojo', 'ojo_intervenido', 'ojo_operado', 'lateralidad', 'via_ojo'].includes(vid)) {
    if (val.includes('ambos') || val === 'ao') return BODY_SITE_AO;
    if (val.includes('izquierdo') || val === 'oi') return BODY_SITE_OI;
    if (val.includes('derecho') || val === 'od') return BODY_SITE_OD;
  }

  const hasAo = /(^|_)(ao)($|_)/.test(vid) || lbl.includes('ambos ojos') || /\bao\b/.test(lbl);
  const hasOd = /(^|_)(od)($|_)/.test(vid) || lbl.includes('ojo derecho') || /\bod\b/.test(lbl);
  const hasOi = /(^|_)(oi)($|_)/.test(vid) || lbl.includes('ojo izquierdo') || /\boi\b/.test(lbl);

  if (hasAo || (hasOd && hasOi)) return BODY_SITE_AO;
  if (hasOd) return BODY_SITE_OD;
  if (hasOi) return BODY_SITE_OI;
  return null;
}

export function extractIcd10Codes(text: string): string[] {
  const regex = /\b([HEZ]\d{2}(?:\.?\d{1,2})?)\b/g;
  const seen = new Set<string>();
  const out: string[] = [];
  let match: RegExpExecArray | null;
  while ((match = regex.exec(text)) !== null) {
    const clean = match[1].toUpperCase().replace('.', '');
    if (clean.length < 3) continue;
    const formatted = clean.length >= 4 ? `${clean.slice(0, 3)}.${clean.slice(3)}` : clean;
    if (!seen.has(formatted)) {
      seen.add(formatted);
      out.push(formatted);
    }
  }
  return out;
}

export function inferClientFhirDescriptor(
  variable: TemplateVariable,
  catalogType: CatalogTypeId
): FhirVariableDescriptor {
  if (variable.fhir) return variable.fhir;
  const vid = variable.id.trim().toLowerCase();
  const eye = detectEyeLaterality(vid, variable.label);
  const isOd = eye?.code === BODY_SITE_OD.code;
  const isOi = eye?.code === BODY_SITE_OI.code;
  const defaultRes = CATALOG_FHIR_SPECS[catalogType]?.resourceType || 'Observation';

  if (vid.includes('pio')) {
    return {
      resourceType: 'Observation',
      fhirPath: 'Observation.valueQuantity',
      system: LOINC_SYSTEM,
      code: isOd ? '79893-4' : isOi ? '79892-6' : '56844-4',
      display: isOd
        ? 'Intraocular pressure of Right eye'
        : isOi
          ? 'Intraocular pressure of Left eye'
          : 'Intraocular pressure of Eye',
      unit: 'mmHg',
      ucumCode: 'mm[Hg]',
      bodySiteCode: eye?.code,
      bodySiteDisplay: eye?.display,
    };
  }
  if ((vid.includes('lente') || vid.includes('lio')) && !vid.includes('poder')) {
    return {
      resourceType: 'Device',
      fhirPath: 'Device.type.text',
      system: SNOMED_SYSTEM,
      code: '313236002',
      display: 'Intraocular lens implant',
      masterSheetColumn: 'Device.implant.type',
    };
  }
  if (vid.includes('poder_lio') || (vid.includes('poder') && vid.includes('lio'))) {
    return {
      resourceType: 'Observation',
      fhirPath: 'Observation.valueQuantity',
      system: LOINC_SYSTEM,
      code: '79901-5',
      display: 'Intraocular lens power predicted',
      unit: 'D',
      ucumCode: 'diop',
      masterSheetColumn: 'Observation.lensPower',
    };
  }
  if (['ojo', 'ojo_intervenido', 'ojo_operado', 'lateralidad'].includes(vid)) {
    return {
      resourceType: defaultRes,
      fhirPath: `${defaultRes}.bodySite`,
      system: SNOMED_SYSTEM,
      code: '272741003',
      display: 'Laterality',
      masterSheetColumn: 'Procedure.bodySite',
    };
  }
  return {
    resourceType: variable.type === 'number' ? 'Observation' : defaultRes,
    fhirPath:
      variable.type === 'number' ? 'Observation.valueQuantity' : `${defaultRes}.valueString`,
    bodySiteCode: eye?.code,
    bodySiteDisplay: eye?.display,
  };
}

function parseFirstNumber(raw: string): number | null {
  const m = /[-+]?\d+(?:[.,]\d+)?/.exec((raw || '').replace(',', '.'));
  if (!m) return null;
  const n = Number(m[0]);
  return Number.isFinite(n) ? n : null;
}

function buildBodySiteConcept(eye: EyeSiteSpec): Record<string, unknown> {
  return {
    coding: [{ system: SNOMED_SYSTEM, code: eye.code, display: eye.display }],
    text: eye.text,
  };
}

export function buildFhirBundleFromBlocks(
  blocks: InsertedBlock[],
  options?: { bundleId?: string; timestamp?: string }
): FhirR4Bundle {
  const nowIso = options?.timestamp || new Date().toISOString();
  const bundleId = options?.bundleId || `autotext-v14-${Date.now()}`;
  const patientRef = `urn:uuid:${bundleId}-patient`;

  const entries: FhirBundleEntry[] = [];
  const masterSheetRow: Record<string, string> = {};
  const patientFields: Record<string, string> = {};
  let hasNonCatA = false;

  for (const blk of blocks) {
    const cat = (blk.category || 'A').toUpperCase();
    if (cat === 'B' || cat === 'C') hasNonCatA = true;
    for (const v of blk.variables) {
      const val = (blk.values[v.id] ?? v.defaultValue ?? '').trim();
      if (!val) continue;
      const fdesc = inferClientFhirDescriptor(v, blk.catalogType);
      if (fdesc.masterSheetColumn && (cat !== 'A' || !fdesc.masterSheetColumn.startsWith('Patient.'))) {
        masterSheetRow[fdesc.masterSheetColumn] = val;
      }
      if ((cat === 'B' || cat === 'C') && fdesc.resourceType === 'Patient') {
        patientFields[fdesc.fhirPath] = val;
      }
    }
  }

  const isEphemeralIdentified = hasNonCatA && Object.keys(patientFields).length > 0;
  const patientResource: Record<string, unknown> = {
    resourceType: 'Patient',
    id: isEphemeralIdentified ? 'patient-ephemeral' : 'patient-anonymous',
  };

  if (isEphemeralIdentified) {
    if (patientFields['Patient.name.text'] || patientFields['Patient.name.family']) {
      patientResource.name = [
        {
          ...(patientFields['Patient.name.text'] ? { text: patientFields['Patient.name.text'] } : {}),
          ...(patientFields['Patient.name.family'] ? { family: patientFields['Patient.name.family'] } : {}),
        },
      ];
    }
    if (patientFields['Patient.identifier.value']) {
      patientResource.identifier = [{ value: patientFields['Patient.identifier.value'] }];
    }
    if (patientFields['Patient.birthDate']) {
      patientResource.birthDate = patientFields['Patient.birthDate'];
    }
  } else {
    patientResource.meta = {
      security: [
        {
          system: 'http://terminology.hl7.org/CodeSystem/v3-ObservationValue',
          code: 'ANONYED',
          display: 'anonymized',
        },
      ],
    };
  }

  entries.push({ fullUrl: patientRef, resource: patientResource });

  const compositionSections: Record<string, unknown>[] = [];

  blocks.forEach((blk, index) => {
    const idx = index + 1;
    const catSpec = CATALOG_FHIR_SPECS[blk.catalogType] || CATALOG_FHIR_SPECS['03_examen_fisico'];
    const primaryType = blk.fhirResourceType || catSpec.resourceType;
    const renderedText = renderBlockText(blk);
    const sectionRefs: Array<{ reference: string }> = [];

    let blockEye: EyeSiteSpec | null = null;
    for (const latKey of ['ojo', 'ojo_intervenido', 'ojo_operado', 'lateralidad', 'via_ojo']) {
      if (blk.values[latKey]) {
        blockEye = detectEyeLaterality(latKey, '', blk.values[latKey]);
        if (blockEye) break;
      }
    }

    const icdCodes =
      blk.icd10Codes && blk.icd10Codes.length > 0
        ? blk.icd10Codes
        : extractIcd10Codes(`${blk.label}\n${renderedText}`);

    const primUrl = `urn:uuid:${bundleId}-block-${idx}`;
    let primRes: Record<string, unknown>;

    if (primaryType === 'Condition') {
      primRes = {
        resourceType: 'Condition',
        id: `cond-${idx}-${blk.catalogId}`,
        clinicalStatus: {
          coding: [{ system: 'http://terminology.hl7.org/CodeSystem/condition-clinical', code: 'active' }],
        },
        verificationStatus: {
          coding: [{ system: 'http://terminology.hl7.org/CodeSystem/condition-ver-status', code: 'confirmed' }],
        },
        code:
          icdCodes.length > 0
            ? {
                coding: icdCodes.map((code) => ({ system: ICD10_SYSTEM, code, display: blk.label })),
                text: blk.label,
              }
            : { text: blk.label },
        subject: { reference: patientRef },
        recordedDate: nowIso,
        note: renderedText ? [{ text: renderedText }] : [],
        ...(blockEye ? { bodySite: [buildBodySiteConcept(blockEye)] } : {}),
      };
    } else if (primaryType === 'Procedure') {
      masterSheetRow['Procedure.code'] = masterSheetRow['Procedure.code'] || blk.label;
      primRes = {
        resourceType: 'Procedure',
        id: `proc-${idx}-${blk.catalogId}`,
        status: 'completed',
        code: { text: blk.label },
        subject: { reference: patientRef },
        performedDateTime: nowIso,
        note: renderedText ? [{ text: renderedText }] : [],
        ...(blockEye ? { bodySite: [buildBodySiteConcept(blockEye)] } : {}),
      };
    } else if (primaryType === 'MedicationRequest') {
      const medDisplay =
        [blk.values.nombre_medicamento, blk.values.concentracion, blk.values.forma_farmaceutica]
          .filter(Boolean)
          .join(' ')
          .trim() || blk.label;
      const qty = parseFirstNumber(blk.values.cantidad || '');
      primRes = {
        resourceType: 'MedicationRequest',
        id: `medreq-${idx}-${blk.catalogId}`,
        status: 'active',
        intent: 'order',
        medicationCodeableConcept: { text: medDisplay },
        subject: { reference: patientRef },
        authoredOn: nowIso,
        dosageInstruction: [
          {
            text: renderedText || blk.label,
            route: {
              coding: [{ system: SNOMED_SYSTEM, code: '54485002', display: 'Ophthalmic route' }],
            },
            ...(blockEye ? { site: buildBodySiteConcept(blockEye) } : {}),
          },
        ],
        ...(qty !== null
          ? {
              dispenseRequest: {
                quantity: { value: qty, unit: blk.values.presentacion || 'unit' },
              },
            }
          : {}),
      };
    } else if (primaryType === 'Consent') {
      primRes = {
        resourceType: 'Consent',
        id: `consent-${idx}-${blk.catalogId}`,
        status: 'active',
        scope: {
          coding: [{ system: 'http://terminology.hl7.org/CodeSystem/consentscope', code: 'treatment' }],
        },
        category: [{ coding: [{ system: LOINC_SYSTEM, code: '59284-0', display: 'Consent Document' }] }],
        patient: { reference: patientRef },
        dateTime: nowIso,
      };
    } else if (primaryType === 'CarePlan') {
      primRes = {
        resourceType: 'CarePlan',
        id: `careplan-${idx}-${blk.catalogId}`,
        status: 'active',
        intent: 'plan',
        title: blk.label,
        description: renderedText || blk.label,
        subject: { reference: patientRef },
        created: nowIso,
      };
    } else if (primaryType === 'ServiceRequest') {
      primRes = {
        resourceType: 'ServiceRequest',
        id: `srvreq-${idx}-${blk.catalogId}`,
        status: 'active',
        intent: 'order',
        code: { text: blk.label },
        subject: { reference: patientRef },
        authoredOn: nowIso,
        note: renderedText ? [{ text: renderedText }] : [],
        ...(blockEye ? { bodySite: [buildBodySiteConcept(blockEye)] } : {}),
      };
    } else if (primaryType === 'Communication') {
      primRes = {
        resourceType: 'Communication',
        id: `comm-${idx}-${blk.catalogId}`,
        status: 'completed',
        subject: { reference: patientRef },
        sent: nowIso,
        payload: [{ contentString: renderedText || blk.label }],
      };
    } else if (primaryType === 'Organization') {
      primRes = {
        resourceType: 'Organization',
        id: `org-${idx}-${blk.catalogId}`,
        active: true,
        name: blk.label,
      };
    } else if (primaryType === 'Encounter') {
      primRes = {
        resourceType: 'Encounter',
        id: `enc-${idx}-${blk.catalogId}`,
        status: 'finished',
        class: {
          system: 'http://terminology.hl7.org/CodeSystem/v3-ActCode',
          code: 'AMB',
          display: 'ambulatory',
        },
        subject: { reference: patientRef },
      };
    } else {
      primRes = {
        resourceType: 'Observation',
        id: `obs-block-${idx}-${blk.catalogId}`,
        status: 'final',
        category: [
          {
            coding: [
              {
                system: 'http://terminology.hl7.org/CodeSystem/observation-category',
                code: 'exam',
                display: 'Exam',
              },
            ],
          },
        ],
        code: {
          coding: [{ system: LOINC_SYSTEM, code: '70948-5', display: 'Ophthalmology physical exam' }],
          text: blk.label,
        },
        subject: { reference: patientRef },
        effectiveDateTime: nowIso,
        valueString: renderedText || blk.label,
        ...(blockEye ? { bodySite: buildBodySiteConcept(blockEye) } : {}),
      };
    }

    entries.push({ fullUrl: primUrl, resource: primRes });
    sectionRefs.push({ reference: primUrl });

    for (const v of blk.variables) {
      const valStr = (blk.values[v.id] ?? v.defaultValue ?? '').trim();
      if (!valStr) continue;
      const fdesc = inferClientFhirDescriptor(v, blk.catalogType);
      const varUrl = `urn:uuid:${bundleId}-var-${idx}-${v.id}`;

      if (fdesc.resourceType === 'Device') {
        entries.push({
          fullUrl: varUrl,
          resource: {
            resourceType: 'Device',
            id: `dev-${idx}-${v.id}`,
            status: 'active',
            type: {
              coding: [
                {
                  system: fdesc.system || SNOMED_SYSTEM,
                  code: fdesc.code || '313236002',
                  display: fdesc.display || 'Intraocular lens implant',
                },
              ],
              text: valStr,
            },
            patient: { reference: patientRef },
            ...(fdesc.masterSheetColumn
              ? { extension: [{ url: MASTER_SHEET_EXT_URL, valueString: fdesc.masterSheetColumn }] }
              : {}),
          },
        });
        sectionRefs.push({ reference: varUrl });
      } else if (fdesc.resourceType === 'Observation') {
        const vEye = detectEyeLaterality(v.id, v.label, valStr) || blockEye;
        const numVal = parseFirstNumber(valStr);
        const isQty = fdesc.fhirPath === 'Observation.valueQuantity' && numVal !== null;
        entries.push({
          fullUrl: varUrl,
          resource: {
            resourceType: 'Observation',
            id: `obs-${idx}-${v.id}`,
            status: 'final',
            category: [
              {
                coding: [
                  {
                    system: 'http://terminology.hl7.org/CodeSystem/observation-category',
                    code: 'exam',
                    display: 'Exam',
                  },
                ],
              },
            ],
            code: fdesc.code
              ? {
                  coding: [
                    {
                      system: fdesc.system || LOINC_SYSTEM,
                      code: fdesc.code,
                      display: fdesc.display || v.label,
                    },
                  ],
                  text: v.label,
                }
              : { text: v.label },
            subject: { reference: patientRef },
            effectiveDateTime: nowIso,
            ...(vEye ? { bodySite: buildBodySiteConcept(vEye) } : {}),
            ...(isQty
              ? {
                  valueQuantity: {
                    value: numVal,
                    ...(fdesc.unit ? { unit: fdesc.unit } : {}),
                    ...(fdesc.ucumCode ? { system: UCUM_SYSTEM, code: fdesc.ucumCode } : {}),
                  },
                }
              : { valueString: valStr }),
            ...(fdesc.masterSheetColumn
              ? { extension: [{ url: MASTER_SHEET_EXT_URL, valueString: fdesc.masterSheetColumn }] }
              : {}),
          },
        });
        sectionRefs.push({ reference: varUrl });
      }
    }

    const safeXhtml = escapeHtml(renderedText || blk.label).replace(/\n/g, '<br/>');
    compositionSections.push({
      title: blk.label,
      code: {
        coding: [
          {
            system: LOINC_SYSTEM,
            code: blk.fhirSectionLoinc || catSpec.sectionLoinc,
            display: catSpec.sectionDisplay,
          },
        ],
      },
      text: {
        status: 'generated',
        div: `<div xmlns="http://www.w3.org/1999/xhtml"><p>${safeXhtml}</p></div>`,
      },
      entry: sectionRefs,
    });
  });

  const compositionResource: Record<string, unknown> = {
    resourceType: 'Composition',
    id: `comp-${bundleId}`,
    status: 'final',
    type: {
      coding: [
        {
          system: LOINC_SYSTEM,
          code: '34817-7',
          display: 'Otorhinolaryngology+Ophthalmology Note',
        },
      ],
      text: 'Historia Clínica Oftalmológica Estructurada — AutoText v14 (HL7 FHIR R4)',
    },
    subject: { reference: patientRef },
    date: nowIso,
    author: [{ display: 'AutoText v14 Clinical Ophthalmology Composer' }],
    title: 'Nota Clínica Oftalmológica Interoperable (HL7 FHIR R4)',
    section: compositionSections,
    ...(Object.keys(masterSheetRow).length > 0
      ? {
          extension: [
            {
              url: `${MASTER_SHEET_EXT_URL}/row-json`,
              valueString: JSON.stringify(masterSheetRow),
            },
          ],
        }
      : {}),
  };

  entries.splice(1, 0, {
    fullUrl: `urn:uuid:${bundleId}-composition`,
    resource: compositionResource,
  });

  return {
    resourceType: 'Bundle',
    id: bundleId,
    meta: {
      versionId: '1',
      lastUpdated: nowIso,
      profile: ['http://hl7.org/fhir/StructureDefinition/Bundle'],
      tag: [
        {
          system: 'https://jlnaviaa.github.io/autotext_component/fhir',
          code: `fhir-r4-${FHIR_R4_VERSION}`,
          display: 'Universal HL7 FHIR R4 Interoperable Clinical Bundle',
        },
      ],
    },
    type: 'collection',
    timestamp: nowIso,
    entry: entries,
  };
}
