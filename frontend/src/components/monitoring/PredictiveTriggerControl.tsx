/**
 * PredictiveTriggerControl — presenter control to reveal a predictive early-warning
 * alert on demand. Lists entities the active persona can see that have a predictive
 * story and triggers the shared {@link PredictiveWatchBanner}.
 */

import { useEffect, useState } from 'react'
import {
  EuiPanel,
  EuiFlexGroup,
  EuiFlexItem,
  EuiSelect,
  EuiButton,
  EuiButtonEmpty,
  EuiText,
  EuiIcon,
  EuiBadge,
  EuiSpacer,
} from '@elastic/eui'
import { usePredictiveDemo } from '../../contexts/PredictiveDemoContext'

interface PredictiveTriggerControlProps {
  title?: string
}

export function PredictiveTriggerControl({
  title = 'Predictive early-warning demo',
}: PredictiveTriggerControlProps) {
  const { candidates, triggered, loading, trigger, reset } = usePredictiveDemo()
  const [choice, setChoice] = useState<string>('')

  useEffect(() => {
    if (triggered && candidates.some((c) => c.machine_name === triggered)) {
      setChoice(triggered)
    } else if (candidates.length > 0 && !candidates.some((c) => c.machine_name === choice)) {
      setChoice(candidates[0].machine_name)
    } else if (candidates.length === 0) {
      setChoice('')
    }
  }, [candidates, triggered, choice])

  if (loading || candidates.length === 0) return null

  const selected = candidates.find((c) => c.machine_name === choice)

  return (
    <EuiPanel hasBorder paddingSize="m" color="subdued">
      <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false} wrap>
        <EuiFlexItem grow={false}>
          <EuiIcon type="play" color="warning" />
        </EuiFlexItem>
        <EuiFlexItem grow={false}>
          <EuiText size="s">
            <strong>{title}</strong>
          </EuiText>
        </EuiFlexItem>
        <EuiFlexItem grow={false}>
          <EuiBadge color="hollow">presenter control</EuiBadge>
        </EuiFlexItem>
      </EuiFlexGroup>

      <EuiSpacer size="s" />

      <EuiFlexGroup alignItems="center" gutterSize="m" responsive={false} wrap>
        <EuiFlexItem grow={false} style={{ minWidth: 220 }}>
          <EuiSelect
            compressed
            prepend="Machine"
            aria-label="Machine to trigger predictive alert"
            value={choice}
            onChange={(e) => setChoice(e.target.value)}
            options={candidates.map((c) => ({
              value: c.machine_name,
              text: `${c.machine_name}${c.facility ? ` · ${c.facility}` : ''}`,
            }))}
          />
        </EuiFlexItem>
        <EuiFlexItem grow={false}>
          <EuiButton
            size="s"
            color="warning"
            fill
            iconType="alert"
            disabled={!choice}
            onClick={() => choice && trigger(choice)}
          >
            Trigger predictive alert
          </EuiButton>
        </EuiFlexItem>
        {triggered && (
          <EuiFlexItem grow={false}>
            <EuiButtonEmpty size="s" iconType="cross" onClick={reset}>
              Reset
            </EuiButtonEmpty>
          </EuiFlexItem>
        )}
      </EuiFlexGroup>

      {selected?.deviation && (
        <>
          <EuiSpacer size="xs" />
          <EuiText size="xs" color="subdued">
            {selected.machine_name} is running +{selected.deviation.temperature_c.toFixed(0)}°C above
            baseline
            {selected.lead_time_hours != null &&
              `, ~${selected.lead_time_hours.toFixed(0)}h of warning before the threshold alarm`}
            {selected.ml?.available && selected.ml.max_record_score != null
              ? ` · Elastic ML score ${selected.ml.max_record_score.toFixed(0)}`
              : ''}
            .
          </EuiText>
        </>
      )}
    </EuiPanel>
  )
}

export default PredictiveTriggerControl
