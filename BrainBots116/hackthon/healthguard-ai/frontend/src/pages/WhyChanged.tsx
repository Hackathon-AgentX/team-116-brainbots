import React, { useEffect, useState } from 'react'
import {
  TrendingUp, TrendingDown, RefreshCw, AlertCircle,
  ChevronRight, Star
} from 'lucide-react'
import { healthApi } from '../services/api'
import { AgentAnalysis } from '../types'

export default function WhyChanged() {
  const [analysis, setAnalysis] = useState<AgentAnalysis | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const res = await healthApi.agentAnalyze({})
      setAnalysis(res.data)
      setError('')
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  if (loading) return <div className="loading"><div className="spinner" />Analyzing health data...</div>
  if (error) return <div className="loading" style={{ color: 'var(--red)' }}>⚠️ {error}</div>
  if (!analysis) return null

  const { health_score, previous_score, score_change, risk_level,
    summary, insights, recommendations, contributing_factors,
    detected_trends, evidence } = analysis

  const isPositive = score_change >= 0
  const riskColors: Record<string, string> = {
    low: 'var(--green)', moderate: 'var(--yellow)',
    high: 'var(--orange)', critical: 'var(--red)',
  }
  const riskColor = riskColors[risk_level] || 'var(--text-muted)'

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">Why Did My Score Change?</h1>
          <p className="page-subtitle" style={{ marginBottom: 0 }}>AI-powered analysis of your health score drivers</p>
        </div>
        <button className="btn btn-ghost" onClick={load} disabled={loading}>
          <RefreshCw size={14} />
          Re-analyze
        </button>
      </div>

      {/* Score Change Hero */}
      <div className="card" style={{ marginBottom: 16, background: 'linear-gradient(135deg, rgba(99,102,241,0.08) 0%, rgba(168,85,247,0.05) 100%)', borderColor: 'rgba(99,102,241,0.3)' }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr auto 1fr auto 1fr', gap: 0, alignItems: 'center' }}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 4 }}>Previous Score</div>
            <div style={{ fontSize: 36, fontWeight: 800, color: 'var(--text-muted)' }}>{previous_score.toFixed(1)}</div>
            <div style={{ fontSize: 11, color: 'var(--text-dim)' }}>out of 100</div>
          </div>

          <div style={{ padding: '0 20px', textAlign: 'center' }}>
            <div style={{ fontSize: 28, color: isPositive ? 'var(--green)' : 'var(--red)' }}>
              {isPositive ? '▲' : '▼'}
            </div>
            <div style={{ fontSize: 16, fontWeight: 700, color: isPositive ? 'var(--green)' : 'var(--red)' }}>
              {isPositive ? '+' : ''}{score_change.toFixed(1)}
            </div>
          </div>

          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 4 }}>Current Score</div>
            <div style={{ fontSize: 36, fontWeight: 800, color: health_score >= 70 ? 'var(--green)' : health_score >= 50 ? 'var(--yellow)' : 'var(--orange)' }}>
              {health_score.toFixed(1)}
            </div>
            <div style={{ fontSize: 11, color: 'var(--text-dim)' }}>out of 100</div>
          </div>

          <div style={{ width: 1, background: 'var(--border)', margin: '0 20px', alignSelf: 'stretch' }} />

          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 4 }}>Risk Level</div>
            <div style={{ fontSize: 22, fontWeight: 700, color: riskColor, textTransform: 'uppercase' }}>
              {risk_level}
            </div>
            <div style={{ width: 60, height: 4, background: 'var(--border)', borderRadius: 2, margin: '6px auto 0' }}>
              <div style={{
                height: '100%', borderRadius: 2, background: riskColor,
                width: risk_level === 'low' ? '20%' : risk_level === 'moderate' ? '50%' : risk_level === 'high' ? '75%' : '100%',
              }} />
            </div>
          </div>
        </div>
        <div style={{ marginTop: 16, padding: '12px', background: 'rgba(255,255,255,0.03)', borderRadius: 8, fontSize: 13, color: 'var(--text-muted)', lineHeight: 1.6 }}>
          {summary}
        </div>
      </div>

      <div className="grid-2" style={{ gap: 16 }}>
        {/* Contributing Factors */}
        <div className="card">
          <div className="card-title" style={{ marginBottom: 16 }}>
            <AlertCircle size={16} style={{ color: 'var(--orange)' }} />
            Top Contributing Factors
          </div>
          {contributing_factors.length === 0 ? (
            <div style={{ fontSize: 13, color: 'var(--text-muted)', textAlign: 'center', padding: '20px 0' }}>
              All metrics within healthy range ✅
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {contributing_factors.map((f, i) => (
                <div key={i} style={{
                  padding: '10px 12px', borderRadius: 8,
                  background: f.impact === 'negative' ? 'rgba(239,68,68,0.06)' : 'rgba(34,197,94,0.06)',
                  border: `1px solid ${f.impact === 'negative' ? 'rgba(239,68,68,0.2)' : 'rgba(34,197,94,0.2)'}`,
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 3 }}>
                    <span style={{ fontSize: 13, fontWeight: 600 }}>{f.factor}</span>
                    <span style={{ fontSize: 12, fontWeight: 700, color: f.score_impact < 0 ? 'var(--red)' : 'var(--green)' }}>
                      {f.score_impact > 0 ? '+' : ''}{f.score_impact} pts
                    </span>
                  </div>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{f.detail}</div>
                  <div style={{ fontSize: 10, marginTop: 4 }}>
                    <span style={{
                      padding: '1px 8px', borderRadius: 20, fontSize: 10, fontWeight: 600,
                      background: f.weight === 'critical' ? 'rgba(239,68,68,0.15)' : f.weight === 'high' ? 'rgba(249,115,22,0.15)' : 'rgba(100,116,139,0.15)',
                      color: f.weight === 'critical' ? 'var(--red)' : f.weight === 'high' ? 'var(--orange)' : 'var(--text-muted)',
                    }}>
                      {f.weight} priority
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Detected Trends */}
        <div className="card">
          <div className="card-title" style={{ marginBottom: 16 }}>
            <TrendingUp size={16} style={{ color: 'var(--accent-light)' }} />
            Detected Trends
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {detected_trends.map((trend, i) => (
              <div key={i} style={{
                padding: '10px 12px', borderRadius: 8,
                background: 'var(--bg)', border: '1px solid var(--border)',
                fontSize: 13, color: 'var(--text)', display: 'flex', gap: 8, alignItems: 'flex-start',
              }}>
                <ChevronRight size={14} style={{ color: 'var(--accent-light)', marginTop: 2, flexShrink: 0 }} />
                {trend}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Insights */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="card-title" style={{ marginBottom: 16 }}>
          💡 AI Insights
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {insights.map((insight, i) => (
            <div key={i} style={{
              padding: '10px 14px', borderRadius: 8,
              background: 'var(--bg)', border: '1px solid var(--border)',
              fontSize: 13, lineHeight: 1.6,
            }}>
              {insight}
            </div>
          ))}
        </div>
      </div>

      {/* Recommendations */}
      <div className="card" style={{ marginTop: 16 }}>
        <div className="card-title" style={{ marginBottom: 16 }}>
          <Star size={16} style={{ color: '#eab308' }} />
          Recommended Actions
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {recommendations.map((rec, i) => (
            <div key={i} style={{
              padding: '10px 14px', borderRadius: 8,
              background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.15)',
              fontSize: 13, display: 'flex', gap: 8, alignItems: 'flex-start',
            }}>
              <span style={{ color: 'var(--accent-light)', fontWeight: 700, flexShrink: 0 }}>{i + 1}.</span>
              {rec}
            </div>
          ))}
        </div>
      </div>

      {/* RAG Evidence */}
      {evidence && evidence.length > 0 && (
        <div className="card" style={{ marginTop: 16 }}>
          <div className="card-title" style={{ marginBottom: 16 }}>
            📚 Retrieved Evidence
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {evidence.map((ev: any, i: number) => (
              <div key={i} style={{
                padding: '12px 14px', borderRadius: 8,
                background: 'var(--bg)', border: '1px solid var(--border)',
              }}>
                <div style={{ display: 'flex', gap: 8, marginBottom: 8, alignItems: 'center' }}>
                  <span style={{ fontSize: 11, fontWeight: 700, color: 'var(--accent-light)', background: 'rgba(99,102,241,0.1)', padding: '2px 8px', borderRadius: 20 }}>
                    {ev.category || 'Health'}
                  </span>
                  <span style={{ fontSize: 11, color: 'var(--text-dim)' }}>{ev.source}</span>
                  {ev.relevance_score && (
                    <span style={{ fontSize: 10, color: 'var(--text-dim)', marginLeft: 'auto' }}>
                      {ev.relevance_score}% relevance
                    </span>
                  )}
                </div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.7 }}>{ev.content}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
