/**
 * ContextBuildSummary — collapsible context pack inspector (demo scrutiny).
 *
 * Collapsed by default for a production-like chat. Expand to inspect sources,
 * token counts, and the assembled prompt.
 */

import { useState } from 'react'
import {
  EuiAccordion,
  EuiCode,
  EuiFlexGroup,
  EuiFlexItem,
  EuiIcon,
  EuiLoadingSpinner,
  EuiSpacer,
  EuiSwitch,
  EuiText,
} from '@elastic/eui'
import type { AssembledContext, ContextBuildStatus, ContextCard } from '../../../types/context'
import { EXPECTED_CONTEXT_SOURCES } from '../../../types/context'

const SOURCE_ICONS: Record<string, string> = {
  customer_profile: 'user',
  search_context: 'search',
  policies: 'document',
  vocabulary: 'training',
  recently_viewed: 'clock',
  facets: 'visBarVertical',
}

interface ContextBuildSummaryProps {
  cards: ContextCard[]
  assembled: AssembledContext | null
  status: ContextBuildStatus
  contextEnabled: boolean
  onContextEnabledChange?: (enabled: boolean) => void
}

function formatSourcePreview(card: ContextCard): string | null {
  if (card.status !== 'ready' || card.items.length === 0) return null

  switch (card.source) {
    case 'customer_profile': {
      const item = card.items[0] as Record<string, unknown>
      if (item.guest) return 'Guest'
      if (typeof item.displayName === 'string') return item.displayName as string
      if (typeof item.profile_context === 'string') return 'Custom context'
      return null
    }
    case 'policies':
      return (card.items as Array<{ policy_id?: string }>)
        .map((p) => p.policy_id)
        .filter(Boolean)
        .slice(0, 2)
        .join(', ') || null
    case 'vocabulary':
      return `${card.items.length} catalog match${card.items.length === 1 ? '' : 'es'}`
    case 'recently_viewed':
      return (card.items as Array<{ title?: string }>)
        .map((r) => r.title)
        .filter(Boolean)
        .slice(0, 2)
        .join(', ') || null
    case 'facets': {
      const facet = card.items[0] as Record<string, unknown> | undefined
      const depts = facet?.categories as Array<{ key?: string }> | undefined
      if (depts?.length) {
        return depts
          .slice(0, 3)
          .map((d) => d.key)
          .filter(Boolean)
          .join(', ')
      }
      return null
    }
    default:
      return null
  }
}

function buildCollapsedPreview(cards: ContextCard[]): string | null {
  const parts: string[] = []
  for (const source of ['customer_profile', 'policies', 'vocabulary', 'recently_viewed'] as const) {
    const card = cards.find((c) => c.source === source)
    if (!card) continue
    const preview = formatSourcePreview(card)
    if (preview) {
      const label = card.label.replace(/^./, (c) => c.toLowerCase())
      parts.push(`${label}: ${preview}`)
    }
  }
  return parts.length > 0 ? parts.join(' · ') : null
}

function SourceRow({ card }: { card: ContextCard }) {
  const [open, setOpen] = useState(false)
  const hasContent = card.status === 'ready' && card.items.length > 0
  const isEmpty = card.status === 'empty' || (card.status === 'ready' && card.items.length === 0)
  const preview = formatSourcePreview(card)

  return (
    <div style={{ marginBottom: 4 }}>
      <button
        type="button"
        onClick={() => hasContent && setOpen(!open)}
        disabled={!hasContent}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 6,
          width: '100%',
          background: 'none',
          border: 'none',
          padding: '3px 0',
          cursor: hasContent ? 'pointer' : 'default',
          textAlign: 'left',
          color: 'var(--euiTextSubduedColor)',
          fontSize: 12,
        }}
      >
        {card.status === 'loading' ? (
          <EuiLoadingSpinner size="s" />
        ) : card.status === 'error' ? (
          <EuiIcon type="crossInCircle" color="danger" size="s" />
        ) : isEmpty ? (
          <EuiIcon type="minusInCircle" color="subdued" size="s" />
        ) : (
          <EuiIcon type="checkInCircleFilled" color="success" size="s" />
        )}
        <EuiIcon type={SOURCE_ICONS[card.source] ?? 'package'} size="s" color="subdued" />
        <span style={{ flex: 1, fontWeight: 500 }}>{card.label}</span>
        {isEmpty && (
          <span style={{ opacity: 0.55, fontStyle: 'italic' }}>
            {card.elastic_source === 'skipped' ? 'skipped' : 'empty'}
          </span>
        )}
        {hasContent && (
          <>
            {preview && (
              <span style={{ opacity: 0.7, maxWidth: 180, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {preview}
              </span>
            )}
            <span style={{ opacity: 0.7 }}>{card.token_count} tok</span>
            <span style={{ opacity: 0.7 }}>{card.duration_ms}ms</span>
            <EuiIcon type={open ? 'arrowDown' : 'arrowRight'} size="s" color="subdued" />
          </>
        )}
      </button>
      {open && hasContent && (
        <div style={{ marginLeft: 22, marginTop: 4 }}>
          <EuiCode
            language="json"
            transparentBackground
            style={{ fontSize: 10, maxHeight: 120, overflow: 'auto', display: 'block' }}
          >
            {JSON.stringify(card.items, null, 2)}
          </EuiCode>
        </div>
      )}
    </div>
  )
}

