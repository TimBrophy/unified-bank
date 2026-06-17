/**
 * MonitoringConsoleExamplePage — template example for fleet health triage consoles.
 *
 * Uses fixture data from /api/monitoring/fleet with persona-scoped filtering.
 * Demonstrates StatusCard, ActivityFeed, AccessScopeBanner, and DetailFlyout patterns.
 */

import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  EuiFlexGroup,
  EuiFlexItem,
  EuiPageTemplate,
  EuiPanel,
  EuiStat,
  EuiText,
  EuiSpacer,
  EuiFieldSearch,
  EuiSelect,
  EuiLoadingSpinner,
  EuiCallOut,
  EuiBadge,
} from '@elastic/eui'
import { StatusCard } from '../../components/common/StatusCard'
import { ActivityFeed } from '../../components/common/ActivityFeed'
import { BaselineChart } from '../../components/common/BaselineChart'
import { AccessScopeBanner } from '../../components/access/AccessScopeBanner'
import { PredictiveTriggerControl } from '../../components/monitoring/PredictiveTriggerControl'
import { PredictiveWatchBanner } from '../../components/monitoring/PredictiveWatchBanner'
import { ResetDemoControl } from '../../components/monitoring/ResetDemoControl'
import { BrandedEmptyState } from '../../components/common/BrandedEmptyState'
import { DetailFlyout } from '../../layouts/DetailFlyout'
import { useAccessOptional } from '../../contexts/AccessContext'
import {
  fetchFleet,
  fetchPredictiveDetail,
  type FleetResponse,
  type MonitoringEntity,
  type PredictiveAlert,
} from '../../services/monitoringApi'
import { statusVisual, severityColor } from '../../utils/statusVisual'

const REFRESH_MS = 15000

