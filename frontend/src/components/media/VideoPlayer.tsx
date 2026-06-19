import { useCallback, useEffect, useRef, useState } from 'react'
import { EuiText } from '@elastic/eui'

export interface VideoClip {
  /** Document URI — used as the identifier for "Find similar to this clip" */
  id: string
  startSec: number
  /** null means "to end of video" */
  endSec: number | null
  label?: string
  /** Base64 data URI of a keyframe extracted from this clip (e.g. "data:image/jpeg;base64,...") */
  thumbnailDataUri?: string
}

export interface VideoPlayerProps {
  src: string
  poster?: string
  durationSeconds?: number
  clips?: VideoClip[]
  transcript?: string
  /** v2 hook: URL to a WebVTT/SRT file for synced caption display */
  transcriptUrl?: string
  onFindSimilarClip?: (clipId: string) => void
  autoPlay?: boolean
  style?: React.CSSProperties
}

function fmt(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export function VideoPlayer({
  src,
  poster,
  durationSeconds,
  clips,
  transcript,
  onFindSimilarClip,
  autoPlay,
  style,
}: VideoPlayerProps) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const [currentTime, setCurrentTime] = useState(0)
  const [intrinsicDuration, setIntrinsicDuration] = useState<number | null>(null)

  useEffect(() => {
    const video = videoRef.current
    if (!video) return
    const onTime = () => setCurrentTime(video.currentTime)
    const onMeta = () => setIntrinsicDuration(video.duration)
    video.addEventListener('timeupdate', onTime)
    video.addEventListener('loadedmetadata', onMeta)
    return () => {
      video.removeEventListener('timeupdate', onTime)
      video.removeEventListener('loadedmetadata', onMeta)
    }
  }, [])

  const seekTo = useCallback((sec: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = sec
      videoRef.current.play().catch(() => {})
    }
  }, [])

  const totalDuration = intrinsicDuration ?? durationSeconds ?? 1

  const activeIdx = clips
    ? clips.findIndex((clip, i) => {
        const end = clip.endSec ?? clips[i + 1]?.startSec ?? totalDuration
        return currentTime >= clip.startSec && currentTime < end
      })
    : -1

  return (
    <div style={style}>
      <video
        ref={videoRef}
        src={src}
        poster={poster}
        controls
        autoPlay={autoPlay}
        style={{ width: '100%', display: 'block', borderRadius: 4 }}
      />

      {clips && clips.length > 0 && (
        <div style={{ marginTop: 8 }}>
          <EuiText size="xs" color="subdued" style={{ marginBottom: 4 }}>
            <strong>Segments</strong>
          </EuiText>
          <div
            style={{
              display: 'flex',
              gap: 3,
              overflowX: 'auto',
              paddingBottom: 2,
            }}
          >
            {clips.map((clip, i) => {
              const end = clip.endSec ?? clips[i + 1]?.startSec ?? totalDuration
              const pct = Math.max(((end - clip.startSec) / totalDuration) * 100, 6)
              const isActive = i === activeIdx

              const hasThumbnail = Boolean(clip.thumbnailDataUri)

              return (
                <div
                  key={clip.id}
                  onClick={() => seekTo(clip.startSec)}
                  title={clip.label ?? `Clip ${i + 1}`}
                  style={{
                    flex: `1 1 ${pct}%`,
                    minWidth: hasThumbnail ? 100 : 72,
                    cursor: 'pointer',
                    borderRadius: 4,
                    overflow: 'hidden',
                    border: `2px solid ${isActive ? 'var(--euiColorPrimary)' : 'transparent'}`,
                    background: isActive ? 'var(--euiColorPrimary)' : 'var(--euiColorLightShade)',
                    transition: 'border-color 0.15s ease, background 0.15s ease',
                    userSelect: 'none',
                    position: 'relative',
                  }}
                >
                  {hasThumbnail ? (
                    <>
                      <img
                        src={clip.thumbnailDataUri}
                        alt={clip.label ?? `Clip ${i + 1}`}
                        style={{
                          width: '100%',
                          height: 60,
                          objectFit: 'cover',
                          display: 'block',
                        }}
                      />
                      {/* Overlay label bar */}
                      <div
                        style={{
                          position: 'absolute',
                          bottom: 0,
                          left: 0,
                          right: 0,
                          background: isActive
                            ? 'var(--euiColorPrimary)'
                            : 'rgba(0,0,0,0.65)',
                          padding: '3px 6px',
                        }}
                      >
                        <div
                          style={{
                            fontSize: 10,
                            fontWeight: 600,
                            color: '#fff',
                            whiteSpace: 'nowrap',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                          }}
                        >
                          {clip.label ?? `Clip ${i + 1}`}
                        </div>
                        <div style={{ fontSize: 9, color: 'rgba(255,255,255,0.8)', marginTop: 1 }}>
                          {fmt(clip.startSec)}{clip.endSec != null ? `–${fmt(clip.endSec)}` : ''}
                        </div>
                      </div>
                    </>
                  ) : (
                    <div style={{ padding: '6px 8px' }}>
                      <div
                        style={{
                          fontSize: 11,
                          fontWeight: 600,
                          color: isActive ? '#fff' : 'var(--euiTextColor)',
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                        }}
                      >
                        {clip.label ?? `Clip ${i + 1}`}
                      </div>
                      <div
                        style={{
                          fontSize: 10,
                          opacity: 0.75,
                          color: isActive ? '#fff' : 'var(--euiTextSubduedColor)',
                          marginTop: 1,
                        }}
                      >
                        {fmt(clip.startSec)}
                        {clip.endSec != null ? ` – ${fmt(clip.endSec)}` : ''}
                      </div>
                    </div>
                  )}
                  {onFindSimilarClip && (
                    <div
                      style={{
                        position: hasThumbnail ? 'absolute' : 'relative',
                        top: hasThumbnail ? 4 : undefined,
                        right: hasThumbnail ? 4 : undefined,
                        padding: hasThumbnail ? 0 : '0 8px 6px',
                      }}
                      onClick={(e) => {
                        e.stopPropagation()
                        onFindSimilarClip(clip.id)
                      }}
                    >
                      <span
                        style={{
                          fontSize: 10,
                          color: hasThumbnail ? '#fff' : isActive ? 'rgba(255,255,255,0.85)' : 'var(--euiColorPrimary)',
                          textDecoration: 'underline',
                          cursor: 'pointer',
                          background: hasThumbnail ? 'rgba(0,0,0,0.55)' : 'none',
                          borderRadius: hasThumbnail ? 3 : 0,
                          padding: hasThumbnail ? '1px 4px' : 0,
                        }}
                      >
                        {hasThumbnail ? '~' : 'Find similar'}
                      </span>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}

      {transcript && (
        <div
          style={{
            marginTop: 12,
            padding: '10px 14px',
            background: 'var(--euiColorLightestShade)',
            border: '1px solid var(--euiColorLightShade)',
            borderRadius: 4,
            maxHeight: 160,
            overflowY: 'auto',
          }}
        >
          <EuiText size="xs" color="subdued" style={{ marginBottom: 4 }}>
            <strong>Transcription</strong>
          </EuiText>
          <EuiText size="s">
            <p style={{ margin: 0, lineHeight: 1.65 }}>{transcript}</p>
          </EuiText>
        </div>
      )}
    </div>
  )
}
