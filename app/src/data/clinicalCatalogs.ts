import type { CatalogItem, CatalogTypeId, SiteSectionId, WorkSite } from '../types/autotext';

export interface CatalogTypeMeta {
  id: CatalogTypeId;
  label: string;
  shortBadge: string;
  description: string;
}

export type QuickFilterId = 'all' | 'examen' | 'diagnostico' | 'cirugia' | 'formula' | 'cuidados';

export interface QuickFilterMeta {
  id: QuickFilterId;
  label: string;
  description: string;
  catalogs?: CatalogTypeId[];
}

export interface SiteSectionMeta {
  id: SiteSectionId;
  label: string;
  description: string;
}

export const SITE_SECTION_FILTERS: SiteSectionMeta[] = [
  {
    id: 'consulta_plantillas',
    label: 'Plantillas',
    description: 'Sección Google Sites: Consulta / Plantillas (Adulto, Pediátrico, Lactante, Neonato)',
  },
  {
    id: 'consulta_patologia',
    label: 'Patología',
    description: 'Sección Google Sites: Consulta / Patología',
  },
  {
    id: 'consulta_postoperatorio',
    label: 'Postop.',
    description: 'Sección Google Sites: Consulta / Postoperatorio',
  },
  {
    id: 'consulta_prequirurgico',
    label: 'Prequir.',
    description: 'Sección Google Sites: Consulta / Prequirúrgico',
  },
  {
    id: 'consulta_medicamentos',
    label: 'Medicamentos',
    description: 'Sección Google Sites: Consulta / Medicamentos',
  },
  {
    id: 'consulta_convenios',
    label: 'Convenios',
    description: 'Sección Google Sites: Consulta / Convenios',
  },
  {
    id: 'procedimientos',
    label: 'Procedimientos',
    description: 'Sección Google Sites: Procedimientos quirúrgicos y láser',
  },
  {
    id: 'consentimiento',
    label: 'Consentimiento',
    description: 'Sección Google Sites: Consentimientos informados',
  },
  {
    id: 'recomendaciones',
    label: 'Recomendaciones',
    description: 'Sección Google Sites: Recomendaciones pre y posoperatorias',
  },
];

export const SITE_SECTION_LABEL_BY_ID: Record<SiteSectionId, string> = Object.fromEntries(
  SITE_SECTION_FILTERS.map((s) => [s.id, s.label])
) as Record<SiteSectionId, string>;

export const CATALOG_TYPES: CatalogTypeMeta[] = [
  {
    id: '01_identificacion',
    label: '01. Identificación y contexto',
    shortBadge: 'ID',
    description: 'Datos efímeros del paciente, fecha, aseguradora y sede de atención',
  },
  {
    id: '02_anamnesis_antecedentes',
    label: '02. Anamnesis y antecedentes',
    shortBadge: 'Anamnesis',
    description: 'Motivo de consulta, enfermedad actual y antecedentes sistémicos/oculares',
  },
  {
    id: '03_examen_fisico',
    label: '03. Examen físico oftalmológico',
    shortBadge: 'Examen',
    description: 'Perfiles por edad (Neonato, Lactante, Pediátrico, Adulto) y módulos OD/OI',
  },
  {
    id: '04_paraclinicos',
    label: '04. Paraclínicos',
    shortBadge: 'Paraclínico',
    description: 'Órdenes y lectura de biometría LIO, OCT, campo visual, córnea y preanestésicos',
  },
  {
    id: '05_analisis_diagnostico',
    label: '05. Análisis y diagnóstico (CIE-10)',
    shortBadge: 'Análisis',
    description: 'Consulta, láser y cirugía de catarata con LIO combobox editable',
  },
  {
    id: '06_consentimiento_informado',
    label: '06. Consentimiento informado',
    shortBadge: 'Consentimiento',
    description: 'Riesgos médico-legales específicos por procedimiento (Categoría A)',
  },
  {
    id: '07_descripcion_procedimiento',
    label: '07. Descripción de procedimiento',
    shortBadge: 'Quirúrgico',
    description: 'Notas quirúrgicas (faco + LIO editable, pterigión, párpados) y láser YAG',
  },
  {
    id: '08_formulacion_medica',
    label: '08. Formulación médica',
    shortBadge: 'Fórmula',
    description: 'Catálogo exclusivo de fármacos, constructor de receta y esquemas posoperatorios',
  },
  {
    id: '09_recomendaciones_patologia',
    label: '09. Recomendaciones por patología',
    shortBadge: 'Autocuidado',
    description: 'Medidas no farmacológicas de autocuidado (blefaritis, ojo seco, DMRE, glaucoma)',
  },
  {
    id: '10_recomendaciones_previas',
    label: '10. Recomendaciones previas',
    shortBadge: 'Pre-proc.',
    description: 'Preparación prequirúrgica y pre-láser sin fármacos posoperatorios',
  },
  {
    id: '11_recomendaciones_posteriores',
    label: '11. Recomendaciones posteriores',
    shortBadge: 'Cuidados posop.',
    description: 'Cuidados físicos e higiénicos poscirugía y posláser sin medicamentos',
  },
  {
    id: '12_signos_alarma',
    label: '12. Signos de alarma',
    shortBadge: 'Alarma',
    description: 'Pautas de alerta temprana y ruta de urgencias (EPS y particular)',
  },
  {
    id: '13_interconsulta_remision_control',
    label: '13. Remisión, control e incapacidad',
    shortBadge: 'Control / Rem.',
    description: 'Interconsulta a subespecialidades, cita de control posoperatorio e incapacidad',
  },
  {
    id: '14_interconsulta_convenios',
    label: '14. Directorio de convenios',
    shortBadge: 'Convenio',
    description: 'Ópticas aliadas, centros diagnósticos, horarios y líneas de agendamiento',
  },
];

