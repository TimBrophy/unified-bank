/**
 * FacetedSearchLayout — Sidebar + results composition for search pages.
 *
 * Encodes the standard search page structure from PAGE_RECIPES Recipe 2:
 * title, search bar, optional mode toolbar / pills, results header, facet sidebar,
 * and scrollable results grid. Detail flyouts render via the `detailPanel` slot.
 */

import type { ReactNode } from 'react';
import {
  EuiPageTemplate,
  EuiFlexGroup,
  EuiFlexItem,
  EuiSpacer,
  EuiTitle,
} from '@elastic/eui';

export interface FacetedSearchLayoutProps {
  /** Page heading */
  title: ReactNode;
  /** Actions in the title row (info button, chat toggle, etc.) */
  headerActions?: ReactNode;
  /** Banners above search (connection errors, config warnings) */
  banners?: ReactNode;
  /** Mode toolbar, strategy toggles, etc. */
  toolbar?: ReactNode;
  /** Search input row */
  searchBar: ReactNode;
  /** Demo pills or quick filters below the search bar */
  pills?: ReactNode;
  /** "Found N results" row with sort / inspector controls */
  resultsHeader?: ReactNode;
  /** Facet sidebar — omit or pass null to hide */
  sidebar?: ReactNode | null;
  /** Main results area (grid, list, map, etc.) */
  results: ReactNode;
  /** Detail flyout / modal — rendered outside the page template section */
  detailPanel?: ReactNode;
  /** Max content width (default 1400) */
  maxWidth?: number;
  /** Sidebar width in px (default 250) */
  sidebarWidth?: number;
}

export function FacetedSearchLayout({
  title,
  headerActions,
  banners,
  toolbar,
  searchBar,
  pills,
  resultsHeader,
  sidebar,
  results,
  detailPanel,
  maxWidth = 1400,
  sidebarWidth = 250,
}: FacetedSearchLayoutProps) {
  return (
    <>
      <EuiSpacer size="xxl" />
      <EuiSpacer size="l" />

      <EuiPageTemplate restrictWidth={maxWidth} panelled={false}>
        <EuiPageTemplate.Section>
          <EuiFlexGroup justifyContent="spaceBetween" alignItems="center">
            <EuiFlexItem grow={false}>
              <EuiTitle size="l">
                <h1>{title}</h1>
              </EuiTitle>
            </EuiFlexItem>
            {headerActions && (
              <EuiFlexItem grow={false}>{headerActions}</EuiFlexItem>
            )}
          </EuiFlexGroup>
          <EuiSpacer size="l" />

          {banners}
          {toolbar}
          {searchBar}
          {pills}
          <EuiSpacer size="l" />

          {resultsHeader}
          {resultsHeader && <EuiSpacer size="m" />}

          <EuiFlexGroup>
            {sidebar && (
              <EuiFlexItem grow={false} style={{ width: sidebarWidth }}>
                {sidebar}
              </EuiFlexItem>
            )}
            <EuiFlexItem>{results}</EuiFlexItem>
          </EuiFlexGroup>
        </EuiPageTemplate.Section>
      </EuiPageTemplate>

      {detailPanel}
    </>
  );
}

export default FacetedSearchLayout;
