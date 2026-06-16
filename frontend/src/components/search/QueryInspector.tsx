import { useState, useCallback, useMemo, type CSSProperties, type PointerEvent as ReactPointerEvent } from 'react';
import {
  EuiButton,
  EuiButtonEmpty,
  EuiButtonIcon,
  EuiButtonGroup,
  EuiModal,
  EuiModalHeader,
  EuiModalHeaderTitle,
  EuiModalBody,
  EuiModalFooter,
  EuiCodeBlock,
  EuiFlexGroup,
  EuiFlexItem,
  EuiText,
  EuiIcon,
  EuiCopy,
  EuiBadge,
  EuiSpacer,
  EuiCallOut,
  EuiPanel,
  EuiToolTip,
  EuiPopover,
  EuiPopoverTitle,
  EuiTabs,
  EuiTab,
} from '@elastic/eui';
import { JsonTreeView } from '../common/JsonTreeView';

export interface QueryInspectorHit {
  id: string;
  score: number;
  source: Record<string, unknown>;
  highlight?: Record<string, string[]> | null;
}

interface QueryInspectorProps {
  /** Elasticsearch query body from es_query response field */
  query: Record<string, unknown> | null;
  /** Current page of search hits */
  results?: QueryInspectorHit[] | null;
  total?: number;
  tookMs?: number | null;
  loading?: boolean;
  /**
   * popover — subtle icon, technical details on demand (default, production UI)
   * inline  — collapsible panel (demo / lab layouts)
   * compact — card with View Query button
   */
  mode?: 'popover' | 'inline' | 'compact';
  /** Popover anchor position */
  popoverPosition?: 'downRight' | 'downLeft' | 'downCenter' | 'upRight' | 'upLeft';
}

type ViewMode = 'tree' | 'raw';
type InspectorTab = 'query' | 'results';

const POPOVER_SIZE_STORAGE_KEY = 'query-inspector-popover-size';
const POPOVER_DEFAULT_SIZE = { width: 480, height: 360 };
const POPOVER_MIN_SIZE = { width: 320, height: 200 };

function loadPopoverSize(): { width: number; height: number } {
  try {
    const raw = localStorage.getItem(POPOVER_SIZE_STORAGE_KEY);
    if (!raw) return POPOVER_DEFAULT_SIZE;
    const parsed = JSON.parse(raw) as { width?: number; height?: number };
    return {
      width: Math.max(POPOVER_MIN_SIZE.width, parsed.width ?? POPOVER_DEFAULT_SIZE.width),
      height: Math.max(POPOVER_MIN_SIZE.height, parsed.height ?? POPOVER_DEFAULT_SIZE.height),
    };
  } catch {
    return POPOVER_DEFAULT_SIZE;
  }
}

function savePopoverSize(size: { width: number; height: number }) {
  try {
    localStorage.setItem(POPOVER_SIZE_STORAGE_KEY, JSON.stringify(size));
  } catch {
    // ignore quota errors
  }
}

function clampPopoverSize(width: number, height: number) {
  const maxWidth = Math.floor(window.innerWidth * 0.92);
  const maxHeight = Math.floor(window.innerHeight * 0.8);
  return {
    width: Math.min(maxWidth, Math.max(POPOVER_MIN_SIZE.width, Math.round(width))),
    height: Math.min(maxHeight, Math.max(POPOVER_MIN_SIZE.height, Math.round(height))),
  };
}

type PopoverAnchor = NonNullable<QueryInspectorProps['popoverPosition']>;

function getResizeHandleConfig(anchor: PopoverAnchor) {
  const opensBelow = anchor.startsWith('down');
  const anchorRight = anchor === 'downRight' || anchor === 'upRight';

  if (opensBelow) {
    return anchorRight
      ? { corner: 'bottom-left' as const, cursor: 'nesw-resize' as const, fixedWidthEdge: 'right' as const, fixedHeightEdge: 'top' as const }
      : { corner: 'bottom-right' as const, cursor: 'nwse-resize' as const, fixedWidthEdge: 'left' as const, fixedHeightEdge: 'top' as const };
  }

  return anchorRight
    ? { corner: 'top-left' as const, cursor: 'nwse-resize' as const, fixedWidthEdge: 'right' as const, fixedHeightEdge: 'bottom' as const }
    : { corner: 'top-right' as const, cursor: 'nesw-resize' as const, fixedWidthEdge: 'left' as const, fixedHeightEdge: 'bottom' as const };
}