export function MonitoringConsoleExamplePage() {
  const access = useAccessOptional()
  const [data, setData] = useState<FleetResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<MonitoringEntity | null>(null)
  const [predictiveDetail, setPredictiveDetail] = useState<PredictiveAlert | null>(null)
  const [query, setQuery] = useState('')
  const [facility, setFacility] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')

  const loadFleet = useCallback(async (opts?: { silent?: boolean }) => {
    if (!opts?.silent) setLoading(true)
    try {
      const r = await fetchFleet()
      setData(r)
      setError(null)
    } catch (e) {
      if (!opts?.silent) setError(e instanceof Error ? e.message : 'Failed to load fleet')
    } finally {
      if (!opts?.silent) setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadFleet()
  }, [loadFleet, access?.currentPersonaId])

  useEffect(() => {
    if (!selected) {
      setPredictiveDetail(null)
      return
    }
    let cancelled = false
    fetchPredictiveDetail(selected.entity_id)
      .then((detail) => {
        if (!cancelled) setPredictiveDetail(detail)
      })
      .catch(() => {
        if (!cancelled) setPredictiveDetail(null)
      })
    return () => {
      cancelled = true
    }
  }, [selected, access?.currentPersonaId])

  const openMachine = useCallback(
    (machineName: string) => {
      const entity = data?.entities.find((e) => e.entity_name === machineName)
      if (entity) setSelected(entity)
    },
    [data],
  )

  useEffect(() => {
    const id = window.setInterval(() => loadFleet({ silent: true }), REFRESH_MS)
    return () => window.clearInterval(id)
  }, [loadFleet, access?.currentPersonaId])

  const facilities = useMemo(() => {
    const set = new Set((data?.entities ?? []).map((m) => m.facility))
    return ['all', ...Array.from(set)]
  }, [data])

  const filtered = useMemo(() => {
    let rows = data?.entities ?? []
    if (facility !== 'all') rows = rows.filter((m) => m.facility === facility)
    if (statusFilter !== 'all') rows = rows.filter((m) => m.status === statusFilter)
    if (query.trim()) {
      const q = query.trim().toLowerCase()
      rows = rows.filter(
        (m) =>
          m.entity_name.toLowerCase().includes(q) ||
          m.entity_type.toLowerCase().includes(q),
      )
    }
    return rows
  }, [data, facility, statusFilter, query])

  const feedItems = useMemo(
    () =>
      (data?.entities ?? [])
        .filter((m) => m.active_alarm_count > 0)
        .map((m) => ({
          id: m.entity_id,
          title: m.entity_name,
          subtitle: m.entity_type,
          isActive: !!m.active_alarm_code,
          severity: m.active_alarm_severity,
          eventCount: m.active_alarm_count,
          timestamp: m.last_reading,
          detail: m.active_alarm_code
            ? `${m.active_alarm_code} · active · ${m.facility}`
            : undefined,
        })),
    [data],
  )

  if (loading && !data) {
    return (
      <EuiPageTemplate paddingSize="l">
        <EuiFlexGroup justifyContent="center" style={{ minHeight: 320 }}>
          <EuiFlexItem grow={false}>
            <EuiLoadingSpinner size="xl" />
          </EuiFlexItem>
        </EuiFlexGroup>
      </EuiPageTemplate>
    )
  }

  return (
    <EuiPageTemplate panelled={false} restrictWidth={false}>
      <EuiPageTemplate.Section paddingSize="l" style={{ paddingTop: 72 }}>
        <EuiText><h1>Operations Center</h1></EuiText>
        <EuiText size="s" color="subdued">
          Example monitoring console — fixture fleet with persona-scoped visibility.
        </EuiText>
        <EuiSpacer size="m" />
        <AccessScopeBanner visibleCount={data?.summary.total} />
        <EuiSpacer size="m" />
        <PredictiveTriggerControl />
        <EuiSpacer size="m" />
        <PredictiveWatchBanner onView={openMachine} />
        <ResetDemoControl />
        <EuiSpacer size="m" />

        {error && (
          <>
            <EuiCallOut title="Could not load fleet" color="danger" iconType="alert">
              {error}
            </EuiCallOut>
            <EuiSpacer size="m" />
          </>
        )}

        {data && (
          <EuiFlexGroup gutterSize="m" wrap>
            <EuiFlexItem grow={false} style={{ minWidth: 140 }}>
              <EuiPanel hasBorder paddingSize="m">
                <EuiStat title={data.summary.total} description="Machines" titleSize="m" />
              </EuiPanel>
            </EuiFlexItem>
            <EuiFlexItem grow={false} style={{ minWidth: 140 }}>
              <EuiPanel hasBorder paddingSize="m">
                <EuiStat title={data.summary.online} description="Online" titleColor="success" titleSize="m" />
              </EuiPanel>
            </EuiFlexItem>
            <EuiFlexItem grow={false} style={{ minWidth: 140 }}>
              <EuiPanel hasBorder paddingSize="m">
                <EuiStat title={data.summary.alarm_count} description="Alarm events" titleColor="danger" titleSize="m" />
              </EuiPanel>
            </EuiFlexItem>
            <EuiFlexItem grow={false} style={{ minWidth: 140 }}>
              <EuiPanel hasBorder paddingSize="m">
                <EuiStat title={`${data.summary.avg_utilization}%`} description="Avg utilization" titleSize="m" />
              </EuiPanel>
            </EuiFlexItem>
          </EuiFlexGroup>
        )}

        <EuiSpacer size="l" />
        <EuiFlexGroup gutterSize="m" alignItems="center">
          <EuiFlexItem grow={2}>
            <EuiFieldSearch
              placeholder="Search machines…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              isClearable
            />
          </EuiFlexItem>
          <EuiFlexItem grow={false} style={{ minWidth: 160 }}>
            <EuiSelect
              options={facilities.map((f) => ({
                value: f,
                text: f === 'all' ? 'All facilities' : f,
              }))}
              value={facility}
              onChange={(e) => setFacility(e.target.value)}
            />
          </EuiFlexItem>
          <EuiFlexItem grow={false} style={{ minWidth: 140 }}>
            <EuiSelect
              options={[
                { value: 'all', text: 'All statuses' },
                { value: 'Running', text: 'Running' },
                { value: 'Alarm', text: 'Alarm' },
                { value: 'Warning', text: 'Warning' },
                { value: 'Idle', text: 'Idle' },
                { value: 'Offline', text: 'Offline' },
              ]}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            />
          </EuiFlexItem>
        </EuiFlexGroup>

        <EuiSpacer size="m" />
        <EuiFlexGroup gutterSize="l" alignItems="stretch">
          <EuiFlexItem grow={3}>
            {filtered.length === 0 ? (
              <BrandedEmptyState
                iconType="visGauge"
                title="No machines match"
                body="Try clearing filters or switching to a persona with broader access."
              />
            ) : (
              <EuiFlexGroup gutterSize="m" wrap>
                {filtered.map((m) => {
                  const sv = statusVisual(m.status)
                  const tempHot = m.temperature_c >= 65
                  return (
                    <EuiFlexItem key={m.entity_id} style={{ minWidth: 280, maxWidth: 400 }}>
                      <StatusCard
                        title={m.entity_name}
                        subtitle={`${m.entity_type} · ${m.facility}`}
                        status={sv}
                        metrics={[
                          {
                            label: 'Spindle',
                            value: Math.round(m.speed_rpm).toLocaleString(),
                            suffix: 'rpm',
                          },
                          {
                            label: 'Temp',
                            value: m.temperature_c.toFixed(1),
                            suffix: '°C',
                            warn: tempHot,
                          },
                        ]}
                        progress={{ value: m.utilization, label: 'Utilization' }}
                        badge={
                          m.active_alarm_code
                            ? {
                                label: m.active_alarm_code,
                                severity: m.active_alarm_severity,
                              }
                            : undefined
                        }
                        onClick={() => setSelected(m)}
                      />
                    </EuiFlexItem>
                  )
                })}
              </EuiFlexGroup>
            )}
          </EuiFlexItem>
          <EuiFlexItem grow={2}>
            <ActivityFeed
              items={feedItems}
              onSelect={(item) => {
                const entity = data?.entities.find((e) => e.entity_id === item.id)
                if (entity) setSelected(entity)
              }}
              title="Recent alarm activity"
              subtitle="fixture window"
            />
          </EuiFlexItem>
        </EuiFlexGroup>

        <DetailFlyout
          isOpen={!!selected}
          onClose={() => setSelected(null)}
          title={selected?.entity_name ?? ''}
          subtitle={selected ? `${selected.entity_type} · ${selected.facility}` : undefined}
          headerIcon="gear"
        >
          {selected && (
            <>
              <EuiBadge color={statusVisual(selected.status).color}>{selected.status}</EuiBadge>
              <EuiSpacer size="m" />
              <EuiText size="s">
                Program:{' '}
                {selected.program_id_redacted || selected.program_id === null ? (
                  <EuiBadge color="hollow" iconType="lock">
                    Restricted by field-level security
                  </EuiBadge>
                ) : (
                  selected.program_id
                )}
              </EuiText>
              <EuiSpacer size="s" />
              <EuiText size="s">
                RPM: <strong>{Math.round(selected.speed_rpm).toLocaleString()}</strong> · Temp:{' '}
                <strong>{selected.temperature_c.toFixed(1)}°C</strong> · Utilization:{' '}
                <strong>{selected.utilization}%</strong>
              </EuiText>
              {selected.active_alarm_code && (
                <>
                  <EuiSpacer size="m" />
                  <EuiBadge color={severityColor(selected.active_alarm_severity)}>
                    {selected.active_alarm_code}
                  </EuiBadge>
                </>
              )}
              {predictiveDetail?.available && predictiveDetail.baseline && predictiveDetail.actual && (
                <>
                  <EuiSpacer size="l" />
                  <EuiText size="s">
                    <strong>Predictive early warning</strong>
                  </EuiText>
                  <EuiText size="xs" color="subdued">
                    Spindle temperature vs model-learned baseline
                    {predictiveDetail.ml?.max_record_score != null &&
                      ` · ML score ${predictiveDetail.ml.max_record_score.toFixed(0)}`}
                  </EuiText>
                  <EuiSpacer size="s" />
                  <BaselineChart
                    actual={predictiveDetail.actual.map((p) => ({
                      timestamp: p.timestamp,
                      value: p.temperature_c,
                    }))}
                    baseline={predictiveDetail.baseline.temperature_c}
                    onsetTimestamp={predictiveDetail.onset_timestamp}
                    valueSuffix="°C"
                  />
                  {predictiveDetail.narrative && (
                    <>
                      <EuiSpacer size="s" />
                      <EuiText size="xs" color="subdued">
                        {predictiveDetail.narrative}
                      </EuiText>
                    </>
                  )}
                </>
              )}
            </>
          )}
        </DetailFlyout>
      </EuiPageTemplate.Section>
    </EuiPageTemplate>
  )
}

export default MonitoringConsoleExamplePage
