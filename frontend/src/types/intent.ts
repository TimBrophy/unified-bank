export type SearchIntent = 'search' | 'agent';
export type RouteMode = 'search' | 'agent' | 'auto';
/** Passed to POST /api/intent/detect — `auto` uses backend INTENT_DETECT_MODE */
export type IntentMode = 'auto' | 'heuristics' | 'llm' | 'classifier';
export type CopilotPageState = 'search' | 'detecting' | 'split';

export interface IntentDetectionResult {
  intent: SearchIntent;
  confidence: number;
  reasoning: string;
  mode_used?: IntentMode | 'heuristics' | 'llm' | 'classifier';
}