function useCornerResize(
  anchor: PopoverAnchor,
  size: { width: number; height: number },
  onSizeChange: (size: { width: number; height: number }) => void,
) {
  const config = getResizeHandleConfig(anchor);

  const onPointerDown = useCallback(
    (event: ReactPointerEvent<HTMLDivElement>) => {
      event.preventDefault();
      event.stopPropagation();

      const startX = event.clientX;
      const startY = event.clientY;
      const startSize = size;
      const target = event.currentTarget;
      target.setPointerCapture(event.pointerId);

      const onPointerMove = (moveEvent: PointerEvent) => {
        const deltaX = moveEvent.clientX - startX;
        const deltaY = moveEvent.clientY - startY;

        let width = startSize.width;
        let height = startSize.height;

        if (config.fixedWidthEdge === 'right') {
          width = startSize.width - deltaX;
        } else {
          width = startSize.width + deltaX;
        }

        if (config.fixedHeightEdge === 'top') {
          height = startSize.height + deltaY;
        } else {
          height = startSize.height - deltaY;
        }

        onSizeChange(clampPopoverSize(width, height));
      };

      const endResize = (endEvent: PointerEvent) => {
        target.releasePointerCapture(endEvent.pointerId);
        target.removeEventListener('pointermove', onPointerMove);
        target.removeEventListener('pointerup', endResize);
        target.removeEventListener('pointercancel', endResize);
        document.body.style.removeProperty('user-select');
        document.body.style.removeProperty('cursor');
      };

      document.body.style.userSelect = 'none';
      document.body.style.cursor = config.cursor;
      target.addEventListener('pointermove', onPointerMove);
      target.addEventListener('pointerup', endResize);
      target.addEventListener('pointercancel', endResize);
    },
    [config, onSizeChange, size],
  );

  const handleStyle: CSSProperties = {
    position: 'absolute',
    width: 18,
    height: 18,
    zIndex: 2,
    touchAction: 'none',
    cursor: config.cursor,
    ...(config.corner === 'bottom-left' ? { left: 0, bottom: 0 } : {}),
    ...(config.corner === 'bottom-right' ? { right: 0, bottom: 0 } : {}),
    ...(config.corner === 'top-left' ? { left: 0, top: 0 } : {}),
    ...(config.corner === 'top-right' ? { right: 0, top: 0 } : {}),
  };

  return { onPointerDown, handleStyle, corner: config.corner };
}

