/**
 * PredictiveWatchBanner — early-warning surface for the predictive demo moment.
 *
 * Reveals the alert for the machine triggered via {@link PredictiveTriggerControl}.
 * Includes an optional maintenance dispatch stub that simulates workflow action.
 */

import { useEffect, useRef, useState } from 'react'
import {
  EuiCallOut,
  EuiButton,
  EuiFlexGroup,
  EuiFlexItem,
  EuiBadge,
  EuiSpacer,
  EuiPopover,
  EuiFormRow,
  EuiFieldText,
  EuiLoadingSpinner,
  EuiText,
  EuiIcon,
} from '@elastic/eui'
import { usePredictiveDemo } from '../../contexts/PredictiveDemoContext'
import {
  dispatchPredictiveMaintenance,
  pollPredictiveDispatch,
  type DispatchExecution,
} from '../../services/monitoringApi'

const RECIPIENT_KEY = 'demo.maintenance.recipient'

interface PredictiveWatchBannerProps {
  onView: (machineName: string) => void
}

export function PredictiveWatchBanner({ onView }: PredictiveWatchBannerProps) {
  const { triggeredAlert } = usePredictiveDemo()

  const [recipient, setRecipient] = useState<string>(() => {
    try {
      return localStorage.getItem(RECIPIENT_KEY) ?? ''
    } catch {
      return ''
    }
  })
  const [popoverOpen, setPopoverOpen] = useState(false)
  const [dispatching, setDispatching] = useState(false)
  const [exec, setExec] = useState<DispatchExecution | null>(null)
  const [error, setError] = useState<string | null>(null)
  const machineRef = useRef<string | null>(null)

  const machineName = triggeredAlert?.machine_name ?? null

  useEffect(() => {
    if (machineRef.current !== machineName) {
      machineRef.current = machineName
      setExec(null)
      setError(null)
      setDispatching(false)
      setPopoverOpen(false)
    }
  }, [machineName])

  if (!triggeredAlert) return null
  const a = triggeredAlert

  const runDispatch = async () => {
    setPopoverOpen(false)
    setError(null)
    setExec(null)
    setDispatching(true)
    try {
      localStorage.setItem(RECIPIENT_KEY, recipient.trim())
    } catch {
      /* localStorage unavailable */
    }
    try {
      const started = await dispatchPredictiveMaintenance({
        entity_name: a.machine_name,
        recipient: recipient.trim() || undefined,
        summary: a.narrative,
      })
      const finalExec = await pollPredictiveDispatch(started.execution_id, setExec)
      setExec(finalExec)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Dispatch failed')
    } finally {
      setDispatching(false)
    }
  }

  const completed = exec?.status === 'completed'
  const failed = exec?.status === 'failed' || exec?.status === 'cancelled'

  const dispatchButton = (
    <EuiButton
      size="s"
      color="danger"
      iconType="email"
      onClick={() => setPopoverOpen((o) => !o)}
      isLoading={dispatching}
      isDisabled={dispatching || completed}
    >
      {completed ? 'Maintenance dispatched' : dispatching ? 'Dispatching…' : 'Dispatch maintenance'}
    </EuiButton>
  )

  return (
    <>
      <EuiCallOut
        title="Predictive early warning — failure developing, act now"
        color="warning"
        iconType="alert"
      >
        <div style={{ marginTop: 8 }}>
          <EuiFlexGroup alignItems="center" gutterSize="m" wrap responsive={false}>
            <EuiFlexItem grow={false}>
              <EuiBadge color="warning">{a.machine_name}</EuiBadge>
            </EuiFlexItem>
            {a.ml?.available && a.ml.max_record_score != null && (
              <EuiFlexItem grow={false}>
                <EuiBadge color="danger" iconType="anomalyChart">
                  ML score {a.ml.max_record_score.toFixed(0)}
                </EuiBadge>
              </EuiFlexItem>
            )}
            {a.deviation && (
              <EuiFlexItem grow={false}>
                <EuiBadge color="hollow">+{a.deviation.temperature_c.toFixed(0)}°C vs baseline</EuiBadge>
              </EuiFlexItem>
            )}
            {a.lead_time_hours != null && (
              <EuiFlexItem grow={false}>
                <EuiBadge color="hollow">~{a.lead_time_hours.toFixed(0)}h to act</EuiBadge>
              </EuiFlexItem>
            )}
            <EuiFlexItem grow={false}>
              <EuiButton size="s" color="warning" fill onClick={() => onView(a.machine_name)}>
                View predictive alert
              </EuiButton>
            </EuiFlexItem>
            <EuiFlexItem grow={false}>
              <EuiPopover
                isOpen={popoverOpen}
                closePopover={() => setPopoverOpen(false)}
                button={dispatchButton}
                anchorPosition="downRight"
              >
                <div style={{ width: 280 }}>
                  <EuiFormRow
                    label="Maintenance lead email"
                    helpText="Template stub — simulates drafting a work order from telemetry."
                  >
                    <EuiFieldText
                      placeholder="maintenance@example.com"
                      value={recipient}
                      onChange={(e) => setRecipient(e.target.value)}
                      compressed
                    />
                  </EuiFormRow>
                  <EuiSpacer size="s" />
                  <EuiButton
                    size="s"
                    color="danger"
                    fill
                    fullWidth
                    iconType="email"
                    onClick={runDispatch}
                  >
                    Draft &amp; email work order
                  </EuiButton>
                </div>
              </EuiPopover>
            </EuiFlexItem>
          </EuiFlexGroup>
          {a.narrative && <p style={{ margin: '8px 0 0', fontSize: 13 }}>{a.narrative}</p>}
        </div>
      </EuiCallOut>

      {(dispatching || exec || error) && (
        <>
          <EuiSpacer size="s" />
          {dispatching && !completed && (
            <EuiText size="s" color="subdued">
              <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
                <EuiFlexItem grow={false}>
                  <EuiLoadingSpinner size="m" />
                </EuiFlexItem>
                <EuiFlexItem grow={false}>
                  Maintenance planner is investigating <strong>{a.machine_name}</strong> and drafting
                  the work order…
                </EuiFlexItem>
              </EuiFlexGroup>
            </EuiText>
          )}
          {completed && (
            <EuiCallOut
              size="s"
              color="success"
              iconType="check"
              title="Work order drafted — the prediction is now an action (demo stub)"
            >
              <EuiText size="s">
                In a production demo, an Elastic Workflow would draft a work order for{' '}
                <strong>{a.machine_name}</strong> from its telemetry and email it to the maintenance
                lead.
              </EuiText>
            </EuiCallOut>
          )}
          {failed && (
            <EuiCallOut size="s" color="danger" iconType="alert" title="Dispatch did not complete">
              <EuiText size="s">
                The workflow run ended with status <strong>{exec?.status}</strong>.
              </EuiText>
            </EuiCallOut>
          )}
          {error && (
            <EuiCallOut size="s" color="danger" iconType="alert" title="Could not dispatch maintenance">
              <EuiText size="s">
                <EuiIcon type="warning" /> {error}
              </EuiText>
            </EuiCallOut>
          )}
        </>
      )}
      <EuiSpacer size="l" />
    </>
  )
}

export default PredictiveWatchBanner
