/**
 * AccessControlPage — explains and demonstrates persona-scoped data access.
 */

import { useNavigate } from 'react-router-dom'
import {
  EuiBadge,
  EuiButton,
  EuiCodeBlock,
  EuiFlexGrid,
  EuiFlexGroup,
  EuiFlexItem,
  EuiPanel,
  EuiSpacer,
  EuiText,
  EuiTitle,
  EuiPageTemplate,
} from '@elastic/eui'
import { useAccess } from '../contexts/AccessContext'

const TONE_HEX: Record<string, string> = {
  primary: '#0b64dd',
  accent: '#bd271e',
  success: '#00a37a',
  warning: '#d97706',
}

export function AccessControlPage() {
  const navigate = useNavigate()
  const { personas, currentPersonaId, setPersona, overview } = useAccess()

  return (
    <EuiPageTemplate panelled={false} restrictWidth={false}>
      <EuiPageTemplate.Section paddingSize="l" style={{ paddingTop: 72 }}>
        <EuiFlexGroup alignItems="center" gutterSize="m">
          <EuiFlexItem grow={false}>
            <EuiTitle size="l"><h1>Data Access Control</h1></EuiTitle>
          </EuiFlexItem>
          <EuiFlexItem grow={false}>
            <EuiBadge color="hollow" iconType="lock">DLS · FLS · Need-to-know</EuiBadge>
          </EuiFlexItem>
        </EuiFlexGroup>

        <EuiSpacer size="s" />
        <EuiText size="s" color="subdued">
          One telemetry pipeline, many clearances. Each identity below maps to an Elasticsearch
          role with Document-Level Security (which documents) and Field-Level Security (which
          fields). The Operations example applies demo-tier filtering via the API; production
          demos should use scoped API keys against real cluster roles.
        </EuiText>

        {overview && (
          <>
            <EuiSpacer size="l" />
            <EuiPanel hasBorder paddingSize="m">
              <EuiText size="s">
                Unscoped fleet: <strong>{overview.total_machines}</strong> machines across{' '}
                <strong>{overview.total_facilities}</strong> facilities — switch persona on the
                Operations page to see the visible set shrink.
              </EuiText>
            </EuiPanel>
          </>
        )}

        <EuiSpacer size="l" />
        <EuiTitle size="s"><h2>Identities</h2></EuiTitle>
        <EuiSpacer size="m" />

        <EuiFlexGrid columns={2} gutterSize="l">
          {personas.map((p) => {
            const active = p.id === currentPersonaId
            const tone = TONE_HEX[p.tone] ?? TONE_HEX.primary
            return (
              <EuiFlexItem key={p.id}>
                <EuiPanel
                  hasBorder
                  paddingSize="m"
                  style={{
                    borderColor: active ? tone : undefined,
                    borderWidth: active ? 2 : 1,
                  }}
                >
                  <EuiFlexGroup justifyContent="spaceBetween" alignItems="flexStart">
                    <EuiFlexItem>
                      <EuiText size="s"><strong>{p.label}</strong></EuiText>
                      <EuiText size="xs" color="subdued">{p.sublabel}</EuiText>
                    </EuiFlexItem>
                    {active && <EuiBadge color="success">Active</EuiBadge>}
                  </EuiFlexGroup>
                  <EuiSpacer size="s" />
                  <EuiText size="s">{p.description}</EuiText>
                  <EuiSpacer size="s" />
                  <EuiText size="xs" color="subdued">
                    Can see: {p.can_see.join(' · ')}
                  </EuiText>
                  {p.restrictions.length > 0 && (
                    <EuiText size="xs" color="subdued">
                      Restrictions: {p.restrictions.join(' · ')}
                    </EuiText>
                  )}
                  <EuiSpacer size="m" />
                  <EuiButton
                    size="s"
                    fill={active}
                    onClick={() => setPersona(p.id)}
                  >
                    {active ? 'Active identity' : `Act as ${p.label}`}
                  </EuiButton>
                  <EuiSpacer size="m" />
                  <EuiText size="xs"><strong>Role descriptor</strong></EuiText>
                  <EuiCodeBlock language="json" isCopyable fontSize="s" paddingSize="s">
                    {JSON.stringify({ [p.role_id]: p.role_descriptor }, null, 2)}
                  </EuiCodeBlock>
                </EuiPanel>
              </EuiFlexItem>
            )
          })}
        </EuiFlexGrid>

        <EuiSpacer size="l" />
        <EuiButton onClick={() => navigate('/examples/monitoring')} iconType="visGauge">
          Open Operations example
        </EuiButton>
      </EuiPageTemplate.Section>
    </EuiPageTemplate>
  )
}

export default AccessControlPage
