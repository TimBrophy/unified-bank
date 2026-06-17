/**
 * Composable retriever strategies for search modes.
 *
 * Each toolbar mode in searchConfig.searchModes carries a strategy that maps
 * directly to RetrieverBuilder on the backend. See docs/SEARCH_MODES.md.
 */

import type { SearchConfig } from './searchConfig'

/** Base retrieval layer — maps to RetrieverBuilder.build() */
export type RetrievalType = 'keyword' | 'semantic' | 'hybrid'

export type HybridFusion = 'linear' | 'rrf'

export interface HybridStrategyConfig {
  /** Fusion method — linear is the template default */
  fusion?: HybridFusion
  /** 0 = all keyword, 100 = all semantic (linear hybrid only) */
  semanticWeight?: number
}

export interface RerankStrategyConfig {
  /** Text field passed to text_similarity_reranker */
  field: string
  /** Inference endpoint ID — falls back to searchConfig.rerankDefaults */
  inferenceEndpoint?: string
  windowSize?: number
}

/** Full retriever recipe for one search mode */
export interface RetrieverStrategy {
  retrieval: RetrievalType
  hybrid?: HybridStrategyConfig
  rerank?: RerankStrategyConfig
  /** Override auto-discovered semantic_text field (e.g. jinaSemanticText) */
  semanticField?: string
}

/** Shared rerank defaults merged into per-mode strategy.rerank */
export interface RerankDefaults {
  field?: string
  inferenceEndpoint?: string
  windowSize?: number
}

/** Snake_case payload sent to POST /api/search */
export interface ApiRetrieverStrategy {
  retrieval: RetrievalType
  hybrid?: {
    fusion?: HybridFusion
    semantic_weight?: number
  }
  rerank?: {
    field: string
    inference_endpoint?: string
    window_size?: number
  }
  semantic_field?: string
}

/** Named presets — spread into searchModes[].strategy or override fields */
export const SEARCH_STRATEGY_PRESETS = {
  keyword: { retrieval: 'keyword' },
  semantic: { retrieval: 'semantic' },
  hybrid: {
    retrieval: 'hybrid',
    hybrid: { fusion: 'linear', semanticWeight: 50 },
  },
  keywordRerank: {
    retrieval: 'keyword',
    rerank: { field: 'description' },
  },
  semanticRerank: {
    retrieval: 'semantic',
    rerank: { field: 'description' },
  },
  hybridRerank: {
    retrieval: 'hybrid',
    hybrid: { fusion: 'linear', semanticWeight: 50 },
    rerank: { field: 'description' },
  },
} as const satisfies Record<string, RetrieverStrategy>

/** Legacy search_type strings → strategy (backend uses the same mapping) */
export const LEGACY_SEARCH_TYPE_STRATEGIES: Record<string, RetrieverStrategy> = {
  keyword: SEARCH_STRATEGY_PRESETS.keyword,
  semantic: SEARCH_STRATEGY_PRESETS.semantic,
  hybrid: SEARCH_STRATEGY_PRESETS.hybrid,
  auto: SEARCH_STRATEGY_PRESETS.hybrid,
}

/**
 * Resolve a mode strategy with optional rerankDefaults from searchConfig.
 */
export function resolveModeStrategy(
  strategy: RetrieverStrategy,
  config?: Pick<SearchConfig, 'rerankDefaults'>,
): RetrieverStrategy {
  if (!strategy.rerank) {
    return strategy
  }
  const defaults = config?.rerankDefaults
  return {
    ...strategy,
    rerank: {
      field: strategy.rerank.field ?? defaults?.field ?? 'description',
      inferenceEndpoint:
        strategy.rerank.inferenceEndpoint ?? defaults?.inferenceEndpoint,
      windowSize: strategy.rerank.windowSize ?? defaults?.windowSize,
    },
  }
}

/** Convert camelCase config strategy to API snake_case body */
export function strategyToApi(
  strategy: RetrieverStrategy,
  config?: Pick<SearchConfig, 'rerankDefaults'>,
): ApiRetrieverStrategy {
  const resolved = resolveModeStrategy(strategy, config)
  const api: ApiRetrieverStrategy = { retrieval: resolved.retrieval }

  if (resolved.hybrid) {
    api.hybrid = {
      fusion: resolved.hybrid.fusion ?? 'linear',
      semantic_weight: resolved.hybrid.semanticWeight,
    }
  }

  if (resolved.rerank?.field) {
    api.rerank = {
      field: resolved.rerank.field,
      inference_endpoint: resolved.rerank.inferenceEndpoint,
      window_size: resolved.rerank.windowSize,
    }
  }

  if (resolved.semanticField) {
    api.semantic_field = resolved.semanticField
  }

  return api
}

/** Resolve strategy for a mode id from searchConfig.searchModes */
export function getStrategyForModeId(
  modeId: string,
  config: Pick<SearchConfig, 'searchModes' | 'rerankDefaults'>,
): RetrieverStrategy | undefined {
  const mode = config.searchModes?.find((m) => m.id === modeId)
  if (mode?.strategy) {
    return resolveModeStrategy(mode.strategy, config)
  }
  return LEGACY_SEARCH_TYPE_STRATEGIES[modeId]
}

/** Resolve a mode id to the snake_case API strategy payload */
export function resolveStrategyForMode(
  modeId: string,
  config: Pick<SearchConfig, 'searchModes' | 'rerankDefaults'>,
): ApiRetrieverStrategy | undefined {
  const strategy = getStrategyForModeId(modeId, config)
  return strategy ? strategyToApi(strategy, config) : undefined
}
