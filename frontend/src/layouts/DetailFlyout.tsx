/**
 * DetailFlyout — Reusable right-side detail panel.
 *
 * Standardises the EuiFlyout pattern used across geo (StoreDetailPanel),
 * search result viewers, and other master-detail layouts.
 */

import type { ReactNode } from 'react';
import {
  EuiFlyout,
  EuiFlyoutBody,
  EuiFlyoutHeader,
  EuiFlexGroup,
  EuiFlexItem,
  EuiIcon,
  EuiTitle,
  EuiText,
  type EuiFlyoutSize,
  type IconType,
} from '@elastic/eui';

export interface DetailFlyoutProps {
  /** When false, nothing is rendered */
  isOpen: boolean;
  onClose: () => void;
  /** Primary heading (document title, store name, etc.) */
  title: ReactNode;
  /** Optional subdued line under the title */
  subtitle?: ReactNode;
  /** Icon shown beside the title */
  headerIcon?: IconType;
  /** EUI flyout width preset */
  size?: EuiFlyoutSize;
  /** Accessible label id target */
  titleId?: string;
  children: ReactNode;
}

export function DetailFlyout({
  isOpen,
  onClose,
  title,
  subtitle,
  headerIcon = 'document',
  size = 'm',
  titleId = 'detailFlyoutTitle',
  children,
}: DetailFlyoutProps) {
  if (!isOpen) return null;

  return (
    <EuiFlyout onClose={onClose} size={size} ownFocus aria-labelledby={titleId}>
      <EuiFlyoutHeader hasBorder>
        <EuiFlexGroup alignItems="center" gutterSize="s" responsive={false}>
          <EuiFlexItem grow={false}>
            <EuiIcon type={headerIcon} size="l" />
          </EuiFlexItem>
          <EuiFlexItem>
            <EuiTitle size="s">
              <h2 id={titleId}>{title}</h2>
            </EuiTitle>
            {subtitle && (
              <EuiText size="xs" color="subdued">
                <p style={{ margin: '4px 0 0' }}>{subtitle}</p>
              </EuiText>
            )}
          </EuiFlexItem>
        </EuiFlexGroup>
      </EuiFlyoutHeader>
      <EuiFlyoutBody>{children}</EuiFlyoutBody>
    </EuiFlyout>
  );
}

export default DetailFlyout;
