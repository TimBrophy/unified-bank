export interface ContextCard {
  source: string
  label: string
  elastic_source: string
  items: unknown[]
  token_count: number
  duration_ms: number
  status: 'loading' | 'ready' | 'error' | 'empty'
}

export interface AssembledContext {
  system_prompt: string
  total_tokens: number
  build_duration_ms: number
  estimated: boolean
}

export type ContextBuildStatus =
  | 'idle'
  | 'building'
  | 'complete'
  | 'error'
  | 'disabled'

export const EXPECTED_CONTEXT_SOURCES = [
  'customer_profile',
  'search_context',
  'policies',
  'vocabulary',
  'recently_viewed',
  'facets',
] as const

export const DEFAULT_NAIVE_TOKENS = 200
