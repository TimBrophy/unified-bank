/**
 * IdentitySwitcher — "Acting as" persona control for DLS/FLS demo narratives.
 */

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  EuiPopover,
  EuiContextMenuPanel,
  EuiContextMenuItem,
  EuiIcon,
  EuiText,
  EuiBadge,
  EuiHorizontalRule,
  EuiAvatar,
  EuiToolTip,
} from '@elastic/eui'
import { useAccessOptional } from '../../contexts/AccessContext'

const TONE_COLOR: Record<string, string> = {
  primary: '#0b64dd',
  accent: '#bd271e',
  success: '#00a37a',
  warning: '#d97706',
}

export function IdentitySwitcher() {
  const navigate = useNavigate()
  const access = useAccessOptional()
  const [isOpen, setIsOpen] = useState(false)

  if (!access || access.personas.length === 0) return null

  const { personas, currentPersona, currentPersonaId, setPersona } = access
  const activeLabel = currentPersona?.label ?? 'Full access'
  const activeTone = TONE_COLOR[currentPersona?.tone ?? 'primary'] ?? TONE_COLOR.primary
  const restricted =
    (currentPersona?.restrictions?.length ?? 0) > 0 || !!currentPersona?.fls_except?.length

  const button = (
    <EuiToolTip
      position="bottom"
      content={`Acting as ${activeLabel}${restricted ? ' · access-restricted' : ''}`}
    >
      <button
        type="button"
        onClick={() => setIsOpen((v) => !v)}
        aria-label={`Acting as ${activeLabel}. Switch identity`}
        style={{
          display: 'flex',
          alignItems: 'center',
          background: 'transparent',
          border: 'none',
          padding: '0 4px',
          cursor: 'pointer',
          height: '100%',
          position: 'relative',
        }}
      >
        {currentPersona?.icon ? (
          <EuiAvatar name={activeLabel} iconType={currentPersona.icon} color={activeTone} size="s" />
        ) : (
          <EuiAvatar name={activeLabel} color={activeTone} size="s" />
        )}
        {restricted && (
          <EuiIcon type="lock" size="s" color="#fff" style={{ marginLeft: 2 }} aria-hidden />
        )}
      </button>
    </EuiToolTip>
  )

  const items = personas.map((p) => {
    const isActive = p.id === currentPersonaId
    const tone = TONE_COLOR[p.tone] ?? TONE_COLOR.primary
    return (
      <EuiContextMenuItem
        key={p.id}
        icon={<EuiIcon type={p.icon} color={tone} />}
        onClick={() => {
          setPersona(p.id)
          setIsOpen(false)
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, minWidth: 280 }}>
          <div style={{ flexGrow: 1 }}>
            <EuiText size="s"><strong>{p.label}</strong></EuiText>
            <EuiText size="xs" color="subdued">{p.sublabel}</EuiText>
          </div>
          {isActive && <EuiBadge color="success">Active</EuiBadge>}
        </div>
      </EuiContextMenuItem>
    )
  })

  return (
    <EuiPopover
      button={button}
      isOpen={isOpen}
      closePopover={() => setIsOpen(false)}
      anchorPosition="downLeft"
      panelPaddingSize="none"
    >
      <div style={{ padding: '12px 12px 8px', minWidth: 300 }}>
        <EuiText size="xs" color="subdued">
          Switch identity — each maps to an Elasticsearch DLS/FLS role in full demos.
        </EuiText>
      </div>
      <EuiHorizontalRule margin="none" />
      <EuiContextMenuPanel items={items} />
      <EuiHorizontalRule margin="none" />
      <div style={{ padding: '8px 12px' }}>
        <EuiContextMenuItem
          icon={<EuiIcon type="securityApp" />}
          onClick={() => {
            navigate('/access')
            setIsOpen(false)
          }}
        >
          View access-control model
        </EuiContextMenuItem>
      </div>
    </EuiPopover>
  )
}
