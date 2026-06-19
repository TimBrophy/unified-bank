import {
  EuiButtonEmpty,
  EuiFlexGroup,
  EuiFlexItem,
  EuiIcon,
  EuiPanel,
  EuiSpacer,
  EuiText,
  EuiTitle,
} from '@elastic/eui'

export type MediaContentType =
  | 'text'
  | 'composite'
  | 'picture'
  | 'graphic'
  | 'video'
  | 'audio'
  | string

export interface MediaResultCardProps {
  contentType: MediaContentType
  headline: string
  /** Elasticsearch highlight output — may contain <em> tags. Must come from ES, not user input. */
  excerpt?: string
  thumbnailUrl?: string
  durationSeconds?: number
  byline?: string
  date?: string
  score?: number
  onFindSimilar?: () => void
  /** Opens the detail flyout */
  onExpand?: () => void
}

function fmtDuration(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

const BADGE_STYLES: Record<string, { bg: string; color: string }> = {
  VIDEO:   { bg: '#06136E', color: '#fff' },
  PICTURE: { bg: '#065e5e', color: '#fff' },
  AUDIO:   { bg: '#3d1a5a', color: '#fff' },
  STORY:   { bg: '#1a3a1a', color: '#fff' },
}

function badge(contentType: string) {
  const label =
    contentType === 'picture' || contentType === 'graphic' ? 'PICTURE'
    : contentType === 'video' ? 'VIDEO'
    : contentType === 'audio' ? 'AUDIO'
    : 'STORY'
  const { bg, color } = BADGE_STYLES[label]
  return (
    <span
      style={{
        display: 'inline-block',
        padding: '2px 7px',
        borderRadius: 3,
        fontSize: 10,
        fontWeight: 700,
        letterSpacing: '0.06em',
        textTransform: 'uppercase',
        background: bg,
        color,
      }}
    >
      {label}
    </span>
  )
}

function MediaThumbnail({
  url,
  headline,
  isVideo,
  durationSeconds,
  onClick,
}: {
  url?: string
  headline: string
  isVideo: boolean
  durationSeconds?: number
  onClick?: () => void
}) {
  return (
    <div
      onClick={onClick}
      style={{
        position: 'relative',
        width: 168,
        height: 112,
        flexShrink: 0,
        borderRadius: 8,
        overflow: 'hidden',
        cursor: onClick ? 'pointer' : 'default',
      }}
    >
      {url ? (
        <img
          src={url}
          alt={headline}
          loading="lazy"
          style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
        />
      ) : (
        <div
          style={{
            width: '100%',
            height: '100%',
            background: 'var(--euiColorLightShade)',
            border: '1px solid var(--euiColorMediumShade)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <EuiIcon type={isVideo ? 'videoPlayer' : 'image'} size="l" color="subdued" />
        </div>
      )}

      {isVideo && (
        <>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              background: 'rgba(6,19,110,0.38)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <EuiIcon type="playFilled" size="xl" color="ghost" />
          </div>
          {durationSeconds != null && (
            <div
              style={{
                position: 'absolute',
                bottom: 6,
                right: 8,
                background: 'rgba(0,0,0,0.72)',
                color: '#fff',
                fontSize: 11,
                fontWeight: 600,
                padding: '1px 5px',
                borderRadius: 3,
                letterSpacing: '0.02em',
              }}
            >
              {fmtDuration(durationSeconds)}
            </div>
          )}
        </>
      )}
    </div>
  )
}

export function MediaResultCard({
  contentType,
  headline,
  excerpt,
  thumbnailUrl,
  durationSeconds,
  byline,
  date,
  score,
  onFindSimilar,
  onExpand,
}: MediaResultCardProps) {
  const isVideo = contentType === 'video'
  const hasThumbnailCol = Boolean(thumbnailUrl) || isVideo

  const metaLine = [byline, date].filter(Boolean).join(' · ')

  const expandLabel = isVideo ? 'Play' : contentType === 'picture' || contentType === 'graphic' ? 'View' : null

  return (
    <EuiPanel paddingSize="m" hasShadow={false} hasBorder>
      <EuiFlexGroup gutterSize="m" alignItems="flexStart" responsive={false}>
        {hasThumbnailCol && (
          <EuiFlexItem grow={false}>
            <MediaThumbnail
              url={thumbnailUrl}
              headline={headline}
              isVideo={isVideo}
              durationSeconds={durationSeconds}
              onClick={onExpand}
            />
          </EuiFlexItem>
        )}

        <EuiFlexItem style={{ minWidth: 0 }}>
          <EuiFlexGroup gutterSize="s" alignItems="center" responsive={false}>
            <EuiFlexItem grow={false}>{badge(contentType)}</EuiFlexItem>
            {score != null && (
              <EuiFlexItem grow={false}>
                <EuiText size="xs" color="subdued">
                  {score.toFixed(2)}
                </EuiText>
              </EuiFlexItem>
            )}
          </EuiFlexGroup>

          <EuiSpacer size="s" />

          <EuiTitle size="xs">
            <h3
              style={{
                margin: 0,
                lineHeight: 1.35,
                cursor: onExpand ? 'pointer' : 'default',
              }}
              onClick={onExpand}
            >
              {headline}
            </h3>
          </EuiTitle>

          {excerpt && (
            <>
              <EuiSpacer size="s" />
              <EuiText size="s" style={{ lineHeight: 1.5 }}>
                <p
                  style={{ margin: 0 }}
                  dangerouslySetInnerHTML={{ __html: excerpt }}
                />
              </EuiText>
            </>
          )}

          {metaLine && (
            <>
              <EuiSpacer size="s" />
              <EuiText size="xs" color="subdued">
                {metaLine}
              </EuiText>
            </>
          )}

          <EuiSpacer size="s" />

          <EuiFlexGroup gutterSize="xs" responsive={false}>
            {onFindSimilar && (
              <EuiFlexItem grow={false}>
                <EuiButtonEmpty size="s" iconType="merge" onClick={onFindSimilar}>
                  Find similar
                </EuiButtonEmpty>
              </EuiFlexItem>
            )}
            {onExpand && expandLabel && (
              <EuiFlexItem grow={false}>
                <EuiButtonEmpty size="s" iconType="expand" onClick={onExpand}>
                  {expandLabel}
                </EuiButtonEmpty>
              </EuiFlexItem>
            )}
          </EuiFlexGroup>
        </EuiFlexItem>
      </EuiFlexGroup>
    </EuiPanel>
  )
}
