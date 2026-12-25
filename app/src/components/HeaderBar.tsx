import { Check, Copy, Database, Eraser, Eye, FileEdit, Printer, Wifi, WifiOff } from 'lucide-react';
import type { MouseEvent } from 'react';
import styles from './HeaderBar.module.css';

interface HeaderBarProps {
  isOnline: boolean;
  copiedMode: 'none' | 'normal' | 'upper' | 'fhir';
  activeBlockCount: number;
  overrideCount?: number;
  showEditor?: boolean;
  onClearCanvas: () => void;
  onCopyNormal: () => void;
  onCopyUpper: () => void;
  onExportFhir: (downloadFile: boolean) => void;
  onPrint: () => void;
}

export function HeaderBar({
  isOnline,
  copiedMode,
  activeBlockCount,
  overrideCount = 0,
  showEditor = false,
  onClearCanvas,
  onCopyNormal,
  onCopyUpper,
  onExportFhir,
  onPrint,
}: HeaderBarProps) {
  const handleFhirClick = (e: MouseEvent<HTMLButtonElement>) => {
    onExportFhir(e.shiftKey);
  };

  return (
    <header className={`${styles.header} no-print`}>
      <div className={styles.brandGroup}>
        <div className={styles.logoBadge} aria-hidden="true">
          <Eye size={19} />
        </div>
        <div className={styles.titleWrap}>
          <h1 className={styles.title}>AutoText v14 — Historia Clínica por Catálogos</h1>
          <div className={styles.subtitle}>
            <span>{activeBlockCount} bloque(s) activos</span>
            <span>·</span>
            <span className={`${styles.statusPill} ${isOnline ? styles.online : styles.offline}`}>
              {isOnline ? <Wifi size={12} /> : <WifiOff size={12} />}
              {isOnline ? 'PWA Offline + HL7 FHIR R4' : 'Modo Offline + FHIR R4'}
            </span>
          </div>
        </div>
      </div>

      <div className={styles.actions}>
        {import.meta.env.DEV && showEditor && (
          <a
            href="./editor.html"
            target="_blank"
            rel="noopener noreferrer"
            className={styles.btn}
            title="Abrir editor visual para modificar los componentes finales"
          >
            <FileEdit size={15} />
            {overrideCount > 0 ? `Editar (${overrideCount})` : 'Editar'}
          </a>
        )}

        <button
          type="button"
          className={styles.btn}
          onClick={onClearCanvas}
          title="Limpiar lienzo y variables para iniciar una nueva historia clínica"
        >
          <Eraser size={15} />
          Nuevo lienzo
        </button>

        <button
          type="button"
          className={`${styles.btn} ${copiedMode === 'normal' ? styles.btnSuccess : styles.btnPrimary}`}
          onClick={onCopyNormal}
          title="Copiar 100% texto plano para Historia Clínica Electrónica"
        >
          {copiedMode === 'normal' ? <Check size={15} /> : <Copy size={15} />}
          {copiedMode === 'normal' ? 'Copiado' : 'Copiar HCE'}
        </button>

        <button
          type="button"
          className={`${styles.btn} ${copiedMode === 'upper' ? styles.btnSuccess : ''}`}
          onClick={onCopyUpper}
          title="Copiar en MAYÚSCULAS (Atajo: Alt+M)"
        >
          {copiedMode === 'upper' ? <Check size={15} /> : <Copy size={15} />}
          Alt+M (MAYÚS)
        </button>

        <button
          type="button"
          className={`${styles.btn} ${copiedMode === 'fhir' ? styles.btnSuccess : ''}`}
          onClick={handleFhirClick}
          title="Copiar Bundle JSON HL7 FHIR R4 universal (Shift+Clic para descargar .fhir.json | Atajo: Alt+F)"
        >
          {copiedMode === 'fhir' ? <Check size={15} /> : <Database size={15} />}
          {copiedMode === 'fhir' ? 'FHIR copiado' : 'HL7 FHIR'}
        </button>

        <button
          type="button"
          className={styles.btn}
          onClick={onPrint}
          title="Imprimir con formato y marca de agua Plantilla_Verum.svg"
        >
          <Printer size={15} />
          Imprimir
        </button>
      </div>
    </header>
  );
}
