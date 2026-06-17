/**
 * Simplified Search Hook for Starter Template
 *
 * A clean, minimal search hook that provides:
 * - Query state management
 * - Results, pagination, and loading states
 * - Filter and sort support
 * - Aggregations for faceted search
 * - Composable retriever strategies (search modes)
 * - Error handling
 *
 * For the full-featured version, see useSearch.ts
 */

import { useState, useCallback, useEffect, useMemo } from 'react';
import { searchConfig, getFieldBoosts } from '../config/searchConfig';
import {
  strategyToApi,
  LEGACY_SEARCH_TYPE_STRATEGIES,
  type ApiRetrieverStrategy,
  type RetrieverStrategy,
} from '../config/searchStrategy';

export interface SearchHit {
  id: string;
  score: number;
  source: Record<string, unknown>;
  highlight?: Record<string, string[]>;
}

export interface AggregationBucket {
  key: string;
  doc_count: number;
}

export interface SearchFilters {
  [key: string]: unknown;
}

/** Overrides for search() to avoid stale-closure issues when called right after state setters */
export interface SearchOverrides {
  query?: string;
  filters?: SearchFilters;
  page?: number;
  /** Composable retriever recipe — preferred over searchType */
  strategy?: ApiRetrieverStrategy;
  /** Legacy fallback when strategy is omitted */
  searchType?: string;
  sortBy?: string | null;
  sortDir?: 'asc' | 'desc';
}

export interface UseSearchOptions {
  initialQuery?: string;
  pageSize?: number;
  autoSearch?: boolean;
  apiUrl?: string;
  facets?: Array<{ field: string; size?: number }>;
  /** Static retriever strategy (use getStrategy for mode-driven search pages) */
  strategy?: ApiRetrieverStrategy;
  /** Resolve strategy for the active search mode (from searchConfig.searchModes) */
  getStrategy?: () => ApiRetrieverStrategy | undefined;
  /** Legacy search_type when no strategy is resolved */
  searchType?: string;
  /** Request raw ES query body in response (for Query Inspector) */
  includeQuery?: boolean;
}

export interface UseSearchResult {
  query: string;
  results: SearchHit[];
  total: number;
  page: number;
  totalPages: number;
  loading: boolean;
  error: string | null;
  warnings: string[];
  aggregations: Record<string, AggregationBucket[]>;
  tookMs: number | null;
  esQuery: Record<string, unknown> | null;
  filters: SearchFilters;
  sortBy: string | null;
  sortDir: 'asc' | 'desc';
  setQuery: (query: string) => void;
  search: (overrides?: SearchOverrides) => Promise<void>;
  setPage: (page: number) => void;
  setFilter: (field: string, value: unknown) => void;
  setSort: (field: string | null, dir?: 'asc' | 'desc') => void;
  clearFilters: () => void;
  reset: () => void;
}

function resolveApiStrategy(
  strategy?: ApiRetrieverStrategy,
  searchType?: string,
): ApiRetrieverStrategy {
  if (strategy) {
    return strategy;
  }
  const legacy = searchType ? LEGACY_SEARCH_TYPE_STRATEGIES[searchType] : undefined;
  if (legacy) {
    return strategyToApi(legacy, searchConfig);
  }
  return strategyToApi(
    LEGACY_SEARCH_TYPE_STRATEGIES.keyword as RetrieverStrategy,
    searchConfig,
  );
}

async function readSearchError(response: Response): Promise<string> {
  const fallback = `Search failed (${response.status})`;
  try {
    const data = await response.json();
    if (typeof data.detail === 'string') {
      return data.detail;
    }
    if (data.detail) {
      return JSON.stringify(data.detail);
    }
  } catch {
    // ignore JSON parse errors
  }
  return fallback;
}

