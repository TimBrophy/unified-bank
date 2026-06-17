import type { ClientContext } from '../types/clientContext'

export interface CollectClientContextInput {
  query: string
  profileId?: string | null
  profileContext?: string | null
  recentlyViewed?: string[]
  activeFilters?: Record<string, string>
  selectedResultId?: string | null
  uiState?: Record<string, unknown>
}

/**
 * Gather browser-side context for POST /api/context/build.
 * Demo pages extend uiState with domain-specific keys (cart, mode, etc.).
 */
export function collectClientContext(input: CollectClientContextInput): ClientContext {
  return {
    query: input.query.trim(),
    profileId: input.profileId ?? null,
    profileContext: input.profileContext ?? null,
    recentlyViewed: input.recentlyViewed ?? [],
    activeFilters: input.activeFilters ?? {},
    selectedResultId: input.selectedResultId ?? null,
    uiState: input.uiState ?? {},
  }
}
