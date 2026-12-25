import { CATALOG_TYPES } from '../data/clinicalCatalogs';
import type { CatalogItem, CatalogTypeId } from '../types/autotext';

export const CATALOG_OVERRIDES_STORAGE_KEY = 'autotext_v14_custom_overrides';

export interface CatalogOverridesPayload {
  schemaVersion: string;
  updatedAt?: string;
  overrides: Record<string, CatalogItem>;
}

export function loadCatalogOverrides(): CatalogOverridesPayload | null {
  try {
    const raw = window.localStorage.getItem(CATALOG_OVERRIDES_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<CatalogOverridesPayload>;
    if (!parsed || typeof parsed.overrides !== 'object' || parsed.overrides === null) {
      return null;
    }
    return {
      schemaVersion: typeof parsed.schemaVersion === 'string' ? parsed.schemaVersion : '14.2-overrides',
      updatedAt: parsed.updatedAt,
      overrides: parsed.overrides,
    };
  } catch {
    return null;
  }
}

export function applyCatalogOverrides(
  baseMap: Record<CatalogTypeId, CatalogItem[]>,
  payload: CatalogOverridesPayload | null
): { map: Record<CatalogTypeId, CatalogItem[]>; overrideCount: number } {
  const cloned = {} as Record<CatalogTypeId, CatalogItem[]>;
  for (const ct of CATALOG_TYPES) {
    cloned[ct.id] = (baseMap[ct.id] || []).slice();
  }

  if (!payload || !payload.overrides) {
    return { map: cloned, overrideCount: 0 };
  }

  let overrideCount = 0;
  for (const item of Object.values(payload.overrides)) {
    if (!item || !item.catalogType || !item.id || !item.label || typeof item.body !== 'string') {
      continue;
    }
    const list = cloned[item.catalogType];
    if (!list) continue;
    const existingIndex = list.findIndex((entry) => entry.id === item.id);
    if (existingIndex >= 0) {
      list[existingIndex] = item;
    } else {
      list.push(item);
    }
    overrideCount += 1;
  }

  return { map: cloned, overrideCount };
}
