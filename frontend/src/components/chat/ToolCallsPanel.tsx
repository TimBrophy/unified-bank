/**
 * ToolCallsPanel — collapsible tool invocation list for assistant messages.
 * Stays visible after the response completes (unlike the old streaming-only cards).
 */

import { useState, useEffect, useRef } from 'react'
import { EuiIcon } from '@elastic/eui'
import { ToolCall } from '../../hooks/useAgentChat'
import { ToolCallCard } from './ToolCallCard'
import { formatToolDisplayName } from '../../utils/agentToolDisplay'

interface ToolCallsPanelProps {
  tools: ToolCall[]
  isComplete: boolean
}

export function ToolCallsPanel({ tools, isComplete }: ToolCallsPanelProps) {
  const [isExpanded, setIsExpanded] = useState(!isComplete)
  const hasAutoCollapsed = useRef(false)
  const pendingCount = tools.filter(t => t.status === 'pending').length

  useEffect(() => {
    if (!isComplete) {
      hasAutoCollapsed.current = false
      setIsExpanded(true)
    }
  }, [isComplete])

  useEffect(() => {
    if (isComplete && !hasAutoCollapsed.current && isExpanded) {
      hasAutoCollapsed.current = true
      const timer = setTimeout(() => setIsExpanded(false), 800)
      return () => clearTimeout(timer)
    }
  }, [isComplete, isExpanded])

  if (!tools.length) return null

  const summaryLabel = isComplete
    ? `Used ${tools.length} tool${tools.length === 1 ? '' : 's'}`
    : pendingCount > 0
      ? `Running ${pendingCount} tool${pendingCount === 1 ? '' : 's'}...`
      : 'Using tools...'

  const previewName = formatToolDisplayName(tools[tools.length - 1]?.name, tools[tools.length - 1]?.id)

  return (
    <div style={{ marginBottom: isExpanded ? '12px' : '8px' }}>
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          background: 'none',
          border: 'none',
          padding: '4px 0',
          cursor: 'pointer',
          width: '100%',
          textAlign: 'left',
          color: 'var(--euiTextSubduedColor)',
          fontSize: '12px',
        }}
        aria-expanded={isExpanded}
      >
        <EuiIcon type="wrench" size="s" color="subdued" />
        <span style={{ fontWeight: 500, opacity: 0.8 }}>{summaryLabel}</span>
        <EuiIcon type={isExpanded ? 'arrowDown' : 'arrowRight'} size="s" style={{ opacity: 0.5 }} />
        {!isExpanded && isComplete && (
          <span
            style={{
              flex: 1,
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
              opacity: 0.5,
              marginLeft: '4px',
            }}
          >
            {previewName}
          </span>
        )}
      </button>

      <div
        style={{
          maxHeight: isExpanded ? '2000px' : 0,
          overflow: 'hidden',
          transition: 'max-height 0.3s ease, opacity 0.25s ease',
          opacity: isExpanded ? 1 : 0,
        }}
      >
        <div style={{ marginTop: '8px' }}>
          {tools.map((tool, index) => (
            <div
              key={`${tool.id}-${index}`}
              style={{ marginBottom: index < tools.length - 1 ? '8px' : 0 }}
            >
              <ToolCallCard tool={tool} />
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