export function QueryInspector({
  query,
  results,
  total,
  tookMs,
  loading = false,
  mode = 'popover',
  popoverPosition = 'downLeft',
}: QueryInspectorProps) {
  const [isPopoverOpen, setIsPopoverOpen] = useState(false);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isAccordionOpen, setIsAccordionOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<InspectorTab>('query');
  const [viewMode, setViewMode] = useState<ViewMode>('tree');
  const [popoverSize, setPopoverSize] = useState(loadPopoverSize);
  const handlePopoverSizeChange = useCallback((next: { width: number; height: number }) => {
    setPopoverSize(next);
    savePopoverSize(next);
  }, []);
  const { onPointerDown, handleStyle, corner } = useCornerResize(
    popoverPosition,
    popoverSize,
    handlePopoverSizeChange,
  );

  const isRetrieverQuery = Boolean(query && 'retriever' in query);
  const viewModeButtons = [
    { id: 'tree', label: 'Tree' },
    { id: 'raw', label: 'Raw' },
  ];

  const resultsPayload = useMemo(() => {
    if (!results?.length && total === undefined) return null;
    return {
      total: total ?? results?.length ?? 0,
      took_ms: tookMs ?? null,
      hits_on_page: results?.length ?? 0,
      hits: (results ?? []).map((hit) => ({
        id: hit.id,
        score: hit.score,
        source: hit.source,
        ...(hit.highlight ? { highlight: hit.highlight } : {}),
      })),
    };
  }, [results, total, tookMs]);

  const activeData = activeTab === 'query' ? query : resultsPayload;
  const formattedActive = activeData ? JSON.stringify(activeData, null, 2) : null;
  const activeLines = formattedActive ? formattedActive.split('\n').length : 0;
  const activeSize = formattedActive ? formattedActive.length : 0;

  const formattedQuery = query ? JSON.stringify(query, null, 2) : null;
  const queryLines = formattedQuery ? formattedQuery.split('\n').length : 0;
  const querySize = formattedQuery ? formattedQuery.length : 0;

  const hasInspectableData = Boolean(query || resultsPayload);
  const handleOpenModal = useCallback(() => {
    setIsPopoverOpen(false);
    setIsModalOpen(true);
  }, []);
  const handleCloseModal = useCallback(() => setIsModalOpen(false), []);

  const inspectorBody = (resizable = false) => (
    <InspectorBody
      activeTab={activeTab}
      onTabChange={setActiveTab}
      viewMode={viewMode}
      onViewModeChange={setViewMode}
      viewModeButtons={viewModeButtons}
      query={query}
      resultsPayload={resultsPayload}
      activeData={activeData}
      formattedActive={formattedActive}
      activeLines={activeLines}
      activeSize={activeSize}
      loading={loading}
      onExpand={handleOpenModal}
      compact={!resizable}
      resizable={resizable}
    />
  );

  if (mode === 'popover') {
    const button = (
      <EuiToolTip content="Inspect query & results" position="top">
        <EuiButtonIcon
          iconType="inspect"
          aria-label="Inspect Elasticsearch query and results"
          onClick={() => setIsPopoverOpen((open) => !open)}
          color="text"
          display="empty"
          size="s"
          isLoading={loading}
          isDisabled={!hasInspectableData && !loading}
        />
      </EuiToolTip>
    );

    return (
      <>
        <EuiPopover
          button={button}
          isOpen={isPopoverOpen}
          closePopover={() => setIsPopoverOpen(false)}
          anchorPosition={popoverPosition}
          panelPaddingSize="none"
          panelStyle={{ maxWidth: '92vw', overflow: 'visible' }}
        >
          <div
            className="query-inspector-popover-panel"
            style={{
              position: 'relative',
              overflow: 'hidden',
              width: popoverSize.width,
              height: popoverSize.height,
              boxSizing: 'border-box',
              display: 'flex',
              flexDirection: 'column',
            }}
          >
            <EuiPopoverTitle paddingSize="s">
              <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
                <EuiFlexItem grow={false}>
                  <EuiIcon type="inspect" size="s" color="subdued" />
                </EuiFlexItem>
                <EuiFlexItem grow={false}>
                  <EuiText size="s"><strong>Search inspector</strong></EuiText>
                </EuiFlexItem>
                {query && (
                  <EuiFlexItem grow={false}>
                    <EuiBadge color={isRetrieverQuery ? 'success' : 'hollow'}>
                      {isRetrieverQuery ? 'Retriever' : 'DSL'}
                    </EuiBadge>
                  </EuiFlexItem>
                )}
              </EuiFlexGroup>
            </EuiPopoverTitle>
            <div style={{ flex: 1, minHeight: 0, padding: '0 8px 8px', display: 'flex', flexDirection: 'column' }}>
              {inspectorBody(true)}
            </div>
            <EuiToolTip content={`Resize from ${corner}`} position="left">
              <div
                role="separator"
                aria-label={`Resize inspector panel from ${corner}`}
                onPointerDown={onPointerDown}
                style={handleStyle}
              />
            </EuiToolTip>
          </div>
        </EuiPopover>

        {isModalOpen && (
          <QueryInspectorModal
            query={query}
            resultsPayload={resultsPayload}
            queryLines={queryLines}
            querySize={querySize}
            isRetrieverQuery={isRetrieverQuery}
            loading={loading}
            onClose={handleCloseModal}
          />
        )}
      </>
    );
  }

  if (mode === 'inline') {
    return (
      <>
        <EuiPanel paddingSize="s" hasBorder>
          <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
            <EuiFlexItem grow={false}>
              <EuiButtonIcon
                iconType={isAccordionOpen ? 'arrowDown' : 'arrowRight'}
                aria-label="Toggle query inspector"
                onClick={() => setIsAccordionOpen(!isAccordionOpen)}
                size="s"
              />
            </EuiFlexItem>
            <EuiFlexItem grow={false}>
              <EuiIcon type="inspect" size="s" color="primary" />
            </EuiFlexItem>
            <EuiFlexItem grow={false}>
              <EuiText size="xs"><strong>Query Inspector</strong></EuiText>
            </EuiFlexItem>
            {query && (
              <EuiFlexItem grow={false}>
                <EuiBadge color={isRetrieverQuery ? 'success' : 'hollow'}>
                  {isRetrieverQuery ? 'Retriever' : 'DSL'}
                </EuiBadge>
              </EuiFlexItem>
            )}
            {loading && (
              <EuiFlexItem grow={false}>
                <EuiBadge color="warning">Loading…</EuiBadge>
              </EuiFlexItem>
            )}
            <EuiFlexItem grow />
            {hasInspectableData && (
              <>
                <EuiFlexItem grow={false}>
                  <EuiCopy textToCopy={formattedQuery || ''}>
                    {(copy) => (
                      <EuiToolTip content="Copy query">
                        <EuiButtonIcon iconType="copy" aria-label="Copy query" onClick={copy} size="xs" />
                      </EuiToolTip>
                    )}
                  </EuiCopy>
                </EuiFlexItem>
                <EuiFlexItem grow={false}>
                  <EuiToolTip content="Open full screen">
                    <EuiButtonIcon iconType="expand" aria-label="Open full screen" onClick={handleOpenModal} size="xs" />
                  </EuiToolTip>
                </EuiFlexItem>
              </>
            )}
          </EuiFlexGroup>

          {isAccordionOpen && (
            <div style={{ marginTop: 8 }}>
              {inspectorBody(false)}
            </div>
          )}
        </EuiPanel>

        {isModalOpen && (
          <QueryInspectorModal
            query={query}
            resultsPayload={resultsPayload}
            queryLines={queryLines}
            querySize={querySize}
            isRetrieverQuery={isRetrieverQuery}
            loading={loading}
            onClose={handleCloseModal}
          />
        )}
      </>
    );
  }

  return (
    <>
      <EuiPanel paddingSize="s" hasBorder>
        <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
          <EuiFlexItem grow={false}>
            <EuiIcon type="inspect" size="m" color="primary" />
          </EuiFlexItem>
          <EuiFlexItem>
            <EuiText size="s"><strong>Query Inspector</strong></EuiText>
            <EuiText size="xs" color="subdued">
              {query ? `${queryLines} lines • ${(querySize / 1024).toFixed(1)} KB` : 'Run a search to inspect'}
            </EuiText>
          </EuiFlexItem>
          <EuiFlexItem grow={false}>
            <EuiButton size="s" iconType="document" onClick={handleOpenModal} isDisabled={!query} isLoading={loading}>
              View Query
            </EuiButton>
          </EuiFlexItem>
        </EuiFlexGroup>
      </EuiPanel>

      {isModalOpen && (
        <QueryInspectorModal
          query={query}
          resultsPayload={resultsPayload}
          queryLines={queryLines}
          querySize={querySize}
          isRetrieverQuery={isRetrieverQuery}
          loading={loading}
          onClose={handleCloseModal}
        />
      )}
    </>
  );
}

