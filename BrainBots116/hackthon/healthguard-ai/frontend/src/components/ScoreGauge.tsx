import React from 'react'

interface Props {
  score: number
}

export default function ScoreGauge({ score }: Props) {
  const radius = 70
  const stroke = 10
  const normalizedRadius = radius - stroke / 2
  const circumference = normalizedRadius * 2 * Math.PI
  const angle = (score / 100) * 0.75  // 270 degree arc
  const dashoffset = circumference - angle * circumference

  const getColor = (s: number) =>
    s >= 80 ? '#22c55e' : s >= 65 ? '#eab308' : s >= 50 ? '#f97316' : '#ef4444'

  const color = getColor(score)

  return (
    <svg width={160} height={100} style={{ overflow: 'visible' }}>
      <defs>
        <linearGradient id="gaugeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor={color} stopOpacity="0.6" />
          <stop offset="100%" stopColor={color} />
        </linearGradient>
      </defs>

      {/* Background track — 270° arc */}
      <path
        d={describeArc(80, 85, normalizedRadius, -225, 45)}
        fill="none"
        stroke="rgba(255,255,255,0.06)"
        strokeWidth={stroke}
        strokeLinecap="round"
      />

      {/* Score arc */}
      <path
        d={describeArc(80, 85, normalizedRadius, -225, -225 + (score / 100) * 270)}
        fill="none"
        stroke={`url(#gaugeGrad)`}
        strokeWidth={stroke}
        strokeLinecap="round"
        style={{ transition: 'all 0.8s ease' }}
      />

      {/* Center text */}
      <text x="80" y="78" textAnchor="middle" fontSize="28" fontWeight="800" fill={color}>
        {score.toFixed(0)}
      </text>
      <text x="80" y="95" textAnchor="middle" fontSize="10" fill="rgba(148,163,184,0.7)">
        / 100
      </text>
    </svg>
  )
}

function polarToCartesian(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) }
}

function describeArc(cx: number, cy: number, r: number, startAngle: number, endAngle: number) {
  const start = polarToCartesian(cx, cy, r, endAngle)
  const end = polarToCartesian(cx, cy, r, startAngle)
  const largeArc = endAngle - startAngle <= 180 ? 0 : 1
  return `M ${start.x} ${start.y} A ${r} ${r} 0 ${largeArc} 0 ${end.x} ${end.y}`
}
