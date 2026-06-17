/**
 * Simplified Search Page for Starter Template
 * 
 * A clean, minimal search page with:
 * - Search bar with suggestions
 * - Results grid with product cards
 * - Faceted filter sidebar
 * - Pagination
 * - OTel click tracking
 * - Query Inspector (collapsible ES query / retriever explorer)
 * - Search copilot (intent-routed slide-in chat) when searchConfig.copilot.enabled
 * - Unconfigured index detection with warning banner
 * 
 * Removed features (see SearchPage.tsx for full version):
 * - Lab Mode / Ranking Pipeline
 * - Personalization UI
 * - Query Rules editing
 * - Demo Query Pills
 * - Position Delta tracking
 * - Resizable sidebar panel
 */

import type { ReactNode } from 'react';
import { useCallback, useState, useEffect, useMemo } from 'react';
import { recordClickEvent } from '../otel';
import {
  EuiFlexGroup,
  EuiFlexItem,
  EuiSpacer,
  EuiText,
  EuiCallOut,
  EuiPagination,
  EuiLoadingSpinner,
  EuiEmptyPrompt,
  EuiTitle,
  EuiPanel,
  EuiFacetGroup,
  EuiFacetButton,
  EuiFieldSearch,
  EuiButton,
  EuiButtonIcon,
  EuiCode,
  EuiAccordion,
  EuiLink,
  EuiSelect,
  EuiBadge,
  EuiToolTip,
} from '@elastic/eui';
import { SearchResultCard } from '../components/search/SearchResultCard';
import { QueryInspector } from '../components/search/QueryInspector';
import { SearchResultDetailView, type ResultDetailPresentation } from '../components/search/resultViewers';
import {
  CollapsedFacetRail,
  CopilotRouteModeSelector,
  DetectingIntentBanner,
  IntentBadge,
  SearchCopilotPanel,
} from '../components/search/copilot';
import { FacetedSearchLayout, SearchCopilotLayout } from '../layouts';
import { useSearchCopilot } from '../hooks/useSearchCopilot';
import { useProfileContext } from '../hooks/useProfileContext';
import { useProfile } from '../profiles';
import { collectClientContext } from '../services/collectClientContext';
import { useSearchSimple } from '../hooks/useSearchSimple';
import type { SearchHit } from '../hooks/useSearchSimple';
import { searchConfig } from '../config/searchConfig';
import type { SearchModeConfig, DemoPill } from '../config/searchConfig';
import { resolveStrategyForMode } from '../config/searchStrategy';

interface FieldsConfig {
  index: string;
  configured: boolean;
  fields: Array<{
    name: string;
    type: string;
    searchable: boolean;
    aggregatable: boolean;
    likely_purpose: string | null;
  }>;
  suggested_config: {
    searchFields: string[];
    display: Record<string, string>;
    facets: Array<{ field: string; label: string; size: number }>;
  } | null;
}

export interface SearchPageSimpleProps {
  /** Custom result card renderer. Replaces the default SearchResultCard. */
  renderResult?: (hit: SearchHit, options: { position: number; onClick: () => void; isConfigured: boolean }) => ReactNode;
  /** Custom detail view. Overrides the default flyout (ProductResultFlyout / GenericResultFlyout). */
  renderDetail?: (hit: SearchHit, onClose: () => void) => ReactNode;
  /** Default detail presentation when renderDetail is not set */
  detailPresentation?: ResultDetailPresentation;
  /** Custom empty state (before first search) */
  renderEmptyState?: () => ReactNode;
  /** Additional actions rendered in the header area (e.g., floating chat button) */
  headerActions?: ReactNode;
}

