import { describe, expect, it } from 'vitest';
import {
  classifyVariableColumn,
  formatPrescriptionText,
  groupVariablesIntoClinicalRows,
  interpolateText,
  isPersonalVariable,
  normalizeSearchText,
  renderBlockText,
} from './templateEngine';
import {
  CATALOG_TYPES,
  DEFAULT_LIO_OPTIONS,
  QUICK_FILTERS,
  SITE_SECTION_FILTERS,
  createEmptyCatalogsMap,
} from '../data/clinicalCatalogs';
import { applyCatalogOverrides } from './catalogOverrides';
import { buildFhirBundleFromBlocks, extractIcd10Codes } from './fhirExporter';
import type { CatalogItem, InsertedBlock, PersonalDataPolicy, TemplateVariable } from '../types/autotext';

const SAMPLE_POLICY: PersonalDataPolicy = {
  personal_label_regex:
    'paciente|nombres?|apellidos?|documento|c[eé]dula|identificaci|tel[eé]fono|celular|direcci[oó]n|correo|e-?mail|nacimiento|historia cl|\\bhc\\b|fecha_actual|fecha_consulta',
  deny_stems: ['ADULTO'],
  allow_stems: ['ENTREGA_PACIENTE'],
  allow_content_regex: 'receta|f[oó]rmula',
};

