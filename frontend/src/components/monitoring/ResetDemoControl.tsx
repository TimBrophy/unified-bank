/**
 * ResetDemoControl — presenter control to return the demo to a clean starting state.
 * Clears the triggered predictive alert and resets identity to full_access.
 */

import { useState } from 'react'
import {
  EuiPanel,
  EuiFlexGroup,
  EuiFlexItem,
  EuiButton,
  EuiText,
  EuiIcon,
  EuiBadge,
  EuiSpacer,
} from '@elastic/eui'
import { usePredictiveDemo } from '../../contexts/PredictiveDemoContext'
import { useAccess } from '../../contexts/AccessContext'

const DEFAULT_PERSONA_ID = 'full_access'

export function ResetDemoControl() {
  const { reset: resetPredictive, triggered } = usePredictiveDemo()
  const { setPersona, currentPersonaId } = useAccess()
  const [justReset, setJustReset] = useState(false)

  const isDirty = triggered != null || currentPersonaId !== DEFAULT_PERSONA_ID

  const handleReset = () => {
    resetPredictive()
    setPersona(DEFAULT_PERSONA_ID)
    setJustReset(true)
    window.setTimeout(() => setJustReset(false), 2500)
  }

  return (
    <EuiPanel hasBorder paddingSize="m" color="subdued">
      <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false} wrap>
        <EuiFlexItem grow={false}>
          <EuiIcon type="refresh" color="primary" />
        </EuiFlexItem>
        <EuiFlexItem grow={false}>
          <EuiText size="s">
            <strong>Reset demo state</strong>
          </EuiText>
        </EuiFlexItem>
        <EuiFlexItem grow={false}>
          <EuiBadge color="hollow">presenter control</EuiBadge>
        </EuiFlexItem>
        <EuiFlexItem />
        <EuiFlexItem grow={false}>
          <EuiButton
            size="s"
            iconType="refresh"
            color={justReset ? 'success' : 'primary'}
            onClick={handleReset}
            disabled={!isDirty && !justReset}
          >
            {justReset ? 'Reset done' : 'Reset demo'}
          </EuiButton>
        </EuiFlexItem>
      </EuiFlexGroup>
      <EuiSpacer size="xs" />
      <EuiText size="xs" color="subdued">
        Clears the triggered predictive alert and returns to the default full-access identity.
      </EuiText>
    </EuiPanel>
  )
}

export default ResetDemoControl