export const CATALOG_BADGE_BY_ID: Record<CatalogTypeId, string> = Object.fromEntries(
  CATALOG_TYPES.map((c) => [c.id, c.shortBadge])
) as Record<CatalogTypeId, string>;

export const QUICK_FILTERS: QuickFilterMeta[] = [
  {
    id: 'all',
    label: 'Todos',
    description: 'Búsqueda global instantánea en todas las plantillas clínicas',
  },
  {
    id: 'examen',
    label: 'Examen',
    description: 'Identificación, anamnesis y examen físico por edades o módulos OD/OI',
    catalogs: ['01_identificacion', '02_anamnesis_antecedentes', '03_examen_fisico'],
  },
  {
    id: 'diagnostico',
    label: 'Diagnóstico',
    description: 'Impresión diagnóstica CIE-10 (con LIO editable) y paraclínicos',
    catalogs: ['04_paraclinicos', '05_analisis_diagnostico'],
  },
  {
    id: 'cirugia',
    label: 'Cirugía',
    description: 'Descripciones quirúrgicas, notas láser YAG y consentimientos informados',
    catalogs: ['06_consentimiento_informado', '07_descripcion_procedimiento'],
  },
  {
    id: 'formula',
    label: 'Fórmula',
    description: 'Constructor interactivo de receta y esquemas posoperatorios',
    catalogs: ['08_formulacion_medica'],
  },
  {
    id: 'cuidados',
    label: 'Cuidados / Control',
    description: 'Recomendaciones pre/posoperatorias, signos de alarma, control, remisión y convenios',
    catalogs: [
      '09_recomendaciones_patologia',
      '10_recomendaciones_previas',
      '11_recomendaciones_posteriores',
      '12_signos_alarma',
      '13_interconsulta_remision_control',
      '14_interconsulta_convenios',
    ],
  },
];

export const DEFAULT_LIO_OPTIONS: string[] = [
  'monofocal asférica plegable de una pieza',
  'monofocal tórica plegable',
  'de rango extendido (EDOF)',
  'de rango extendido (EDOF) tórica',
  'trifocal difractiva',
  'trifocal tórica',
  'acrílica de tres piezas en surco ciliar',
  'rígida de PMMA de tres piezas',
];

export function createEmptyCatalogsMap(): Record<CatalogTypeId, CatalogItem[]> {
  return {
    '01_identificacion': [],
    '02_anamnesis_antecedentes': [],
    '03_examen_fisico': [],
    '04_paraclinicos': [],
    '05_analisis_diagnostico': [],
    '06_consentimiento_informado': [],
    '07_descripcion_procedimiento': [],
    '08_formulacion_medica': [],
    '09_recomendaciones_patologia': [],
    '10_recomendaciones_previas': [],
    '11_recomendaciones_posteriores': [],
    '12_signos_alarma': [],
    '13_interconsulta_remision_control': [],
    '14_interconsulta_convenios': [],
  };
}

export function hydrateDynamicCatalogVariables(
  items: CatalogItem[],
  sites: WorkSite[]
): CatalogItem[] {
  const siteOptions =
    sites.length > 0
      ? sites.map((s) => s.full_text)
      : [
          'Centro Profesional Edificio Vida, torre 1, consultorio 1122, Santiago de Cali.',
          'Clínica Nuestra Señora del Palmar, consultorio 104, Palmira.',
        ];
  const today = new Date().toISOString().slice(0, 10);

  return items.map((item) => ({
    ...item,
    variables: (item.variables || []).map((v) => {
      if (v.type === 'date' && (!v.defaultValue || v.defaultValue === 'hoy')) {
        return { ...v, defaultValue: today };
      }
      if (v.id === 'sede_consulta' || v.id === 'sede_control' || v.id === 'sitio_atencion') {
        return {
          ...v,
          type: 'select',
          defaultValue: siteOptions[0],
          options: siteOptions,
        };
      }
      return v;
    }),
  }));
}
