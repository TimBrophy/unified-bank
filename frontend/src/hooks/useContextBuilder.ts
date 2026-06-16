import { useCallback, useState } from 'react'
import type {
  AssembledContext,
  ContextBuildStatus,
  ContextCard,
} from '../types/context'
import type { ClientContext } from '../types/clientContext'

interface StreamCardLine {
  source: string
  label: string
  elastic_source: string
  items: unknown[]
  token_count: number
  duration_ms: number
  status: string
}

interface StreamAssembledLine {
  source: 'assembled'
  system_prompt: string
  total_tokens: number
  build_duration_ms: number
  estimated: boolean
  context_profile?: string
}

interface StreamSkippedLine {
  source: 'skipped'
  status: 'disabled'
  total_tokens: number
}

export interface BuildContextRequest {
  clientContext: ClientContext
  contextProfile?: string
  context_enabled: boolean
}

function isAssembledLine(
  data: StreamCardLine | StreamAssembledLine | StreamSkippedLine,
): data is StreamAssembledLine {
  return data.source === 'assembled'
}

function isSkippedLine(
  data: StreamCardLine | StreamAssembledLine | StreamSkippedLine,
): data is StreamSkippedLine {
  return data.source === 'skipped'
}

const CONTEXT_BUILD_TIMEOUT_MS = 45_000

export function useContextBuilder() {
  const [cards, setCards] = useState<ContextCard[]>([])
  const [assembled, setAssembled] = useState<AssembledContext | null>(null)
  const [status, setStatus] = useState<ContextBuildStatus>('idle')
  const [lastRequest, setLastRequest] = useState<BuildContextRequest | null>(null)
  const [contextProfile, setContextProfile] = useState<string>('default')

  const reset = useCallback(() => {
    setCards([])
    setAssembled(null)
    setStatus('idle')
    setLastRequest(null)
  }, [])

  const buildContext = useCallback(async (req: BuildContextRequest) => {
    const query = req.clientContext.query.trim()
    if (!query) return

    const profile = req.contextProfile ?? 'default'
    setLastRequest(req)
    setContextProfile(profile)
    setCards([])
    setAssembled(null)
    setStatus(req.context_enabled ? 'building' : 'disabled')

    try {
      const abortController = new AbortController()
      const timeoutId = window.setTimeout(
        () => abortController.abort(),
        CONTEXT_BUILD_TIMEOUT_MS,
      )

      const response = await fetch('/api/context/build', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_context: {
            query,
            profile_id: req.clientContext.profileId ?? null,
            profile_context: req.clientContext.profileContext ?? null,
            recently_viewed: req.clientContext.recentlyViewed ?? [],
            active_filters: req.clientContext.activeFilters ?? {},
            selected_result_id: req.clientContext.selectedResultId ?? null,
            ui_state: req.clientContext.uiState ?? {},
          },
          context_profile: profile,
          context_enabled: req.context_enabled,
        }),
        signal: abortController.signal,
      })

      clearTimeout(timeoutId)

      if (!response.ok) {
        throw new Error(`Context build failed (${response.status})`)
      }

      const reader = response.body?.getReader()
      if (!reader) {
        throw new Error('No response body for context stream')
      }

      const decoder = new TextDecoder()
      let buffer = ''
      let gotAssembled = false

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        for (const line of lines) {
          const trimmed = line.trim()
          if (!trimmed) continue

          const data = JSON.parse(trimmed) as
            | StreamCardLine
            | StreamAssembledLine
            | StreamSkippedLine

          if (isSkippedLine(data)) {
            setStatus('disabled')
            gotAssembled = true
            continue
          }

          if (data.source === 'error') {
            setStatus('error')
            gotAssembled = true
            continue
          }

          if (isAssembledLine(data)) {
            setAssembled({
              system_prompt: data.system_prompt,
              total_tokens: data.total_tokens,
              build_duration_ms: data.build_duration_ms,
              estimated: data.estimated,
            })
            if (data.context_profile) {
              setContextProfile(data.context_profile)
            }
            setStatus('complete')
            gotAssembled = true
            continue
          }

          const card: ContextCard = {
            source: data.source,
            label: data.label,
            elastic_source: data.elastic_source,
            items: data.items,
            token_count: data.token_count,
            duration_ms: data.duration_ms,
            status:
              data.status === 'ready'
                ? 'ready'
                : data.status === 'error'
                  ? 'error'
                  : data.status === 'empty'
                    ? 'empty'
                    : 'loading',
          }

          setCards((prev) => {
            const idx = prev.findIndex((c) => c.source === card.source)
            if (idx >= 0) {
              const next = [...prev]
              next[idx] = card
              return next
            }
            return [...prev, card]
          })
        }
      }

      if (!gotAssembled) {
        setStatus('error')
      }
    } catch (err) {
      setStatus('error')
      if (err instanceof Error && err.name === 'AbortError') {
        console.warn('Context build timed out')
      }
    }
  }, [])

  return {
    cards,
    assembled,
    status,
    lastRequest,
    contextProfile,
    buildContext,
    reset,
  }
}
