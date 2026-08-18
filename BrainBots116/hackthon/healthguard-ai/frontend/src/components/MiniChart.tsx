import React from 'react'

interface Props {
  data: number[]
  color?: string
  height?: number
}

export default function MiniChart({ data, color = '#6366f1', height = 36 }: Props) {
  if (!data || data.length < 2) return null

  const min = Math.min(...data)
  const max = Math.max(...data)
  const range = max - min || 1
  const width = 100
  const h = height

  const points = data.map((v, i) => {
    const x = (i / (data.length - 1)) * width
    const y = h - ((v - min) / range) * (h - 4) - 2
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })

  const pathD = 'M ' + points.join(' L ')
  const areaD = `${pathD} L ${width},${h} L 0,${h} Z`

  return (
    <svg width="100%" height={h} viewBox={`0 0 ${width} ${h}`} preserveAspectRatio="none">
      <defs>
        <linearGradient id={`mini-${color.replace('#', '')}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.3" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={areaD} fill={`url(#mini-${color.replace('#', '')})`} />
      <path d={pathD} stroke={color} strokeWidth="1.5" fill="none" />
    </svg>
  )
}
