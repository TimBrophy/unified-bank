/**
 * SearchCopilotPanel — Agent chat in the search split view with context pack UI.
 */

import { useCallback } from 'react'
import {
  EuiButtonEmpty,
  EuiFlexGroup,
  EuiFlexItem,
  EuiPanel,
  EuiText,
  EuiTitle,
} from '@elastic/eui'
import { ChatContainer } from '../../chat/ChatContainer'
import type { SearchCopilotConfig } from '../../../config/searchConfig'
import type { AssembledContext, ContextBuildStatus } from '../../../types/context'
import type { BuildContextRequest } from '../../../hooks/useContextBuilder'
import type { ContextCard } from '../../../types/context'

export interface SearchCopilotPanelProps {
  config: SearchCopilotConfig
  sessionKey: number
  autoMessage: string | null
  onAutoMessageSent: () => void
  onExit: () => void
  activeQuery?: string
  contextEnabled: boolean
  onContextEnabledChange: (enabled: boolean) => void
  contextCards: ContextCard[]
  contextAssembled: AssembledContext | null
  contextStatus: ContextBuildStatus
  contextLastRequest: BuildContextRequest | null
}

export function SearchCopilotPanel({
  config,
  sessionKey,
  autoMessage,
  onAutoMessageSent,
  onExit,
  activeQuery,
  contextEnabled,
  onContextEnabledChange,
  contextCards,
  contextAssembled,
  contextStatus,
  contextLastRequest,
}: SearchCopilotPanelProps) {
  const modeContext = activeQuery
    ? `The user searched for: "${activeQuery}". Help them refine or answer follow-up questions. Search results are visible beside this chat.`
    : null

  const handleFirstMessageSent = useCallback(() => {
    onAutoMessageSent()
  }, [onAutoMessageSent])

  return (
    <EuiPanel
      paddingSize="none"
      hasShadow
      hasBorder
      style={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden',
        borderRadius: 12,
      }}
    >
      <div
        style={{
          padding: '12px 16px',
          borderBottom: '1px solid var(--euiColorLightShade)',
          flexShrink: 0,
        }}
      >
        <EuiFlexGroup alignItems="center" justifyContent="spaceBetween" responsive={false}>
          <EuiFlexItem grow={false}>
            <EuiTitle size="xs">
              <h2>{config.assistantName ?? 'Search copilot'}</h2>
            </EuiTitle>
            {config.tagline && (
              <EuiText size="xs" color="subdued">
                <p style={{ margin: '2px 0 0' }}>{config.tagline}</p>
              </EuiText>
            )}
          </EuiFlexItem>
          <EuiFlexItem grow={false}>
            <EuiButtonEmpty size="s" iconType="cross" onClick={onExit}>
              Back to search
            </EuiButtonEmpty>
          </EuiFlexItem>
        </EuiFlexGroup>
      </div>

      <div key={sessionKey} style={{ flex: 1, minHeight: 0 }}>
        <ChatContainer
          title={config.assistantName ?? 'Search copilot'}
          greeting={config.greeting ?? 'I can help you find the right products. What are you looking for?'}
          placeholder={config.inputPlaceholder ?? 'Ask a follow-up…'}
          assistantName={config.assistantName}
          assistantAvatarUrl={config.assistantAvatarUrl}
          assistantAvatarColor={config.assistantAvatarColor}
          modeContext={modeContext}
          agentId={config.agentId ?? null}
          waitForContext
          pendingFirstMessage={autoMessage}
          contextBuildStatus={contextStatus}
          contextAssembled={contextAssembled}
          contextEnabled={contextEnabled}
          contextLastRequest={contextLastRequest}
          onPendingFirstMessageSent={handleFirstMessageSent}
          contextCards={contextCards}
          onContextEnabledChange={onContextEnabledChange}
          hideHeader
          embedded
        />
      </div>
    </EuiPanel>
  )
}

export default SearchCopilotPanel
