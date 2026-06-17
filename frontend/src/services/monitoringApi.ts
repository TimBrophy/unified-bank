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

export async function fetchFleet(): Promise<FleetResponse> {
  const res = await fetch('/api/monitoring/fleet', { headers: personaHeaders() })
  if (!res.ok) throw new Error(`Failed to load fleet (${res.status})`)
  return res.json() as Promise<FleetResponse>
}
