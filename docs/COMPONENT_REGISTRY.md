# Component Registry

> **Read this before proposing new code.** Know what already exists, its maturity, and where to find it.

**Status legend**: **Production** (battle-tested) | **Working** (functional, less tested) | **Experimental** (spike/POC) | **Stub** (placeholder)

---

## Frontend Pages

| Page | Path | Status | Use When |
|------|------|--------|----------|
| ChatPage | `pages/ChatPage.tsx` | Production | Single-agent chat with Agent Builder |
| A2AChatPage | `pages/A2AChatPage.tsx` | Production | Multi-agent orchestration with coordinator LLM |
| SearchPageSimple | `pages/SearchPageSimple.tsx` | Production | Faceted search with field discovery and OTel tracking |
| AuditPage | `pages/AuditPage.tsx` | Production | Conversation history, reasoning steps, tool call audit |
| BrandEditorPage | `pages/BrandEditorPage.tsx` | Production | Visual brand theme editor with color pickers and logo upload |
| BrandedDemoPage | `pages/BrandedDemoPage.tsx` | Production | Full-screen branded demo via `?brand=<id>` param |
| MCPExplorerPage | `pages/MCPExplorerPage.tsx` | Production | MCP server tool explorer with schema viewer and test execution |
| OverlayDemoPage | `pages/OverlayDemoPage.tsx` | Production | FloatingChatWidget overlay showcase |
| OverlayGuidePage | `pages/OverlayGuidePage.tsx` | Production | Tampermonkey injection guide with script generator |
| DemoGuidePage | `pages/DemoGuidePage.tsx` | Production | Presenter guide with demo tracks and talking points |
| GeoSearchPage | `pages/GeoSearchPage.tsx` | Working | Geo search with dual map implementations (Leaflet + Mapbox), 5 search modes |
| ProfilePage | `pages/ProfilePage.tsx` | Working | Data-driven demo persona page with stats, attributes, tags, people sections |
| VisualSearchPage | `pages/VisualSearchPage.tsx` | Working | Text-to-image and image-to-image kNN search with Jina CLIP v2 |
| VoiceChatPage | `pages/VoiceChatPage.tsx` | Working | Voice-first chat UX with STT controls and TTS availability fallback |
| WorkflowsPage | `pages/WorkflowsPage.tsx` | Working | Workflow management: health, deploy, run, poll, recipe library |
| WelcomePage | `pages/WelcomePage.tsx` | Production | Landing page with feature cards and connection status |
| BrandedHomePage | `pages/BrandedHomePage.tsx` | Production | Config-driven branded homepage with hero, categories, featured items, assistant CTA |
| MonitoringConsoleExamplePage | `pages/examples/MonitoringConsoleExamplePage.tsx` | Working | Fleet health triage console with predictive early-warning presenter controls, BaselineChart flyout, persona-scoped fixture API |
| AccessControlPage | `pages/AccessControlPage.tsx` | Working | DLS/FLS persona explainer with role descriptors and identity switching |

## Frontend Components

### Chat (`components/chat/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| ChatContainer | `components/chat/ChatContainer.tsx` | Production | Core chat with SSE streaming, exposes `sendMessage` via ref |
| ChatHeader | `components/chat/ChatHeader.tsx` | Production | Title + reset button |
| ChatInput | `components/chat/ChatInput.tsx` | Production | Auto-resize textarea, Enter to send |
| MessageBubble | `components/chat/MessageBubble.tsx` | Production | Role-aware message with markdown, reasoning, tool calls |
| MarkdownContent | `components/chat/MarkdownContent.tsx` | Production | Markdown renderer with syntax highlighting |
| ReasoningSteps | `components/chat/ReasoningSteps.tsx` | Production | Collapsible reasoning step display |
| ToolCallCard | `components/chat/ToolCallCard.tsx` | Production | Expandable tool call params/results |
| SuggestionChips | `components/chat/SuggestionChips.tsx` | Production | Quick prompt suggestion buttons |
| AgentEmptyState | `components/chat/AgentEmptyState.tsx` | Production | Config-injectable empty state — pass `AgentEmptyStateConfig` to set logo, name, tagline, and suggestion cards |
| SourceLinksPanel | `components/chat/SourceLinksPanel.tsx` | Production | Right-panel list of source URLs emitted by the `browser_show_source_links` browser tool |
| QuickPrompts | `components/chat/QuickPrompts.tsx` | Production | Demo prompt pills |
| FloatingChatWidget | `components/chat/FloatingChatWidget.tsx` | Production | Floating chat overlay with FAB toggle |

