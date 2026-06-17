/**
 * useAgentChat Hook
 * 
 * Custom hook for managing chat state with Elastic Agent Builder.
 * Handles message streaming, tool calls, reasoning steps, and error recovery.
 */

import { useState, useCallback, useRef } from 'react'
import { streamAgentMessage, getErrorMessage, NormalizedEvent, type ConnectionStatus } from '../services/agentApi'
import type { BrowserToolInvocation, BrowserApiTool } from '../types/browserTools'
import { normalizeToolId, getBrowserToolParams } from '../config/browserToolDispatch'
import { isRawToolCallId } from '../utils/agentToolDisplay'

export interface ToolCall {
  /** Opaque tool_call_id from Agent Builder (e.g. call_4653974) */
  id: string
  /** Human-readable tool_id / tool_name when available */
  name?: string
  params: Record<string, unknown>
  status: 'pending' | 'complete' | 'error'
  result?: unknown
}

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  reasoning?: string[]
  toolCalls?: ToolCall[]
  isComplete: boolean
  error?: string
}

interface UseAgentChatOptions {
  initialGreeting?: string
  /** Browser API tool definitions to register with Agent Builder */
  browserApiTools?: BrowserApiTool[]
  /** Callback when a browser tool call is received from the agent */
  onBrowserToolCall?: (invocation: BrowserToolInvocation) => void | Promise<void>
  /** Rich profile context string — injected on the first message of each conversation */
  profileContext?: string | null
  /** Active mode context prefix (e.g. "[Mode: Planner — Help the user plan...]") */
  modeContext?: string | null
  /** Override agent ID for mode-specific routing */
  agentId?: string | null
}

interface UseAgentChatReturn {
  messages: Message[]
  isLoading: boolean
  connectionStatus: ConnectionStatus
  conversationId: string | undefined
  sendMessage: (content: string, options?: SendMessageOptions) => Promise<void>
  cancelStream: () => void
  resetConversation: () => void
}

export interface SendMessageOptions {
  /** Pre-assembled context pack — injected once on first message */
  systemPrompt?: string | null
  contextEnabled?: boolean
}

/**
 * Hook for managing Agent Builder chat interactions.
 */
