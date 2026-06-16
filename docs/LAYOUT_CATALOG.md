# Layout Catalog

> Composable layout primitives for demo pages. **Read this before inventing new page structure.**
>
> Pair with [PAGE_RECIPES.md](./PAGE_RECIPES.md) for full-page patterns and
> [COMPONENT_REGISTRY.md](./COMPONENT_REGISTRY.md) for component maturity.

---

## Layout primitives (`frontend/src/layouts/`)

| Layout | File | Use when |
|--------|------|----------|
| **DetailFlyout** | `layouts/DetailFlyout.tsx` | Right-side detail panel for any master-detail flow (search hit, store, document) |
| **FacetedSearchLayout** | `layouts/FacetedSearchLayout.tsx` | Search pages with optional facet sidebar + results grid |

### DetailFlyout

Standardises `EuiFlyout` header + body. Used by geo (`StoreDetailPanel`) and search result viewers.

```tsx
import { DetailFlyout } from '../layouts';

<DetailFlyout
  isOpen={isOpen}
  onClose={onClose}
  title="Product name"
  subtitle="Optional meta line"
  headerIcon="package"
  size="m"
>
  {/* scrollable body content */}
</DetailFlyout>
```

### FacetedSearchLayout

Slot-based search page shell. **SearchPageSimple** is the reference implementation.

```tsx
import { FacetedSearchLayout } from '../layouts';

<FacetedSearchLayout
  title="Product Search"
  headerActions={<PageInfoButton {...PAGE_INFO.search} />}
  banners={<ConfigWarningBanner />}
  toolbar={<SearchModeToolbar />}
  searchBar={<SearchBarRow />}
  pills={<DemoPills />}
  resultsHeader={<ResultsMetaRow />}
  sidebar={<FacetSidebar />}
  results={<ResultsGrid />}
  detailPanel={<SearchResultDetailView hit={selected} onClose={clear} />}
/>
```

**Slots**

| Slot | Required | Purpose |
|------|----------|---------|
| `title` | yes | Page `<h1>` |
| `searchBar` | yes | Query input row |
| `results` | yes | Grid, list, or map |
| `headerActions` | no | Top-right actions |
| `banners` | no | Errors, config warnings |
| `toolbar` | no | Mode toggles, strategy pills |
| `pills` | no | Demo query suggestions |
| `resultsHeader` | no | Hit count, sort, QueryInspector |
| `sidebar` | no | Facet filters (`null` hides) |
| `detailPanel` | no | Flyout or modal for selected item |

---

## Default result viewers (`frontend/src/components/search/resultViewers/`)

| Viewer | When used |
|--------|-----------|
| **SearchResultDetailView** | Router — picks viewer automatically |
| **ProductResultFlyout** | Configured index with `display.title` mapped |
| **GenericResultFlyout** | Unconfigured index — highlights + JSON tree |
| **ProductDetailContent** | Shared body (flyout + modal) |

### SearchResultDetailView (default)

Wired into **SearchPageSimple** — clicking a result opens a flyout by default.

```tsx
import { SearchResultDetailView } from '../components/search/resultViewers';

<SearchResultDetailView
  hit={selectedHit}
  onClose={() => setSelectedHit(null)}
  isConfigured={isConfigured}
  presentation="flyout"  // or "modal"
/>
```

**Override for custom demos**

```tsx
<SearchPageSimple
  renderDetail={(hit, onClose) => <MyCustomPanel hit={hit} onClose={onClose} />}
/>
```

---

## Search copilot (`SearchCopilotLayout`)

Intent-routed slide-in agent chat beside search results.

**Flow**

1. User submits query → search runs immediately (results visible)
2. Intent detection runs via `POST /api/intent/detect` (backend-owned strategies)
3. `agent` intent → chat panel slides in (~40% width); `search` intent → results only
4. While chat is open: search bar greyed out, facet sidebar collapsed to rail

**Enable in `searchConfig`**

```typescript
copilot: {
  enabled: true,
  assistantName: 'Shopping Assistant',
  greeting: 'I can help you find the right products…',
}
```

**Demo routing control** — header shows Search | Auto | Chat toggle (`CopilotRouteModeSelector`).

**Agent-style demo queries** (example pills when `copilot.enabled`):

- `gift ideas for tech enthusiast`
- `comfortable running shoes under $100`
- `something for a formal dinner`

**Key files**

| File | Role |
|------|------|
| `layouts/SearchCopilotLayout.tsx` | Split viewport with slide-in chat |
| `hooks/useSearchCopilot.ts` | Page state: search → detecting → split |
| `hooks/useIntentDetection.ts` | Calls backend API; route modes are UI overrides only |
| `services/intentApi.ts` | `POST /api/intent/detect` client |
| `components/search/copilot/SearchCopilotPanel.tsx` | ChatContainer in bordered panel |
| `backend/app/routes/intent.py` | Intent API route |
| `backend/app/services/intent_detection.py` | Heuristics, LLM, classifier strategies |

**Backend strategies** (`INTENT_DETECT_MODE` in `backend/.env`):

| Mode | Description |
|------|-------------|
| `heuristics` | Regex patterns (default) |
| `llm` | LLM via `LLM_PROXY_*` |
| `classifier` | Future ES inference model (`INTENT_CLASSIFIER_ENDPOINT`) |

Frontend sends `mode: "auto"` by default (uses server config). Demo UI **Search | Auto | Chat** bypasses detection when not in Auto.

---

## Existing layouts (not in `layouts/` yet)

| Component | Path | Pattern |
|-----------|------|---------|
| SplitChatContentLayout | `components/common/SplitChatContentLayout.tsx` | Fixed viewport chat + tabbed content |
| Layout | `components/layout/Layout.tsx` | App shell with header + outlet |

Use **SplitChatContentLayout** for agent + context pages (Recipe 3 in PAGE_RECIPES).

---

## Agent checklist

1. Pick layout from this catalog (don't rebuild page chrome).
2. Use **default result viewers** unless the demo needs custom detail UI.
3. Override via slots (`renderDetail`, `renderResult`, `headerActions`) not forks.
4. Add new reusable layouts to `frontend/src/layouts/` and update this file.
