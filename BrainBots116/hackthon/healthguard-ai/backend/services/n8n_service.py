"""
n8n Webhook Service for HealthGuard AI
────────────────────────────────────────────────────────────────
Reads N8N_WEBHOOK_URL from backend/.env (never from frontend code,
never hardcoded).

Security:
  - URL is loaded once at import time from environment only.
  - URL is never logged in full, never returned in any API response.
  - Only the mode ("live" / "demo") and HTTP status are ever reported.

Payload sent to n8n (POST application/json):
  {
    "event_type":         str,   # e.g. "critical_alert"
    "priority":           str,   # "low" | "medium" | "high" | "critical"
    "reason":             str,   # human-readable trigger reason
    "risk_score":         float, # 0-100
    "recommended_action": str,   # top recommended action
    "timestamp":          str,   # ISO-8601 UTC
    "source":             "healthguard-ai",
    "health_score":       float  # current overall health score
  }

Behaviour:
  - Webhook URL configured  → POST with 10 s timeout, one automatic retry
  - HTTP 2xx               → status "triggered"
  - HTTP non-2xx           → status "error", detail logged (no URL in logs)
  - Network / timeout error → status "error", falls back automatically
  - No URL configured       → status "simulated" (demo mode, no network call)
"""

import os
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, Optional

# ── Load .env ─────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path, override=False)
except ImportError:
    pass

logger = logging.getLogger(__name__)

# ── Config — read once, never re-exposed ──────────────────────
_WEBHOOK_URL: Optional[str] = os.getenv("N8N_WEBHOOK_URL", "").strip() or None
_TIMEOUT: float = float(os.getenv("N8N_TIMEOUT_SECONDS", "10"))

if _WEBHOOK_URL:
    # Log only the host part so we confirm config without leaking the full path/token
    try:
        from urllib.parse import urlparse
        _host = urlparse(_WEBHOOK_URL).netloc
    except Exception:
        _host = "configured"
    logger.info("n8n mode: LIVE (host: %s, timeout: %.0fs)", _host, _TIMEOUT)
else:
    logger.info("n8n mode: DEMO — set N8N_WEBHOOK_URL in backend/.env to enable live webhooks")


# ── Demo descriptions ─────────────────────────────────────────
_DEMO_MESSAGES: Dict[str, str] = {
    "critical_alert":      "📧 Email + SMS dispatched to user and emergency contact",
    "health_report":       "📊 Weekly health report generated and emailed",
    "medication_reminder": "💊 Medication reminder pushed to phone notifications",
    "doctor_alert":        "🏥 Health summary forwarded to connected healthcare provider",
    "goal_achievement":    "🏆 Achievement badge unlocked and logged",
}


def is_n8n_enabled() -> bool:
    return _WEBHOOK_URL is not None


def get_n8n_mode() -> str:
    return "live" if is_n8n_enabled() else "demo"


def _build_payload(
    event_type: str,
    priority: str,
    reason: str,
    risk_score: float,
    recommended_action: str,
    health_score: float,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build the canonical n8n webhook payload."""
    payload: Dict[str, Any] = {
        "event_type":         event_type,
        "priority":           priority,
        "reason":             reason,
        "risk_score":         round(risk_score, 1),
        "recommended_action": recommended_action,
        "timestamp":          datetime.now(timezone.utc).isoformat(),
        "source":             "healthguard-ai",
        "health_score":       round(health_score, 1),
    }
    if extra:
        payload.update(extra)
    return payload


async def trigger_webhook(
    event_type: str,
    priority: str,
    reason: str,
    risk_score: float,
    recommended_action: str,
    health_score: float,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    POST to the n8n webhook with the canonical payload.
    Returns a result dict — the URL itself is never included.
    Falls back to demo mode if no URL is configured or on any error.
    """
    payload = _build_payload(
        event_type, priority, reason, risk_score,
        recommended_action, health_score, extra,
    )

    # ── Demo mode ─────────────────────────────────────────────
    if not is_n8n_enabled():
        sim_msg = _DEMO_MESSAGES.get(
            event_type,
            f"Automation workflow '{event_type}' queued for execution",
        )
        return {
            "status":      "simulated",
            "n8n_mode":    "demo",
            "workflow_id": f"demo_{datetime.now().strftime('%H%M%S%f')[:10]}",
            "message":     f"[DEMO] {sim_msg}",
            "payload_sent": payload,
            "timestamp":   payload["timestamp"],
        }

    # ── Live mode — POST with timeout + one retry ──────────────
    import httpx

    last_error: Optional[str] = None

    for attempt in range(1, 3):           # attempt 1, then attempt 2 (one retry)
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(_TIMEOUT)) as client:
                response = await client.post(
                    _WEBHOOK_URL,         # type: ignore[arg-type]
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                        "X-Source": "healthguard-ai",
                    },
                )

            if response.status_code < 300:
                logger.info(
                    "n8n webhook triggered: event=%s priority=%s status=%d",
                    event_type, priority, response.status_code,
                )
                return {
                    "status":      "triggered",
                    "n8n_mode":    "live",
                    "workflow_id": f"wf_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    "http_status": response.status_code,
                    "message":     f"n8n workflow triggered (HTTP {response.status_code})",
                    "payload_sent": payload,
                    "timestamp":   payload["timestamp"],
                }
            else:
                # Non-2xx — log status only, not the URL
                last_error = f"HTTP {response.status_code}"
                logger.warning(
                    "n8n webhook returned non-2xx on attempt %d: %s",
                    attempt, last_error,
                )

        except httpx.TimeoutException:
            last_error = f"Timeout after {_TIMEOUT}s"
            logger.warning("n8n webhook timeout on attempt %d", attempt)

        except httpx.RequestError as exc:
            last_error = f"{type(exc).__name__}: {str(exc)[:80]}"
            logger.warning("n8n webhook request error on attempt %d: %s", attempt, last_error)

    # Both attempts failed — return error, fall through to demo message
    sim_msg = _DEMO_MESSAGES.get(event_type, f"Workflow '{event_type}' could not be triggered")
    return {
        "status":      "error",
        "n8n_mode":    "live",
        "workflow_id": None,
        "message":     (
            f"n8n webhook failed after {attempt} attempt(s): {last_error}. "
            f"Fallback: {sim_msg}"
        ),
        "payload_sent": payload,
        "timestamp":   payload["timestamp"],
    }
