import { forwardRef, useImperativeHandle, useRef } from 'react';
import { Bold, Italic, List, RemoveFormatting, Underline } from 'lucide-react';
import { textToHtmlParagraphs } from '../utils/templateEngine';
import styles from './RichClinicalCanvas.module.css';

export interface RichClinicalCanvasHandle {
  insertBlock: (uid: string, text: string) => void;
  updateBlock: (uid: string, text: string) => void;
  removeBlock: (uid: string) => void;
  clear: () => void;
  getPlainText: () => string;
  getHtml: () => string;
}

interface RichClinicalCanvasProps {
  fontSizePt: string;
  useWatermark: boolean;
  onChangeFontSize: (size: string) => void;
  onToggleWatermark: (enabled: boolean) => void;
  onContentChange: () => void;
}

const FONT_SIZES = ['9pt', '9.5pt', '10pt', '10.5pt', '11pt', '12pt', '13pt'];

export const RichClinicalCanvas = forwardRef<RichClinicalCanvasHandle, RichClinicalCanvasProps>(
  function RichClinicalCanvas(
    { fontSizePt, useWatermark, onChangeFontSize, onToggleWatermark, onContentChange },
    ref
  ) {
    const editorRef = useRef<HTMLDivElement>(null);

    useImperativeHandle(ref, () => ({
      insertBlock(uid: string, text: string) {
        const el = editorRef.current;
        if (!el) return;
        const blockDiv = document.createElement('div');
        blockDiv.setAttribute('data-block-uid', uid);
        blockDiv.innerHTML = textToHtmlParagraphs(text);
        el.appendChild(blockDiv);
        blockDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        onContentChange();
      },
      updateBlock(uid: string, text: string) {
        const el = editorRef.current;
        if (!el) return;
        const target = el.querySelector<HTMLDivElement>(`[data-block-uid="${uid}"]`);
        if (target) {
          target.innerHTML = textToHtmlParagraphs(text);
          onContentChange();
        }
      },
      removeBlock(uid: string) {
        const el = editorRef.current;
        if (!el) return;
        const target = el.querySelector<HTMLDivElement>(`[data-block-uid="${uid}"]`);
        if (target) {
          target.remove();
          onContentChange();
        }
      },
      clear() {
        const el = editorRef.current;
        if (!el) return;
        el.innerHTML = '';
        onContentChange();
      },
      getPlainText() {
        const el = editorRef.current;
        if (!el) return '';
        return (el.innerText || '').replace(/\n{3,}/g, '\n\n').trim();
      },
      getHtml() {
        return editorRef.current?.innerHTML || '';
      },
    }));

    const execFormat = (command: string) => {
      editorRef.current?.focus();
      document.execCommand(command, false);
      onContentChange();
    };

    return (
      <section className={`${styles.panel} no-print`} aria-label="Lienzo clínico editable">
        <div className={styles.toolbar}>
          <div className={styles.formatGroup}>
            <button
              type="button"
              className={styles.toolBtn}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => execFormat('bold')}
              title="Negrita (Ctrl+B)"
            >
              <Bold size={15} />
            </button>
            <button
              type="button"
              className={styles.toolBtn}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => execFormat('italic')}
              title="Cursiva (Ctrl+I)"
            >
              <Italic size={15} />
            </button>
            <button
              type="button"
              className={styles.toolBtn}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => execFormat('underline')}
              title="Subrayado (Ctrl+U)"
            >
              <Underline size={15} />
            </button>
            <button
              type="button"
              className={styles.toolBtn}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => execFormat('insertUnorderedList')}
              title="Lista con viñetas"
            >
              <List size={15} />
            </button>
            <button
              type="button"
              className={styles.toolBtn}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => execFormat('removeFormat')}
              title="Limpiar formato"
            >
              <RemoveFormatting size={15} />
            </button>
          </div>

          <div className={styles.rightGroup}>
            <select
              className={styles.sizeSelect}
              value={fontSizePt}
              onChange={(e) => onChangeFontSize(e.target.value)}
              aria-label="Tamaño de letra"
              title="Tamaño de letra en pantalla e impresión"
            >
              {FONT_SIZES.map((sz) => (
                <option key={sz} value={sz}>
                  Letra {sz}
                </option>
              ))}
            </select>

            <label className={styles.watermarkToggle} title="Incluir membrete Plantilla_Verum.svg al imprimir">
              <input
                type="checkbox"
                checked={useWatermark}
                onChange={(e) => onToggleWatermark(e.target.checked)}
              />
              Marca de agua
            </label>
          </div>
        </div>

        <div className={styles.editorWrap}>
          <div
            ref={editorRef}
            className={styles.canvas}
            contentEditable
            suppressContentEditableWarning
            spellCheck
            style={{ fontSize: fontSizePt }}
            onInput={onContentChange}
          />
        </div>
      </section>
    );
  }
);
