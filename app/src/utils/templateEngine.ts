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

const SPANISH_MONTHS = [
  'enero',
  'febrero',
  'marzo',
  'abril',
  'mayo',
  'junio',
  'julio',
  'agosto',
  'septiembre',
  'octubre',
  'noviembre',
  'diciembre',
];

export function resolveTemporalInputType(
  variable: Pick<TemplateVariable, 'id' | 'label' | 'type'>
): 'date' | 'time' | null {
  if (variable.type === 'date') return 'date';
  if (variable.type === 'time' || variable.type === 'hour') return 'time';
  if (variable.type && variable.type !== 'text') return null;

  const id = variable.id.trim();
  const hasPartSuffix = /(^|_)(dia|mes|anio|ano)($|_)/i.test(id);
  if (!hasPartSuffix && /(^|_)(fecha)($|_)/i.test(id)) return 'date';
  if (/(^|_)(hora)($|_)/i.test(id)) return 'time';
  return null;
}

export function formatSpanishDate(raw: string): string {
  const m = raw.trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return raw;
  const year = m[1];
  const monthIdx = Number(m[2]) - 1;
  const day = Number(m[3]);
  const monthName = SPANISH_MONTHS[monthIdx];
  if (!monthName || !Number.isFinite(day) || day < 1 || day > 31) return raw;
  return `${day} de ${monthName} de ${year}`;
}

export function formatSpanishTime(raw: string): string {
  const m = raw.trim().match(/^(\d{1,2}):(\d{2})(?::\d{2})?$/);
  if (!m) return raw;
  const hours24 = Number(m[1]);
  const minutes = m[2];
  if (!Number.isFinite(hours24) || hours24 < 0 || hours24 > 23) return raw;
  const period = hours24 < 12 ? 'a. m.' : 'p. m.';
  const hours12 = hours24 % 12 === 0 ? 12 : hours24 % 12;
  return `${hours12}:${minutes} ${period}`;
}

export function renderBlockText(
  block: Pick<InsertedBlock, 'body' | 'values' | 'renderer'> & {
    variables?: TemplateVariable[];
  }
): string {
  if (block.renderer === 'prescription') {
    return formatPrescriptionText(block.values);
  }
  const formattedValues: Record<string, string> = { ...block.values };
  if (block.variables) {
    for (const v of block.variables) {
      const kind = resolveTemporalInputType(v);
      const val = formattedValues[v.id];
      if (!val) continue;
      if (kind === 'date') {
        formattedValues[v.id] = formatSpanishDate(val);
      } else if (kind === 'time') {
        formattedValues[v.id] = formatSpanishTime(val);
      }
    }
  }
  return interpolateText(block.body, formattedValues)
    .replace(/\b([ap]\.\s*m\.)\./gi, '$1')
    .trim();
}

export function canApplyLinkedValue(
  variable: TemplateVariable,
  nextValue: string
): boolean {
  if (variable.type === 'select' && variable.options && variable.options.length > 0) {
    return variable.options.includes(nextValue);
  }
  return true;
}

export function stripInlineFormat(text: string): string {
  return text
    .replace(/\*\*([^*\n]+)\*\*/g, '$1')
    .replace(/__([^_\n]+)__/g, '$1')
    .replace(/(^|[^*\w])\*([^*\n]+)\*(?!\*)/g, '$1$2');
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
  const escaped = escapeHtml(text);
  return escaped
    .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
    .replace(/__([^_\n]+)__/g, '<u>$1</u>')
    .replace(/(^|[^*\w])\*([^*\n]+)\*(?!\*)/g, '$1<em>$2</em>')
    .replace(/\n/g, '<br>');
}
