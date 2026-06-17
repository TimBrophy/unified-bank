/**
 * GenericResultFlyout — Raw document viewer for unconfigured indexes.
 *
 * Shows highlights, score, and a collapsible JSON tree of the _source.
 */

import {
  EuiBadge,
  EuiCodeBlock,
  EuiSpacer,
  EuiText,
  EuiTitle,
} from '@elastic/eui';
import { DetailFlyout } from '../../../layouts/DetailFlyout';
import { JsonTreeView } from '../../common/JsonTreeView';
import type { SearchHit } from '../../../hooks/useSearchSimple';

export interface GenericResultFlyoutProps {
  hit: SearchHit | null;
  onClose: () => void;
}

export function GenericResultFlyout({ hit, onClose }: GenericResultFlyoutProps) {
  if (!hit) return null;

  const previewTitle =
    (typeof hit.source.title === 'string' && hit.source.title)
    || (typeof hit.source.name === 'string' && hit.source.name)
    || hit.id;

  const highlightEntries = hit.highlight ? Object.entries(hit.highlight) : [];

  return (
    <DetailFlyout
      isOpen
      onClose={onClose}
      title={previewTitle}
      subtitle={`Document ${hit.id}`}
      headerIcon="document"
      size="m"
    >
      {hit.score != null && (
        <>
          <EuiBadge color="hollow">Score: {hit.score.toFixed(4)}</EuiBadge>
          <EuiSpacer size="m" />
        </>
      )}

      {highlightEntries.length > 0 && (
        <>
          <EuiTitle size="xxs"><h3>Highlights</h3></EuiTitle>
          <EuiSpacer size="s" />
          {highlightEntries.map(([field, snippets]) => (
            <div key={field} style={{ marginBottom: 8 }}>
              <EuiText size="xs" color="subdued"><strong>{field}</strong></EuiText>
              {snippets.map((snippet, index) => (
                <EuiText key={`${field}-${index}`} size="s">
                  <p dangerouslySetInnerHTML={{ __html: snippet }} />
                </EuiText>
              ))}
            </div>
          ))}
          <EuiSpacer size="m" />
        </>
      )}

      <EuiTitle size="xxs"><h3>Source document</h3></EuiTitle>
      <EuiSpacer size="s" />
      <JsonTreeView data={hit.source} defaultExpandDepth={2} />

      <EuiSpacer size="m" />
      <EuiTitle size="xxs"><h3>Raw JSON</h3></EuiTitle>
      <EuiSpacer size="s" />
      <EuiCodeBlock language="json" fontSize="s" paddingSize="s" isCopyable>
        {JSON.stringify(hit.source, null, 2)}
      </EuiCodeBlock>
    </DetailFlyout>
  );
}

export default GenericResultFlyout;
