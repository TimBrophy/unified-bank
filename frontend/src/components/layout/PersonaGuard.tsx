/**
 * PersonaGuard — route-level access control by persona.
 *
 * UI enforcement for direct-URL access; pair with Elasticsearch DLS/FLS for
 * data-layer enforcement in production demos.
 */

import type { ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { EuiButton } from '@elastic/eui'
import { useAccessOptional } from '../../contexts/AccessContext'
import { personaCanAccessPath } from './navigationConfig'
import { BrandedEmptyState } from '../common/BrandedEmptyState'

export function PersonaGuard({ children }: { children: ReactNode }) {
  const location = useLocation()
  const navigate = useNavigate()
  const access = useAccessOptional()
  const personaId = access?.currentPersonaId ?? null

  if (personaCanAccessPath(location.pathname, personaId)) {
    return <>{children}</>
  }

  const who = access?.currentPersona?.label ?? 'your current identity'
  return (
    <div style={{ paddingTop: 96, maxWidth: 640, margin: '0 auto' }}>
      <BrandedEmptyState
        iconType="lock"
        title="Access restricted"
        body={`This page is limited to oversight roles. ${who} doesn't have access. Switch identity from the header, or return home.`}
        actions={
          <EuiButton color="primary" fill onClick={() => navigate('/')}>
            Back to home
          </EuiButton>
        }
      />
    </div>
  )
}

export default PersonaGuard