interface InspectorBodyProps {
  activeTab: InspectorTab;
  onTabChange: (tab: InspectorTab) => void;
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
  viewModeButtons: Array<{ id: string; label: string }>;
  query: Record<string, unknown> | null;
  resultsPayload: Record<string, unknown> | null;
  activeData: Record<string, unknown> | null;
  formattedActive: string | null;
  activeLines: number;
  activeSize: number;
  loading: boolean;
  onExpand?: () => void;
  compact?: boolean;
  /** Fill a resizable popover — content scrolls with panel height */
  resizable?: boolean;
}

function InspectorBody({
  activeTab,
  onTabChange,
  viewMode,
  onViewModeChange,
  viewModeButtons,
  query,
  resultsPayload,
  activeData,
  formattedActive,
  activeLines,
  activeSize,
  loading,
  onExpand,
  compact = false,
  resizable = false,
}: InspectorBodyProps) {
  const maxHeight = compact ? 280 : 400;

  return (
    <div
      style={{
        padding: compact ? '0 4px 4px' : undefined,
        display: resizable ? 'flex' : undefined,
        flexDirection: resizable ? 'column' : undefined,
        height: resizable ? '100%' : undefined,
        minHeight: resizable ? 0 : undefined,
      }}
    >
      <EuiTabs size="s">
        <EuiTab onClick={() => onTabChange('query')} isSelected={activeTab === 'query'}>
          Query
        </EuiTab>
        <EuiTab onClick={() => onTabChange('results')} isSelected={activeTab === 'results'} disabled={!resultsPayload}>
          Results
        </EuiTab>
      </EuiTabs>

      <EuiSpacer size="s" />

      {loading ? (
        <EuiText size="xs" color="subdued">Loading…</EuiText>
      ) : activeData ? (
        <>
          <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
            <EuiFlexItem grow={false}>
              <EuiText size="xs" color="subdued">
                {activeLines} lines • {(activeSize / 1024).toFixed(1)} KB
              </EuiText>
            </EuiFlexItem>
            <EuiFlexItem grow />
            <EuiFlexItem grow={false}>
              <EuiButtonGroup
                legend="View mode"
                options={viewModeButtons}
                idSelected={viewMode}
                onChange={(id) => onViewModeChange(id as ViewMode)}
                buttonSize="compressed"
                isFullWidth={false}
              />
            </EuiFlexItem>
            {onExpand && (
              <EuiFlexItem grow={false}>
                <EuiToolTip content="Full screen">
                  <EuiButtonIcon iconType="expand" aria-label="Full screen" onClick={onExpand} size="xs" />
                </EuiToolTip>
              </EuiFlexItem>
            )}
            <EuiFlexItem grow={false}>
              <EuiCopy textToCopy={formattedActive || ''}>
                {(copy) => (
                  <EuiToolTip content="Copy JSON">
                    <EuiButtonIcon iconType="copy" aria-label="Copy JSON" onClick={copy} size="xs" />
                  </EuiToolTip>
                )}
              </EuiCopy>
            </EuiFlexItem>
          </EuiFlexGroup>

          <EuiSpacer size="xs" />

          <div
            style={
              resizable
                ? { flex: 1, minHeight: 0, overflow: 'auto' }
                : undefined
            }
          >
            {viewMode === 'tree' ? (
              <JsonTreeView
                data={activeData}
                defaultExpandDepth={activeTab === 'query' ? 2 : 1}
                style={resizable ? undefined : { maxHeight, overflow: 'auto' }}
              />
            ) : (
              <EuiCodeBlock
                language="json"
                fontSize="s"
                paddingSize="s"
                overflowHeight={resizable ? undefined : maxHeight}
                isCopyable={false}
              >
                {formattedActive}
              </EuiCodeBlock>
            )}
          </div>
        </>
      ) : (
        <EuiText size="xs" color="subdued">
          {activeTab === 'query'
            ? 'Run a search to inspect the Elasticsearch query'
            : 'No results to inspect yet'}
        </EuiText>
      )}

      {activeTab === 'query' && !query && resultsPayload && !loading && (
        <EuiText size="xs" color="subdued" style={{ marginTop: 8 }}>
          Query not captured — check include_query is enabled.
        </EuiText>
      )}
    </div>
  );
}

