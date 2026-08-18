import React, { useEffect, useState, useCallback } from 'react'
import { TrendingUp, TrendingDown, Minus, RefreshCw } from 'lucide-react'
import {
  LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend
} from 'recharts'
import { healthApi } from '../services/api'

const METRIC_CONFIG = [
  { key: 'Sleep (hrs)', color: '#818cf8', unit: 'hrs', refMin: 7, refMax: 9 },
  { key: 'Resting HR (bpm)', color: '#ef4444', unit: 'bpm', refMin: 60, refMax: 75 },
  { key: 'Steps', color: '#22c55e', unit: '', refMin: 8000, refMax: 12000 },
  { key: 'Water (ml)', color: '#06b6d4', unit: 'ml', refMin: 2000, refMax: 3000 },
  { key: 'Health Score', color: '#eab308', unit: '', refMin: 65, refMax: 100 },
  { key: 'Calories Burned', color: '#f97316', unit: 'kcal', refMin: 300, refMax: 700 },
]

export default function HealthTrends() {
  const [trends, setTrends] = useState<any[]>([])
  const [days, setDays] = useState(7)
  const [loading, setLoading] = useState(true)
  const [combined, setCombined] = useState<any[]>([])
  const [refreshing, setRefreshing] = useState(false)

  const load = useCallback(async () => {
    setRefreshing(true)
    try {
      const res = await healthApi.getTrends(days)
      const t = res.data.trends || []
      setTrends(t)

      // Build combined data for the overview chart
      if (t.length > 0) {
        const scoreData = t.find((x: any) => x.metric === 'Health Score')
        if (scoreData) {
          const combined = scoreData.dates.map((date: string, i: number) => {
            const row: any = { date: date.slice(5) }
            t.forEach((m: any) => {
              row[m.metric] = m.values[i] ?? 0
            })
            return row
          })
          setCombined(combined)
        }
      }
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [days])

  useEffect(() => { load() }, [load])

  const getTrendBadge = (dir: string, pct: number) => {
    const cls = dir === 'up' ? 'badge-green' : dir === 'down' ? 'badge-red' : 'badge-gray'
    const Icon = dir === 'up' ? TrendingUp : dir === 'down' ? TrendingDown : Minus
    return (
      <span className={`badge ${cls}`} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 10 }}>
        <Icon size={10} />
        {pct > 0 ? '+' : ''}{pct}%
      </span>
    )
  }

  if (loading) return <div className="loading"><div className="spinner" /> Loading trends...</div>

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">Health Trends</h1>
          <p className="page-subtitle" style={{ marginBottom: 0 }}>Visualize your health metrics over time</p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          {[7, 14, 30].map(d => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`btn ${days === d ? 'btn-primary' : 'btn-ghost'}`}
              style={{ padding: '6px 14px', fontSize: 12 }}
            >
              {d}d
            </button>
          ))}
          <button className="btn btn-ghost" onClick={load} disabled={refreshing}>
            <RefreshCw size={14} style={{ animation: refreshing ? 'spin 0.8s linear infinite' : 'none' }} />
          </button>
        </div>
      </div>

      {/* Health Score Overview */}
      {combined.length > 0 && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 16, fontSize: 14 }}>
            📊 Health Score — {days}-Day Overview
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={combined}>
              <defs>
                <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#eab308" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#eab308" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
              <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, fontSize: 12 }} />
              <Area type="monotone" dataKey="Health Score" stroke="#eab308" fill="url(#scoreGrad)" strokeWidth={2} dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Individual metric charts */}
      <div className="grid-2">
        {trends.map((trend: any) => {
          const config = METRIC_CONFIG.find(c => c.key === trend.metric)
          const color = config?.color || '#6366f1'
          const chartData = trend.dates.map((date: string, i: number) => ({
            date: date.slice(5),
            value: trend.values[i],
          }))

          return (
            <div key={trend.metric} className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                  <span style={{ fontSize: 13, fontWeight: 600 }}>{trend.metric}</span>
                  <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                    <span style={{ fontSize: 20, fontWeight: 700, color }}>
                      {trend.average.toLocaleString()}{config?.unit ? ' ' + config.unit : ''}
                    </span>
                    {getTrendBadge(trend.trend_direction, trend.trend_percentage)}
                  </div>
                </div>
                <div style={{ textAlign: 'right', fontSize: 11, color: 'var(--text-dim)' }}>
                  <div>Min: {trend.min_val.toLocaleString()}</div>
                  <div>Max: {trend.max_val.toLocaleString()}</div>
                </div>
              </div>
              <ResponsiveContainer width="100%" height={140}>
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                  <XAxis dataKey="date" tick={{ fontSize: 10, fill: 'var(--text-dim)' }} />
                  <YAxis tick={{ fontSize: 10, fill: 'var(--text-dim)' }} width={40} />
                  <Tooltip
                    contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, fontSize: 11 }}
                    formatter={(v: number) => [v.toLocaleString() + (config?.unit ? ' ' + config.unit : ''), trend.metric]}
                  />
                  <Line type="monotone" dataKey="value" stroke={color} strokeWidth={2} dot={{ r: 2, fill: color }} activeDot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )
        })}
      </div>
    </div>
  )
}
