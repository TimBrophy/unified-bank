/**
 * Fire the first agent message only after the context pack finishes building.
 */

import { useEffect, useRef } from 'react'
import type { AssembledContext, ContextBuildStatus } from '../types/context'
import type { BuildContextRequest } from './useContextBuilder'

interface UseAutoFirstMessageOptions {
  status: ContextBuildStatus
  assembled: AssembledContext | null
  lastRequest: BuildContextRequest | null
  contextEnabled: boolean
  messageCount: number
  onSend: (text: string, systemPrompt: string | null) => void
}

export function useAutoFirstMessage({
  status,
  assembled,
  lastRequest,
  contextEnabled,
  messageCount,
  onSend,
}: UseAutoFirstMessageOptions): void {
  const firedRef = useRef(false)

  useEffect(() => {
    firedRef.current = false
  }, [lastRequest?.clientContext?.query])

  useEffect(() => {
    if (status !== 'complete' && status !== 'disabled' && status !== 'error') return
    const query = lastRequest?.clientContext?.query
    if (!query) return
    if (messageCount > 0) return
    if (firedRef.current) return

    firedRef.current = true

    const systemPrompt =
      contextEnabled && status === 'complete'
        ? (assembled?.system_prompt ?? null)
        : null

    onSend(query, systemPrompt)
  }, [status, assembled, lastRequest, contextEnabled, messageCount, onSend])
}
