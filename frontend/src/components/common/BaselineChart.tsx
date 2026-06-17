/**
 * BaselineChart — actual-vs-baseline time series overlay.
 *
 * Pure inline SVG (no charting dependency). Plots an actual series as a line,
 * a dashed baseline reference, and an optional deviation onset marker — useful
 * for predictive maintenance, anomaly, or SLA drift narratives.
 */

import { EuiText } from '@elastic/eui'

export interface TimeSeriesPoint {
  timestamp: string
  value: number
}

export interface BaselineChartProps {
  actual: TimeSeriesPoint[]
  baseline: number
  onsetTimestamp?: string
  /** Suffix for Y-axis labels (default: empty) */
  valueSuffix?: string
  width?: number
  height?: number
}

export function BaselineChart({
  actual,
  baseline,
  onsetTimestamp,
  valueSuffix = '',
  width = 520,
  height = 200,
}: BaselineChartProps) {
  if (!actual || actual.length < 2) {
    return (
      <EuiText size="s" color="subdued">
        Not enough samples to chart.
      </EuiText>
    )
  }

  const padL = 40
  const padR = 12
  const padT = 16
  const padB = 28
  const plotW = width - padL - padR
  const plotH = height - padT - padB

  const values = actual.map((p) => p.value)
  const min = Math.min(baseline, ...values)
  const max = Math.max(baseline, ...values)
  const range = max - min || 1
  const yPad = range * 0.1
  const yMin = min - yPad
  const yMax = max + yPad
  const yRange = yMax - yMin

  const x = (i: number) => padL + (i / (actual.length - 1)) * plotW
  const y = (v: number) => padT + (1 - (v - yMin) / yRange) * plotH

  const linePath = actual.map((p, i) => `${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(' ')
  const areaPath = `${x(0)},${padT + plotH} ${linePath} ${x(actual.length - 1)},${padT + plotH}`
  const baselineY = y(baseline)

  const onsetIdx = onsetTimestamp
    ? actual.findIndex((p) => new Date(p.timestamp).getTime() >= new Date(onsetTimestamp).getTime())
    : -1

  const ticks = [yMin, (yMin + yMax) / 2, yMax]

  const fmtTime = (iso: string) =>
    new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit' })

  return (
    <svg width="100%" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Actual trend vs baseline">
      {ticks.map((t, i) => (
        <g key={i}>
          <line x1={padL} y1={y(t)} x2={width - padR} y2={y(t)} stroke="var(--euiColorLightShade)" strokeWidth={1} />
          <text x={padL - 6} y={y(t) + 3} textAnchor="end" fontSize={10} fill="var(--euiTextSubduedColor)">
            {t.toFixed(0)}{valueSuffix}
          </text>
        </g>
      ))}

      <line
        x1={padL}
        y1={baselineY}
        x2={width - padR}
        y2={baselineY}
        stroke="#1BA672"
        strokeWidth={1.5}
        strokeDasharray="5 4"
      />
      <text x={width - padR} y={baselineY - 4} textAnchor="end" fontSize={10} fill="#1BA672">
        baseline {baseline.toFixed(1)}{valueSuffix}
      </text>

      <polygon points={areaPath} fill="#BD271E" opacity={0.1} />
      <polyline points={linePath} fill="none" stroke="#BD271E" strokeWidth={2} strokeLinejoin="round" />

      {onsetIdx >= 0 && (
        <g>
          <line
            x1={x(onsetIdx)}
            y1={padT}
            x2={x(onsetIdx)}
            y2={padT + plotH}
            stroke="#C9820A"
            strokeWidth={1.5}
            strokeDasharray="3 3"
          />
          <circle cx={x(onsetIdx)} cy={y(actual[onsetIdx].value)} r={4} fill="#C9820A" />
          <text x={x(onsetIdx) + 4} y={padT + 10} fontSize={10} fill="#C9820A">
            deviation onset
          </text>
        </g>
      )}

      <text x={padL} y={height - 8} fontSize={10} fill="var(--euiTextSubduedColor)">
        {fmtTime(actual[0].timestamp)}
      </text>
      <text x={width - padR} y={height - 8} textAnchor="end" fontSize={10} fill="var(--euiTextSubduedColor)">
        {fmtTime(actual[actual.length - 1].timestamp)}
      </text>
    </svg>
  )
}

export default BaselineChart
