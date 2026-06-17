/**
 * Sparkline — tiny inline-SVG trend line for a numeric series.
 *
 * No charting dependency; renders a smoothed polyline scaled to the given
 * width/height. Use on status cards, table rows, or flyout headers.
 */

export interface SparklineProps {
  values: number[]
  width?: number
  height?: number
  color?: string
  /** Fill the area under the line with a faint tint */
  fill?: boolean
  strokeWidth?: number
}

export function Sparkline({
  values,
  width = 120,
  height = 32,
  color = 'var(--brand-primary, #0B7FD4)',
  fill = true,
  strokeWidth = 1.5,
}: SparklineProps) {
  if (!values || values.length < 2) {
    return <div style={{ width, height }} aria-hidden />
  }

  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1
  const stepX = width / (values.length - 1)
  const pad = 2

  const points = values.map((v, i) => {
    const x = i * stepX
    const y = height - pad - ((v - min) / range) * (height - pad * 2)
    return [x, y] as const
  })

  const linePath = points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
  const areaPath =
    `${points[0][0]},${height} ` + linePath + ` ${points[points.length - 1][0]},${height}`

  return (
    <svg width={width} height={height} role="img" aria-label="trend" style={{ display: 'block' }}>
      {fill && <polygon points={areaPath} fill={color} opacity={0.12} />}
      <polyline
        points={linePath}
        fill="none"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinejoin="round"
        strokeLinecap="round"
      />
    </svg>
  )
}

export default Sparkline
