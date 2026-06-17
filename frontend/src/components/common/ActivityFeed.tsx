/**
 * ActivityFeed — sorted severity-ranked activity panel for triage consoles.
 *
 * Generic feed for alarms, incidents, tickets, or alerts. Renders a scrollable
 * list with severity dots, optional active/cleared state, and BrandedEmptyState
 * when the feed is empty.
 */

import {
  EuiPanel,
  EuiText,
  EuiFlexGroup,
  EuiFlexItem,
  EuiBadge,
  EuiSpacer,
} from '@elastic/eui'
import { BrandedEmptyState } from './BrandedEmptyState'
import { severityHex, severityColor, timeAgo } from '../../utils/statusVisual'

export interface ActivityFeedItem {
  id: string
  title: string
  subtitle?: string
  /** When true, item is actively in alarm/incident state */
  isActive?: boolean
  severity?: string | null
  eventCount?: number
  timestamp?: string | null
  detail?: string
}

export interface ActivityFeedProps {
  items: ActivityFeedItem[]
  onSelect?: (item: ActivityFeedItem) => void
  title?: string
  subtitle?: string
  emptyTitle?: string
  emptyBody?: string
  maxHeight?: number
}

export function ActivityFeed({
  items,
  onSelect,
  title = 'Recent activity',
  subtitle,
  emptyTitle = 'All clear',
  emptyBody = 'No active items in the selected window.',
  maxHeight = 460,
}: ActivityFeedProps) {
  const rows = [...items].sort((a, b) => {
    const ca = a.isActive ? 0 : 1
    const cb = b.isActive ? 0 : 1
    if (ca !== cb) return ca - cb
    return (b.eventCount ?? 0) - (a.eventCount ?? 0)
  })

  const totalEvents = rows.reduce((n, item) => n + (item.eventCount ?? (item.isActive ? 1 : 0)), 0)

  return (
    <EuiPanel hasBorder paddingSize="m" style={{ height: '100%' }}>
      <EuiFlexGroup justifyContent="spaceBetween" alignItems="center" responsive={false}>
        <EuiFlexItem grow={false}>
          <EuiText size="s">
            <strong>{title}</strong>
          </EuiText>
          {subtitle && (
            <EuiText size="xs" color="subdued">
              {subtitle}
            </EuiText>
          )}
        </EuiFlexItem>
        <EuiFlexItem grow={false}>
          <EuiBadge color={totalEvents ? 'danger' : 'success'}>{totalEvents} events</EuiBadge>
        </EuiFlexItem>
      </EuiFlexGroup>
      <EuiSpacer size="s" />

      {rows.length === 0 ? (
        <BrandedEmptyState iconType="checkInCircleFilled" title={emptyTitle} body={emptyBody} size="s" />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight, overflowY: 'auto' }}>
          {rows.map((item) => {
            const live = !!item.isActive
            const clickable = !!onSelect
            return (
              <button
                key={item.id}
                type="button"
                onClick={onSelect ? () => onSelect(item) : undefined}
                disabled={!clickable}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 10,
                  width: '100%',
                  textAlign: 'left',
                  padding: '8px 10px',
                  borderRadius: 8,
                  border: '1px solid var(--euiColorLightShade)',
                  background: 'var(--euiColorEmptyShade)',
                  cursor: clickable ? 'pointer' : 'default',
                }}
              >
                <span
                  style={{
                    width: 10,
                    height: 10,
                    borderRadius: '50%',
                    background: live ? severityHex(item.severity) : '#98A2B3',
                    flexShrink: 0,
                  }}
                />
                <span style={{ flex: 1, minWidth: 0 }}>
                  <EuiText size="s">
                    <strong>{item.title}</strong>
                    {item.subtitle && (
                      <span style={{ color: 'var(--euiTextSubduedColor)', fontSize: 12 }}>
                        {' '}
                        {item.subtitle}
                      </span>
                    )}
                  </EuiText>
                  <EuiText size="xs" color="subdued">
                    {item.detail ??
                      (live
                        ? `active · ${timeAgo(item.timestamp)}`
                        : `${item.eventCount ?? 0} event${(item.eventCount ?? 0) !== 1 ? 's' : ''} · cleared`)}
                  </EuiText>
                </span>
                {live ? (
                  <EuiBadge color={severityColor(item.severity)}>
                    {(item.severity ?? 'INFO').toUpperCase()}
                  </EuiBadge>
                ) : item.eventCount && item.eventCount > 1 ? (
                  <EuiBadge color="hollow">×{item.eventCount}</EuiBadge>
                ) : null}
              </button>
            )
          })}
        </div>
      )}
    </EuiPanel>
  )
}

export default ActivityFeed
