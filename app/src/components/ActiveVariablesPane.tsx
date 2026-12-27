import { Fragment } from 'react';
import { ChevronDown, ChevronRight, Trash2 } from 'lucide-react';
import type { InsertedBlock, PersonalDataPolicy, TemplateVariable } from '../types/autotext';
import {
  groupVariablesIntoClinicalRows,
  isPersonalVariable,
  resolveTemporalInputType,
  type VariableColumnSlot,
} from '../utils/templateEngine';
import styles from './ActiveVariablesPane.module.css';

interface ActiveVariablesPaneProps {
  blocks: InsertedBlock[];
  policy: PersonalDataPolicy | null;
  onChangeVariable: (blockUid: string, varId: string, value: string) => void;
  onToggleCollapse: (blockUid: string) => void;
  onRemoveBlock: (blockUid: string) => void;
}

export function ActiveVariablesPane({
  blocks,
  policy,
  onChangeVariable,
  onToggleCollapse,
  onRemoveBlock,
}: ActiveVariablesPaneProps) {
  const sharedVarCounts = new Map<string, number>();
  for (const b of blocks) {
    for (const v of b.variables) {
      sharedVarCounts.set(v.id, (sharedVarCounts.get(v.id) || 0) + 1);
    }
  }

  const renderField = (
    block: InsertedBlock,
    v: TemplateVariable,
    slot: VariableColumnSlot
  ) => {
    const isPersonal = Boolean(v.ephemeral) || isPersonalVariable(v, policy);
    const isShared = (sharedVarCounts.get(v.id) || 0) > 1;
    const temporalType = resolveTemporalInputType(v);
    const val = block.values[v.id] ?? v.defaultValue ?? '';
    const datalistId = `dl_${block.uid}_${v.id}`;
    const slotClass =
      slot === 'od' ? styles.fieldOd : slot === 'oi' ? styles.fieldOi : styles.fieldFull;

    return (
      <label key={v.id} className={`${styles.field} ${slotClass}`}>
        <span className={styles.label}>
          <span className={styles.labelTitleWrap}>
            {slot === 'od' && <span className={styles.eyeTagOd}>OD</span>}
            {slot === 'oi' && <span className={styles.eyeTagOi}>OI</span>}
            <span>{v.label}</span>
          </span>
          <span className={styles.badgesWrap}>
            {isShared && (
              <span
                className={styles.linkedBadge}
                title="Variable compartida: se sincroniza automáticamente en todas las fichas insertadas"
              >
                Vinculada
              </span>
            )}
            {isPersonal && (
              <span
                className={styles.ephemeral}
                title="Dato personal efímero: no se guarda en disco"
              >
                Efímero
              </span>
            )}
          </span>
        </span>

        {v.type === 'combobox' ? (
          <>
            <input
              type="text"
              list={v.options && v.options.length > 0 ? datalistId : undefined}
              className={styles.input}
              value={val}
              placeholder={v.placeholder || 'Seleccionar o escribir...'}
              onChange={(e) => onChangeVariable(block.uid, v.id, e.target.value)}
            />
            {v.options && v.options.length > 0 && (
              <datalist id={datalistId}>
                {v.options.map((opt) => (
                  <option key={opt} value={opt} />
                ))}
              </datalist>
            )}
          </>
        ) : v.type === 'select' && v.options ? (
          <select
            className={styles.select}
            value={val}
            onChange={(e) => onChangeVariable(block.uid, v.id, e.target.value)}
          >
            {v.options.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        ) : v.type === 'textarea' ? (
          <textarea
            className={styles.textarea}
            value={val}
            placeholder={v.placeholder}
            onChange={(e) => onChangeVariable(block.uid, v.id, e.target.value)}
          />
        ) : (
          <input
            type={
              temporalType
                ? temporalType
                : v.type === 'number'
                  ? 'number'
                  : 'text'
            }
            className={styles.input}
            value={val}
            placeholder={v.placeholder}
            onChange={(e) => onChangeVariable(block.uid, v.id, e.target.value)}
          />
        )}
      </label>
    );
  };

  return (
    <section className={styles.pane} aria-label="Editor de variables clínicas (OD | OI)">
      <div className={styles.header}>
        <span>Variables Clínicas (OD | OI / Ambos Ojos)</span>
        <span>{blocks.length} bloque(s)</span>
      </div>

      <div className={styles.scroll}>
        {blocks.length === 0 ? (
          <div className={styles.empty}>
            Busca arriba en un solo paso (ej. <strong>adulto</strong>, <strong>catarata</strong>,{' '}
            <strong>fórmula</strong> o <strong>alarma</strong>) o toca una píldora rápida y haz{' '}
            <strong>1 clic</strong> sobre cualquier plantilla para insertarla.
          </div>
        ) : (
          blocks.map((block) => {
            const { rows, hasEyePairs } = groupVariablesIntoClinicalRows(block.variables);

            return (
              <div key={block.uid} className={styles.card}>
                <div className={styles.cardHeader}>
                  <button
                    type="button"
                    className={styles.cardTitleBtn}
                    onClick={() => onToggleCollapse(block.uid)}
                  >
                    {block.collapsed ? <ChevronRight size={15} /> : <ChevronDown size={15} />}
                    <span className={styles.cardTitleText} title={block.label}>
                      {block.label}
                    </span>
                  </button>
                  <button
                    type="button"
                    className={styles.removeBtn}
                    onClick={() => onRemoveBlock(block.uid)}
                    title="Quitar bloque y eliminar del lienzo"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>

                {!block.collapsed &&
                  (block.variables.length === 0 ? (
                    <div className={styles.noVarsNote}>
                      Bloque de texto directo. Puedes editarlo libremente en el lienzo derecho.
                    </div>
                  ) : (
                    <>
                      {hasEyePairs && (
                        <div className={styles.eyeColumnsBanner} aria-hidden="true">
                          <span className={styles.bannerOd}>Ojo derecho (OD)</span>
                          <span className={styles.bannerOi}>Ojo izquierdo (OI)</span>
                        </div>
                      )}
                      <div className={styles.varsGrid}>
                        {rows.map((row) =>
                          row.kind === 'full' ? (
                            renderField(block, row.variable, 'full')
                          ) : (
                            <Fragment key={row.key}>
                              {row.od ? (
                                renderField(block, row.od, 'od')
                              ) : (
                                <div className={styles.emptyEyeSlotOd} aria-hidden="true" />
                              )}
                              {row.oi ? (
                                renderField(block, row.oi, 'oi')
                              ) : (
                                <div className={styles.emptyEyeSlotOi} aria-hidden="true" />
                              )}
                            </Fragment>
                          )
                        )}
                      </div>
                    </>
                  ))}
              </div>
            );
          })
        )}
      </div>
    </section>
  );
}
