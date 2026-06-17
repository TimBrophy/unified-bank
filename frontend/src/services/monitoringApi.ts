import { personaHeaders } from './accessStore'

export interface MonitoringEntity {
  entity_id: string
  entity_name: string
  entity_type: string
  facility: string
  status: string
  speed_rpm: number
  temperature_c: number
  utilization: number
  program_id: string | null
  program_id_redacted?: boolean
  active_alarm_code: string | null
  active_alarm_severity: string | null
  active_alarm_count: number
  last_reading: string
}

export interface FleetSummary {
  total: number
  online: number
  alarm_count: number
  avg_utilization: number
  facilities: number
}

export interface FleetResponse {
  summary: FleetSummary
  entities: MonitoringEntity[]
  facilities: string[]
  persona_id: string
}

export interface PredictiveActualPoint {
  timestamp: string
  temperature_c: number
  speed_rpm?: number
}

export interface PredictiveAlert {
  available: boolean
  entity_id?: string
  machine_name: string
  entity_name?: string
  entity_type?: string
  facility?: string
  baseline?: { temperature_c: number; speed_rpm?: number }
  actual?: PredictiveActualPoint[]
  onset_timestamp?: string
  alarm_timestamp?: string
  deviation?: {
    temperature_c: number
    rpm_percent?: number
    peak_temperature_c?: number
    peak_speed_rpm?: number
  }
  lead_time_hours?: number
  ml?: {
    available: boolean
    job_id?: string
    max_record_score?: number
    typical_c?: number
    actual_c?: number
  }
  narrative?: string
}

export interface PredictiveCandidatesResponse {
  alerts: PredictiveAlert[]
  persona_id: string
}

export interface DispatchExecution {
  status: 'running' | 'completed' | 'failed' | 'cancelled'
  execution_id?: string
  kibana_url?: string | null
}

export async function fetchFleet(): Promise<FleetResponse> {
  const res = await fetch('/api/monitoring/fleet', { headers: personaHeaders() })
  if (!res.ok) throw new Error(`Failed to load fleet (${res.status})`)
  return res.json() as Promise<FleetResponse>
}

export async function fetchPredictiveCandidates(): Promise<PredictiveCandidatesResponse> {
  const res = await fetch('/api/monitoring/predictive/candidates', { headers: personaHeaders() })
  if (!res.ok) throw new Error(`Failed to load predictive candidates (${res.status})`)
  return res.json() as Promise<PredictiveCandidatesResponse>
}

export async function fetchPredictiveDetail(entityId: string): Promise<PredictiveAlert> {
  const res = await fetch(`/api/monitoring/predictive/${encodeURIComponent(entityId)}`, {
    headers: personaHeaders(),
  })
  if (!res.ok) throw new Error(`Failed to load predictive detail (${res.status})`)
  return res.json() as Promise<PredictiveAlert>
}

export async function dispatchPredictiveMaintenance(body: {
  entity_name: string
  recipient?: string
  summary?: string
}): Promise<{ execution_id: string }> {
  const res = await fetch('/api/monitoring/predictive/dispatch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...personaHeaders() },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const detail = await res.text()
    throw new Error(detail || `Dispatch failed (${res.status})`)
  }
  return res.json() as Promise<{ execution_id: string }>
}

export async function pollPredictiveDispatch(
  executionId: string,
  onUpdate?: (exec: DispatchExecution) => void,
): Promise<DispatchExecution> {
  const res = await fetch(`/api/monitoring/predictive/dispatch/${encodeURIComponent(executionId)}`, {
    headers: personaHeaders(),
  })
  if (!res.ok) throw new Error(`Failed to poll dispatch (${res.status})`)
  const exec = (await res.json()) as DispatchExecution
  onUpdate?.(exec)
  return exec
}
