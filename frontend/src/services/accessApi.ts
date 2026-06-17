/** Access-control API client — personas and fleet overview for DLS/FLS demo UI. */

export interface DlsLabel {
  field: string
  value: string
  label: string
}

export interface Persona {
  id: string
  label: string
  sublabel: string
  icon: string
  tone: string
  role_id: string
  description: string
  can_see: string[]
  restrictions: string[]
  dls: Record<string, unknown> | null
  dls_labels: DlsLabel[]
  fls_except: string[]
  role_descriptor: Record<string, unknown>
}

export interface AccessOverview {
  total_machines: number
  total_facilities: number
  total_programs: number
}

export async function fetchPersonas(): Promise<Persona[]> {
  const res = await fetch('/api/access/personas')
  if (!res.ok) throw new Error(`Failed to load personas (${res.status})`)
  const data = (await res.json()) as { personas: Persona[] }
  return data.personas
}

export async function fetchAccessOverview(): Promise<AccessOverview> {
  const res = await fetch('/api/access/overview')
  if (!res.ok) throw new Error(`Failed to load access overview (${res.status})`)
  return res.json() as Promise<AccessOverview>
}
