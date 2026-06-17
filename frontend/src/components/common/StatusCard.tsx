/**
 * StatusCard — colour-coded entity card for monitoring / triage grids.
 *
 * Shows operational status (left border + badge), optional metric pairs,
 * utilization progress bar, and severity badge. Clickable when onClick is set.
 */

import {
  EuiPanel,
  EuiFlexGroup,
  EuiFlexItem,
  EuiText,
  EuiBadge,
  EuiIcon,
  EuiProgress,
} from '@elastic/eui'
import type { StatusVisual } from '../../utils/statusVisual'
import { severityColor } from '../../utils/statusVisual'

export interface StatusCardMetric {
  label: string
  value: string
  /** Highlight value in danger colour */
  warn?: boolean
  suffix?: string
}

export interface StatusCardProps {
  title: string
  subtitle?: string
  status: StatusVisual
  metrics?: StatusCardMetric[]
  progress?: { value: number; max?: number; label?: string }
  badge?: { label: string; severity?: string | null; icon?: string }
  onClick?: () => void
  ariaLabel?: string
}

export function StatusCard({
  title,
  subtitle,
  status,
  metrics = [],
  progress,
  badge,
  onClick,
  ariaLabel,
}: StatusCardProps) {
  const utilPct = progress ? Math.round(progress.value) : undefined

  return (
    <EuiPanel
      hasBorder
      paddingSize="m"
      onClick={onClick}
      style={{
        cursor: onClick ? 'pointer' : undefined,
        borderLeft: `4px solid ${status.hex}`,
        height: '100%',
      }}
      aria-label={ariaLabel ?? `${title} — ${status.label}`}
    >
      <EuiFlexGroup justifyContent="spaceBetween" alignItems="center" gutterSize="s" responsive={false}>
        <EuiFlexItem grow={false}>
          <EuiText size="s">
            <strong style={{ fontSize: 15 }}>{title}</strong>
          </EuiText>
          {subtitle && (
            <EuiText size="xs" color="subdued">
              {subtitle}
            </EuiText>
          )}
        </EuiFlexItem>
        <EuiFlexItem grow={false}>
          <EuiBadge color={status.color} iconType={status.icon}>
            {status.label}
          </EuiBadge>
        </EuiFlexItem>
      </EuiFlexGroup>

      {metrics.length > 0 && (
        <div style={{ marginTop: 12, marginBottom: 8 }}>
          <EuiFlexGroup gutterSize="m" responsive={false}>
            {metrics.map((m) => (
              <EuiFlexItem key={m.label}>
                <EuiText size="xs" color="subdued">
                  {m.label}
                </EuiText>
                <EuiText size="s" color={m.warn ? 'danger' : undefined}>
                  <strong>{m.value}</strong>
                  {m.suffix && (
                    <span style={{ color: 'var(--euiTextSubduedColor)', fontSize: 11 }}> {m.suffix}</span>
                  )}
                  {m.warn && (
                    <EuiIcon type="temperature" size="s" color="danger" style={{ marginLeft: 4 }} />
                  )}
                </EuiText>
              </EuiFlexItem>
            ))}
          </EuiFlexGroup>
        </div>
      )}

      {progress?.label && utilPct !== undefined && (
        <>
          <EuiText size="xs" color="subdued" style={{ marginBottom: 4 }}>
            {progress.label} {utilPct}%
          </EuiText>
          <EuiProgress
            value={utilPct}
            max={progress.max ?? 100}
            size="xs"
            color={status.color === 'subdued' ? 'subdued' : status.color}
          />
        </>
      )}

      {badge && (
        <div style={{ marginTop: metrics.length > 0 || progress ? 10 : 12 }}>
          <EuiBadge color={severityColor(badge.severity)} iconType={badge.icon ?? 'warning'}>
            {badge.label}
          </EuiBadge>
        </div>
      )}
    </EuiPanel>
  )
}

export default StatusCard
