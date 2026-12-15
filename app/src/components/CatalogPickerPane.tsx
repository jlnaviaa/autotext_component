import { useMemo, useState } from 'react';
import { Plus, Search, X } from 'lucide-react';
import {
  CATALOG_BADGE_BY_ID,
  CATALOG_TYPES,
  QUICK_FILTERS,
  SITE_SECTION_FILTERS,
  SITE_SECTION_LABEL_BY_ID,
  type QuickFilterId,
} from '../data/clinicalCatalogs';
import type { CatalogItem, CatalogTypeId, SiteSectionId } from '../types/autotext';
import { normalizeSearchText } from '../utils/templateEngine';
import styles from './CatalogPickerPane.module.css';

interface CatalogPickerPaneProps {
  itemsByType: Record<CatalogTypeId, CatalogItem[]>;
  onInsertItem: (item: CatalogItem) => void;
}

export function CatalogPickerPane({ itemsByType, onInsertItem }: CatalogPickerPaneProps) {
  const [activeFilter, setActiveFilter] = useState<QuickFilterId>('all');
  const [activeSiteSection, setActiveSiteSection] = useState<SiteSectionId | null>(null);
  const [query, setQuery] = useState('');

  const allItemsOrdered = useMemo(() => {
    const out: CatalogItem[] = [];
    for (const ct of CATALOG_TYPES) {
      const list = itemsByType[ct.id] || [];
      out.push(...list);
    }
    return out;
  }, [itemsByType]);

  const scopedItems = useMemo(() => {
    if (activeSiteSection) {
      return allItemsOrdered.filter((it) => it.siteSection === activeSiteSection);
    }
    const filterMeta = QUICK_FILTERS.find((f) => f.id === activeFilter);
    if (!filterMeta || !filterMeta.catalogs) return allItemsOrdered;
    const allowed = new Set<CatalogTypeId>(filterMeta.catalogs);
    return allItemsOrdered.filter((it) => allowed.has(it.catalogType));
  }, [allItemsOrdered, activeFilter, activeSiteSection]);

  const filteredItems = useMemo(() => {
    const tokens = normalizeSearchText(query)
      .split(/\s+/)
      .filter(Boolean);
    if (tokens.length === 0) return scopedItems;

    return scopedItems.filter((item) => {
      const badge = CATALOG_BADGE_BY_ID[item.catalogType] || '';
      const siteLabel = item.siteSection ? SITE_SECTION_LABEL_BY_ID[item.siteSection] || '' : '';
      const haystack = normalizeSearchText(
        `${item.label} ${item.group || ''} ${badge} ${siteLabel} ${item.id} ${item.body}`
      );
      return tokens.every((tok) => haystack.includes(tok));
    });
  }, [scopedItems, query]);

  const handleSelectQuickFilter = (qfId: QuickFilterId) => {
    setActiveSiteSection(null);
    setActiveFilter(qfId);
  };

  const handleToggleSiteSection = (secId: SiteSectionId) => {
    setActiveFilter('all');
    setActiveSiteSection((prev) => (prev === secId ? null : secId));
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && filteredItems.length > 0) {
      e.preventDefault();
      onInsertItem(filteredItems[0]);
    } else if (e.key === 'Escape' && query) {
      e.preventDefault();
      setQuery('');
    }
  };

  return (
    <section className={styles.pane} aria-label="Buscador clínico unificado">
      <div className={styles.toolbar}>
        <div className={styles.searchWrap}>
          <Search size={15} color="var(--text-muted)" />
          <input
            type="search"
            className={styles.searchInput}
            placeholder="Buscar en todo (ej. adulto, catarata, H401, fórmula, alarma) y pulsar Enter o clic..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            aria-label="Buscador global de plantillas clínicas"
          />
          {query && (
            <button
              type="button"
              className={styles.clearSearchBtn}
              onClick={() => setQuery('')}
              title="Limpiar búsqueda (Esc)"
              aria-label="Limpiar búsqueda"
            >
              <X size={13} />
            </button>
          )}
        </div>

        <div className={styles.pillsRow} role="tablist" aria-label="Etapas clínicas rápidas">
          {QUICK_FILTERS.map((qf) => {
            const isActive = !activeSiteSection && activeFilter === qf.id;
            return (
              <button
                key={qf.id}
                type="button"
                role="tab"
                aria-selected={isActive}
                title={qf.description}
                className={`${styles.pillBtn} ${isActive ? styles.pillBtnActive : ''}`}
                onClick={() => handleSelectQuickFilter(qf.id)}
              >
                {qf.label}
              </button>
            );
          })}
          <span className={styles.countHint}>{filteredItems.length}</span>
        </div>

        <div className={styles.sitesRow} role="group" aria-label="Secciones cotidianas de Google Sites">
          <span className={styles.sitesLabel}>Sites:</span>
          {SITE_SECTION_FILTERS.map((sec) => {
            const isActive = activeSiteSection === sec.id;
            return (
              <button
                key={sec.id}
                type="button"
                aria-pressed={isActive}
                title={sec.description}
                className={`${styles.sitePillBtn} ${isActive ? styles.sitePillBtnActive : ''}`}
                onClick={() => handleToggleSiteSection(sec.id)}
              >
                {sec.label}
              </button>
            );
          })}
        </div>
      </div>

      <div className={styles.results}>
        {filteredItems.length === 0 ? (
          <div className={styles.empty}>
            Sin coincidencias. Prueba otro término o cambia el filtro a <strong>Todos</strong>.
          </div>
        ) : (
          filteredItems.map((item) => {
            const badge = CATALOG_BADGE_BY_ID[item.catalogType] || item.group || '';
            return (
              <button
                key={`${item.catalogType}_${item.id}`}
                type="button"
                className={styles.itemRowBtn}
                onClick={() => onInsertItem(item)}
                title={`Clic para insertar: ${item.label}`}
              >
                <div className={styles.itemInfo}>
                  <div className={styles.itemTitleLine}>
                    <span className={styles.badge}>{badge}</span>
                    <span className={styles.itemLabel}>{item.label}</span>
                  </div>
                  <span className={styles.itemMeta}>
                    {item.group ? `${item.group} · ` : ''}
                    {item.variables.length > 0
                      ? `${item.variables.length} variable(s)`
                      : 'Texto directo'}
                  </span>
                </div>
                <span className={styles.insertChip} aria-hidden="true">
                  <Plus size={13} />
                  Insertar
                </span>
              </button>
            );
          })
        )}
      </div>
    </section>
  );
}
