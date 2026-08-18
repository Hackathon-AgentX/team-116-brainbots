import React, { useEffect, useState, useCallback } from 'react'
import {
  Moon, Heart, Footprints, Droplets, Flame, Pill,
  TrendingUp, TrendingDown, Minus, AlertTriangle, Activity,
  RefreshCw, ChevronRight
} from 'lucide-react'
import { healthApi } from '../services/api'
import { DashboardData } from '../types'
import ScoreGauge from '../components/ScoreGauge'
import AlertCard from '../components/AlertCard'
import MiniChart from '../components/MiniChart'

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [trendData, setTrendData] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshing, setRefreshing] = useState(false)

  const load = useCallback(async () => {
    try {
      setRefreshing(true)
      const [dash, trends] = await Promise.all([
        healthApi.getDashboard(),
        healthApi.getTrends(7),
      ])
      setData(dash.data)
      setTrendData(trends.data)
      setError('')
    } catch (e: any) {
      setError(e.message || 'Failed to load dashboard')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  if (loading) return <div className="loading"><div className="spinner" /> Loading dashboard...</div>
  if (error) return <div className="loading" style={{ color: 'var(--red)' }}>⚠️ {error} — Is the backend running?</div>
  if (!data) return null

  const m = data.latest_metrics
  const avg = data.weekly_averages

  const metrics = [
    {
      icon: Moon, label: 'Sleep', value: `${m.sleep_hours}h`,
      detail: `Quality ${m.sleep_quality}/10`,
      color: '#818cf8', target: '7-9h',
      good: m.sleep_hours >= 7, trend: trendData?.trends?.[0],
    },
    {
      icon: Heart, label: 'Heart Rate', value: `${m.heart_rate_resting}`,
      detail: `${m.heart_rate_avg} bpm avg`,
      color: '#ef4444', target: '< 70 bpm',
      good: m.heart_rate_resting < 75, trend: trendData?.trends?.[1],
    },
    {
      icon: Footprints, label: 'Steps', value: m.steps.toLocaleString(),
      detail: `${Math.round(m.steps / 100)}% of 10k`,
      color: '#22c55e', target: '10,000',
      good: m.steps >= 8000, trend: trendData?.trends?.[2],
    },
    {
      icon: Droplets, label: 'Water', value: `${m.water_ml}ml`,
      detail: `${Math.round(m.water_ml / 2000 * 100)}% of 2L`,
      color: '#06b6d4', target: '2,000ml',
      good: m.water_ml >= 2000, trend: trendData?.trends?.[3],
    },
    {
      icon: Flame, label: 'Calories', value: m.calories_burned.toLocaleString(),
      detail: `Consumed ${m.calories_consumed}`,
      color: '#f97316', target: '500+',
      good: m.calories_burned >= 400, trend: trendData?.trends?.[5],
    },
    {
      icon: Pill, label: 'Medication', value: m.medication_taken ? '✓ Taken' : '✗ Missed',
      detail: `${Math.round((avg.medication_adherence || 0))}% weekly`,
      color: '#a855f7', target: '100%',
      good: m.medication_taken, trend: null,
    },
  ]

  const getScoreColor = (s: number) =>
    s >= 80 ? 'var(--green)' : s >= 65 ? 'var(--yellow)' : s >= 50 ? 'var(--orange)' : 'var(--red)'

  const getTrendIcon = (dir: string) => {
    if (dir === 'up') return <TrendingUp size={12} />
    if (dir === 'down') return <TrendingDown size={12} />
    return <Minus size={12} />
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">Health Dashboard</h1>
          <p className="page-subtitle" style={{ marginBottom: 0 }}>
            Updated: {data.last_updated} · {data.alerts.length} active alert{data.alerts.length !== 1 ? 's' : ''}
          </p>
        </div>
        <button className="btn btn-ghost" onClick={load} disabled={refreshing}>
          <RefreshCw size={14} style={{ animation: refreshing ? 'spin 0.8s linear infinite' : 'none' }} />
          Refresh
        </button>
      </div>

      {/* Score + Status Row */}
      <div style={{ display: 'grid', gridTemplateColumns: '260px 1fr', gap: 16, marginBottom: 16 }}>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '24px 20px' }}>
          <ScoreGauge score={data.health_score} />
          <div style={{ marginTop: 12, textAlign: 'center' }}>
            <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>Health Priority Score</div>
            <div style={{ marginTop: 6, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6 }}>
              <span className={`badge badge-${data.health_score >= 80 ? 'green' : data.health_score >= 65 ? 'yellow' : 'red'}`}>
                {data.health_score >= 80 ? 'Excellent' : data.health_score >= 65 ? 'Good' : data.health_score >= 50 ? 'Fair' : 'Needs Attention'}
              </span>
              <span style={{ fontSize: 12, color: 'var(--text-dim)', display: 'flex', alignItems: 'center', gap: 4 }}>
                {data.score_trend === 'up' ? <TrendingUp size={12} style={{ color: 'var(--green)' }} /> :
                 data.score_trend === 'down' ? <TrendingDown size={12} style={{ color: 'var(--red)' }} /> :
                 <Minus size={12} />}
                {data.score_trend}
              </span>
            </div>
          </div>
        </div>

        {/* 7-day Weekly Averages */}
        <div className="card">
          <div className="card-header">
            <div className="card-title"><Activity size={16} style={{ color: 'var(--accent-light)' }} /> 7-Day Averages</div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
            {[
              { label: 'Avg Sleep', value: `${avg.sleep_hours?.toFixed(1) || '--'}h`, color: '#818cf8' },
              { label: 'Avg HR', value: `${avg.heart_rate_resting?.toFixed(0) || '--'}bpm`, color: '#ef4444' },
              { label: 'Avg Steps', value: `${(avg.steps || 0).toLocaleString()}`, color: '#22c55e' },
              { label: 'Avg Water', value: `${avg.water_ml?.toFixed(0) || '--'}ml`, color: '#06b6d4' },
              { label: 'Med. Adh.', value: `${avg.medication_adherence?.toFixed(0) || '--'}%`, color: '#a855f7' },
              { label: 'Avg Score', value: `${avg.health_score?.toFixed(1) || '--'}`, color: '#eab308' },
            ].map(({ label, value, color }) => (
              <div key={label} style={{ background: 'var(--bg)', borderRadius: 8, padding: '12px 14px', border: '1px solid var(--border)' }}>
                <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>{label}</div>
                <div style={{ fontSize: 20, fontWeight: 700, color }}>{value}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid-3" style={{ marginBottom: 16 }}>
        {metrics.map(({ icon: Icon, label, value, detail, color, target, good, trend }) => (
          <div key={label} className="card" style={{ position: 'relative' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div style={{
                width: 40, height: 40, borderRadius: 10,
                background: `${color}18`,
                display: 'flex', alignItems: 'center', justifyContent: 'center'
              }}>
                <Icon size={20} style={{ color }} />
              </div>
              <span className={`badge badge-${good ? 'green' : 'red'}`} style={{ fontSize: 10 }}>
                {good ? '✓ On Track' : '⚠ Below Target'}
              </span>
            </div>
            <div style={{ marginTop: 12 }}>
              <div style={{ fontSize: 22, fontWeight: 700, color }}>{value}</div>
              <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>{label}</div>
              <div style={{ fontSize: 11, color: 'var(--text-dim)', marginTop: 2 }}>{detail}</div>
            </div>
            {trend && (
              <div style={{ marginTop: 12 }}>
                <MiniChart data={trend.values.slice(-7)} color={color} />
              </div>
            )}
            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 8 }}>
              <span style={{ fontSize: 10, color: 'var(--text-dim)' }}>Target: {target}</span>
              {trend && (
                <span style={{ fontSize: 10, display: 'flex', alignItems: 'center', gap: 3, color: trend.trend_direction === 'up' ? 'var(--green)' : trend.trend_direction === 'down' ? 'var(--red)' : 'var(--text-dim)' }}>
                  {getTrendIcon(trend.trend_direction)}
                  {trend.trend_percentage > 0 ? '+' : ''}{trend.trend_percentage}%
                </span>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Alerts */}
      {data.alerts.length > 0 && (
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <AlertTriangle size={16} style={{ color: 'var(--orange)' }} />
              Recent Alerts
              <span className="badge badge-orange">{data.alerts.length}</span>
            </div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {data.alerts.map(alert => (
              <AlertCard key={alert.id} alert={alert} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
