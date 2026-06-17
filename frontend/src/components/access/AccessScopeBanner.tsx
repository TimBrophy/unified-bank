/**
 * AccessScopeBanner — shows what the active persona can and can't see.
 */

import {
  EuiCallOut,
  EuiFlexGroup,
  EuiFlexItem,
  EuiBadge,
  EuiText,
  EuiButtonEmpty,
  EuiIcon,
} from '@elastic/eui'
import { useNavigate } from 'react-router-dom'
import { useAccessOptional } from '../../contexts/AccessContext'

interface AccessScopeBannerProps {
  visibleCount?: number
  entityLabel?: string
  /** When true, hide counts until fleet data matches the active persona */
  loading?: boolean
}

const TONE_TO_CALLOUT: Record<string, 'primary' | 'success' | 'warning' | 'danger'> = {
  primary: 'primary',
  accent: 'danger',
  success: 'success',
  warning: 'warning',
}

export function AccessScopeBanner({
  visibleCount,
  entityLabel = 'machines',
  loading = false,
}: AccessScopeBannerProps) {
  const navigate = useNavigate()
  const access = useAccessOptional()
  const currentPersona = access?.currentPersona
  const overview = access?.overview

  if (!currentPersona) return null

  const restricted =
    currentPersona.restrictions.length > 0 || currentPersona.fls_except.length > 0
  const total = overview?.total_machines
  const hidden =
    total !== undefined && visibleCount !== undefined
      ? Math.max(total - visibleCount, 0)
      : undefined

  return (
    <EuiCallOut
      size="s"
      color={restricted ? TONE_TO_CALLOUT[currentPersona.tone] ?? 'primary' : 'success'}
      iconType={restricted ? 'lock' : 'check'}
      title={
        <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false} wrap>
          <EuiFlexItem grow={false}>
            <EuiIcon type={currentPersona.icon} />
          </EuiFlexItem>
          <EuiFlexItem grow={false}>
            <span>
              Acting as <strong>{currentPersona.label}</strong> · {currentPersona.sublabel}
            </span>
          </EuiFlexItem>
          {!loading && visibleCount !== undefined && (
            <EuiFlexItem grow={false}>
              <EuiBadge color={hidden ? 'warning' : 'success'}>
                {visibleCount} {entityLabel} visible
                {hidden ? ` · ${hidden} hidden by policy` : ''}
              </EuiBadge>
            </EuiFlexItem>
          )}
          {loading && (
            <EuiFlexItem grow={false}>
              <EuiBadge color="hollow">Refreshing scope…</EuiBadge>
            </EuiFlexItem>
          )}
        </EuiFlexGroup>
      }
    >
      {restricted ? (
        <EuiText size="s" color="subdued">
          {currentPersona.restrictions.join(' · ')}
          {currentPersona.fls_except.length > 0 &&
            ` · Fields redacted: ${currentPersona.fls_except.join(', ')}`}
        </EuiText>
      ) : (
        <EuiText size="s" color="subdued">
          Full fleet visibility — switch to a restricted identity to demo need-to-know scoping.
        </EuiText>
      )}
      <EuiButtonEmpty size="s" onClick={() => navigate('/access')} iconType="securityApp">
        View access model
      </EuiButtonEmpty>
    </EuiCallOut>
  )
}

export default AccessScopeBanner
