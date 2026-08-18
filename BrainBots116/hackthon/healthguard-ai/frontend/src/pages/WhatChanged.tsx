import React, { useEffect, useState } from 'react'
import { TrendingUp, TrendingDown, Minus, RefreshCw } from 'lucide-react'
import { healthApi } from '../services/api'

const METRIC_LABELS: Record<string, { label: string; unit: string; icon: string; color: string }> = {
  sleep_hours: { label: 'Sleep', unit: 'hrs', icon: '🌙', color: '#818cf8' },
  heart_rate_resting: { label: 'Resting HR', unit: 'bpm', icon: '❤️', color: '#ef4444' },
  steps: { label: 'Steps', unit: '', icon: '👟', color: '#22c55e' },
  water_ml: { label: 'Water', unit: 'ml', icon: '💧', color: '#06b6d4' },
  health_score: { label: 'Health Score', unit: '', icon: '⭐', color: '#eab308' },
  calories_burned: { label: 'Calories', unit: 'kcal', icon: '🔥', color: '#f97316' },
}

export default function WhatChanged() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const res = await healthApi.getBaseline()
      setData(res.data)
      setError('')
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  if (loading) return <div className="loading"><div className="spinner" />Loading comparison data...</div>
  if (error) return <div className="loading" style={{ color: 'var(--red)' }}>⚠️ {error}</div>
  if (!data?.today) return <div className="loading" style={{ color: 'var(--text-muted)' }}>No data available yet.</div>

  const renderChange = (comparison: any, metricKey: string) => {
    if (!comparison) return null
    const { value, baseline, change, change_pct, direction } = comparison
    const conf = METRIC_LABELS[metricKey]
    if (!conf) return null

    const isGoodUp = ['sleep_hours', 'steps', 'water_ml', 'health_score', 'calories_burned'].includes(metricKey)
    const isGoodChange = (isGoodUp && change > 0) || (!isGoodUp && change < 0)
    const changeColor = change === 0 ? 'var(--text-muted)' : isGoodChange ? 'var(--green)' : 'var(--red)'

    const Icon = direction === 'up' ? TrendingUp : direction === 'down' ? TrendingDown : Minus

    const fmt = (v: number) => metricKey === 'steps' ? v.toLocaleString() : v.toFixed(metricKey === 'sleep_hours' ? 1 : 0)

    return (
      <div style={{
        background: 'var(--bg)', border: '1px solid var(--border)',
        borderRadius: 10, padding: '14px 16px',
        borderLeft: `3px solid ${conf.color}`,
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            <span style={{ fontSize: 20 }}>{conf.icon}</span>
            <div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginBottom: 2 }}>{conf.label}</div>
              <div style={{ fontSize: 20, fontWeight: 700, color: conf.color }}>
                {fmt(value)}{conf.unit ? ' ' + conf.unit : ''}
              </div>
            </div>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: 10, color: 'var(--text-dim)', marginBottom: 3 }}>vs 7-day avg</div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 4, justifyContent: 'flex-end' }}>
              <Icon size={14} style={{ color: changeColor }} />
              <span style={{ fontSize: 14, fontWeight: 600, color: changeColor }}>
                {change > 0 ? '+' : ''}{fmt(change)}{conf.unit ? ' ' + conf.unit : ''}
              </span>
            </div>
            <div style={{ fontSize: 10, color: changeColor }}>
              {change_pct > 0 ? '+' : ''}{change_pct.toFixed(1)}% from avg
            </div>
            <div style={{ fontSize: 10, color: 'var(--text-dim)', marginTop: 2 }}>
              Avg: {fmt(baseline)}{conf.unit ? ' ' + conf.unit : ''}
            </div>
          </div>
        </div>
      </div>
    )
  }

  const keys = Object.keys(METRIC_LABELS)

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">What Changed Today?</h1>
          <p className="page-subtitle" style={{ marginBottom: 0 }}>
            Today vs Yesterday vs {data.period_days}-day personal baseline
          </p>
        </div>
        <button className="btn btn-ghost" onClick={load}>
          <RefreshCw size={14} />
          Refresh
        </button>
      </div>

      {/* Summary row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12, marginBottom: 16 }}>
        {[
          { label: 'Today', date: data.today?.date, score: data.today?.health_score },
          { label: 'Yesterday', date: data.yesterday?.date, score: data.yesterday?.health_score },
          { label: `${data.period_days}-Day Baseline`, date: 'Personal average', score: data.averages?.health_score },
        ].map(({ label, date, score }) => (
          <div key={label} className="card" style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 4 }}>{label}</div>
            <div style={{ fontSize: 28, fontWeight: 700, color: score >= 70 ? 'var(--green)' : score >= 50 ? 'var(--yellow)' : 'var(--orange)' }}>
              {score?.toFixed(1) || '--'}
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Health Score</div>
            <div style={{ fontSize: 10, color: 'var(--text-dim)', marginTop: 4 }}>{date}</div>
          </div>
        ))}
      </div>

      {/* Today vs Baseline */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="card-title" style={{ marginBottom: 16 }}>
          📅 Today vs {data.period_days}-Day Baseline
        </div>
        <div className="grid-2" style={{ gap: 10 }}>
          {keys.map(key => renderChange(data.today_comparison?.[key], key))}
        </div>
      </div>

      {/* Yesterday vs Baseline */}
      <div className="card">
        <div className="card-title" style={{ marginBottom: 16 }}>
          📆 Yesterday vs {data.period_days}-Day Baseline
        </div>
        <div className="grid-2" style={{ gap: 10 }}>
          {keys.map(key => renderChange(data.yesterday_comparison?.[key], key))}
        </div>
      </div>
    </div>
  )
}
