# Agent Context Pack Pattern

Pre-assemble agent context **before** calling Agent Builder to minimise token burn and tool calls during the conversation.

Demos plug in their own `contextProfile` and client-context collectors without changing the copilot UI.

---

## Two layers

| Layer | Who builds it | When | Examples |
|-------|---------------|------|----------|
| **Client context** | Frontend (`collectClientContext`) | On copilot open — instant, no ES | Query, persona, recently viewed titles, active facet filters, flyout selection, `uiState` |
| **Server context** | Backend (`POST /api/context/build`) | After intent → agent, before chat | Facet aggs, policy percolate, catalog vocabulary, ES user profiles |

```text
User submits query
  → intent detection (search | agent)
  → if agent:
       1. collectClientContext()     ← browser
       2. POST /api/context/build    ← backend profile runs ES sources
       3. wait for assembled prompt
       4. POST /api/agent/chat       ← system_prompt injected once
```

Toggle **Pre-build context** in the copilot panel to A/B compare with/without the pack.

---

## Configuration (per demo)

### 1. Pick a backend profile

In `searchConfig.copilot`:

```typescript
copilot: {
  enabled: true,
  contextProfile: 'default',  // or 'extended'
  agentId: 'your-agent-id',
}
```

Built-in profiles (`backend/app/services/context_profiles.py`):

| Profile | Sources | Use when |
|---------|---------|----------|
| `default` | search_context, recently_viewed, facets | Any index — minimal template |
| `extended` | + customer_profile, policies, vocabulary | Demos with optional profile/policy/catalog indices |

Add a new demo profile:

```python
# backend/app/services/context_profiles.py
CONTEXT_PROFILES["retail"] = [
    "search_context", "recently_viewed", "facets", "customer_profile",
]
```

Implement any new source id in `context_builder.py` (one fetch function per source).

### 2. Collect client context on your page

Use `collectClientContext()` or pass a custom `getClientContext` to `useSearchCopilot`:

```typescript
import { collectClientContext } from '../services/collectClientContext'

const copilot = useSearchCopilot({
  enabled: true,
  onSearch: runSearch,
  contextProfile: searchConfig.copilot?.contextProfile ?? 'default',
  getClientContext: (query) => collectClientContext({
    query,
    profileId: isGuest ? null : profileId,
    profileContext,
    recentlyViewed,
    activeFilters: filters,
    selectedResultId: detailHit?.id ?? null,
    uiState: { searchMode: activeMode },  // demo-specific
  }),
})
```

`ClientContext` fields (`frontend/src/types/clientContext.ts`):

- `query` — required
- `profileId` / `profileContext` — persona from ProfileProvider
- `recentlyViewed` — titles user clicked
- `activeFilters` — facet state when copilot opened
- `selectedResultId` — flyout product id
- `uiState` — arbitrary JSON for demo-specific UI (cart, mode, map viewport, etc.)

### 3. Optional ES indices (server sources)

Set in `backend/.env` when using the `extended` profile:

```bash
DEMO_USER_PROFILES_INDEX=demo-user-profiles
SEARCH_POLICIES_INDEX=search-policies
ES_CATALOG_INDEX=catalog-metadata
SEARCH_INDEX=search-ecommerce   # used by facets source
```

Missing indices are **skipped gracefully** — the source card shows `empty`, build continues.

---

## API contract

### `POST /api/context/build` (streaming NDJSON)

Request:

```json
{
  "client_context": {
    "query": "gift ideas for someone who likes gardening",
    "profile_id": "user-alex",
    "profile_context": "--- CUSTOMER PROFILE ---\n...",
    "recently_viewed": ["Ceramic plant pot"],
    "active_filters": { "category": "Gifts" },
    "ui_state": { "searchMode": "hybrid" }
  },
  "context_profile": "extended",
  "context_enabled": true
}
```

Response stream: one JSON object per line — source cards, then final `assembled` line with `system_prompt`.

### `POST /api/context/pack` (single JSON)

Same request body; returns full pack for external LLMs / Copilot SDK integration.

### Agent injection

First chat message includes:

```text
--- ASSEMBLED CONTEXT (system) ---
<assembled prompt>
--- END CONTEXT ---

<user message>
```

Set `context_enabled: true` + `system_prompt` on `POST /api/agent/chat`. Follow-up messages do **not** resend the pack.

---

## Testing

1. Enable copilot in `searchConfig.ts` (see commented example in default config)
2. Set `AGENT_ID` in `backend/.env`
3. Open `/search` → submit a conversational query → watch context cards stream
4. Toggle **Pre-build context** off → compare tool calls / tokens

For a minimal setup without optional indices: use `contextProfile: 'default'` — facets still work against `SEARCH_INDEX`.

---

## Key files

| Layer | Path |
|-------|------|
| Pattern doc | `docs/AGENT_CONTEXT_PACK.md` |
| Client types | `frontend/src/types/clientContext.ts` |
| Client collector | `frontend/src/services/collectClientContext.ts` |
| Copilot hook | `frontend/src/hooks/useSearchCopilot.ts` |
| Context stream hook | `frontend/src/hooks/useContextBuilder.ts` |
| Build UI | `frontend/src/components/search/copilot/ContextBuildSummary.tsx` |
| Profile registry | `backend/app/services/context_profiles.py` |
| Source fetchers | `backend/app/services/context_builder.py` |
| API routes | `backend/app/routes/context.py` |
| Agent injection | `backend/app/services/agent_chat.py` |

---

## Adding a new server source (checklist)

1. Add source id to one or more profiles in `context_profiles.py`
2. Implement `_fetch_<source>()` in `context_builder.py`
3. Wire it in `stream_context_pack()` behind the profile gate
4. Add `_format_<source>_section()` + include in `assemble_system_prompt()`
5. Add to `EXPECTED_CONTEXT_SOURCES` in `frontend/src/types/context.ts` (UI ordering)
6. Test via `curl -X POST /api/context/build ...`

Client-only context (no ES): extend `ClientContext.uiState` and format it in `_build_search_context` or a new local source — no index required.