### A2A (`components/a2a/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| A2AChatContainer | `components/a2a/A2AChatContainer.tsx` | Production | A2A chat with health check and agent selector |
| A2AMessageBubble | `components/a2a/A2AMessageBubble.tsx` | Production | Message bubble with function call visualization |
| A2ASetupRequired | `components/a2a/A2ASetupRequired.tsx` | Production | Setup guide when LLM proxy not configured |
| AgentSelector | `components/a2a/AgentSelector.tsx` | Production | Multi-select for coordinator agents |
| FunctionCallCard | `components/a2a/FunctionCallCard.tsx` | Production | Function call details with agent steps |
| AgentArchitectureGraph | `components/a2a/AgentArchitectureGraph.tsx` | Production | Visual coordinator-agent architecture diagram |

### Audit (`components/audit/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| ConversationList | `components/audit/ConversationList.tsx` | Production | Conversation list with agent filter and search |
| ConversationDetail | `components/audit/ConversationDetail.tsx` | Production | Full conversation view with reasoning and tool calls |

### Layout (`layouts/` + `components/layout/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| DetailFlyout | `layouts/DetailFlyout.tsx` | Working | Reusable EuiFlyout shell for master-detail (search, geo, docs) |
| FacetedSearchLayout | `layouts/FacetedSearchLayout.tsx` | Working | Slot-based search page: sidebar, results, detail panel — see `docs/LAYOUT_CATALOG.md` |
| SearchCopilotLayout | `layouts/SearchCopilotLayout.tsx` | Working | Slide-in agent chat beside search results |
| CopilotRouteModeSelector | `components/search/copilot/CopilotRouteModeSelector.tsx` | Working | Search / Auto / Chat routing toggle in copilot header |
| Layout | `components/layout/Layout.tsx` | Production | Root layout wrapper with AppHeader, route outlet, and fixed header offset |
| AppHeader | `components/layout/AppHeader.tsx` | Production | Main nav with brand switcher and theme toggle |
| AppHeaderSimple | `components/layout/AppHeaderSimple.tsx` | Production | Simplified header variant |
| ThemeToggle | `components/layout/ThemeToggle.tsx` | Production | Light/dark mode toggle |
| PageInfoButton | `components/layout/PageInfoButton.tsx` | Production | Info flyout with page details |
| IdentitySwitcher | `components/layout/IdentitySwitcher.tsx` | Working | Header "Acting as" control for DLS/FLS persona demos |
| PersonaGuard | `components/layout/PersonaGuard.tsx` | Working | Route guard — branded lock screen when persona lacks nav access |

### Geo (`components/geo/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| MapProvider | `components/geo/MapProvider.tsx` | Working | Context for map library selection, viewport state, fit-to-bounds, user geolocation |
| LeafletMap | `components/geo/LeafletMap.tsx` | Working | Leaflet map with markers, heatmap circles, delivery zone polygons, fit-to-bounds |
| MapboxMap | `components/geo/MapboxMap.tsx` | Working | Mapbox GL JS map with vector tiles, heatmap layer, delivery zones (requires `VITE_MAPBOX_TOKEN`) |
| MapControls | `components/geo/MapControls.tsx` | Working | Sidebar: library toggle, search mode radios, zoom controls, radius slider, filters |
| StoreMarker | `components/geo/StoreMarker.tsx` | Working | Shared marker popup content (name, type, rating, distance) |
| StoreDetailPanel | `components/geo/StoreDetailPanel.tsx` | Working | EuiFlyout with full store details on marker click |
| FormatComparisonPanel | `components/geo/FormatComparisonPanel.tsx` | Working | Query inspector showing ES query + response JSON |
| HeatmapLayer | `components/geo/HeatmapLayer.tsx` | Working | Heatmap data preparation utilities |
| DeliveryZoneLayer | `components/geo/DeliveryZoneLayer.tsx` | Working | Delivery zone polygon data extraction |
| VectorTileLayer | `components/geo/VectorTileLayer.tsx` | Working | Info badge for Mapbox-only vector tile mode |

