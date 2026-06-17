/**
 * Product Detail Modal — full-screen modal variant of product details.
 *
 * Used by VisualSearchPage. Prefer ProductResultFlyout / SearchResultDetailView
 * for search pages (flyout keeps results visible).
 */

import {
  EuiModal,
  EuiModalHeader,
  EuiModalHeaderTitle,
  EuiModalBody,
} from '@elastic/eui';
import { getDisplayValue } from './SearchResultCard';
import { searchConfig } from '../../config/searchConfig';
import { ProductDetailContent, type ProductDetailContentProps } from './resultViewers/ProductDetailContent';

export interface ProductDetailConfig {
  locale?: string;
  currency?: string;
  productLinkText?: string;
  customSections?: ProductDetailContentProps['customSections'];
}

interface ProductDetailModalProps {
  source: Record<string, unknown>;
  highlight?: Record<string, string[]> | null;
  onClose: () => void;
  config?: ProductDetailConfig;
}

function extractCategory(source: Record<string, unknown>): string[] {
  const raw = source.category;
  if (!raw || typeof raw !== 'object') {
    return raw ? [String(raw)] : [];
  }
  const cat = raw as Record<string, string | null>;
  return [cat.l1, cat.l2, cat.l3, cat.l4].filter((v): v is string => !!v);
}

export function ProductDetailModal({ source, highlight, onClose, config }: ProductDetailModalProps) {
  const display = searchConfig.display;
  const title =
    getDisplayValue(source, display.title, highlight)
    || getDisplayValue(source, 'name', highlight)
    || getDisplayValue(source, 'title', highlight)
    || 'Product Details';

  const categories = extractCategory(source);
  const categorySection = categories.length > 0
    ? [{
        id: 'categories',
        title: 'Categories',
        render: () => (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {categories.map((cat) => (
              <span key={cat} style={{ fontSize: '0.85rem' }}>{cat}</span>
            ))}
          </div>
        ),
      }]
    : [];

  return (
    <EuiModal onClose={onClose} style={{ maxWidth: 800, width: '90vw' }}>
      <EuiModalHeader>
        <EuiModalHeaderTitle>
          <span dangerouslySetInnerHTML={{ __html: title }} />
        </EuiModalHeaderTitle>
      </EuiModalHeader>

      <EuiModalBody>
        <ProductDetailContent
          source={source}
          highlight={highlight}
          productLinkText={config?.productLinkText}
          customSections={[...categorySection, ...(config?.customSections ?? [])]}
        />
      </EuiModalBody>
    </EuiModal>
  );
}

export default ProductDetailModal;
