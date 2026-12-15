import { Check, Copy, Eraser, Eye, Printer, Wifi, WifiOff } from 'lucide-react';
import styles from './HeaderBar.module.css';

interface HeaderBarProps {
  isOnline: boolean;
  copiedMode: 'none' | 'normal' | 'upper';
  activeBlockCount: number;
  onClearCanvas: () => void;
  onCopyNormal: () => void;
  onCopyUpper: () => void;
  onPrint: () => void;
}

export function HeaderBar({
  isOnline,
  copiedMode,
  activeBlockCount,
  onClearCanvas,
  onCopyNormal,
  onCopyUpper,
  onPrint,
}: HeaderBarProps) {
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
              {isOnline ? 'PWA Offline lista' : 'Modo Offline'}
            </span>
          </div>
        </div>
      </div>

      <div className={styles.actions}>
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
