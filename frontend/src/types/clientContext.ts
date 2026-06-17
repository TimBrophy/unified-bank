/**
 * Client-side context collected in the browser before the agent is called.
 *
 * This is the "what the user is doing right now" layer — cheap to gather,
 * no Elasticsearch round-trips. The backend context profile adds ES-backed
 * sources on top (policies, facets, profiles index, etc.).
 *
 * See docs/AGENT_CONTEXT_PACK.md
 */

export interface ClientContext {
  /** Active search query that triggered copilot */
  query: string
  /** Demo persona id (guest = null) */
  profileId?: string | null
  /** Natural-language profile string from useProfileContext */
  profileContext?: string | null
  /** Product titles the user clicked in this session */
  recentlyViewed?: string[]
  /** Active facet filters when copilot opened */
  activeFilters?: Record<string, string>
  /** Optional detail flyout product id */
  selectedResultId?: string | null
  /** Extensible UI state — demo-specific keys only */
  uiState?: Record<string, unknown>
}
