/**
 * CollapsedFacetRail — Minimized facet panel when copilot chat is open.
 */

import {
  EuiBadge,
  EuiIcon,
  EuiSpacer,
  EuiText,
  EuiToolTip,
} from '@elastic/eui';
import type { FacetConfig } from '../../../config/searchConfig';
import type { AggregationBucket } from '../../../hooks/useSearchSimple';

interface CollapsedFacetRailProps {
  facetConfigs: FacetConfig[];
  aggregations: Record<string, AggregationBucket[]>;
  filters: Record<string, unknown>;
  onFilterClick: (field: string, value: string | null) => void;
}

export function CollapsedFacetRail({
  facetConfigs,
  aggregations,
  filters,
  onFilterClick,
}: CollapsedFacetRailProps) {
  const activeFilters = facetConfigs
    .map((facet) => {
      const value = filters[facet.field];
      if (value === undefined || value === null || value === '') return null;
      return { field: facet.field, label: facet.label, value: String(value) };
    })
    .filter(Boolean) as Array<{ field: string; label: string; value: string }>;

  return (
    <div
      style={{
        width: 56,
        flexShrink: 0,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 8,
        padding: '4px 0',
      }}
    >
      <EuiToolTip content="Filters minimized while copilot is active" position="right">
        <EuiIcon type="filter" color="subdued" />
      </EuiToolTip>

      {activeFilters.length > 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, alignItems: 'center' }}>
          {activeFilters.map((filter) => (
            <EuiToolTip key={`${filter.field}-${filter.value}`} content={`${filter.label}: ${filter.value}`} position="right">
              <EuiBadge
                color="primary"
                iconType="cross"
                iconOnClick={() => onFilterClick(filter.field, null)}
                iconOnClickAriaLabel={`Remove ${filter.label} filter`}
              >
                {filter.value.length > 8 ? `${filter.value.slice(0, 8)}…` : filter.value}
              </EuiBadge>
            </EuiToolTip>
          ))}
        </div>
      ) : (
        <EuiText size="xs" color="subdued" style={{ writingMode: 'vertical-rl' }}>
          Filters
        </EuiText>
      )}
      <EuiSpacer size="s" />

      {facetConfigs.map((facet) => {
        const buckets = aggregations[facet.field] ?? [];
        if (buckets.length === 0) return null;
        const selected = filters[facet.field];
        return (
          <EuiToolTip key={facet.field} content={facet.label} position="right">
            <EuiText size="xs" color="subdued">
              {selected ? '•' : ''}
              {buckets.length}
            </EuiText>
          </EuiToolTip>
        );
      })}
    </div>
  );
}

export default CollapsedFacetRail;
