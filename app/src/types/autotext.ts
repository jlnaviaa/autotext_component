export type CatalogTypeId =
  | '01_identificacion'
  | '02_anamnesis_antecedentes'
  | '03_examen_fisico'
  | '04_paraclinicos'
  | '05_analisis_diagnostico'
  | '06_consentimiento_informado'
  | '07_descripcion_procedimiento'
  | '08_formulacion_medica'
  | '09_recomendaciones_patologia'
  | '10_recomendaciones_previas'
  | '11_recomendaciones_posteriores'
  | '12_signos_alarma'
  | '13_interconsulta_remision_control'
  | '14_interconsulta_convenios';

export type DataCategory = 'A' | 'B' | 'C';

export type SiteSectionId =
  | 'consulta_plantillas'
  | 'consulta_patologia'
  | 'consulta_postoperatorio'
  | 'consulta_prequirurgico'
  | 'consulta_medicamentos'
  | 'consulta_convenios'
  | 'procedimientos'
  | 'consentimiento'
  | 'recomendaciones';

export interface FhirVariableDescriptor {
  resourceType: string;
  fhirPath: string;
  system?: string;
  code?: string;
  display?: string;
  unit?: string;
  ucumCode?: string;
  bodySiteCode?: string;
  bodySiteDisplay?: string;
  masterSheetColumn?: string;
}

export interface TemplateVariable {
  id: string;
  label: string;
  type?: 'text' | 'textarea' | 'select' | 'combobox' | 'number' | 'date' | 'time' | 'hour';
  defaultValue?: string;
  options?: string[];
  placeholder?: string;
  ephemeral?: boolean;
  fhir?: FhirVariableDescriptor;
}

export interface CatalogItem {
  id: string;
  catalogType: CatalogTypeId;
  category?: DataCategory;
  group?: string;
  label: string;
  body: string;
  variables: TemplateVariable[];
  renderer?: 'template' | 'prescription';
  siteSection?: SiteSectionId;
  source?: string;
  fhirResourceType?: string;
  fhirSectionLoinc?: string;
  icd10Codes?: string[];
}

export interface CatalogsV14Payload {
  schemaVersion: string;
  fhirVersion?: string;
  catalogCount: number;
  itemCount: number;
  catalogs: Partial<Record<CatalogTypeId, CatalogItem[]>>;
}

export interface InsertedBlock {
  uid: string;
  catalogId: string;
  catalogType: CatalogTypeId;
  category?: DataCategory;
  label: string;
  body: string;
  variables: TemplateVariable[];
  values: Record<string, string>;
  renderer?: 'template' | 'prescription';
  collapsed?: boolean;
  fhirResourceType?: string;
  fhirSectionLoinc?: string;
  icd10Codes?: string[];
}

export interface WorkSite {
  id: string;
  short_label: string;
  full_text: string;
}

export interface WorkSitesPayload {
  sitios: WorkSite[];
}

export interface PersonalDataPolicy {
  _description?: string;
  personal_label_regex: string;
  deny_stems: string[];
  allow_stems: string[];
  allow_content_regex: string;
}