export function useSearchSimple(options: UseSearchOptions = {}): UseSearchResult {
  const {
    initialQuery = '',
    pageSize = 12,
    autoSearch = false,
    apiUrl = '',
    facets: facetsProp,
    strategy: strategyOption,
    getStrategy,
    searchType = 'keyword',
    includeQuery = true,
  } = options;

  const defaultStrategy = useMemo(
    () => resolveApiStrategy(strategyOption, searchType),
    [strategyOption, searchType],
  );

  const resolvedFacets = useMemo(() => {
    const raw = facetsProp ?? searchConfig.facets ?? [];
    return raw.map(f => ({ field: f.field, size: f.size ?? 20 }));
  }, [facetsProp]);

  const [query, setQuery] = useState(initialQuery);
  const [results, setResults] = useState<SearchHit[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPageState] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [aggregations, setAggregations] = useState<Record<string, AggregationBucket[]>>({});
  const [tookMs, setTookMs] = useState<number | null>(null);
  const [esQuery, setEsQuery] = useState<Record<string, unknown> | null>(null);
  const [filters, setFilters] = useState<SearchFilters>({});
  const [sortBy, setSortBy] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');

  const search = useCallback(async (overrides?: SearchOverrides) => {
    const effectiveQuery = overrides?.query ?? query;
    const effectiveFilters = overrides?.filters ?? filters;
    const effectivePage = overrides?.page ?? page;
    const effectiveStrategy = overrides?.strategy
      ?? getStrategy?.()
      ?? (overrides?.searchType
        ? resolveApiStrategy(undefined, overrides.searchType)
        : defaultStrategy);
    const effectiveSortBy = overrides?.sortBy !== undefined ? overrides.sortBy : sortBy;
    const effectiveSortDir = overrides?.sortDir ?? sortDir;

    setLoading(true);
    setError(null);
    setWarnings([]);

    try {
      const activeFilters = Object.keys(effectiveFilters).length > 0 ? effectiveFilters : undefined;
      const fieldBoosts = getFieldBoosts();

      const response = await fetch(`${apiUrl}/api/search`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: effectiveQuery,
          page: effectivePage,
          page_size: pageSize,
          filters: activeFilters,
          sort_by: effectiveSortBy || undefined,
          sort_dir: effectiveSortDir,
          strategy: effectiveStrategy,
          field_boosts: fieldBoosts,
          include_query: includeQuery,
          facets: resolvedFacets.length > 0 ? resolvedFacets : undefined,
        }),
      });

      if (!response.ok) {
        throw new Error(await readSearchError(response));
      }

      const data = await response.json();

      setResults(data.hits || []);
      setTotal(data.total || 0);
      setTotalPages(data.total_pages || 0);
      setAggregations(data.aggregations || {});
      setTookMs(data.took_ms ?? null);
      setEsQuery(includeQuery ? (data.es_query ?? null) : null);
      setWarnings(Array.isArray(data.warnings) ? data.warnings : []);
      setPageState(data.page || 1);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Search failed';
      setError(message);
      setResults([]);
      setTotal(0);
      setTotalPages(0);
      setEsQuery(null);
      setWarnings([]);
    } finally {
      setLoading(false);
    }
  }, [
    query,
    page,
    pageSize,
    filters,
    sortBy,
    sortDir,
    apiUrl,
    resolvedFacets,
    getStrategy,
    defaultStrategy,
    includeQuery,
  ]);

  const setPage = useCallback((newPage: number) => {
    setPageState(newPage);
  }, []);

  const setFilter = useCallback((field: string, value: unknown) => {
    setFilters(prev => {
      const next = { ...prev };
      if (value === undefined || value === null || value === '') {
        delete next[field];
      } else {
        next[field] = value;
      }
      return next;
    });
    setPageState(1);
  }, []);

  const setSort = useCallback((field: string | null, dir: 'asc' | 'desc' = 'desc') => {
    setSortBy(field);
    setSortDir(dir);
    setPageState(1);
  }, []);

  const clearFilters = useCallback(() => {
    setFilters({});
    setSortBy(null);
    setSortDir('desc');
    setPageState(1);
  }, []);

  const reset = useCallback(() => {
    setQuery('');
    setResults([]);
    setTotal(0);
    setPageState(1);
    setTotalPages(0);
    setError(null);
    setWarnings([]);
    setAggregations({});
    setTookMs(null);
    setEsQuery(null);
    setFilters({});
    setSortBy(null);
    setSortDir('desc');
  }, []);

  useEffect(() => {
    if (autoSearch) {
      search();
    }
  }, [autoSearch, filters, sortBy, sortDir, page, search]);

  return {
    query,
    results,
    total,
    page,
    totalPages,
    loading,
    error,
    warnings,
    aggregations,
    tookMs,
    esQuery,
    filters,
    sortBy,
    sortDir,
    setQuery,
    search,
    setPage,
    setFilter,
    setSort,
    clearFilters,
    reset,
  };
}

export default useSearchSimple;
