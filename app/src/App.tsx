import { useCallback, useEffect, useRef, useState } from 'react';
import { ActiveVariablesPane } from './components/ActiveVariablesPane';
import { CatalogPickerPane } from './components/CatalogPickerPane';
import { HeaderBar } from './components/HeaderBar';
import {
  RichClinicalCanvas,
  type RichClinicalCanvasHandle,
} from './components/RichClinicalCanvas';
import {
  CATALOG_TYPES,
  createEmptyCatalogsMap,
  hydrateDynamicCatalogVariables,
} from './data/clinicalCatalogs';
import type {
  CatalogItem,
  CatalogTypeId,
  CatalogsV14Payload,
  InsertedBlock,
  PersonalDataPolicy,
  WorkSitesPayload,
} from './types/autotext';
import {
  CATALOG_OVERRIDES_STORAGE_KEY,
  applyCatalogOverrides,
  loadCatalogOverrides,
} from './utils/catalogOverrides';
import { buildFhirBundleFromBlocks } from './utils/fhirExporter';
import {
  buildInitialBlockValues,
  canApplyLinkedValue,
  renderBlockText,
} from './utils/templateEngine';
import styles from './App.module.css';

async function fetchJsonSafe<T>(url: string, fallback: T): Promise<T> {
  try {
    const res = await fetch(url);
    if (!res.ok) return fallback;
    return (await res.json()) as T;
  } catch {
    return fallback;
  }
}

const isDevEditorEnabled = import.meta.env.DEV;

