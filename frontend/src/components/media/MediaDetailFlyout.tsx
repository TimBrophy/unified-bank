import {
  EuiBadge,
  EuiButtonEmpty,
  EuiDescriptionList,
  EuiFlexGroup,
  EuiFlexItem,
  EuiFlyout,
  EuiFlyoutBody,
  EuiFlyoutFooter,
  EuiFlyoutHeader,
  EuiSpacer,
  EuiText,
  EuiTitle,
} from '@elastic/eui'
import { VideoPlayer, type VideoClip } from './VideoPlayer'

export interface MediaDetailFlyoutProps {
  contentType: string
  headline: string
  description?: string
  // Video
  videoSrc?: string
  videoPoster?: string
  clips?: VideoClip[]
  transcript?: string
  /** v2 hook: URL to WebVTT/SRT for synced captions */
  transcriptUrl?: string
  onFindSimilarClip?: (clipId: string) => void
  // Image
  imageSrc?: string
  imageAlt?: string
  // Metadata shown as a description list
  byline?: string
  date?: string
  usageTerms?: string
  copyrightNotice?: string
  extraFields?: Array<{ title: string; description: string }>
  // Actions
  onFindSimilar?: () => void
  onClose: () => void
}

function badgeColor(contentType: string) {
  if (contentType === 'video') return 'primary'
  if (contentType === 'picture' || contentType === 'graphic') return 'success'
  if (contentType === 'audio') return 'accent'
  return 'hollow'
}

export function MediaDetailFlyout({
  contentType,
  headline,
  description,
  videoSrc,
  videoPoster,
  clips,
  transcript,
  transcriptUrl,
  onFindSimilarClip,
  imageSrc,
  imageAlt,
  byline,
  date,
  usageTerms,
  copyrightNotice,
  extraFields,
  onFindSimilar,
  onClose,
}: MediaDetailFlyoutProps) {
  const isVideo = contentType === 'video'
  const isPicture = contentType === 'picture' || contentType === 'graphic'

  const metaItems = [
    byline ? { title: 'Byline', description: byline } : null,
    date ? { title: 'Date', description: date } : null,
    copyrightNotice ? { title: 'Copyright', description: copyrightNotice } : null,
    usageTerms ? { title: 'Usage terms', description: usageTerms } : null,
    ...(extraFields ?? []),
  ].filter(Boolean) as Array<{ title: string; description: string }>

  return (
    <EuiFlyout
      ownFocus
      onClose={onClose}
      size={isVideo || isPicture ? 'l' : 'm'}
      aria-labelledby="media-detail-headline"
    >
      <EuiFlyoutHeader hasBorder>
        <EuiFlexGroup gutterSize="s" alignItems="center" responsive={false}>
          <EuiFlexItem grow={false}>
            <EuiBadge color={badgeColor(contentType)}>
              {contentType.toUpperCase()}
            </EuiBadge>
          </EuiFlexItem>
        </EuiFlexGroup>
        <EuiSpacer size="s" />
        <EuiTitle size="m" id="media-detail-headline">
          <h2 style={{ lineHeight: 1.3 }}>{headline}</h2>
        </EuiTitle>
      </EuiFlyoutHeader>

      <EuiFlyoutBody>
        {isVideo && videoSrc && (
          <>
            <VideoPlayer
              src={videoSrc}
              poster={videoPoster}
              clips={clips}
              transcript={transcript}
              transcriptUrl={transcriptUrl}
              onFindSimilarClip={onFindSimilarClip}
              autoPlay
            />
            <EuiSpacer size="l" />
          </>
        )}

        {isPicture && imageSrc && (
          <>
            <img
              src={imageSrc}
              alt={imageAlt ?? headline}
              style={{
                width: '100%',
                maxHeight: 420,
                objectFit: 'contain',
                borderRadius: 4,
                display: 'block',
                background: 'var(--euiColorLightestShade)',
              }}
            />
            <EuiSpacer size="l" />
          </>
        )}

        {description && (
          <>
            <EuiText>
              <p style={{ lineHeight: 1.65, margin: 0 }}>{description}</p>
            </EuiText>
            <EuiSpacer size="l" />
          </>
        )}

        {metaItems.length > 0 && (
          <EuiDescriptionList
            type="column"
            columnWidths={[1, 2]}
            listItems={metaItems}
            compressed
          />
        )}
      </EuiFlyoutBody>

      <EuiFlyoutFooter>
        <EuiFlexGroup justifyContent="spaceBetween" responsive={false}>
          <EuiFlexItem grow={false}>
            <EuiButtonEmpty iconType="cross" onClick={onClose}>
              Close
            </EuiButtonEmpty>
          </EuiFlexItem>
          {onFindSimilar && (
            <EuiFlexItem grow={false}>
              <EuiButtonEmpty iconType="merge" onClick={() => { onFindSimilar(); onClose() }}>
                Find similar
              </EuiButtonEmpty>
            </EuiFlexItem>
          )}
        </EuiFlexGroup>
      </EuiFlyoutFooter>
    </EuiFlyout>
  )
}