export function SearchPageSimple({
  renderResult,
  renderDetail,
  detailPresentation = 'flyout',
  renderEmptyState,
  headerActions,
}: SearchPageSimpleProps = {}) {
  // Search mode state
  const searchModes = searchConfig.searchModes ?? [];
  const hasMultipleModes = searchModes.length > 1;
  const [activeMode, setActiveMode] = useState<string>(searchModes[0]?.id ?? 'keyword');
  const activeModeConfig = searchModes.find(m => m.id === activeMode) ?? searchModes[0];

  const getStrategy = useMemo(
    () => () => resolveStrategyForMode(activeMode, searchConfig),
    [activeMode],
  );

  // Mode pills + shared agent pills (always shown when copilot is enabled)
  const copilotEnabledForPills = Boolean(searchConfig.copilot?.enabled);
  const modePills: DemoPill[] = searchConfig.demoPills?.[activeMode] ?? [];
  const agentPills: DemoPill[] = copilotEnabledForPills
    ? (searchConfig.demoPills?.agent ?? [])
    : [];
  const agentPillLabels = useMemo(
    () => new Set(agentPills.map((p) => p.label)),
    [agentPills],
  );
  const activePills: DemoPill[] = useMemo(() => {
    const seen = new Set<string>();
    const merged: DemoPill[] = [];
    for (const pill of [...modePills, ...agentPills]) {
      if (seen.has(pill.label)) continue;
      seen.add(pill.label);
      merged.push(pill);
    }
    return merged;
  }, [modePills, agentPills]);

  // Sort state (derive from config)
  const sortOptions = searchConfig.sortOptions ?? [];

  // Detail view state
  const [detailHit, setDetailHit] = useState<SearchHit | null>(null);

  const {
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
    setQuery,
    search,
    setPage,
    setFilter,
    setSort,
    sortBy,
    sortDir,
    clearFilters,
  } = useSearchSimple({
    pageSize: searchConfig.pageSize ?? 12,
    getStrategy,
    includeQuery: true,
  });

  const [searchInput, setSearchInput] = useState('');
  const [hasSearched, setHasSearched] = useState(false);
  const [fieldsConfig, setFieldsConfig] = useState<FieldsConfig | null>(null);
  const [fieldsLoading, setFieldsLoading] = useState(true);
  const [fieldsError, setFieldsError] = useState<string | null>(null);

  // Fetch field configuration on mount
  useEffect(() => {
    const fetchFieldsConfig = async () => {
      try {
        const response = await fetch(`/api/search/fields`);
        if (response.ok) {
          const data = await response.json();
          setFieldsConfig(data);
        } else if (response.status === 400) {
          // SEARCH_INDEX not configured
          setFieldsError('Search index not configured');
        } else {
          setFieldsError(`Failed to load field config: ${response.status}`);
        }
      } catch {
        setFieldsError('Could not connect to backend');
      } finally {
        setFieldsLoading(false);
      }
    };

    fetchFieldsConfig();
  }, []);

  // Determine if search is properly configured
  const isConfigured = fieldsConfig?.configured ?? true;

  const copilotConfig = searchConfig.copilot;
  const copilotEnabled = Boolean(copilotConfig?.enabled);
  const { profileId, isGuest, setProfile } = useProfile();
  const profileContext = useProfileContext();
  const [recentlyViewed, setRecentlyViewed] = useState<string[]>([]);

  const runSearch = useCallback((q: string) => {
    setSearchInput(q);
    setQuery(q);
    setHasSearched(true);
    search({ query: q });
  }, [setQuery, search]);

  const copilot = useSearchCopilot({
    enabled: copilotEnabled,
    onSearch: runSearch,
    contextProfile: copilotConfig?.contextProfile ?? 'default',
    getClientContext: useCallback((query: string) => collectClientContext({
      query,
      profileId: isGuest ? null : profileId,
      profileContext,
      recentlyViewed,
      activeFilters: Object.fromEntries(
        Object.entries(filters).map(([k, v]) => [k, String(v)]),
      ),
      selectedResultId: detailHit?.id ?? null,
    }), [isGuest, profileId, profileContext, recentlyViewed, filters, detailHit?.id]),
  });

  // Handle search submission (use overrides to avoid stale closure)
  const handleSearch = useCallback(() => {
    if (copilotEnabled) {
      void copilot.submitQuery(searchInput);
      return;
    }
    runSearch(searchInput);
  }, [copilotEnabled, copilot, searchInput, runSearch]);

  // Mode switching — re-run search with new mode
  const handleModeChange = useCallback((modeId: string) => {
    setActiveMode(modeId);
    const nextStrategy = resolveStrategyForMode(modeId, searchConfig);
    if (hasSearched) {
      search({ query: searchInput || query, strategy: nextStrategy });
    }
  }, [hasSearched, searchInput, query, search, searchModes]);

  // Demo pill click — set query and search (agent pills seed persona + recently viewed)
  const handlePillClick = useCallback((pill: DemoPill) => {
    if (pill.profileId) {
      setProfile(pill.profileId);
    }
    if (pill.recentlyViewed?.length) {
      setRecentlyViewed(pill.recentlyViewed);
    }
    if (copilotEnabled) {
      void copilot.submitQuery(pill.query, {
        profileId: pill.profileId ?? (isGuest ? null : profileId),
        recentlyViewed: pill.recentlyViewed ?? recentlyViewed,
      });
      return;
    }
    runSearch(pill.query);
  }, [copilotEnabled, copilot, runSearch, setProfile, isGuest, profileId, recentlyViewed]);

  // Sort change
  const selectedSort = sortBy ? `${sortBy}:${sortDir}` : '_score:desc';
  const handleSortChange = useCallback((e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value;
    const [field, dir] = value.split(':') as [string, 'asc' | 'desc'];
    const newSortBy = field === '_score' ? null : field;
    const newSortDir = dir ?? 'desc';
    setSort(newSortBy, newSortDir);
    search({ sortBy: newSortBy, sortDir: newSortDir });
  }, [setSort, search]);

  // Handle Enter key in search box
  const handleKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  }, [handleSearch]);

  // Handle result click with OTel tracking and detail view support
  const handleResultClick = useCallback((
    resultId: string,
    position: number,
    hit?: SearchHit,
  ) => {
    recordClickEvent(resultId, position, query, undefined, {
      brand: hit?.source?.brand as string,
      category: hit?.source?.category as string,
      price: hit?.source?.price as number,
      name: (hit?.source?.title ?? hit?.source?.name) as string,
    });
    if (hit) {
      setDetailHit(hit);
      const title = (hit.source?.title ?? hit.source?.name) as string | undefined;
      if (title) {
        setRecentlyViewed((prev) => {
          const next = [title, ...prev.filter((t) => t !== title)];
          return next.slice(0, 5);
        });
      }
    }
  }, [query]);

  // Render facet filters from aggregations
  const renderFacets = () => {
    // Don't show facets if not configured
    if (!isConfigured) return null;

    const facetConfigs = searchConfig.facets || [];
    
    return facetConfigs.map(facetConfig => {
      const buckets = aggregations[facetConfig.field] || [];
      if (buckets.length === 0) return null;

      const selectedValue = filters[facetConfig.field];

      return (
        <EuiPanel key={facetConfig.field} paddingSize="m" hasShadow={false} hasBorder>
          <EuiTitle size="xs">
            <h4>{facetConfig.label}</h4>
          </EuiTitle>
          <EuiSpacer size="s" />
          <EuiFacetGroup>
            {buckets.slice(0, 10).map(bucket => (
              <EuiFacetButton
                key={bucket.key}
                quantity={bucket.doc_count}
                isSelected={selectedValue === bucket.key}
                onClick={() => {
                  if (selectedValue === bucket.key) {
                    setFilter(facetConfig.field, null);
                  } else {
                    setFilter(facetConfig.field, bucket.key);
                  }
                  search();
                }}
              >
                {bucket.key}
              </EuiFacetButton>
            ))}
          </EuiFacetGroup>
        </EuiPanel>
      );
    });
  };

  // Render configuration warning banner
  const renderConfigWarning = () => {
    if (fieldsLoading || isConfigured) return null;

    return (
      <>
        <EuiCallOut
          title="Search needs configuration"
          color="warning"
          iconType="wrench"
        >
          <p>
            The search index <EuiCode>{fieldsConfig?.index || 'unknown'}</EuiCode> has fields 
            that don't match the expected structure. Results are shown in raw JSON format.
          </p>
          
          <EuiAccordion
            id="config-instructions"
            buttonContent="How to configure"
            paddingSize="m"
          >
            <EuiText size="s">
              <p><strong>Option 1: Use AI Assistant</strong></p>
              <p>
                Tell your AI coding assistant (Cursor/Claude Code):
              </p>
              <EuiCode>
                "Configure the search page for my index. Check /api/search/fields for the field mapping."
              </EuiCode>
              
              <EuiSpacer size="m" />
              
              <p><strong>Option 2: Manual Configuration</strong></p>
              <ol>
                <li>
                  Check available fields: <EuiLink href="/api/search/fields" target="_blank">
                    GET /api/search/fields
                  </EuiLink>
                </li>
                <li>
                  Edit <EuiCode>frontend/src/config/searchConfig.ts</EuiCode> to map your fields
                </li>
                <li>
                  Update <EuiCode>backend/app/routes/search_simple.py</EuiCode> search fields
                </li>
              </ol>

              {fieldsConfig?.suggested_config && (
                <>
                  <EuiSpacer size="m" />
                  <p><strong>Suggested Configuration:</strong></p>
                  <EuiCode language="json">
                    {JSON.stringify(fieldsConfig.suggested_config, null, 2)}
                  </EuiCode>
                </>
              )}
            </EuiText>
          </EuiAccordion>
        </EuiCallOut>
        <EuiSpacer size="l" />
      </>
    );
  };

  // Render ES connection error
  const renderConnectionError = () => {
    if (!fieldsError) return null;

    return (
      <>
        <EuiCallOut
          title="Elasticsearch not connected"
          color="danger"
          iconType="alert"
        >
          <p>{fieldsError}</p>
          <p>
            Run <EuiCode>./setup.sh</EuiCode> to configure Elasticsearch connection, 
            or check that the backend server is running.
          </p>
        </EuiCallOut>
        <EuiSpacer size="l" />
      </>
    );
  };

  const renderWarningsBanner = () => {
    if (!hasSearched || warnings.length === 0) return null;

    return (
      <>
        <EuiCallOut title="Search notice" color="warning" iconType="alert">
          <ul style={{ margin: 0, paddingLeft: '1.25rem' }}>
            {warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </EuiCallOut>
        <EuiSpacer size="m" />
      </>
    );
  };

  // Render results grid
  const renderResults = () => {
    if (loading) {
      return (
        <EuiFlexGroup justifyContent="center" alignItems="center" style={{ minHeight: 300 }}>
          <EuiLoadingSpinner size="xl" />
        </EuiFlexGroup>
      );
    }

    if (error) {
      return (
        <EuiCallOut title="Search Error" color="danger" iconType="error">
          {error}
        </EuiCallOut>
      );
    }

    if (!hasSearched) {
      if (renderEmptyState) {
        return renderEmptyState();
      }
      return (
        <EuiEmptyPrompt
          iconType="search"
          title={<h2>Start Searching</h2>}
          body={<p>Enter a search term to find products</p>}
        />
      );
    }

    if (results.length === 0) {
      return (
        <EuiEmptyPrompt
          iconType="search"
          title={<h2>No Results</h2>}
          body={<p>Try a different search term or clear filters</p>}
          actions={
            <EuiButton onClick={clearFilters}>Clear Filters</EuiButton>
          }
        />
      );
    }

    const pageSizeVal = searchConfig.pageSize ?? 12;

    return (
      <>
        <EuiFlexGroup wrap gutterSize="l">
          {results.map((hit, index) => {
            const pos = index + 1 + (page - 1) * pageSizeVal;
            const onClickResult = () => handleResultClick(hit.id, pos, hit);

            if (renderResult) {
              return (
                <EuiFlexItem key={hit.id} grow={false} style={{ width: 280 }}>
                  {renderResult(hit, { position: pos, onClick: onClickResult, isConfigured })}
                </EuiFlexItem>
              );
            }

            return (
              <EuiFlexItem key={hit.id} grow={false} style={{ width: isConfigured ? 280 : 350 }}>
                <SearchResultCard
                  source={hit.source}
                  id={hit.id}
                  score={hit.score}
                  highlight={hit.highlight}
                  position={pos}
                  searchQuery={query}
                  forceGenericMode={!isConfigured}
                  onClick={() => onClickResult()}
                />
              </EuiFlexItem>
            );
          })}
        </EuiFlexGroup>
        
        {totalPages > 1 && (
          <>
            <EuiSpacer size="xl" />
            <EuiFlexGroup justifyContent="center">
              <EuiPagination
                pageCount={totalPages}
                activePage={page - 1}
                onPageClick={(pageIndex) => {
                  const newPage = pageIndex + 1;
                  setPage(newPage);
                  search({ page: newPage });
                }}
              />
            </EuiFlexGroup>
          </>
        )}
      </>
    );
  };

  const pageTitle = `${searchConfig.pageTitle ?? 'Search'}${!isConfigured ? ' (Unconfigured)' : ''}`;

  const modeToolbar = hasMultipleModes ? (
    <>
      <EuiFlexGroup gutterSize="xs" alignItems="center">
        {searchModes.map((mode: SearchModeConfig) => (
          <EuiFlexItem key={mode.id} grow={false}>
            <EuiToolTip content={mode.tooltip}>
              <EuiButtonIcon
                iconType={mode.icon}
                aria-label={mode.label}
                color={activeMode === mode.id ? 'primary' : 'text'}
                display={activeMode === mode.id ? 'fill' : 'empty'}
                onClick={() => handleModeChange(mode.id)}
                isDisabled={copilot.isCopilotActive}
              />
            </EuiToolTip>
          </EuiFlexItem>
        ))}
      </EuiFlexGroup>
      <EuiSpacer size="s" />
    </>
  ) : undefined;

  const searchBarRow = (
    <EuiFlexGroup>
      <EuiFlexItem>
        <EuiFieldSearch
          placeholder={activeModeConfig?.placeholder ?? 'Search...'}
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
          onKeyDown={handleKeyDown}
          fullWidth
          isClearable
          disabled={copilot.isSubmitting || copilot.isCopilotActive}
        />
      </EuiFlexItem>
      <EuiFlexItem grow={false}>
        <EuiButton
          fill
          onClick={handleSearch}
          isLoading={loading || copilot.isSubmitting}
          isDisabled={copilot.isCopilotActive}
        >
          Search
        </EuiButton>
      </EuiFlexItem>
    </EuiFlexGroup>
  );

  const demoPills = activePills.length > 0 ? (
    <>
      <EuiSpacer size="s" />
      <EuiFlexGroup gutterSize="xs" wrap>
        {activePills.map((pill) => {
          const isAgentPill = agentPillLabels.has(pill.label);
          return (
          <EuiFlexItem key={pill.label} grow={false}>
            <EuiBadge
              color={isAgentPill ? 'accent' : 'hollow'}
              iconType={isAgentPill ? 'discuss' : undefined}
              onClick={() => handlePillClick(pill)}
              onClickAriaLabel={isAgentPill ? `Ask assistant: ${pill.query}` : `Search: ${pill.query}`}
              style={{ cursor: copilot.isCopilotActive ? 'not-allowed' : 'pointer', opacity: copilot.isCopilotActive ? 0.5 : 1 }}
            >
              {pill.label}
            </EuiBadge>
          </EuiFlexItem>
          );
        })}
      </EuiFlexGroup>
    </>
  ) : undefined;

  const resultsHeaderRow = (hasSearched || loading) && !error ? (
    <EuiFlexGroup justifyContent="spaceBetween" alignItems="center" gutterSize="s" responsive={false}>
      <EuiFlexItem grow={false}>
        <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
          <EuiFlexItem grow={false}>
            <EuiText size="s" color="subdued">
              {loading ? (
                <p>Searching…</p>
              ) : total > 0 ? (
                <p>
                  Found <strong>{total.toLocaleString()}</strong> results
                  {tookMs !== null && <> in {tookMs}ms</>}
                  {!isConfigured && <> (showing raw JSON)</>}
                </p>
              ) : (
                <p>No results found</p>
              )}
            </EuiText>
          </EuiFlexItem>
          {copilotEnabled && copilot.lastDetection && (
            <EuiFlexItem grow={false}>
              <IntentBadge detection={copilot.lastDetection} />
            </EuiFlexItem>
          )}
        </EuiFlexGroup>
      </EuiFlexItem>
      <EuiFlexItem grow={false}>
        <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
          <EuiFlexItem grow={false}>
            <QueryInspector
              query={esQuery}
              results={results}
              total={total}
              tookMs={tookMs}
              loading={loading}
              mode="popover"
              popoverPosition="downRight"
            />
          </EuiFlexItem>
          {sortOptions.length > 0 && (
            <EuiFlexItem grow={false}>
              <EuiSelect
                compressed
                value={selectedSort}
                onChange={handleSortChange}
                options={sortOptions.map((opt) => ({
                  value: `${opt.field}:${opt.direction}`,
                  text: opt.label,
                }))}
                aria-label="Sort results"
                disabled={copilot.isCopilotActive}
              />
            </EuiFlexItem>
          )}
        </EuiFlexGroup>
      </EuiFlexItem>
    </EuiFlexGroup>
  ) : undefined;

  const detailPanel = detailHit ? (
    renderDetail
      ? renderDetail(detailHit, () => setDetailHit(null))
      : (
        <SearchResultDetailView
          hit={detailHit}
          onClose={() => setDetailHit(null)}
          isConfigured={isConfigured}
          presentation={detailPresentation}
        />
      )
  ) : undefined;

  const combinedHeaderActions = (
    <EuiFlexGroup gutterSize="s" alignItems="center" responsive={false}>
      {copilotEnabled && (
        <EuiFlexItem grow={false}>
          <CopilotRouteModeSelector
            routeMode={copilot.routeMode}
            onChange={copilot.setRouteMode}
          />
        </EuiFlexItem>
      )}
      {headerActions && <EuiFlexItem grow={false}>{headerActions}</EuiFlexItem>}
    </EuiFlexGroup>
  );

  const greyedChromeStyle = copilot.isCopilotActive
    ? { opacity: 0.45, pointerEvents: 'none' as const, transition: 'opacity 300ms ease' }
    : undefined;

  if (copilotEnabled && copilot.isSplit && copilotConfig) {
    return (
      <>
        <SearchCopilotLayout
          isSplit
          resultsPanel={(
            <div style={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
              <EuiTitle size="xs">
                <h2 style={{ margin: '0 0 8px' }}>{pageTitle}</h2>
              </EuiTitle>
              <div style={greyedChromeStyle}>
                {modeToolbar}
                {searchBarRow}
                {demoPills}
                {renderWarningsBanner()}
                <EuiSpacer size="m" />
              </div>
              {resultsHeaderRow}
              <EuiSpacer size="s" />
              <div style={{ flex: 1, minHeight: 0, display: 'flex', gap: 8, overflow: 'hidden' }}>
                {isConfigured && (
                  <CollapsedFacetRail
                    facetConfigs={searchConfig.facets ?? []}
                    aggregations={aggregations}
                    filters={filters}
                    onFilterClick={(field, value) => {
                      setFilter(field, value);
                      search();
                    }}
                  />
                )}
                <div style={{ flex: 1, minHeight: 0, overflow: 'auto' }}>
                  {renderResults()}
                </div>
              </div>
            </div>
          )}
          chatPanel={(
            <SearchCopilotPanel
              config={copilotConfig}
              sessionKey={copilot.chatSessionKey}
              autoMessage={copilot.autoMessage}
              onAutoMessageSent={copilot.clearAutoMessage}
              onExit={copilot.exitCopilot}
              activeQuery={query}
              contextEnabled={copilot.contextEnabled}
              onContextEnabledChange={copilot.setContextEnabled}
              contextCards={copilot.contextCards}
              contextAssembled={copilot.contextAssembled}
              contextStatus={copilot.contextStatus}
              contextLastRequest={copilot.contextLastRequest}
            />
          )}
        />
        {detailPanel}
      </>
    );
  }

  return (
    <FacetedSearchLayout
      title={pageTitle}
      headerActions={combinedHeaderActions}
      banners={(
        <>
          {renderConnectionError()}
          {renderConfigWarning()}
          {renderWarningsBanner()}
          {copilotEnabled && copilot.isDetecting && <DetectingIntentBanner />}
        </>
      )}
      toolbar={modeToolbar}
      searchBar={searchBarRow}
      pills={demoPills}
      resultsHeader={resultsHeaderRow}
      sidebar={isConfigured ? (
        <EuiFlexGroup direction="column" gutterSize="m">
          {renderFacets()}
        </EuiFlexGroup>
      ) : null}
      results={renderResults()}
      detailPanel={detailPanel}
    />
  );
}

export default SearchPageSimple;
