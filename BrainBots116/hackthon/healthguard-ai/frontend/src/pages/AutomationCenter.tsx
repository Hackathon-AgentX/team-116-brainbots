import React, { useEffect, useState, useCallback } from 'react'
import { Zap, AlertTriangle, Clock, CheckCircle, Send, RefreshCw, Bell } from 'lucide-react'
import { healthApi } from '../services/api'

const WORKFLOW_TYPES = [
  { id: 'critical_alert', label: 'Critical Alert', priority: 'critical', icon: '🚨', desc: 'Send emergency notification to user and contacts' },
  { id: 'health_report', label: 'Health Report', priority: 'low', icon: '📊', desc: 'Generate and email weekly health summary' },
  { id: 'medication_reminder', label: 'Med Reminder', priority: 'high', icon: '💊', desc: 'Push medication reminder notification' },
  { id: 'doctor_alert', label: 'Doctor Alert', priority: 'medium', icon: '🏥', desc: 'Send health summary to healthcare provider' },
  { id: 'goal_achievement', label: 'Goal Achieved', priority: 'low', icon: '🏆', desc: 'Log achievement and send congratulation' },
]

interface WorkflowLog {
  id: string
  event_type: string
  priority: string
  status: string
  message: string
  timestamp: string
}

// Risk score per priority level
const RISK_SCORES: Record<string, number> = {
  critical: 90, high: 70, medium: 45, low: 15,
}

// Default reason text per workflow
const WORKFLOW_REASONS: Record<string, string> = {
  critical_alert:      'Health score critically low — immediate intervention required',
  health_report:       'Scheduled weekly health summary report',
  medication_reminder: 'Daily medication adherence check',
  doctor_alert:        'Health metrics require professional review',
  goal_achievement:    'Daily health goal successfully reached',
}

// Default recommended action per workflow
const WORKFLOW_ACTIONS: Record<string, string> = {
  critical_alert:      'Contact healthcare provider immediately and review all metrics',
  health_report:       'Review the weekly summary and adjust habits accordingly',
  medication_reminder: 'Take your prescribed medication now',
  doctor_alert:        'Schedule a check-up with your healthcare provider',
  goal_achievement:    'Maintain current healthy habits and set the next goal',
}

