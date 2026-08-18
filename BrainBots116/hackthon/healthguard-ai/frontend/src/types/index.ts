export interface HealthMetrics {
  id?: number
  date: string
  sleep_hours: number
  sleep_quality: number
  heart_rate_avg: number
  heart_rate_resting: number
  steps: number
  water_ml: number
  calories_burned: number
  calories_consumed: number
  medication_taken: boolean
  weight_kg?: number
  stress_level?: number
  mood?: number
  notes?: string
  health_score?: number
}

export interface Alert {
  id: number
  type: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  message: string
  metric: string
  value: string
  threshold: string
  timestamp: string
  resolved: boolean
}

export interface DashboardData {
  latest_metrics: HealthMetrics
  health_score: number
  score_trend: string
  alerts: Alert[]
  weekly_averages: Record<string, number>
  last_updated: string
}

export interface TrendData {
  metric: string
  dates: string[]
  values: number[]
  trend_direction: string
  trend_percentage: number
  average: number
  min_val: number
  max_val: number
}

export interface RAGResult {
  source: string
  content: string
  relevance_score: number
  category: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp?: string
  sources?: RAGResult[]
}

export interface AgentAnalysis {
  health_score: number
  previous_score: number
  score_change: number
  risk_level: string
  summary: string
  insights: string[]
  recommendations: string[]
  contributing_factors: Array<{
    factor: string
    impact: string
    weight: string
    detail: string
    score_impact: number
  }>
  detected_trends: string[]
  evidence: RAGResult[]
  timestamp: string
}

export interface BaselineData {
  period_days: number
  averages: Record<string, number>
  today: HealthMetrics
  yesterday: HealthMetrics
  today_comparison: Record<string, {
    value: number
    baseline: number
    change: number
    change_pct: number
    direction: string
  }>
  yesterday_comparison: Record<string, {
    value: number
    baseline: number
    change: number
    change_pct: number
    direction: string
  }>
}
