/**
 * ProductDetailContent — Config-driven product/document detail body.
 *
 * Shared by ProductResultFlyout and ProductDetailModal. Field mapping comes
 * from searchConfig.display (or an override displayConfig).
 */

import type { ReactNode } from 'react';
import {
  EuiBadge,
  EuiDescriptionList,
  EuiFlexGroup,
  EuiFlexItem,
  EuiHorizontalRule,
  EuiImage,
  EuiLink,
  EuiSpacer,
  EuiText,
  EuiTitle,
} from '@elastic/eui';
import { searchConfig, formatPrice } from '../../../config/searchConfig';
import type { DisplayFieldsConfig } from '../../../config/searchConfig';
import { getDisplayValue, resolveField } from '../SearchResultCard';

export interface ProductDetailContentProps {
  source: Record<string, unknown>;
  highlight?: Record<string, string[]> | null;
  displayConfig?: DisplayFieldsConfig;
  /** Relevance score shown at the bottom when set */
  score?: number | null;
  /** External product URL field override */
  urlField?: string;
  /** Link label for external URL */
  productLinkText?: string;
  /** Extra sections after standard fields */
  customSections?: Array<{
    id: string;
    title: string;
    render: (source: Record<string, unknown>) => ReactNode | null;
  }>;
}

function resolveUrl(source: Record<string, unknown>, field?: string): string {
  const keys = field ? [field] : ['url', 'link', 'product_url'];
  for (const key of keys) {
    const val = source[key];
    if (typeof val === 'string' && val) return val;
  }
  return '';
}

export function ProductDetailContent({
  source,
  highlight,
  displayConfig,
  score,
  urlField,
  productLinkText = 'View product',
  customSections,
}: ProductDetailContentProps) {
  const display = displayConfig ?? searchConfig.display;

  const title = getDisplayValue(source, display.title, highlight) || 'Untitled';
  const subtitle = getDisplayValue(source, display.subtitle);
  const description = getDisplayValue(source, display.description);
  const imageUrl = getDisplayValue(source, display.image);
  const url = resolveUrl(source, urlField);

  const priceRaw = display.price ? resolveField(source, display.price) : undefined;
  const priceFormatted =
    typeof priceRaw === 'number'
      ? formatPrice(priceRaw)
      : typeof priceRaw === 'string'
        ? priceRaw
        : null;

  const badges = (display.badges ?? [])
    .map((field) => {
      const value = resolveField(source, field);
      return typeof value === 'string' ? value : null;
    })
    .filter(Boolean) as string[];

  const detailItems: Array<{ title: NonNullable<ReactNode>; description: NonNullable<ReactNode> }> = [];
  if (subtitle) detailItems.push({ title: 'Subtitle', description: subtitle });
  if (display.rating) {
    const rating = resolveField(source, display.rating);
    if (rating !== undefined && rating !== null) {
      detailItems.push({ title: 'Rating', description: String(rating) });
    }
  }
  if (display.inStock) {
    const inStock = resolveField(source, display.inStock);
    if (inStock !== undefined && inStock !== null) {
      detailItems.push({ title: 'In stock', description: String(inStock) });
    }
  }

  return (
    <>
      <EuiFlexGroup gutterSize="l" responsive>
        {imageUrl && (
          <EuiFlexItem grow={false} style={{ minWidth: 220, maxWidth: 300 }}>
            <div
              style={{
                background: 'var(--euiColorLightestShade)',
                borderRadius: 'var(--euiBorderRadiusMedium, 6px)',
                padding: 16,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <EuiImage
                src={imageUrl}
                alt={title}
                style={{ width: '100%', maxHeight: 280, objectFit: 'contain' }}
              />
            </div>
          </EuiFlexItem>
        )}

        <EuiFlexItem>
          {priceFormatted && (
            <>
              <EuiText>
                <span
                  style={{
                    fontSize: '1.5rem',
                    fontWeight: 700,
                    color: 'var(--euiColorPrimary)',
                  }}
                >
                  {priceFormatted}
                </span>
              </EuiText>
              <EuiSpacer size="s" />
            </>
          )}

          {detailItems.length > 0 && (
            <>
              <EuiDescriptionList
                type="column"
                listItems={detailItems}
                compressed
                style={{ maxWidth: 360 }}
              />
              <EuiSpacer size="s" />
            </>
          )}

          {badges.length > 0 && (
            <>
              <EuiFlexGroup gutterSize="xs" wrap alignItems="center">
                {badges.map((badge) => (
                  <EuiFlexItem key={badge} grow={false}>
                    <EuiBadge color="hollow">{badge}</EuiBadge>
                  </EuiFlexItem>
                ))}
              </EuiFlexGroup>
              <EuiSpacer size="s" />
            </>
          )}

          {description && (
            <>
              <EuiHorizontalRule margin="s" />
              <EuiText size="s">
                <p dangerouslySetInnerHTML={{ __html: description }} />
              </EuiText>
            </>
          )}

          {customSections?.map((section) => {
            const content = section.render(source);
            if (!content) return null;
            return (
              <div key={section.id}>
                <EuiHorizontalRule margin="s" />
                <EuiTitle size="xxs"><h4>{section.title}</h4></EuiTitle>
                <EuiSpacer size="s" />
                {content}
              </div>
            );
          })}

          {url && (
            <>
              <EuiSpacer size="m" />
              <EuiLink href={url} target="_blank" external>
                {productLinkText}
              </EuiLink>
            </>
          )}
        </EuiFlexItem>
      </EuiFlexGroup>

      {score != null && (
        <>
          <EuiSpacer size="m" />
          <EuiText size="xs" color="subdued">
            Relevance score: {score.toFixed(4)}
          </EuiText>
        </>
      )}
    </>
  );
}

export default ProductDetailContent;
