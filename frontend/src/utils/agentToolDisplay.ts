/**
 * Human-readable labels for Agent Builder tool IDs in chat UI.
 */

const TOOL_LABELS: Record<string, string> = {
  'platform.core.search': 'Search index',
  'platform.core.esql': 'ES|QL query',
  'platform.core.get_document_by_id': 'Get document',
  'platform.core.list_indices': 'List indices',
  'platform.core.get_index_mapping': 'Index mapping',
  'platform.core.get_workflow_execution_status': 'Workflow status',
  index_search: 'Search index',
  esql: 'ES|QL query',
}

const CALL_ID_PATTERN = /^call_[\w-]+$/i

/** True when a reasoning line is a raw tool call id, not human text */
export function isRawToolCallId(text: string): boolean {
  return CALL_ID_PATTERN.test(text.trim())
}

/**
 * Resolve a display name for a tool invocation.
 * Prefers explicit tool_id / tool_name over opaque call_* ids.
 */
export function formatToolDisplayName(name?: string, callId?: string): string {
  const candidate = (name || '').trim()
  if (candidate && !CALL_ID_PATTERN.test(candidate)) {
    if (TOOL_LABELS[candidate]) return TOOL_LABELS[candidate]
    // index_search_products → Search index
    if (candidate.startsWith('index_search')) return 'Search index'
    if (candidate.includes('.')) {
      const short = candidate.split('.').pop() || candidate
      return short.replace(/_/g, ' ')
    }
    return candidate.replace(/_/g, ' ')
  }

  if (callId && CALL_ID_PATTERN.test(callId)) {
    return 'Agent tool'
  }

  return callId || name || 'Tool'
}
