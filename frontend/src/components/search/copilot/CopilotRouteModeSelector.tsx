/**
 * CopilotRouteModeSelector — Demo control for routing mode (search / auto / agent).
 */

import { EuiButtonGroup, EuiToolTip } from '@elastic/eui';
import type { RouteMode } from '../../../types/intent';

interface CopilotRouteModeSelectorProps {
  routeMode: RouteMode;
  onChange: (mode: RouteMode) => void;
}

const OPTIONS = [
  { id: 'search', label: 'Search' },
  { id: 'auto', label: 'Auto' },
  { id: 'agent', label: 'Chat' },
];

export function CopilotRouteModeSelector({ routeMode, onChange }: CopilotRouteModeSelectorProps) {
  return (
    <EuiToolTip content="Routing: direct search, auto-detect, or always open copilot">
      <EuiButtonGroup
        legend="Copilot routing mode"
        options={OPTIONS}
        idSelected={routeMode}
        onChange={(id) => onChange(id as RouteMode)}
        buttonSize="compressed"
        isFullWidth={false}
      />
    </EuiToolTip>
  );
}

export default CopilotRouteModeSelector;