### Media (`components/media/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| VideoPlayer | `components/media/VideoPlayer.tsx` | Working | Native `<video>` with optional segment timeline, static transcript panel; `transcriptUrl` accepted as v2 hook for WebVTT sync |
| MediaResultCard | `components/media/MediaResultCard.tsx` | Working | Horizontal card for VIDEO/PICTURE/AUDIO/STORY results; thumbnail with play overlay, content-type badge, excerpt (supports `<em>` highlights), Find similar + expand actions |
| MediaDetailFlyout | `components/media/MediaDetailFlyout.tsx` | Working | EuiFlyout for media detail — video player or full image + description list metadata; size="l" for video/picture |

### Common (`components/common/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| BrandedEmptyState | `components/common/BrandedEmptyState.tsx` | Production | Brand-themed empty state with icon/image/photo strip, falls back to EUI when no brand vars |
| FeatureGrid | `components/common/FeatureGrid.tsx` | Working | Responsive card grid (3-col desktop, 2-col tablet, 1-col mobile) with images, icons, and click actions |
| HeroSection | `components/common/HeroSection.tsx` | Working | Reusable hero banner with background image, overlay, and centered content; auto-reads brand heroImage |
| PhotoStrip | `components/common/PhotoStrip.tsx` | Working | Horizontal row of images with shape variants (circle, rounded, square) for visual richness |
| SplitChatContentLayout | `components/common/SplitChatContentLayout.tsx` | Working | Fixed-viewport two-column layout for chat + tabbed content panels with internal scrolling |
| TabBar | `components/common/TabBar.tsx` | Working | Custom tab bar with equal-width buttons, icons, badge counts, and content dot indicators |
| TaskSwitcher | `components/common/TaskSwitcher.tsx` | Working | Horizontal pill bar for top-level mode switching with icon and accent colour per task |
| JsonTreeView | `components/common/JsonTreeView.tsx` | Working | Collapsible JSON tree viewer with expand/collapse all, syntax colouring via EUI theme tokens |
| Sparkline | `components/common/Sparkline.tsx` | Working | Inline-SVG mini trend line — no charting library; for status cards and flyouts |
| BaselineChart | `components/common/BaselineChart.tsx` | Working | Actual-vs-baseline time series with deviation onset marker; predictive maintenance narratives |
| StatusCard | `components/common/StatusCard.tsx` | Working | Colour-coded entity card for monitoring grids — status badge, metrics, progress bar |
| ActivityFeed | `components/common/ActivityFeed.tsx` | Working | Severity-sorted activity/alarm feed with empty state; pairs with StatusCard in triage layouts |
| AccessScopeBanner | `components/access/AccessScopeBanner.tsx` | Working | Inline banner showing active persona scope and hidden entity count |

### Monitoring (`components/monitoring/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| PredictiveTriggerControl | `components/monitoring/PredictiveTriggerControl.tsx` | Working | Presenter dropdown to reveal a persona-scoped predictive alert on demand |
| PredictiveWatchBanner | `components/monitoring/PredictiveWatchBanner.tsx` | Working | Early-warning callout with ML score, lead time, view action, and maintenance dispatch stub |
| ResetDemoControl | `components/monitoring/ResetDemoControl.tsx` | Working | Clears triggered predictive state and resets identity to full_access |

### Search (`components/search/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| SearchResultCard | `components/search/SearchResultCard.tsx` | Production | Product card with generic JSON fallback |
| SearchResultDetailView | `components/search/resultViewers/SearchResultDetailView.tsx` | Working | Default detail router — ProductResultFlyout or GenericResultFlyout |
| ProductResultFlyout | `components/search/resultViewers/ProductResultFlyout.tsx` | Working | Config-driven product detail flyout (SearchPageSimple default) |
| GenericResultFlyout | `components/search/resultViewers/GenericResultFlyout.tsx` | Working | Raw JSON + highlights flyout for unconfigured indexes |
| ProductDetailContent | `components/search/resultViewers/ProductDetailContent.tsx` | Working | Shared detail body for flyout and modal |
| ProductDetailModal | `components/search/ProductDetailModal.tsx` | Working | Modal variant — used by VisualSearchPage; prefer flyout for search |
| QueryTuningPanel | `components/search/QueryTuningPanel.tsx` | Working | Field boost sliders + hybrid semantic-weight slider; re-runs search on every change |
| QueryInspector | `components/search/QueryInspector.tsx` | Production | Subtle popover icon on SearchPageSimple; Query + Results tabs, tree/raw JSON, full-screen modal; `inline` mode for lab layouts |
| SearchCopilotPanel | `components/search/copilot/SearchCopilotPanel.tsx` | Working | Agent chat panel in search copilot split view |
| ContextBuildSummary | `components/search/copilot/ContextBuildSummary.tsx` | Working | Streaming context pack cards before agent call; see `docs/AGENT_CONTEXT_PACK.md` |
| DetectingIntentBanner | `components/search/copilot/DetectingIntentBanner.tsx` | Working | Spinner while intent detection runs |
| IntentBadge | `components/search/copilot/IntentBadge.tsx` | Working | Shows direct search vs agent chat routing decision |
| CollapsedFacetRail | `components/search/copilot/CollapsedFacetRail.tsx` | Working | Minimized facet rail when copilot chat is open |
| SearchSummaryBanner | `components/search/SearchSummaryBanner.tsx` | Working | Streaming AI summary banner above results (Google AI Overview style); calls `/api/search/summarise` |