interface QueryInspectorModalProps {
  query: Record<string, unknown> | null;
  resultsPayload: Record<string, unknown> | null;
  queryLines: number;
  querySize: number;
  isRetrieverQuery: boolean;
  loading: boolean;
  onClose: () => void;
}

function QueryInspectorModal({
  query,
  resultsPayload,
  queryLines,
  querySize,
  isRetrieverQuery,
  loading,
  onClose,
}: QueryInspectorModalProps) {
  const [modalTab, setModalTab] = useState<InspectorTab>('query');
  const [modalViewMode, setModalViewMode] = useState<ViewMode>('tree');
  const viewModeButtons = [
    { id: 'tree', label: 'Tree View' },
    { id: 'raw', label: 'Raw JSON' },
  ];

  const modalData = modalTab === 'query' ? query : resultsPayload;
  const formattedModal = modalData ? JSON.stringify(modalData, null, 2) : null;
  const modalLines = formattedModal ? formattedModal.split('\n').length : 0;

  return (
    <EuiModal onClose={onClose} style={{ width: '90vw', maxWidth: 1200 }}>
      <EuiModalHeader>
        <EuiModalHeaderTitle>
          <EuiFlexGroup alignItems="center" gutterSize="m" responsive={false}>
            <EuiFlexItem grow={false}><EuiIcon type="inspect" size="l" /></EuiFlexItem>
            <EuiFlexItem>Search inspector</EuiFlexItem>
            {query && modalTab === 'query' && (
              <>
                <EuiFlexItem grow={false}>
                  <EuiBadge color={isRetrieverQuery ? 'success' : 'hollow'}>
                    {isRetrieverQuery ? 'Retriever API' : 'Query DSL'}
                  </EuiBadge>
                </EuiFlexItem>
                <EuiFlexItem grow={false}><EuiBadge color="hollow">{queryLines} lines</EuiBadge></EuiFlexItem>
                <EuiFlexItem grow={false}><EuiBadge color="hollow">{(querySize / 1024).toFixed(1)} KB</EuiBadge></EuiFlexItem>
              </>
            )}
          </EuiFlexGroup>
        </EuiModalHeaderTitle>
      </EuiModalHeader>

      <EuiModalBody>
        {loading ? (
          <EuiCallOut title="Loading…" color="primary" iconType="clock">
            <p>Waiting for search results…</p>
          </EuiCallOut>
        ) : (
          <InspectorBody
            activeTab={modalTab}
            onTabChange={setModalTab}
            viewMode={modalViewMode}
            onViewModeChange={setModalViewMode}
            viewModeButtons={viewModeButtons}
            query={query}
            resultsPayload={resultsPayload}
            activeData={modalData}
            formattedActive={formattedModal}
            activeLines={modalLines}
            activeSize={formattedModal?.length ?? 0}
            loading={loading}
          />
        )}
      </EuiModalBody>

      <EuiModalFooter>
        <EuiFlexGroup justifyContent="flexEnd">
          <EuiFlexItem grow={false}>
            <EuiFlexGroup gutterSize="s">
              {formattedModal && (
                <EuiFlexItem grow={false}>
                  <EuiCopy textToCopy={formattedModal}>
                    {(copy) => (
                      <EuiButtonEmpty iconType="copy" onClick={copy}>Copy</EuiButtonEmpty>
                    )}
                  </EuiCopy>
                </EuiFlexItem>
              )}
              <EuiFlexItem grow={false}>
                <EuiButton onClick={onClose} fill>Close</EuiButton>
              </EuiFlexItem>
            </EuiFlexGroup>
          </EuiFlexItem>
        </EuiFlexGroup>
      </EuiModalFooter>
    </EuiModal>
  );
}

export default QueryInspector;