export function App() {
  const canvasRef = useRef<RichClinicalCanvasHandle>(null);
  const watermarkImgRef = useRef<HTMLImageElement>(null);
  const baseItemsRef = useRef<Record<CatalogTypeId, CatalogItem[]>>(createEmptyCatalogsMap());

  const [policy, setPolicy] = useState<PersonalDataPolicy | null>(null);
  const [itemsByType, setItemsByType] = useState<Record<CatalogTypeId, CatalogItem[]>>(() =>
    createEmptyCatalogsMap()
  );
  const [overrideCount, setOverrideCount] = useState(0);
  const [blocks, setBlocks] = useState<InsertedBlock[]>([]);
  const [fontSizePt, setFontSizePt] = useState('10.5pt');
  const [useWatermark, setUseWatermark] = useState(true);
  const [printHtml, setPrintHtml] = useState('');
  const [copiedMode, setCopiedMode] = useState<'none' | 'normal' | 'upper' | 'fhir'>('none');
  const [isOnline, setIsOnline] = useState(() => navigator.onLine);

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  // Precargar y decodificar en memoria Plantilla_Verum.svg para garantizar impresión nítida desde el primer clic
  useEffect(() => {
    const preloadImg = new Image();
    preloadImg.src = './marca_agua/Plantilla_Verum.svg';
    void preloadImg.decode?.().catch(() => {});
  }, []);

  useEffect(() => {
    Promise.all([
      fetchJsonSafe<PersonalDataPolicy | null>('./data/politica_datos_personales.json', null),
      fetchJsonSafe<WorkSitesPayload>('./data/sitios_trabajo.json', { sitios: [] }),
      fetchJsonSafe<CatalogsV14Payload | null>('./data/catalogs_v14.json', null),
    ]).then(([pol, sitesData, v14Data]) => {
      setPolicy(pol);
      const sites = sitesData.sitios || [];
      const nextMap = createEmptyCatalogsMap();

      if (v14Data && v14Data.catalogs) {
        for (const ct of CATALOG_TYPES) {
          const rawList = v14Data.catalogs[ct.id] || [];
          nextMap[ct.id] = hydrateDynamicCatalogVariables(rawList, sites);
        }
      }

      baseItemsRef.current = nextMap;
      if (isDevEditorEnabled) {
        const merged = applyCatalogOverrides(nextMap, loadCatalogOverrides());
        setItemsByType(merged.map);
        setOverrideCount(merged.overrideCount);
      } else {
        setItemsByType(nextMap);
      }
    });
  }, []);

  useEffect(() => {
    if (!isDevEditorEnabled) return;
    const syncOverrides = () => {
      const merged = applyCatalogOverrides(baseItemsRef.current, loadCatalogOverrides());
      setItemsByType(merged.map);
      setOverrideCount(merged.overrideCount);
    };
    const onStorage = (e: StorageEvent) => {
      if (e.key === null || e.key === CATALOG_OVERRIDES_STORAGE_KEY) {
        syncOverrides();
      }
    };
    window.addEventListener('storage', onStorage);
    window.addEventListener('focus', syncOverrides);
    return () => {
      window.removeEventListener('storage', onStorage);
      window.removeEventListener('focus', syncOverrides);
    };
  }, []);

  const syncPrintSnapshot = useCallback(() => {
    setPrintHtml(canvasRef.current?.getHtml() || '');
  }, []);

  const handleInsertItem = (item: CatalogItem) => {
    const uid = `blk_${item.id}_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
    const initialValues = buildInitialBlockValues(item.variables);

    // Heredar automáticamente el valor actual de cualquier variable compartida ya presente en el lienzo
    for (const v of item.variables) {
      for (const existing of blocks) {
        if (existing.variables.some((ev) => ev.id === v.id)) {
          const existingVal = existing.values[v.id];
          if (existingVal !== undefined && canApplyLinkedValue(v, existingVal)) {
            initialValues[v.id] = existingVal;
          }
          break;
        }
      }
    }

    const newBlock: InsertedBlock = {
      uid,
      catalogId: item.id,
      catalogType: item.catalogType,
      category: item.category,
      label: item.label,
      body: item.body,
      variables: item.variables,
      values: initialValues,
      renderer: item.renderer,
      collapsed: false,
      fhirResourceType: item.fhirResourceType,
      fhirSectionLoinc: item.fhirSectionLoinc,
      icd10Codes: item.icd10Codes,
    };

    const renderedText = renderBlockText(newBlock);
    setBlocks((prev) => [...prev, newBlock]);
    canvasRef.current?.insertBlock(uid, renderedText);
  };

  const handleChangeVariable = (blockUid: string, varId: string, value: string) => {
    setBlocks((prev) =>
      prev.map((block) => {
        const isTarget = block.uid === blockUid;
        const sharedVar = !isTarget
          ? block.variables.find((v) => v.id === varId)
          : undefined;
        const shouldSync =
          Boolean(sharedVar) && canApplyLinkedValue(sharedVar!, value);
        if (!isTarget && !shouldSync) return block;

        const updated: InsertedBlock = {
          ...block,
          values: { ...block.values, [varId]: value },
        };
        const rendered = renderBlockText(updated);
        canvasRef.current?.updateBlock(block.uid, rendered);
        return updated;
      })
    );
  };

  const handleToggleCollapse = (blockUid: string) => {
    setBlocks((prev) =>
      prev.map((b) => (b.uid === blockUid ? { ...b, collapsed: !b.collapsed } : b))
    );
  };

  const handleRemoveBlock = (blockUid: string) => {
    setBlocks((prev) => prev.filter((b) => b.uid !== blockUid));
    canvasRef.current?.removeBlock(blockUid);
  };

  const handleClearCanvas = () => {
    setBlocks([]);
    canvasRef.current?.clear();
  };

  const copyText = useCallback(async (uppercase: boolean) => {
    const plain = canvasRef.current?.getPlainText() || '';
    if (!plain) return;
    const output = uppercase ? plain.toUpperCase() : plain;
    try {
      await navigator.clipboard.writeText(output);
      setCopiedMode(uppercase ? 'upper' : 'normal');
      window.setTimeout(() => setCopiedMode('none'), 1800);
    } catch {
      // Fallback silencioso
    }
  }, []);

  const exportFhir = useCallback(
    async (downloadFile: boolean) => {
      if (blocks.length === 0) return;
      const bundle = buildFhirBundleFromBlocks(blocks);
      const jsonStr = JSON.stringify(bundle, null, 2);
      if (downloadFile) {
        const blob = new Blob([jsonStr], { type: 'application/fhir+json;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${bundle.id}.fhir.json`;
        a.click();
        URL.revokeObjectURL(url);
      }
      try {
        await navigator.clipboard.writeText(jsonStr);
        setCopiedMode('fhir');
        window.setTimeout(() => setCopiedMode('none'), 1800);
      } catch {
        // Fallback silencioso si el navegador restringe portapapeles
      }
    },
    [blocks]
  );

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.altKey && e.key.toLowerCase() === 'm') {
        e.preventDefault();
        void copyText(true);
      } else if (e.altKey && e.key.toLowerCase() === 'f') {
        e.preventDefault();
        void exportFhir(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [copyText, exportFhir]);

  const handlePrint = async () => {
    syncPrintSnapshot();
    if (useWatermark && watermarkImgRef.current?.decode) {
      try {
        await watermarkImgRef.current.decode();
      } catch {
        // Si ya fue decodificado o falla en entorno jsdom, continuar
      }
    }
    window.setTimeout(() => window.print(), 80);
  };

  return (
    <>
      <div className={`${styles.shell} no-print`}>
        <HeaderBar
          isOnline={isOnline}
          copiedMode={copiedMode}
          activeBlockCount={blocks.length}
          overrideCount={overrideCount}
          showEditor={isDevEditorEnabled}
          onClearCanvas={handleClearCanvas}
          onCopyNormal={() => void copyText(false)}
          onCopyUpper={() => void copyText(true)}
          onExportFhir={(dl) => void exportFhir(dl)}
          onPrint={() => void handlePrint()}
        />

        <main className={styles.twoColumns}>
          <div className={styles.leftColumn}>
            <CatalogPickerPane itemsByType={itemsByType} onInsertItem={handleInsertItem} />
            <ActiveVariablesPane
              blocks={blocks}
              policy={policy}
              onChangeVariable={handleChangeVariable}
              onToggleCollapse={handleToggleCollapse}
              onRemoveBlock={handleRemoveBlock}
            />
          </div>

          <RichClinicalCanvas
            ref={canvasRef}
            fontSizePt={fontSizePt}
            useWatermark={useWatermark}
            onChangeFontSize={setFontSizePt}
            onToggleWatermark={setUseWatermark}
            onContentChange={syncPrintSnapshot}
          />
        </main>
      </div>

      <div
        className="print-area"
        style={{ ['--print-font-size' as string]: fontSizePt }}
      >
        {useWatermark && (
          <img
            ref={watermarkImgRef}
            className="print-watermark-img"
            src="./marca_agua/Plantilla_Verum.svg"
            loading="eager"
            decoding="sync"
            alt=""
          />
        )}
        <table className="print-table">
          <thead>
            <tr>
              <td>
                <div className="print-header-space" />
              </td>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <div
                  className="print-clinical-body"
                  dangerouslySetInnerHTML={{ __html: printHtml }}
                />
              </td>
            </tr>
          </tbody>
          <tfoot>
            <tr>
              <td>
                <div className="print-footer-space" />
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </>
  );
}