export function useAgentChat({
  initialGreeting,
  browserApiTools,
  onBrowserToolCall,
  profileContext,
  modeContext,
  agentId,
}: UseAgentChatOptions = {}): UseAgentChatReturn {
  // Initialize with optional greeting message
  const [messages, setMessages] = useState<Message[]>(() =>
    initialGreeting
      ? [{
          id: 'welcome',
          role: 'assistant',
          content: initialGreeting,
          isComplete: true,
        }]
      : []
  )
  
  const [isLoading, setIsLoading] = useState(false)
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>('idle')
  const [conversationId, setConversationId] = useState<string>()
  const abortRef = useRef<AbortController | null>(null)
  const profileSentRef = useRef(false)

  /**
   * Send a message and stream the response.
   */
  const sendMessage = useCallback(async (
    content: string,
    options?: SendMessageOptions,
  ) => {
    if (!content.trim()) return

    const useSystemPrompt = options?.systemPrompt ?? null
    const useContextEnabled = Boolean(options?.contextEnabled && useSystemPrompt)

    // Add user message immediately
    const userMsg: Message = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: content.trim(),
      isComplete: true,
    }

    // Create placeholder for assistant response
    const assistantId = `assistant-${Date.now()}`
    const assistantMsg: Message = {
      id: assistantId,
      role: 'assistant',
      content: '',
      reasoning: [],
      toolCalls: [],
      isComplete: false,
    }

    setMessages(prev => [...prev, userMsg, assistantMsg])
    setIsLoading(true)
    setConnectionStatus('connecting')

    // Set up abort controller for cancellation
    const abortController = new AbortController()
    abortRef.current = abortController

    const shouldSendProfile = !profileSentRef.current && !!profileContext && !useContextEnabled

    try {
      await streamAgentMessage(
        content.trim(),
        conversationId,
        (event: NormalizedEvent) => {
          // Update conversation ID when received
          if (event.conversationId && !conversationId) {
            setConversationId(event.conversationId)
          }

          // Update assistant message based on event type
          setMessages(prev => prev.map(msg => {
            if (msg.id !== assistantId) return msg

            switch (event.type) {
              case 'reasoning': {
                const step = event.data.reasoning as string
                // Agent Builder sometimes emits raw call_* ids as reasoning lines
                if (isRawToolCallId(step)) return msg
                return {
                  ...msg,
                  reasoning: [...(msg.reasoning || []), step],
                }
              }

              case 'tool_call': {
                const toolName = (
                  event.data.tool_id ||
                  event.data.tool_name ||
                  event.data.name
                ) as string | undefined
                const callId = (event.data.tool_call_id as string | undefined) || `tool-${Date.now()}`
                const rawParams = (event.data.params || event.data.arguments || {}) as Record<string, unknown>
                const resolvedName = toolName && !isRawToolCallId(toolName) ? toolName : undefined

                if (toolName && onBrowserToolCall && (toolName.startsWith('browser_') || toolName.startsWith('browser.'))) {
                  const invocation: BrowserToolInvocation = {
                    toolId: normalizeToolId(toolName),
                    toolCallId: callId,
                    payload: getBrowserToolParams(rawParams),
                    timestamp: Date.now(),
                  }
                  try {
                    Promise.resolve(onBrowserToolCall(invocation)).catch(() => {})
                  } catch { /* sync fire-and-forget */ }
                }

                const tools = [...(msg.toolCalls || [])]
                const existingIdx = tools.findIndex(t => t.id === callId)
                const entry: ToolCall = {
                  id: callId,
                  name: resolvedName || tools[existingIdx]?.name,
                  params: rawParams,
                  status: 'pending',
                }
                if (existingIdx >= 0) {
                  tools[existingIdx] = { ...tools[existingIdx], ...entry }
                } else {
                  tools.push(entry)
                }

                return { ...msg, toolCalls: tools }
              }

              case 'tool_result': {
                const callId = event.data.tool_call_id as string | undefined
                const resultToolName = (
                  event.data.tool_id ||
                  event.data.tool_name ||
                  event.data.name
                ) as string | undefined
                const tools = [...(msg.toolCalls || [])]
                const idx = callId
                  ? tools.findIndex(t => t.id === callId)
                  : tools.length - 1

                if (idx >= 0) {
                  const resolvedName = resultToolName && !isRawToolCallId(resultToolName)
                    ? resultToolName
                    : tools[idx].name
                  tools[idx] = {
                    ...tools[idx],
                    name: resolvedName,
                    status: 'complete',
                    result: event.data.result ?? event.data.output ?? event.data.results,
                  }
                }

                return { ...msg, toolCalls: tools }
              }

              case 'text_chunk': {
                const text = (event.data.text_chunk || event.data.text || '') as string
                return { ...msg, content: msg.content + text }
              }

              case 'message_complete': {
                // Only use message_content if it has actual content
                // Prefer streamed content if available (it's already complete)
                const finalContent = event.data.message_content as string | undefined
                return {
                  ...msg,
                  content: msg.content || finalContent || '',
                  isComplete: true,
                }
              }

              case 'error':
                return {
                  ...msg,
                  error: getErrorMessage(new Error(event.data.message as string)),
                }

              default:
                return msg
            }
          }))
        },
        abortController.signal,
        browserApiTools,
        shouldSendProfile ? profileContext : null,
        modeContext || null,
        agentId || null,
        useSystemPrompt,
        useContextEnabled,
        {
          maxRetries: 3,
          retryDelayMs: 1000,
          onConnectionStatus: (status) => {
            setConnectionStatus(status)
            if (status === 'reconnecting') {
              setMessages(prev => prev.map(msg =>
                msg.id === assistantId
                  ? {
                      ...msg,
                      content: '',
                      reasoning: [],
                      toolCalls: [],
                      error: undefined,
                    }
                  : msg
              ))
            }
          },
        },
      )

      if (shouldSendProfile) {
        profileSentRef.current = true
      }
      setConnectionStatus('idle')
    } catch (error) {
      if ((error as Error).name !== 'AbortError') {
        setConnectionStatus('failed')
        setMessages(prev => prev.map(msg =>
          msg.id === assistantId
            ? {
                ...msg,
                error: getErrorMessage(error),
                content: msg.content || 'Sorry, I encountered an error.',
              }
            : msg
        ))
      } else {
        setConnectionStatus('idle')
      }
    } finally {
      setIsLoading(false)
      abortRef.current = null
      
      // Mark message as complete
      setMessages(prev => prev.map(msg =>
        msg.id === assistantId ? { ...msg, isComplete: true } : msg
      ))
    }
  }, [conversationId, browserApiTools, onBrowserToolCall, profileContext, modeContext, agentId])

  /**
   * Cancel the current streaming response.
   */
  const cancelStream = useCallback(() => {
    abortRef.current?.abort()
    setConnectionStatus('idle')
  }, [])

  /**
   * Reset conversation to initial state.
   */
  const resetConversation = useCallback(() => {
    setConversationId(undefined)
    profileSentRef.current = false
    setConnectionStatus('idle')
    setMessages(
      initialGreeting
        ? [{
            id: 'welcome',
            role: 'assistant',
            content: initialGreeting,
            isComplete: true,
          }]
        : []
    )
  }, [initialGreeting])

  return {
    messages,
    isLoading,
    connectionStatus,
    conversationId,
    sendMessage,
    cancelStream,
    resetConversation,
  }
}