export function ContextBuildSummary({
  cards,
  assembled,
  status,
  contextEnabled,
  onContextEnabledChange,
}: ContextBuildSummaryProps) {
  const [isExpanded, setIsExpanded] = useState(false)

  if (!contextEnabled || status === 'idle') return null

  const isBuilding = status === 'building'
  const isComplete = status === 'complete'
  const isError = status === 'error'

  const orderedCards = (() => {
    const bySource = new Map(cards.map((c) => [c.source, c]))
    const ordered = EXPECTED_CONTEXT_SOURCES.map(
      (s: typeof EXPECTED_CONTEXT_SOURCES[number]) => bySource.get(s),
    ).filter((c): c is ContextCard => c != null)
    const extras = cards.filter(
      (c) => !EXPECTED_CONTEXT_SOURCES.includes(c.source as typeof EXPECTED_CONTEXT_SOURCES[number]),
    )
    return [...ordered, ...extras]
  })()

  const readyCount = orderedCards.filter((c) => c.status === 'ready').length
  const previewLine = isComplete ? buildCollapsedPreview(orderedCards) : null

  const summaryLabel = isBuilding
    ? 'Preparing context…'
    : isError
      ? 'Context unavailable'
      : isComplete
        ? `Context pack · ${readyCount} source${readyCount === 1 ? '' : 's'} · ${assembled?.total_tokens ?? 0} tokens`
        : 'Context disabled'

  return (
    <div style={{ marginBottom: 12, maxWidth: '80%' }}>
      <button
        type="button"
        onClick={() => setIsExpanded(!isExpanded)}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 6,
          background: 'none',
          border: 'none',
          padding: '4px 0',
          cursor: 'pointer',
          width: '100%',
          textAlign: 'left',
          color: 'var(--euiTextSubduedColor)',
          fontSize: 12,
        }}
        aria-expanded={isExpanded}
      >
        {isBuilding ? (
          <EuiLoadingSpinner size="s" />
        ) : (
          <EuiIcon type="inspect" size="s" color="subdued" />
        )}
        <span style={{ fontWeight: 500, opacity: 0.85 }}>{summaryLabel}</span>
        {isComplete && previewLine && (
          <span style={{ opacity: 0.6, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', flex: 1 }}>
            {previewLine}
          </span>
        )}
        {isComplete && assembled?.build_duration_ms != null && (
          <span style={{ opacity: 0.55 }}>({assembled.build_duration_ms}ms)</span>
        )}
        <EuiIcon
          type={isExpanded ? 'arrowDown' : 'arrowRight'}
          size="s"
          style={{ opacity: 0.45 }}
        />
      </button>

      <div
        style={{
          maxHeight: isExpanded ? 2000 : 0,
          overflow: 'hidden',
          transition: 'max-height 0.25s ease, opacity 0.2s ease',
          opacity: isExpanded ? 1 : 0,
        }}
      >
        <div
          style={{
            marginTop: 8,
            padding: '10px 12px',
            borderRadius: 8,
            border: '1px solid var(--euiColorLightShade)',
            background: 'var(--euiColorLightestShade)',
          }}
        >
          {orderedCards.length > 0 && (
            <>
              {orderedCards.map((card) => (
                <SourceRow key={card.source} card={card} />
              ))}
              <EuiSpacer size="s" />
            </>
          )}

          {isComplete && assembled?.system_prompt && (
            <EuiAccordion
              id="context-prompt-viewer"
              buttonContent="Assembled prompt"
              paddingSize="s"
              initialIsOpen={false}
            >
              <EuiCode
                transparentBackground
                style={{
                  fontSize: 10,
                  whiteSpace: 'pre-wrap',
                  display: 'block',
                  maxHeight: 200,
                  overflow: 'auto',
                }}
              >
                {assembled.system_prompt}
              </EuiCode>
            </EuiAccordion>
          )}

          {onContextEnabledChange && (
            <>
              <EuiSpacer size="s" />
              <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
                <EuiFlexItem grow={false}>
                  <EuiSwitch
                    label="Pre-build context"
                    checked={contextEnabled}
                    onChange={(e) => onContextEnabledChange(e.target.checked)}
                    compressed
                  />
                </EuiFlexItem>
                <EuiFlexItem>
                  <EuiText size="xs" color="subdued">
                    <span>Demo: assemble ES context before the agent runs</span>
                  </EuiText>
                </EuiFlexItem>
              </EuiFlexGroup>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