### Voice (`components/voice/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| VoiceChatControls | `components/voice/VoiceChatControls.tsx` | Working | Reusable mic/status control bar (idle/listening/processing/speaking) |

### Profiles (`profiles/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| ProfileProvider | `profiles/ProfileContext.tsx` | Working | Context provider with localStorage + URL param persistence |
| ProfileSwitcher | `profiles/ProfileSwitcher.tsx` | Working | Header dropdown for persona switching |
| useProfileContext | `hooks/useProfileContext.ts` | Working | Natural-language profile string for agent prompts |

### Branding (`components/branding/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| BrandSwitcher | `components/branding/BrandSwitcher.tsx` | Production | Brand theme dropdown |

### Demo (`components/demo/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| DemoPromptPills | `components/demo/DemoPromptPills.tsx` | Production | Configurable demo prompt pills |

### Providers (`components/providers/`)

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| EuiProviderWrapper | `components/providers/EuiProviderWrapper.tsx` | Production | EUI theme provider with colorMode |
| BrandedThemeProvider | `components/providers/BrandedThemeProvider.tsx` | Production | Brand context + CSS variable injection |

### Other

| Component | Path | Status | Notes |
|-----------|------|--------|-------|
| ErrorBoundary | `components/ErrorBoundary.tsx` | Production | React error boundary with EUI styling |

## Frontend Hooks & Services

| Hook/Service | Path | Status | Notes |
|--------------|------|--------|-------|
| useAgentChat | `hooks/useAgentChat.ts` | Production | SSE streaming, tool calls, reasoning |
| useA2AChat | `hooks/useA2AChat.ts` | Production | Coordinator LLM, function calls, agent execution |
| useSearchSimple | `hooks/useSearchSimple.ts` | Production | Query, filters, pagination, aggregations |
| agentApi | `services/agentApi.ts` | Production | Agent Builder SSE client, event normalization |
| auditApi | `services/auditApi.ts` | Production | Conversation history API client |
| analyticsApi | `services/analyticsApi.ts` | Production | ES|QL search analytics (CTR, MRR, zero-results) |
| llmProxyApi | `services/llmProxyApi.ts` | Production | A2A coordinator LLM proxy client |
| useGeoSearch | `hooks/useGeoSearch.ts` | Working | Geo search: nearby, bounding box, aggregations, delivery zone check |
| useVoiceChat | `hooks/useVoiceChat.ts` | Working | Wraps `useAgentChat` with browser STT and chunked TTS playback |
| useTTSPlayback | `hooks/useTTSPlayback.ts` | Working | Queue-based TTS synthesis/playback with abort + cleanup handling |
| workflowsApi | `services/workflowsApi.ts` | Working | Workflows API client (search, deploy, run, poll, cancel) |

## Frontend Utilities

| Utility | Path | Status | Notes |
|---------|------|--------|-------|
| unsplash / STOCK_IMAGES / getStockCategory | `utils/images.ts` | Working | Unsplash URL builder, curated stock image registry (70+ photos, 14 categories), and domain-to-category matcher |
| statusVisual / severityColor / timeAgo | `utils/statusVisual.ts` | Working | Shared status/severity colours and relative time labels for monitoring UIs |

## Frontend Config

