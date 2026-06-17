import { useCallback, useEffect, useRef, useState } from 'react';
import type { CopilotPageState } from '../types/intent';
import { useIntentDetection } from './useIntentDetection';
import { useContextBuilder } from './useContextBuilder';
import { collectClientContext } from '../services/collectClientContext';
import type { ClientContext } from '../types/clientContext';

const SPLIT_TRANSITION_MS = 300;
const DETECTING_MIN_MS = 300;
const CONTEXT_ENABLED_KEY = 'demo-context-enabled';

interface UseSearchCopilotOptions {
  enabled: boolean;
  onSearch: (query: string) => void;
  contextProfile?: string;
  getClientContext?: (query: string) => ClientContext;
}

export function useSearchCopilot({
  enabled,
  onSearch,
  contextProfile = 'default',
  getClientContext,
}: UseSearchCopilotOptions) {
  const {
    routeMode,
    setRouteMode,
    intentMode,
    setIntentMode,
    detectIntent,
    lastDetection,
  } = useIntentDetection();

  const contextBuilder = useContextBuilder();
  const [contextEnabled, setContextEnabledState] = useState(() => {
    if (typeof window === 'undefined') return true;
    return localStorage.getItem(CONTEXT_ENABLED_KEY) !== 'false';
  });

  const setContextEnabled = useCallback((value: boolean) => {
    setContextEnabledState(value);
    localStorage.setItem(CONTEXT_ENABLED_KEY, String(value));
  }, []);

  const [pageState, setPageState] = useState<CopilotPageState>('search');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [chatSessionKey, setChatSessionKey] = useState(0);
  const [autoMessage, setAutoMessage] = useState<string | null>(null);
  const transitionTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearTransitionTimer = useCallback(() => {
    if (transitionTimerRef.current) {
      clearTimeout(transitionTimerRef.current);
      transitionTimerRef.current = null;
    }
  }, []);

  useEffect(() => () => clearTransitionTimer(), [clearTransitionTimer]);

  const transitionToSplit = useCallback(() => {
    clearTransitionTimer();
    setPageState((current) => (current === 'split' ? 'split' : 'detecting'));
    transitionTimerRef.current = setTimeout(() => {
      setPageState('split');
      transitionTimerRef.current = null;
    }, SPLIT_TRANSITION_MS);
  }, [clearTransitionTimer]);

  const exitCopilot = useCallback(() => {
    clearTransitionTimer();
    setPageState('search');
    setAutoMessage(null);
    contextBuilder.reset();
    setChatSessionKey((k) => k + 1);
  }, [clearTransitionTimer, contextBuilder]);

  const submitQuery = useCallback(
    async (query: string, contextOverrides?: Partial<ClientContext>) => {
      const trimmed = query.trim();
      if (!trimmed || isSubmitting || !enabled) return;

      setIsSubmitting(true);
      setPageState('detecting');
      onSearch(trimmed);

      const started = Date.now();
      const result = await detectIntent(trimmed);
      const elapsed = Date.now() - started;
      await new Promise((resolve) => {
        setTimeout(resolve, Math.max(0, DETECTING_MIN_MS - elapsed));
      });

      if (result.intent === 'agent') {
        setAutoMessage(trimmed);
        const baseContext = getClientContext
          ? getClientContext(trimmed)
          : collectClientContext({ query: trimmed });
        const clientContext: ClientContext = {
          ...baseContext,
          ...contextOverrides,
          query: trimmed,
        };
        void contextBuilder.buildContext({
          clientContext,
          contextProfile,
          context_enabled: contextEnabled,
        });
        transitionToSplit();
      } else {
        setPageState('search');
        setAutoMessage(null);
        contextBuilder.reset();
      }
      setIsSubmitting(false);
    },
    [
      isSubmitting,
      enabled,
      onSearch,
      detectIntent,
      transitionToSplit,
      contextBuilder,
      getClientContext,
      contextProfile,
      contextEnabled,
    ],
  );

  const clearAutoMessage = useCallback(() => setAutoMessage(null), []);

  return {
    enabled,
    pageState,
    isSplit: pageState === 'split',
    isDetecting: pageState === 'detecting',
    isCopilotActive: pageState === 'split',
    isSubmitting,
    submitQuery,
    exitCopilot,
    chatSessionKey,
    autoMessage,
    clearAutoMessage,
    routeMode,
    setRouteMode,
    intentMode,
    setIntentMode,
    lastDetection,
    contextEnabled,
    setContextEnabled,
    contextCards: contextBuilder.cards,
    contextAssembled: contextBuilder.assembled,
    contextStatus: contextBuilder.status,
    contextLastRequest: contextBuilder.lastRequest,
    contextProfile: contextBuilder.contextProfile,
  };
}
