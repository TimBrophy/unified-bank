/**
 * Status and severity vocabulary for monitoring / triage UIs.
 *
 * Shared helpers so status grids, activity feeds, and detail flyouts render
 * consistent colours and labels. Demos extend STATUS_PRESETS or pass custom
 * StatusVisual objects to StatusCard.
 */

export interface StatusVisual {
  /** EUI badge/health colour token */
  color: string
  /** Hex for custom surfaces (left borders, dots) */
  hex: string
  label: string
  icon: string
}

/** Common operational states — extend or override per domain. */
export const STATUS_PRESETS: Record<string, StatusVisual> = {
  healthy: { color: 'success', hex: '#1BA672', label: 'Healthy', icon: 'checkInCircleFilled' },
  running: { color: 'success', hex: '#1BA672', label: 'Running', icon: 'play' },
  idle: { color: 'subdued', hex: '#69707D', label: 'Idle', icon: 'pause' },
  warning: { color: 'warning', hex: '#C9820A', label: 'Warning', icon: 'alert' },
  alarm: { color: 'danger', hex: '#BD271E', label: 'Alarm', icon: 'warning' },
  critical: { color: 'danger', hex: '#BD271E', label: 'Critical', icon: 'warning' },
  offline: { color: 'subdued', hex: '#98A2B3', label: 'Offline', icon: 'minusInCircle' },
}

export function statusVisual(status: string, presets = STATUS_PRESETS): StatusVisual {
  const key = status.toLowerCase()
  return (
    presets[key] ??
    presets[status] ??
    Object.values(presets).find((p) => p.label.toLowerCase() === key) ??
    STATUS_PRESETS.idle
  )
}

/** Alarm/event severity → hex colour. */
export function severityHex(severity?: string | null): string {
  switch ((severity ?? '').toUpperCase()) {
    case 'CRITICAL':
    case 'FAULT':
      return '#BD271E'
    case 'WARNING':
      return '#C9820A'
    case 'INFO':
      return '#0B7FD4'
    default:
      return '#69707D'
  }
}

/** Alarm/event severity → EUI badge colour token. */
export function severityColor(severity?: string | null): string {
  switch ((severity ?? '').toUpperCase()) {
    case 'CRITICAL':
    case 'FAULT':
      return 'danger'
    case 'WARNING':
      return 'warning'
    case 'INFO':
      return 'primary'
    default:
      return 'subdued'
  }
}

/** Compact relative-time label, e.g. "3m ago", "2h ago". */
export function timeAgo(iso?: string | null): string {
  if (!iso) return '—'
  const then = new Date(iso).getTime()
  if (Number.isNaN(then)) return '—'
  const diffMs = Date.now() - then
  const min = Math.round(diffMs / 60000)
  if (min < 1) return 'just now'
  if (min < 60) return `${min}m ago`
  const hrs = Math.round(min / 60)
  if (hrs < 24) return `${hrs}h ago`
  const days = Math.round(hrs / 24)
  return `${days}d ago`
}
