from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date


class HealthMetrics(BaseModel):
    id: Optional[int] = None
    date: str
    sleep_hours: float = Field(..., ge=0, le=24)
    sleep_quality: int = Field(..., ge=1, le=10)
    heart_rate_avg: int = Field(..., ge=30, le=220)
    heart_rate_resting: int = Field(..., ge=30, le=150)
    steps: int = Field(..., ge=0)
    water_ml: int = Field(..., ge=0)
    calories_burned: int = Field(..., ge=0)
    calories_consumed: int = Field(..., ge=0)
    medication_taken: bool = True
    weight_kg: Optional[float] = None
    stress_level: Optional[int] = Field(None, ge=1, le=10)
    mood: Optional[int] = Field(None, ge=1, le=10)
    notes: Optional[str] = None
    health_score: Optional[float] = None


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[ChatMessage]] = []


class ChatResponse(BaseModel):
    response: str
    sources: Optional[List[Dict[str, Any]]] = []
    timestamp: str


class RAGSearchRequest(BaseModel):
    query: str
    top_k: Optional[int] = 3


class RAGResult(BaseModel):
    source: str
    content: str
    relevance_score: float
    category: str


class RAGSearchResponse(BaseModel):
    query: str
    results: List[RAGResult]
    ai_interpretation: str


class AgentAnalysisRequest(BaseModel):
    metrics: Optional[HealthMetrics] = None
    analysis_type: str = "full"  # "full", "score_change", "trends", "risk"


class AgentAnalysisResponse(BaseModel):
    health_score: float
    previous_score: float
    score_change: float
    risk_level: str
    summary: str
    insights: List[str]
    recommendations: List[str]
    contributing_factors: List[Dict[str, Any]]
    detected_trends: List[str]
    evidence: List[Dict[str, Any]]
    timestamp: str


class N8nTriggerRequest(BaseModel):
    event_type: str
    priority: str
    reason: str                               # human-readable trigger reason
    risk_score: float                         # 0–100
    recommended_action: str                   # top action from AI analysis
    health_score: float
    # legacy / extra fields — kept for backward-compat
    message: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None


class N8nTriggerResponse(BaseModel):
    status: str                               # "triggered" | "simulated" | "error"
    n8n_mode: Optional[str] = None           # "live" | "demo"
    workflow_id: Optional[str] = None
    http_status: Optional[int] = None
    message: str
    payload_sent: Optional[Dict[str, Any]] = None   # echo of what was posted
    timestamp: str


class Alert(BaseModel):
    id: int
    type: str
    severity: str  # "low", "medium", "high", "critical"
    message: str
    metric: str
    value: Any
    threshold: Any
    timestamp: str
    resolved: bool = False


class DashboardData(BaseModel):
    latest_metrics: HealthMetrics
    health_score: float
    score_trend: str
    alerts: List[Alert]
    weekly_averages: Dict[str, Any]
    last_updated: str


class TrendData(BaseModel):
    metric: str
    dates: List[str]
    values: List[float]
    trend_direction: str  # "up", "down", "stable"
    trend_percentage: float
    average: float
    min_val: float
    max_val: float


class BaselineData(BaseModel):
    period_days: int
    averages: Dict[str, float]
    today_comparison: Dict[str, Any]
    yesterday_comparison: Dict[str, Any]


class RiskAssessment(BaseModel):
    overall_risk: str
    risk_score: float
    risk_factors: List[Dict[str, Any]]
    protective_factors: List[str]
    recommendations: List[str]
