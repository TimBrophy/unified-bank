/**
 * SearchResultDetailView — Default result detail router.
 *
 * Picks the appropriate viewer based on index configuration:
 *   - configured index → ProductResultFlyout (config-driven fields)
 *   - unconfigured index → GenericResultFlyout (raw JSON)
 *
 * Override via SearchPageSimple `renderDetail` for custom demos.
 */

import type { ReactNode } from 'react';
import type { SearchHit } from '../../../hooks/useSearchSimple';
import type { DisplayFieldsConfig } from '../../../config/searchConfig';
import { resolveField } from '../SearchResultCard';
import { searchConfig } from '../../../config/searchConfig';
import { GenericResultFlyout } from './GenericResultFlyout';
import { ProductResultFlyout, type ProductResultFlyoutProps } from './ProductResultFlyout';
import { ProductDetailModal } from '../ProductDetailModal';
import type { ProductDetailConfig } from '../ProductDetailModal';

export type ResultDetailPresentation = 'flyout' | 'modal';

export interface SearchResultDetailViewProps {
  hit: SearchHit | null;
  onClose: () => void;
  /** When false, uses GenericResultFlyout */
  isConfigured?: boolean;
  /** flyout (default) or modal */
  presentation?: ResultDetailPresentation;
  displayConfig?: DisplayFieldsConfig;
  productLinkText?: string;
  customSections?: ProductResultFlyoutProps['customSections'];
  modalConfig?: ProductDetailConfig;
}

function hasDisplayableTitle(
  hit: SearchHit,
  displayConfig?: DisplayFieldsConfig,
): boolean {
  const display = displayConfig ?? searchConfig.display;
  const title = resolveField(hit.source, display.title);
  return typeof title === 'string' && title.length > 0;
}

export function SearchResultDetailView({
  hit,
  onClose,
  isConfigured = true,
  presentation = 'flyout',
  displayConfig,
  productLinkText,
  customSections,
  modalConfig,
}: SearchResultDetailViewProps): ReactNode {
  if (!hit) return null;

  const useProductViewer = isConfigured && hasDisplayableTitle(hit, displayConfig);

  if (!useProductViewer) {
    return <GenericResultFlyout hit={hit} onClose={onClose} />;
  }

  if (presentation === 'modal') {
    return (
      <ProductDetailModal
        source={hit.source}
        highlight={hit.highlight}
        onClose={onClose}
        config={modalConfig}
      />
    );
  }

  return (
    <ProductResultFlyout
      hit={hit}
      onClose={onClose}
      displayConfig={displayConfig}
      productLinkText={productLinkText}
      customSections={customSections}
    />
  );
}

export default SearchResultDetailView;
