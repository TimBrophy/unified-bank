# Search Modes Configuration

> Configure which retrieval strategies appear in the search toolbar and how each
> mode maps to `RetrieverBuilder` on `POST /api/search`.
>
> **AI agents**: Do not create a new search backend route. Add or edit entries
> in `frontend/src/config/searchConfig.ts` → `searchModes`.

---

## Concepts

| Term | Meaning |
|------|---------|
| **Search mode** | Toolbar button (label, icon, placeholder) + a **strategy** |
| **Strategy** | Composable retriever recipe sent to the backend |
| **Retrieval** | Base layer: `keyword`, `semantic`, or `hybrid` |
| **Rerank** | Optional cross-encoder wrapper on any retrieval |

A mode like **BM25 + Rerank** is valid:

```typescript
strategy: {
  retrieval: 'keyword',
  rerank: { field: 'description' },
}
```

---

## Quick start

1. Open `frontend/src/config/searchConfig.ts`
2. Import presets from `searchStrategy.ts`
3. Add modes to `searchModes` — toolbar appears when length > 1
4. Optional: set `rerankDefaults` and `RERANK_INFERENCE_ID` in `backend/.env`
5. Optional: add `demoPills` keyed by mode `id`

```typescript
import { SEARCH_STRATEGY_PRESETS } from './searchStrategy'

searchModes: [
  {
    id: 'keyword',
    label: 'BM25',
    icon: 'search',
    tooltip: 'Keyword search',
    placeholder: 'Search…',
    strategy: SEARCH_STRATEGY_PRESETS.keyword,
  },
  {
    id: 'keyword-rerank',
    label: 'BM25 + Rerank',
    icon: 'sortDescending',
    tooltip: 'Keyword + cross-encoder rerank',
    placeholder: 'Search…',
    strategy: SEARCH_STRATEGY_PRESETS.keywordRerank,
  },
],
```

---

## Presets (`SEARCH_STRATEGY_PRESETS`)

| Preset | Retrieval | Notes |
|--------|-----------|-------|
| `keyword` | BM25 / multi_match | Default single-mode behaviour |
| `semantic` | semantic_text only | Requires `semantic_text` field in index |
| `hybrid` | Linear 50/50 | Default fusion is **linear**, not RRF |
| `keywordRerank` | keyword + rerank | Needs `RERANK_INFERENCE_ID` |
| `semanticRerank` | semantic + rerank | Needs semantic field + rerank endpoint |
| `hybridRerank` | hybrid + rerank | Full stack |

Override preset fields per mode:

```typescript
strategy: {
  ...SEARCH_STRATEGY_PRESETS.hybrid,
  hybrid: { fusion: 'linear', semanticWeight: 30 },
}
```

---

## Strategy reference

### `retrieval`

| Value | Backend behaviour |
|-------|-------------------|
| `keyword` | Standard retriever (BM25 / multi_match) |
| `semantic` | semantic_text query only |
| `hybrid` | Linear fusion of keyword + semantic (default) |

### `hybrid` (optional)

```typescript
hybrid: {
  fusion: 'linear',      // default — use 'rrf' for reciprocal rank fusion
  semanticWeight: 50,   // 0 = all keyword, 100 = all semantic
}
```

### `rerank` (optional)

```typescript
rerank: {
  field: 'description',           // required text field
  inferenceEndpoint: '.jina-reranker-v3',  // optional — falls back to env
  windowSize: 100,
}
```

Set shared defaults once:

```typescript
rerankDefaults: {
  field: 'description',
  windowSize: 100,
},
```

And in `backend/.env`:

```bash
RERANK_INFERENCE_ID=<YOUR_RERANK_INFERENCE_ENDPOINT>
```

If rerank is configured but no inference endpoint is set, the backend logs a
warning and runs without the rerank layer.

---

## API contract

`POST /api/search` accepts:

```json
{
  "query": "running shoes",
  "strategy": {
    "retrieval": "keyword",
    "rerank": {
      "field": "description",
      "inference_endpoint": ".jina-reranker-v3",
      "window_size": 100
    }
  }
}
```

Legacy `search_type` (`keyword`, `semantic`, `hybrid`, `auto`) still works
when `strategy` is omitted. Unknown `search_type` values fall back to hybrid
without rerank — prefer sending `strategy` from `searchConfig.searchModes`.

The frontend resolves each toolbar mode via `resolveStrategyForMode()` in
`searchStrategy.ts` and sends the `strategy` object in `useSearchSimple`.

When semantic fields or rerank endpoints are missing, the API returns
`warnings` alongside results so the UI can explain degraded behaviour.

---

## Per-demo examples

### Retail — show progression

```typescript
searchModes: [
  { id: 'keyword', ..., strategy: SEARCH_STRATEGY_PRESETS.keyword },
  { id: 'semantic', ..., strategy: SEARCH_STRATEGY_PRESETS.semantic },
  { id: 'hybrid', ..., strategy: SEARCH_STRATEGY_PRESETS.hybrid },
  { id: 'rerank', ..., strategy: SEARCH_STRATEGY_PRESETS.keywordRerank },
]
```

### Legal — keyword only

Omit `searchModes` or provide a single mode — toolbar is hidden.

### Custom semantic weight per mode

```typescript
{
  id: 'hybrid-keyword-heavy',
  label: 'Hybrid (30% semantic)',
  icon: 'merge',
  tooltip: 'Favour keyword matching',
  placeholder: 'Search…',
  strategy: {
    retrieval: 'hybrid',
    hybrid: { fusion: 'linear', semanticWeight: 30 },
  },
}
```

---

## Field checklist

| Strategy uses | Index needs |
|---------------|-------------|
| `semantic` or `hybrid` | At least one `semantic_text` field |
| `rerank` | Text `field` + inference endpoint in `.env` |
| Facets | Keyword fields in mapping (may need side query for some retriever modes) |

Discover fields: `GET /api/search/fields`

---

## Demo pills

Key pills by mode id:

```typescript
demoPills: {
  keyword: [{ label: 'Laptop', query: 'laptop' }],
  hybrid: [{ label: 'Gift', query: 'gift ideas' }],
}
```

---

## Query Inspector

`SearchPageSimple` shows a subtle **inspect** icon in the results header (popover
mode). Click to view **Query** and **Results** tabs with tree/raw JSON. Full-screen
expand is available inside the popover. Each search sends `include_query: true`.
Disable per hook with `includeQuery: false`. Use `mode="inline"` for lab layouts.

---

## Related files

| File | Role |
|------|------|
| `frontend/src/config/searchConfig.ts` | Mode toolbar + display config |
| `frontend/src/config/searchStrategy.ts` | Types, presets, API helpers |
| `backend/app/routes/search_simple.py` | Strategy → RetrieverBuilder |
| `backend/app/elasticsearch/retriever_builder.py` | Query construction |
| `docs/PAGE_RECIPES.md` | Recipe 2: Search + Analysis layout |
