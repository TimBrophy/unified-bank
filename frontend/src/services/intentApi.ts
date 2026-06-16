import type { IntentDetectionResult, IntentMode } from '../types/intent';

export interface IntentDetectRequest {
  query: string;
  mode?: IntentMode;
}

/**
 * Classify query intent via backend — single source of truth for copilot routing.
 */
export async function detectIntentApi(
  query: string,
  mode: IntentMode = 'auto',
): Promise<IntentDetectionResult> {
  const response = await fetch('/api/intent/detect', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, mode }),
  });

  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(`Intent detection failed (${response.status}): ${detail}`);
  }

  return response.json() as Promise<IntentDetectionResult>;
}
