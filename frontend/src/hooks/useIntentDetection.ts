import { useCallback, useEffect, useState } from 'react';
import { detectIntentApi } from '../services/intentApi';
import type { IntentDetectionResult, IntentMode, RouteMode } from '../types/intent';

const ROUTE_MODE_KEY = 'search-copilot-route-mode';
const INTENT_MODE_KEY = 'search-copilot-intent-mode';

function loadRouteMode(): RouteMode {
  try {
    const stored = localStorage.getItem(ROUTE_MODE_KEY);
    if (stored === 'search' || stored === 'agent' || stored === 'auto') return stored;
  } catch {
    // ignore
  }
  return 'auto';
}

function loadIntentMode(): IntentMode {
  try {
    const stored = localStorage.getItem(INTENT_MODE_KEY);
    if (stored === 'auto' || stored === 'heuristics' || stored === 'llm' || stored === 'classifier') {
      return stored;
    }
  } catch {
    // ignore
  }
  return 'auto';
}

/**
 * Copilot intent routing. Detection always goes through POST /api/intent/detect.
 * Route mode (Search / Auto / Chat) is a demo UI override only.
 */
export function useIntentDetection() {
  const [routeMode, setRouteModeState] = useState<RouteMode>('auto');
  const [intentMode, setIntentModeState] = useState<IntentMode>('auto');
  const [lastDetection, setLastDetection] = useState<IntentDetectionResult | null>(null);

  useEffect(() => {
    setRouteModeState(loadRouteMode());
    setIntentModeState(loadIntentMode());
  }, []);

  const setRouteMode = useCallback((mode: RouteMode) => {
    setRouteModeState(mode);
    try {
      localStorage.setItem(ROUTE_MODE_KEY, mode);
    } catch {
      // ignore
    }
  }, []);

  const setIntentMode = useCallback((mode: IntentMode) => {
    setIntentModeState(mode);
    try {
      localStorage.setItem(INTENT_MODE_KEY, mode);
    } catch {
      // ignore
    }
  }, []);

  const detectIntent = useCallback(
    async (query: string): Promise<IntentDetectionResult> => {
      if (routeMode === 'search') {
        const result: IntentDetectionResult = {
          intent: 'search',
          confidence: 1,
          reasoning: 'Routing mode is Search only (UI override).',
          mode_used: 'heuristics',
        };
        setLastDetection(result);
        return result;
      }
      if (routeMode === 'agent') {
        const result: IntentDetectionResult = {
          intent: 'agent',
          confidence: 1,
          reasoning: 'Routing mode is Always chat (UI override).',
          mode_used: 'heuristics',
        };
        setLastDetection(result);
        return result;
      }

      try {
        const result = await detectIntentApi(query, intentMode);
        setLastDetection(result);
        return result;
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Intent API unavailable';
        const fallback: IntentDetectionResult = {
          intent: 'search',
          confidence: 0,
          reasoning: `${message}. Defaulting to direct search.`,
          mode_used: 'heuristics',
        };
        setLastDetection(fallback);
        return fallback;
      }
    },
    [routeMode, intentMode],
  );

  return {
    routeMode,
    setRouteMode,
    intentMode,
    setIntentMode,
    detectIntent,
    lastDetection,
  };
}
