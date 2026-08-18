"""
API Routes for HealthGuard AI
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from datetime import datetime, timedelta
from typing import Optional, List
import statistics

from models.health_models import (
    HealthMetrics, ChatRequest, ChatResponse,
    RAGSearchRequest, RAGSearchResponse, RAGResult,
    AgentAnalysisRequest, AgentAnalysisResponse,
    N8nTriggerRequest, N8nTriggerResponse,
    DashboardData, TrendData, BaselineData, RiskAssessment
)
from database.db import (
    get_all_metrics, get_latest_metrics, get_metrics_by_date,
    insert_metrics, get_alerts, calculate_health_score_raw
)
from agents.health_agent import get_health_agent
from rag.rag_service import get_rag_service
from services.openai_service import get_ai_mode, get_openai_model, is_openai_enabled
from services.n8n_service import trigger_webhook, is_n8n_enabled, get_n8n_mode

router = APIRouter()


# ─── Dashboard ───────────────────────────────────────────────────────────────

@router.get("/dashboard")
async def get_dashboard():
    """Full dashboard data for the main view."""
    metrics = get_all_metrics(limit=8)
    
    if not metrics:
        raise HTTPException(status_code=404, detail="No health data found")
    
    latest = metrics[0]
    alerts = get_alerts(resolved=False, limit=5)
    
    # Weekly averages
    week_data = metrics[:7]
    weekly_avg = {}
    if week_data:
        for key in ["sleep_hours", "heart_rate_avg", "heart_rate_resting",
                    "steps", "water_ml", "calories_burned", "health_score"]:
            vals = [d.get(key, 0) for d in week_data if d.get(key) is not None]
            weekly_avg[key] = round(statistics.mean(vals), 1) if vals else 0
        
        weekly_avg["medication_adherence"] = round(
            sum(1 for d in week_data if d.get("medication_taken")) / len(week_data) * 100, 1
        )
    
    # Score trend
    if len(metrics) >= 2:
        score_diff = (latest.get("health_score", 0) or 0) - (metrics[1].get("health_score", 0) or 0)
        score_trend = "up" if score_diff > 0 else "down" if score_diff < 0 else "stable"
    else:
        score_trend = "stable"
    
    return {
        "latest_metrics": latest,
        "health_score": latest.get("health_score", 0),
        "score_trend": score_trend,
        "alerts": alerts,
        "weekly_averages": weekly_avg,
        "last_updated": latest.get("date", datetime.now().strftime("%Y-%m-%d")),
    }


# ─── Health Data ─────────────────────────────────────────────────────────────

@router.get("/health-data")
async def get_health_data(limit: int = Query(default=30, le=90)):
    """Get health data records."""
    data = get_all_metrics(limit=limit)
    return {"data": data, "count": len(data)}


@router.post("/health-data")
async def post_health_data(metrics: HealthMetrics):
    """Submit new health data."""
    data_dict = metrics.model_dump(exclude_none=True)
    if "id" in data_dict:
        del data_dict["id"]
    
    record_id = insert_metrics(data_dict)
    return {"id": record_id, "message": "Health data recorded successfully", "health_score": data_dict.get("health_score")}


# ─── Trends ──────────────────────────────────────────────────────────────────

@router.get("/trends")
async def get_trends(days: int = Query(default=7, le=30)):
    """Get trend data for charts."""
    data = get_all_metrics(limit=days)
    data_reversed = list(reversed(data))
    
    if not data_reversed:
        return {"trends": []}
    
    def build_trend(metric_key: str, label: str):
        dates = [d["date"] for d in data_reversed]
        values = [d.get(metric_key, 0) or 0 for d in data_reversed]
        
        if len(values) >= 2:
            first_half_avg = statistics.mean(values[:len(values)//2]) if values[:len(values)//2] else 0
            second_half_avg = statistics.mean(values[len(values)//2:]) if values[len(values)//2:] else 0
            diff_pct = (second_half_avg - first_half_avg) / (first_half_avg + 0.001) * 100
            trend_dir = "up" if diff_pct > 3 else "down" if diff_pct < -3 else "stable"
        else:
            trend_dir = "stable"
            diff_pct = 0
        
        return {
            "metric": label,
            "dates": dates,
            "values": values,
            "trend_direction": trend_dir,
            "trend_percentage": round(diff_pct, 1),
            "average": round(statistics.mean(values), 1) if values else 0,
            "min_val": min(values) if values else 0,
            "max_val": max(values) if values else 0,
        }
    
    return {
        "trends": [
            build_trend("sleep_hours", "Sleep (hrs)"),
            build_trend("heart_rate_resting", "Resting HR (bpm)"),
            build_trend("steps", "Steps"),
            build_trend("water_ml", "Water (ml)"),
            build_trend("health_score", "Health Score"),
            build_trend("calories_burned", "Calories Burned"),
        ]
    }


# ─── Baseline ────────────────────────────────────────────────────────────────

@router.get("/baseline")
async def get_baseline():
    """7-day baseline comparison."""
    data = get_all_metrics(limit=9)
    
    if len(data) < 2:
        return {"message": "Insufficient data for baseline comparison"}
    
    today = data[0]
    yesterday = data[1] if len(data) > 1 else None
    baseline_data = data[2:9] if len(data) > 2 else data[1:]
    
    def avg(key):
        vals = [d.get(key, 0) or 0 for d in baseline_data]
        return round(statistics.mean(vals), 1) if vals else 0
    
    def compare(current_val, baseline_val):
        if baseline_val == 0:
            return {"value": current_val, "baseline": baseline_val, "change": 0, "change_pct": 0}
        change = current_val - baseline_val
        change_pct = (change / baseline_val) * 100
        return {
            "value": current_val,
            "baseline": round(baseline_val, 1),
            "change": round(change, 1),
            "change_pct": round(change_pct, 1),
            "direction": "up" if change > 0 else "down" if change < 0 else "stable",
        }
    
    keys = ["sleep_hours", "heart_rate_resting", "steps", "water_ml", "health_score", "calories_burned"]
    
    today_comparison = {k: compare(today.get(k, 0) or 0, avg(k)) for k in keys}
    yesterday_comparison = {k: compare((yesterday.get(k, 0) or 0) if yesterday else 0, avg(k)) for k in keys}
    
    return {
        "period_days": len(baseline_data),
        "averages": {k: avg(k) for k in keys},
        "today": today,
        "yesterday": yesterday,
        "today_comparison": today_comparison,
        "yesterday_comparison": yesterday_comparison,
    }


# ─── Risk Assessment ─────────────────────────────────────────────────────────

@router.get("/risk")
async def get_risk():
    """Get risk assessment for latest health data."""
    latest = get_latest_metrics()
    if not latest:
        raise HTTPException(status_code=404, detail="No health data available")
    
    agent = get_health_agent()
    factors = agent._analyze_contributing_factors(latest, get_all_metrics(7))
    risk_level = agent._assess_risk(latest.get("health_score", 50), factors)
    
    risk_score = {"low": 15, "moderate": 45, "high": 70, "critical": 90}.get(risk_level, 50)
    
    risk_factors = [f for f in factors if f.get("impact") == "negative"]
    protective_factors = [f["factor"] for f in factors if f.get("impact") == "positive"]
    
    recommendations = agent._generate_recommendations(latest, factors)
    
    return {
        "overall_risk": risk_level,
        "risk_score": risk_score,
        "risk_factors": risk_factors,
        "protective_factors": protective_factors,
        "recommendations": recommendations,
    }


# ─── AI Agent ────────────────────────────────────────────────────────────────

@router.post("/agent/analyze")
async def agent_analyze(request: AgentAnalysisRequest):
    """Full AI health analysis."""
    agent = get_health_agent()
    
    metrics_data = None
    if request.metrics:
        metrics_data = request.metrics.model_dump(exclude_none=True)
    
    result = agent.analyze(metrics_data)
    return result


@router.post("/agent/chat")
async def agent_chat(request: ChatRequest):
    """AI health chat interface. Uses OpenAI when key is configured, Demo AI otherwise."""
    agent = get_health_agent()
    latest = get_latest_metrics()

    history = [msg.model_dump() for msg in (request.conversation_history or [])]

    result = await agent.chat(
        message=request.message,
        conversation_history=history,
        health_context=latest,
    )

    return {
        "response": result["response"],
        "sources": result.get("sources", []),
        "ai_mode": result.get("ai_mode", "demo"),   # "openai" or "demo" — never the key
        "timestamp": result["timestamp"],
    }


# ─── AI Status ────────────────────────────────────────────────────────────────

@router.get("/ai-status")
async def ai_status():
    """
    Reports which AI mode is active.
    Never exposes the API key — only reports 'openai' or 'demo'.
    """
    enabled = is_openai_enabled()
    return {
        "ai_mode": get_ai_mode(),          # "openai" or "demo"
        "model": get_openai_model() if enabled else None,
        "openai_enabled": enabled,
        "message": (
            f"OpenAI active — model: {get_openai_model()}"
            if enabled
            else "Demo AI mode — set OPENAI_API_KEY in backend/.env to enable OpenAI"
        ),
    }


# ─── RAG ─────────────────────────────────────────────────────────────────────

@router.post("/rag/search")
async def rag_search(request: RAGSearchRequest):
    """Search health knowledge base."""
    rag = get_rag_service()
    latest = get_latest_metrics()
    
    results = rag.search(request.query, top_k=request.top_k or 3)
    interpretation = rag.generate_interpretation(request.query, results, latest)
    
    return {
        "query": request.query,
        "results": results,
        "ai_interpretation": interpretation,
    }


# ─── n8n Integration ─────────────────────────────────────────────────────────

@router.post("/n8n/trigger")
async def n8n_trigger(request: N8nTriggerRequest):
    """
    Trigger an n8n workflow via webhook.
    POSTs: event_type, priority, reason, risk_score, recommended_action, timestamp.
    Uses n8n_service which handles timeout (10 s), one retry, and demo fallback.
    The webhook URL is never returned or logged in full.
    """
    result = await trigger_webhook(
        event_type        = request.event_type,
        priority          = request.priority,
        reason            = request.reason,
        risk_score        = request.risk_score,
        recommended_action= request.recommended_action,
        health_score      = request.health_score,
        extra             = {"metrics": request.metrics or {}},
    )
    return result


@router.get("/n8n/status")
async def n8n_status():
    """
    Reports the n8n integration mode.
    Never exposes the webhook URL — only 'live' or 'demo'.
    """
    enabled = is_n8n_enabled()
    return {
        "n8n_mode":   get_n8n_mode(),    # "live" or "demo"
        "enabled":    enabled,
        "message": (
            "n8n live webhook configured — triggers will POST to your n8n instance"
            if enabled
            else "Demo mode — set N8N_WEBHOOK_URL in backend/.env to enable live webhooks"
        ),
    }


# ─── Alerts ──────────────────────────────────────────────────────────────────

@router.get("/alerts")
async def get_alerts_route(resolved: bool = Query(default=False), limit: int = Query(default=20)):
    """Get health alerts."""
    alerts = get_alerts(resolved=resolved, limit=limit)
    return {"alerts": alerts, "count": len(alerts)}
