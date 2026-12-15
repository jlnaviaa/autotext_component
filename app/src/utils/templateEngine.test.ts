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
  createEmptyCatalogsMap,
} from '../data/clinicalCatalogs';
import type { PersonalDataPolicy, TemplateVariable } from '../types/autotext';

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
    expect(DEFAULT_LIO_OPTIONS.length).toBeGreaterThanOrEqual(6);

    const text = renderBlockText({
      body: 'Implante de LIO {{lente_intraocular}} en {{ojo_intervenido}}.',
      values: { lente_intraocular: 'tórica Clareon +21.5 D', ojo_intervenido: 'ojo derecho' },
      renderer: 'template',
    });
    expect(text).toBe('Implante de LIO tórica Clareon +21.5 D en ojo derecho.');
    expect(interpolateText('OD {{pio_od}}', { pio_od: '14' })).toBe('OD 14');
  });
});
