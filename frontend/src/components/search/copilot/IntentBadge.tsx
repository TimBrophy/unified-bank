import { EuiBadge, EuiToolTip } from '@elastic/eui';
import type { IntentDetectionResult } from '../../../types/intent';

interface IntentBadgeProps {
  detection: IntentDetectionResult | null;
}

export function IntentBadge({ detection }: IntentBadgeProps) {
  if (!detection) return null;

  const isAgent = detection.intent === 'agent';
  const label = isAgent ? 'Agent chat' : 'Direct search';
  const color = isAgent ? 'success' : 'hollow';

  return (
    <EuiToolTip content={detection.reasoning}>
      <EuiBadge color={color}>
        {label} ({Math.round(detection.confidence * 100)}%)
      </EuiBadge>
    </EuiToolTip>
  );
}

export default IntentBadge;
