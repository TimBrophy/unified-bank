/**
 * ProductResultFlyout — Config-driven product detail in a side panel.
 */

import { DetailFlyout } from '../../../layouts/DetailFlyout';
import { searchConfig } from '../../../config/searchConfig';
import type { DisplayFieldsConfig } from '../../../config/searchConfig';
import type { SearchHit } from '../../../hooks/useSearchSimple';
import { getDisplayValue } from '../SearchResultCard';
import { ProductDetailContent, type ProductDetailContentProps } from './ProductDetailContent';

export interface ProductResultFlyoutProps {
  hit: SearchHit | null;
  onClose: () => void;
  displayConfig?: DisplayFieldsConfig;
  productLinkText?: string;
  customSections?: ProductDetailContentProps['customSections'];
}

export function ProductResultFlyout({
  hit,
  onClose,
  displayConfig,
  productLinkText,
  customSections,
}: ProductResultFlyoutProps) {
  if (!hit) return null;

  const display = displayConfig ?? searchConfig.display;
  const title = getDisplayValue(hit.source, display.title, hit.highlight) || 'Product details';

  return (
    <DetailFlyout
      isOpen
      onClose={onClose}
      title={<span dangerouslySetInnerHTML={{ __html: title }} />}
      headerIcon="package"
      size="m"
    >
      <ProductDetailContent
        source={hit.source}
        highlight={hit.highlight}
        displayConfig={displayConfig}
        score={hit.score}
        productLinkText={productLinkText}
        customSections={customSections}
      />
    </DetailFlyout>
  );
}

export default ProductResultFlyout;