describe('templateEngine v14 (Omnibox, Grilla 2 Columnas OD-OI e Impresión Carta)', () => {
  it('maps 100% of internal catalogs into the 5 quick stage filters without orphans', () => {
    expect(CATALOG_TYPES).toHaveLength(14);
    const map = createEmptyCatalogsMap();
    expect(Object.keys(map)).toHaveLength(14);

    const covered = new Set<string>();
    for (const qf of QUICK_FILTERS) {
      for (const cid of qf.catalogs || []) {
        covered.add(cid);
      }
    }
    for (const ct of CATALOG_TYPES) {
      expect(covered.has(ct.id)).toBe(true);
    }
  });

  it('normalizes accents for 1-step global omnibox search', () => {
    expect(normalizeSearchText('Facoemulsificación + LIO Tórica')).toBe(
      'facoemulsificacion + lio torica'
    );
  });

  it('classifies OD to left column, OI to right column, and AO / OD+OI / general to full span', () => {
    expect(classifyVariableColumn({ id: 'od_av_sc_lejos', label: 'AV lejos SC OD' })).toBe('od');
    expect(classifyVariableColumn({ id: 'pio_od', label: 'PIO OD (mmHg)' })).toBe('od');
    expect(classifyVariableColumn({ id: 'oi_av_sc_lejos', label: 'AV lejos SC OI' })).toBe('oi');
    expect(classifyVariableColumn({ id: 'pio_oi', label: 'PIO OI (mmHg)' })).toBe('oi');

    // Variables que incluyen ambos ojos -> ocupan ambas columnas ('full')
    expect(classifyVariableColumn({ id: 'reflejo_luz_ao', label: 'Respuesta a la luz AO' })).toBe(
      'full'
    );
    expect(
      classifyVariableColumn({ id: 'cicloplejia_ped', label: 'Refracción ciclopléjica OD / OI' })
    ).toBe('full');
    expect(classifyVariableColumn({ id: 'mov_ext', label: 'Movimientos extraoculares' })).toBe(
      'full'
    );
    expect(
      classifyVariableColumn({ id: 'lente_intraocular', label: 'Tipo o referencia de LIO' })
    ).toBe('full');
  });

  it('pairs OD and OI on the same horizontal row while keeping full-width variables spanning both', () => {
    const sampleVars: TemplateVariable[] = [
      { id: 'od_esfera', label: 'Esfera OD' },
      { id: 'oi_esfera', label: 'Esfera OI' },
      { id: 'mov_ext', label: 'Movimientos extraoculares (ambos ojos)' },
      { id: 'pio_od', label: 'PIO OD' },
      { id: 'pio_oi', label: 'PIO OI' },
    ];
    const { rows, hasEyePairs } = groupVariablesIntoClinicalRows(sampleVars);
    expect(hasEyePairs).toBe(true);
    expect(rows).toHaveLength(3);
    expect(rows[0].kind).toBe('pair');
    if (rows[0].kind === 'pair') {
      expect(rows[0].od?.id).toBe('od_esfera');
      expect(rows[0].oi?.id).toBe('oi_esfera');
    }
    expect(rows[1].kind).toBe('full');
    if (rows[1].kind === 'full') {
      expect(rows[1].variable.id).toBe('mov_ext');
    }
    expect(rows[2].kind).toBe('pair');
  });

  it('generates the exact requested prescription string format', () => {
    const out = formatPrescriptionText({
      nombre_medicamento: 'Timolol',
      concentracion: '0.5 %',
      forma_farmaceutica: 'solución oftálmica',
      presentacion: 'frasco gotero',
      cantidad: '3',
      dosis: 'Aplicar 1 gota',
      frecuencia: '12',
      tipo_frecuencia: 'horas',
      via_ojo: 'en ambos ojos',
      duracion: 'durante 3 meses',
      nota_uso: 'Uso permanente.',
    });

    expect(out).toBe(
      'Timolol 0.5 %, solución oftálmica, frasco gotero, cantidad 3 frascos. Aplicar 1 gota cada 12 horas en ambos ojos durante 3 meses. Uso permanente.'
    );
  });

  it('identifies ephemeral personal data variables and editable LIO combobox accurately', () => {
    expect(isPersonalVariable({ id: 'nombre_paciente', label: 'Nombre del paciente' }, SAMPLE_POLICY)).toBe(true);
    expect(isPersonalVariable({ id: 'pio_od', label: 'PIO OD (mmHg)' }, SAMPLE_POLICY)).toBe(false);
    expect(DEFAULT_LIO_OPTIONS).toHaveLength(6);
    expect(DEFAULT_LIO_OPTIONS).toContain('monofocal');
    expect(DEFAULT_LIO_OPTIONS).toContain('de visión extendida');
    expect(DEFAULT_LIO_OPTIONS).toContain('de visión continua');
    for (const ct of CATALOG_TYPES) {
      expect(ct.description).not.toMatch(/\bEPS\b/);
      expect(ct.label).not.toMatch(/\bpost-?operatori/i);
      expect(ct.description).not.toMatch(/\bpost-?operatori/i);
    }
    for (const sf of SITE_SECTION_FILTERS) {
      expect(sf.label).not.toMatch(/\bpost-?operatori/i);
      expect(sf.description).not.toMatch(/\bpost-?operatori/i);
    }
    expect(
      SITE_SECTION_FILTERS.find((sf) => sf.id === 'consulta_postoperatorio')?.label
    ).toBe('Posop.');

    const text = renderBlockText({
      body: 'Implante de LIO {{lente_intraocular}} en {{ojo_intervenido}}.',
      values: { lente_intraocular: 'tórica Clareon +21.5 D', ojo_intervenido: 'ojo derecho' },
      renderer: 'template',
    });
    expect(text).toBe('Implante de LIO tórica Clareon +21.5 D en ojo derecho.');
    expect(interpolateText('OD {{pio_od}}', { pio_od: '14' })).toBe('OD 14');
  });

  it('exports universal HL7 FHIR R4 Bundle with LOINC, SNOMED CT, CIE-10, Category A de-identification and Master_Sheet bridge', () => {
    expect(extractIcd10Codes('Diagnóstico H251 Catarata nuclear y H401 GPAA')).toEqual([
      'H25.1',
      'H40.1',
    ]);

    const blocks: InsertedBlock[] = [
      {
        uid: 'blk_1',
        catalogId: 'dx_catarata',
        catalogType: '05_analisis_diagnostico',
        category: 'A',
        label: 'Diagnóstico — H251 Catarata senil nuclear',
        body: 'Impresión diagnóstica: H251 Catarata senil nuclear en {{ojo}}. PIO OD {{pio_od}} mmHg, PIO OI {{pio_oi}} mmHg.',
        variables: [
          { id: 'ojo', label: 'Lateralidad', type: 'select', defaultValue: 'ojo derecho' },
          { id: 'pio_od', label: 'PIO OD (mmHg)', type: 'number', defaultValue: '15' },
          { id: 'pio_oi', label: 'PIO OI (mmHg)', type: 'number', defaultValue: '14' },
        ],
        values: { ojo: 'ojo derecho', pio_od: '16', pio_oi: '14' },
        renderer: 'template',
      },
      {
        uid: 'blk_2',
        catalogId: 'proc_faco',
        catalogType: '07_descripcion_procedimiento',
        category: 'A',
        label: 'Facoemulsificación + LIO',
        body: 'Facoemulsificación en {{ojo_intervenido}} con LIO {{lente_intraocular}} de {{poder_lio}} D.',
        variables: [
          { id: 'ojo_intervenido', label: 'Ojo', type: 'select', defaultValue: 'ojo derecho' },
          {
            id: 'lente_intraocular',
            label: 'LIO',
            type: 'combobox',
            defaultValue: 'monofocal',
          },
          { id: 'poder_lio', label: 'Poder LIO (D)', type: 'number', defaultValue: '21.5' },
        ],
        values: {
          ojo_intervenido: 'ojo derecho',
          lente_intraocular: 'monofocal tórico',
          poder_lio: '22.0',
        },
        renderer: 'template',
      },
    ];

    const bundle = buildFhirBundleFromBlocks(blocks, {
      bundleId: 'test-fhir-bundle',
      timestamp: '2026-12-20T22:00:00-05:00',
    });

    expect(bundle.resourceType).toBe('Bundle');
    expect(bundle.type).toBe('collection');

    const resources = bundle.entry.map((e) => e.resource);
    const patient = resources.find((r) => r.resourceType === 'Patient');
    expect(patient?.id).toBe('patient-anonymous');
    expect(patient?.name).toBeUndefined();

    const composition = resources.find((r) => r.resourceType === 'Composition');
    expect(composition).toBeDefined();

    const condition = resources.find((r) => r.resourceType === 'Condition') as Record<
      string,
      unknown
    >;
    expect(condition).toBeDefined();
    expect(JSON.stringify(condition.code)).toContain('H25.1');

    const device = resources.find((r) => r.resourceType === 'Device') as Record<string, unknown>;
    expect(device).toBeDefined();
    expect(JSON.stringify(device.type)).toContain('monofocal tórico');

    const observations = resources.filter((r) => r.resourceType === 'Observation');
    expect(observations.length).toBeGreaterThanOrEqual(3);
    expect(JSON.stringify(observations)).toContain('79893-4'); // LOINC PIO OD
    expect(JSON.stringify(observations)).toContain('79892-6'); // LOINC PIO OI
    expect(JSON.stringify(observations)).toContain('79901-5'); // LOINC IOL Power
  });

  it('applies local catalog overrides in-place, appends custom items, and leaves base intact when null', () => {
    const base = createEmptyCatalogsMap();
    const original: CatalogItem = {
      id: 'item_a',
      catalogType: '05_analisis_diagnostico',
      category: 'A',
      label: 'Original A',
      body: 'Texto original {{ojo}}.',
      variables: [{ id: 'ojo', label: 'Ojo', type: 'select', defaultValue: 'ojo derecho' }],
      renderer: 'template',
    };
    const sibling: CatalogItem = {
      id: 'item_b',
      catalogType: '05_analisis_diagnostico',
      category: 'A',
      label: 'Original B',
      body: 'Texto B.',
      variables: [],
      renderer: 'template',
    };
    base['05_analisis_diagnostico'] = [original, sibling];

    const unchanged = applyCatalogOverrides(base, null);
    expect(unchanged.overrideCount).toBe(0);
    expect(unchanged.map['05_analisis_diagnostico']).toEqual([original, sibling]);

    const replaced: CatalogItem = {
      ...original,
      label: 'Editado A',
      body: 'Texto editado {{ojo}}.',
    };
    const customNew: CatalogItem = {
      id: 'custom_c',
      catalogType: '05_analisis_diagnostico',
      category: 'A',
      label: 'Nuevo C',
      body: 'Texto nuevo.',
      variables: [],
      renderer: 'template',
    };

    const merged = applyCatalogOverrides(base, {
      schemaVersion: '14.2-overrides',
      overrides: {
        '05_analisis_diagnostico/item_a': replaced,
        '05_analisis_diagnostico/custom_c': customNew,
      },
    });
    expect(merged.overrideCount).toBe(2);
    expect(merged.map['05_analisis_diagnostico'].map((i) => i.id)).toEqual([
      'item_a',
      'item_b',
      'custom_c',
    ]);
    expect(merged.map['05_analisis_diagnostico'][0].label).toBe('Editado A');
    expect(merged.map['05_analisis_diagnostico'][0].body).toBe('Texto editado {{ojo}}.');
    expect(base['05_analisis_diagnostico'][0].label).toBe('Original A');
  });
});