| Module | Path | Status | Notes |
|--------|------|--------|-------|
| AgentPersona types + DEFAULT_PERSONA | `config/agentPersona.ts` | Production | `AgentPersona`, `AgentMode`, `AvatarStyle` types + generic default persona; demos extend with their own persona object |
| Browser tool types | `types/browserTools.ts` | Production | `BrowserApiTool`, `BrowserToolInvocation`, `BrowserToolHandlerMap`, `DispatchOptions` — the full browser tools type system |
| ToolCallsPanel | `components/chat/ToolCallsPanel.tsx` | Working | Collapsible tool-call inspector; persists after response |
| Chat browser tools | `config/chatBrowserTools.ts` | Production | `SHOW_SOURCE_LINKS_BROWSER_TOOL` definition, payload parser, and context strings for the Sources panel pattern |

> **Browser tools framework docs**: `docs/BROWSER_TOOLS.md` — quick start, tool ID normalisation, error containment, and debug console API.

## Backend Routes

| Route | Path | Prefix | Status | Notes |
|-------|------|--------|--------|-------|
| Agent Builder | `routes/agent.py` | `/api/agent` | Production | SSE proxy to Agent Builder |
| Search | `routes/search_simple.py` | `/api/search` | Production | Simplified search with OTel, RetrieverBuilder, field boosts, hybrid balance, query inspector |
| AI Search Summary | `routes/search_summary.py` | `/api/search/summarise` | Working | Streaming AI summary banner over top-N results via Agent Builder converse/async |
| Search (Full) | `routes/search.py` | `/api/search` | Production | Full-featured search with ranking |
| Search Fields | `routes/search_fields.py` | `/api/search/fields` | Production | Field config inspection |
| Analytics | `routes/analytics.py` | `/api/analytics` | Production | ES|QL search analytics |
| Tracking | `routes/tracking.py` | `/api/tracking` | Production | OTel event tracking |
| Audit | `routes/audit.py` | `/api/audit` | Production | Conversation history |
| Branding | `routes/branding.py` | `/api/branding` | Production | Brand CRUD (JSON file store) |
| MCP | `routes/mcp.py` | `/api/mcp` | Production | MCP server proxy (JSON-RPC 2.0) |
| A2A Chat | `routes/a2a/chat.py` | `/api/a2a` | Production | Coordinator chat with streaming |
| A2A Health | `routes/a2a/health.py` | `/api/a2a/health` | Production | LLM proxy status check |
| Geo Search | `routes/geo_search.py` | `/api/geo` | Working | Nearby, bounding box, aggregations, vector tiles, delivery zone check |
| Voice | `routes/voice.py` | `/api/voice` | Working | Google Cloud TTS synthesis, voice presets, health check endpoint |
| Workflows | `routes/workflows.py` | `/api/workflows` | Working | Proxy to Kibana Workflows Management API |
| Profiles | `routes/profiles.py` | `/api/profiles` | Working | Demo persona API — ES index or JSON fallback |
| Intent detection | `routes/intent.py` | `/api/intent` | Working | Search vs agent routing for search copilot |
| Context pack | `routes/context.py` | `/api/context` | Working | Pre-build agent context from ES before chat |
| Visual Search | `routes/visual_search.py` | `/api/visual-search` | Working | Jina CLIP v2 text/image kNN search |
| Agent Management | `routes/agent_management.py` | `/api/agent` | Production | CRUD proxy for Agent Builder agents and tools |
| Agno Demo | `routes/agno_demo.py` | `/api/agno` | Experimental | Agno framework POC |

## Backend Libraries

| Module | Path | Status | Notes |
|--------|------|--------|-------|
| ES Client | `elasticsearch/client.py` | Production | Lazy singleton with connection pooling |
| Retriever Builder | `elasticsearch/retriever_builder.py` | Production | Composable retriever patterns: keyword, semantic, hybrid (RRF + linear), query rules, reranking, collapse/variants |
| Query Builder | `elasticsearch/query_builder.py` | Production | Complex ES query DSL builder |
| Search Logic | `elasticsearch/search.py` | Production | Search orchestration (query + retriever + scoring) |
| Models | `elasticsearch/models.py` | Production | Pydantic models for ES documents |
| Config | `config.py` | Production | Pydantic settings with env var loading |
| A2A Functions | `routes/a2a/functions.py` | Production | Function definition builders for agents |
| A2A Handlers | `routes/a2a/handlers.py` | Production | Server/client function handlers |
| Geo Queries | `elasticsearch/geo_queries.py` | Working | Reusable geo query builders (distance, bounding box, shape, aggregation) |
| A2A Agents | `routes/a2a/agents.py` | Production | Agent discovery and management |