export default function AutomationCenter() {
  const [dashData, setDashData] = useState<any>(null)
  const [n8nStatus, setN8nStatus] = useState<{ n8n_mode: string; enabled: boolean; message: string } | null>(null)
  const [logs, setLogs] = useState<WorkflowLog[]>([])
  const [triggering, setTriggering] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    try {
      const [dash, status] = await Promise.all([
        healthApi.getDashboard(),
        healthApi.n8nStatus(),
      ])
      setDashData(dash.data)
      setN8nStatus(status.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const triggerWorkflow = async (workflow: typeof WORKFLOW_TYPES[0]) => {
    if (triggering) return
    setTriggering(workflow.id)
    try {
      const score = dashData?.health_score || 70
      const riskScore = RISK_SCORES[workflow.priority] ?? 45

      // Send the full required payload — URL stays in backend only
      const res = await healthApi.n8nTrigger({
        event_type:         workflow.id,
        priority:           workflow.priority,
        reason:             WORKFLOW_REASONS[workflow.id] ?? `${workflow.label} triggered`,
        risk_score:         riskScore,
        recommended_action: WORKFLOW_ACTIONS[workflow.id] ?? 'Review your health dashboard',
        health_score:       score,
        metrics:            dashData?.latest_metrics || {},
      })

      const log: WorkflowLog = {
        id:         res.data.workflow_id || Date.now().toString(),
        event_type: workflow.label,
        priority:   workflow.priority,
        status:     res.data.status,
        message:    res.data.message,
        timestamp:  res.data.timestamp || new Date().toISOString(),
      }
      setLogs(prev => [log, ...prev.slice(0, 9)])
    } catch (e: any) {
      const log: WorkflowLog = {
        id:         Date.now().toString(),
        event_type: workflow.label,
        priority:   workflow.priority,
        status:     'error',
        message:    e.message,
        timestamp:  new Date().toISOString(),
      }
      setLogs(prev => [log, ...prev.slice(0, 9)])
    } finally {
      setTriggering(null)
    }
  }

  const getPriorityColor = (p: string) => {
    const map: Record<string, string> = {
      critical: 'var(--red)', high: 'var(--orange)',
      medium: 'var(--yellow)', low: 'var(--green)'
    }
    return map[p] || 'var(--text-muted)'
  }

  const getStatusColor = (s: string) => {
    if (s === 'triggered') return 'var(--green)'
    if (s === 'simulated') return 'var(--blue)'
    if (s === 'error') return 'var(--red)'
    return 'var(--text-muted)'
  }

  if (loading) return <div className="loading"><div className="spinner" />Loading...</div>

  return (
    <div>
      <h1 className="page-title">Automation Center</h1>
      <p className="page-subtitle">n8n workflow integration — trigger automated health actions</p>

      {/* n8n Status Banner — reflects live backend status, URL never shown */}
      {n8nStatus && (() => {
        const isLive = n8nStatus.n8n_mode === 'live'
        return (
          <div className="card" style={{
            marginBottom: 16,
            borderColor: isLive ? 'rgba(34,197,94,0.35)' : 'rgba(59,130,246,0.3)',
            background:  isLive ? 'rgba(34,197,94,0.05)' : 'rgba(59,130,246,0.05)',
          }}>
            <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
              <Zap size={20} style={{ color: isLive ? 'var(--green)' : 'var(--blue)', flexShrink: 0 }} />
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 4 }}>n8n Webhook Integration</div>
                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                  {isLive
                    ? <>Live webhook <strong style={{ color: 'var(--green)' }}>active</strong> — triggers POST to your n8n instance with event_type, priority, reason, risk_score, recommended_action &amp; timestamp.</>
                    : <>Running in <strong style={{ color: 'var(--blue)' }}>DEMO MODE</strong> — set <code style={{ background: 'var(--bg)', padding: '1px 6px', borderRadius: 4, fontSize: 11 }}>N8N_WEBHOOK_URL</code> in <code style={{ background: 'var(--bg)', padding: '1px 6px', borderRadius: 4, fontSize: 11 }}>backend/.env</code> to enable live triggers.</>
                  }
                </div>
              </div>
              <span className={`badge ${isLive ? 'badge-green' : 'badge-blue'}`}>
                {isLive ? 'LIVE' : 'DEMO'}
              </span>
            </div>
          </div>
        )
      })()}

      {/* Current Health Status */}
      {dashData && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div className="card-title" style={{ marginBottom: 12 }}>
            <Bell size={16} style={{ color: 'var(--accent-light)' }} />
            Current Health Status
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
            {[
              { label: 'Health Score', value: dashData.health_score, unit: '/100', color: dashData.health_score >= 70 ? 'var(--green)' : 'var(--orange)' },
              { label: 'Active Alerts', value: dashData.alerts?.length || 0, unit: '', color: dashData.alerts?.length > 0 ? 'var(--orange)' : 'var(--green)' },
              { label: 'Score Trend', value: dashData.score_trend, unit: '', color: dashData.score_trend === 'up' ? 'var(--green)' : dashData.score_trend === 'down' ? 'var(--red)' : 'var(--text-muted)' },
              { label: 'Last Updated', value: dashData.last_updated, unit: '', color: 'var(--text-muted)' },
            ].map(({ label, value, unit, color }) => (
              <div key={label} style={{ textAlign: 'center', padding: 12, background: 'var(--bg)', borderRadius: 8, border: '1px solid var(--border)' }}>
                <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 4 }}>{label}</div>
                <div style={{ fontSize: 18, fontWeight: 700, color }}>{value}{unit}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Workflow Triggers */}
      <div style={{ marginBottom: 16 }}>
        <div className="card-title" style={{ marginBottom: 12 }}>
          <Zap size={16} style={{ color: 'var(--yellow)' }} />
          Available Workflows
        </div>
        <div className="grid-2" style={{ gap: 12 }}>
          {WORKFLOW_TYPES.map(w => (
            <div key={w.id} className="card" style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
              <div style={{ fontSize: 28, flexShrink: 0 }}>{w.icon}</div>
              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
                  <span style={{ fontSize: 13, fontWeight: 600 }}>{w.label}</span>
                  <span style={{ fontSize: 10, fontWeight: 600, color: getPriorityColor(w.priority), textTransform: 'uppercase' }}>
                    {w.priority}
                  </span>
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{w.desc}</div>
              </div>
              <button
                onClick={() => triggerWorkflow(w)}
                disabled={triggering === w.id}
                className="btn btn-primary"
                style={{ padding: '7px 12px', flexShrink: 0, fontSize: 12 }}
              >
                {triggering === w.id
                  ? <RefreshCw size={13} style={{ animation: 'spin 0.8s linear infinite' }} />
                  : <Send size={13} />}
                Trigger
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Execution Log */}
      <div className="card">
        <div className="card-title" style={{ marginBottom: 12 }}>
          <Clock size={16} style={{ color: 'var(--text-muted)' }} />
          Automation Log
          {logs.length > 0 && <span className="badge badge-gray">{logs.length}</span>}
        </div>
        {logs.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '32px 20px', color: 'var(--text-dim)', fontSize: 13 }}>
            No workflows triggered yet. Click "Trigger" on any workflow above.
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {logs.map(log => (
              <div key={log.id} style={{
                display: 'flex', gap: 12, padding: '10px 12px',
                background: 'var(--bg)', borderRadius: 8,
                border: '1px solid var(--border)',
                alignItems: 'flex-start',
              }}>
                <CheckCircle size={16} style={{ color: getStatusColor(log.status), marginTop: 2, flexShrink: 0 }} />
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 3 }}>
                    <span style={{ fontSize: 13, fontWeight: 600 }}>{log.event_type}</span>
                    <span style={{ fontSize: 10, fontWeight: 600, color: getPriorityColor(log.priority), textTransform: 'uppercase' }}>
                      {log.priority}
                    </span>
                    <span style={{ fontSize: 10, padding: '1px 8px', borderRadius: 20, background: `${getStatusColor(log.status)}18`, color: getStatusColor(log.status) }}>
                      {log.status}
                    </span>
                  </div>
                  <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{log.message}</div>
                </div>
                <div style={{ fontSize: 10, color: 'var(--text-dim)', flexShrink: 0 }}>
                  {new Date(log.timestamp).toLocaleTimeString()}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
