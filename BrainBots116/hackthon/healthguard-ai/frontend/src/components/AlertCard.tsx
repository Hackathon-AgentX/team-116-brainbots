import React from 'react'
import { Alert } from '../types'
import { AlertTriangle, Info, AlertCircle, XCircle } from 'lucide-react'

interface Props {
  alert: Alert
}

const SEVERITY_CONFIG = {
  low: { icon: Info, color: 'var(--blue)', bg: 'rgba(59,130,246,0.08)', border: 'rgba(59,130,246,0.2)' },
  medium: { icon: AlertTriangle, color: 'var(--yellow)', bg: 'rgba(234,179,8,0.08)', border: 'rgba(234,179,8,0.2)' },
  high: { icon: AlertCircle, color: 'var(--orange)', bg: 'rgba(249,115,22,0.08)', border: 'rgba(249,115,22,0.2)' },
  critical: { icon: XCircle, color: 'var(--red)', bg: 'rgba(239,68,68,0.08)', border: 'rgba(239,68,68,0.2)' },
}

export default function AlertCard({ alert }: Props) {
  const config = SEVERITY_CONFIG[alert.severity] || SEVERITY_CONFIG.medium
  const Icon = config.icon

  return (
    <div style={{
      display: 'flex', gap: 10, alignItems: 'flex-start',
      padding: '10px 12px', borderRadius: 8,
      background: config.bg, border: `1px solid ${config.border}`,
    }}>
      <Icon size={16} style={{ color: config.color, marginTop: 2, flexShrink: 0 }} />
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 13, color: 'var(--text)', marginBottom: 2 }}>{alert.message}</div>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
          <span style={{ fontSize: 10, color: 'var(--text-dim)' }}>
            {alert.metric}: {alert.value} (threshold: {alert.threshold})
          </span>
          <span style={{ fontSize: 10, color: 'var(--text-dim)' }}>
            {new Date(alert.timestamp).toLocaleDateString()}
          </span>
        </div>
      </div>
      <span style={{
        fontSize: 10, fontWeight: 600, padding: '2px 8px',
        borderRadius: 20, color: config.color, background: config.bg,
        border: `1px solid ${config.border}`, textTransform: 'uppercase',
        flexShrink: 0,
      }}>
        {alert.severity}
      </span>
    </div>
  )
}
