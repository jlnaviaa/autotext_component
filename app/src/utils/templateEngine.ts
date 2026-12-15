import type { InsertedBlock, PersonalDataPolicy, TemplateVariable } from '../types/autotext';

const DEFAULT_PERSONAL_REGEX =
  'paciente|nombres?|apellidos?|documento|c[eé]dula|identificaci|tel[eé]fono|celular|direcci[oó]n|correo|e-?mail|nacimiento|historia cl|\\bhc\\b|fecha_actual|fecha_consulta|fecha_atencion|sitio_atencion';

export type VariableColumnSlot = 'od' | 'oi' | 'full';

export type ClinicalVariableRow =
  | { kind: 'full'; key: string; variable: TemplateVariable }
  | { kind: 'pair'; key: string; od?: TemplateVariable; oi?: TemplateVariable };

export function normalizeSearchText(input: string): string {
  return input
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim();
}

export function classifyVariableColumn(
  variable: Pick<TemplateVariable, 'id' | 'label'>
): VariableColumnSlot {
  const id = variable.id.trim();
  const label = variable.label.trim();

  const hasAo =
    /(^|_)(ao)($|_)/i.test(id) || /\b(AO|ambos\s+ojos)\b/i.test(label);
  const hasOd =
    /(^|_)(od)($|_)/i.test(id) || /\b(OD|ojo\s+derecho)\b/i.test(label);
  const hasOi =
    /(^|_)(oi)($|_)/i.test(id) || /\b(OI|ojo\s+izquierdo)\b/i.test(label);

  // Si abarca ambos ojos (AO u OD + OI) o es variable general/no lateralizada -> ocupa ambas columnas
  if (hasAo || (hasOd && hasOi) || (!hasOd && !hasOi)) {
    return 'full';
  }
  return hasOd ? 'od' : 'oi';
}

export function groupVariablesIntoClinicalRows(
  variables: TemplateVariable[]
): { rows: ClinicalVariableRow[]; hasEyePairs: boolean } {
  const rows: ClinicalVariableRow[] = [];
  let odQueue: TemplateVariable[] = [];
  let oiQueue: TemplateVariable[] = [];
  let hasEyePairs = false;

  const flushEyeQueues = () => {
    const maxLen = Math.max(odQueue.length, oiQueue.length);
    if (maxLen > 0) {
      hasEyePairs = true;
    }
    for (let i = 0; i < maxLen; i++) {
      const od = odQueue[i];
      const oi = oiQueue[i];
      rows.push({
        kind: 'pair',
        key: `pair_${od?.id || 'none'}_${oi?.id || 'none'}_${rows.length}`,
        od,
        oi,
      });
    }
    odQueue = [];
    oiQueue = [];
  };

  for (const v of variables) {
    const slot = classifyVariableColumn(v);
    if (slot === 'full') {
      flushEyeQueues();
      rows.push({ kind: 'full', key: `full_${v.id}`, variable: v });
    } else if (slot === 'od') {
      odQueue.push(v);
    } else {
      oiQueue.push(v);
    }
  }
  flushEyeQueues();

  return { rows, hasEyePairs };
}

export function isPersonalVariable(
  variable: Pick<TemplateVariable, 'id' | 'label'>,
  policy?: PersonalDataPolicy | null
): boolean {
  const pattern = policy?.personal_label_regex || DEFAULT_PERSONAL_REGEX;
  const regex = new RegExp(pattern, 'i');
  return regex.test(`${variable.id} ${variable.label}`);
}

export function buildInitialBlockValues(variables: TemplateVariable[]): Record<string, string> {
  const values: Record<string, string> = {};
  for (const v of variables) {
    values[v.id] = v.defaultValue ?? '';
  }
  return values;
}

export function interpolateText(body: string, values: Record<string, string>): string {
  return body.replace(/\{\{\s*([a-zA-Z0-9_]+)\s*\}\}/g, (_match, varId: string) => {
    const val = values[varId];
    return val !== undefined ? val : `{{${varId}}}`;
  });
}

function getQuantityUnit(presentacion: string, cantidadNum: number): string {
  const base = presentacion.trim().toLowerCase();
  const isPlural = cantidadNum !== 1;
  if (base.includes('frasco')) return isPlural ? 'frascos' : 'frasco';
  if (base.includes('vial')) return isPlural ? 'viales' : 'vial';
  if (base.includes('tubo')) return isPlural ? 'tubos' : 'tubo';
  if (base.includes('caja')) return isPlural ? 'cajas' : 'caja';
  if (base.includes('blíster') || base.includes('blister')) return isPlural ? 'blísters' : 'blíster';
  if (base.includes('sobre')) return isPlural ? 'sobres' : 'sobre';
  return isPlural ? 'unidades' : 'unidad';
}

export function formatPrescriptionText(values: Record<string, string>): string {
  const nombre = (values.nombre_medicamento || '').trim();
  const conc = (values.concentracion || '').trim();
  const forma = (values.forma_farmaceutica || '').trim();
  const pres = (values.presentacion || '').trim();
  const cantRaw = (values.cantidad || '').trim();
  const cantNum = Number(cantRaw);
  const unit = getQuantityUnit(pres, Number.isFinite(cantNum) ? cantNum : 1);

  const headParts: string[] = [];
  const drugTitle = [nombre, conc].filter(Boolean).join(' ');
  if (drugTitle) headParts.push(drugTitle);
  if (forma) headParts.push(forma);
  if (pres) headParts.push(pres);
  if (cantRaw) headParts.push(`cantidad ${cantRaw} ${unit}`);

  const headerSentence = headParts.length > 0 ? `${headParts.join(', ')}.` : '';

  const dosis = (values.dosis || '').trim();
  const freq = (values.frecuencia || '').trim();
  const tipoFreq = (values.tipo_frecuencia || '').trim();
  const via = (values.via_ojo || '').trim();
  const duracion = (values.duracion || '').trim();
  const nota = (values.nota_uso || '').trim();

  const freqPhrase = freq && tipoFreq ? `cada ${freq} ${tipoFreq}` : '';
  const bodyParts = [dosis, freqPhrase, via, duracion].filter(Boolean);
  const bodySentence = bodyParts.length > 0 ? `${bodyParts.join(' ')}.` : '';

  const noteSentence = nota ? (nota.endsWith('.') ? nota : `${nota}.`) : '';

  return [headerSentence, bodySentence, noteSentence].filter(Boolean).join(' ').trim();
}

export function renderBlockText(block: Pick<InsertedBlock, 'body' | 'values' | 'renderer'>): string {
  if (block.renderer === 'prescription') {
    return formatPrescriptionText(block.values);
  }
  return interpolateText(block.body, block.values).trim();
}

export function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function textToHtmlParagraphs(text: string): string {
  return escapeHtml(text).replace(/\n/g, '<br>');
}
