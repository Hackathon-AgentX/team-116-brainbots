"""
OpenAI Service for HealthGuard AI
──────────────────────────────────────────────────────────────
Loads OPENAI_API_KEY from backend/.env (never from frontend or hardcoded).
Falls back to Demo AI mode silently when the key is absent or invalid.

Security rules enforced here:
  - Key is loaded once at import time from environment only.
  - Key is NEVER logged, printed, returned in API responses, or exposed.
  - AI mode (openai / demo) is the only status ever reported externally.
"""
import os
import logging
from pathlib import Path
from typing import Optional

# ── Load .env from the backend directory ─────────────────────
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path, override=False)
except ImportError:
    pass  # python-dotenv not installed — rely on OS env vars

logger = logging.getLogger(__name__)

# ── Read key once — never exposed after this point ───────────
_OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY", "").strip() or None
_OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
_OPENAI_MAX_TOKENS: int = int(os.getenv("OPENAI_MAX_TOKENS", "500"))

# Report mode only — key is never logged
if _OPENAI_API_KEY:
    logger.info("OpenAI mode: ENABLED (model: %s)", _OPENAI_MODEL)
else:
    logger.info("OpenAI mode: DISABLED — using Demo AI (set OPENAI_API_KEY in backend/.env to enable)")


def is_openai_enabled() -> bool:
    """Returns True if a key is configured. Safe to call from anywhere."""
    return _OPENAI_API_KEY is not None


def get_ai_mode() -> str:
    """Returns 'openai' or 'demo'. Never returns the key."""
    return "openai" if is_openai_enabled() else "demo"


def get_openai_model() -> str:
    return _OPENAI_MODEL


# ── System prompt ─────────────────────────────────────────────
_SYSTEM_PROMPT = """You are HealthGuard AI, a knowledgeable and empathetic personal health assistant.
You analyze real health data and provide evidence-based, personalized guidance.

Your role:
- Analyze the user's actual health metrics (provided in context)
- Give clear, actionable, and compassionate responses
- Ground advice in evidence-based health guidelines
- Flag concerning patterns without causing unnecessary alarm
- Keep responses concise and practical (3-5 paragraphs max)

Important rules:
- Never diagnose medical conditions
- Always recommend consulting a healthcare provider for medical decisions
- Base every response on the health data provided in the context
- Do not make up data — if a metric is missing, say so
- Respond in plain text (no markdown headers, minimal bullets)"""


async def openai_chat(
    user_message: str,
    health_context: dict,
    rag_evidence: list,
    conversation_history: list,
) -> Optional[str]:
    """
    Call OpenAI with full health context injected as system context.
    Returns the response string, or None if the call fails (triggers fallback).
    The API key is never included in the return value or logs.
    """
    if not is_openai_enabled():
        return None

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=_OPENAI_API_KEY)

        # Build health context block — injected into system, never sent to frontend
        ctx_lines = ["=== USER HEALTH DATA (today) ==="]
        metric_map = {
            "date": "Date",
            "sleep_hours": "Sleep",
            "sleep_quality": "Sleep Quality (1-10)",
            "heart_rate_avg": "Avg Heart Rate (bpm)",
            "heart_rate_resting": "Resting Heart Rate (bpm)",
            "steps": "Steps",
            "water_ml": "Water Intake (ml)",
            "calories_burned": "Calories Burned",
            "calories_consumed": "Calories Consumed",
            "medication_taken": "Medication Taken",
            "stress_level": "Stress Level (1-10)",
            "mood": "Mood (1-10)",
            "health_score": "Health Score (/100)",
        }
        for key, label in metric_map.items():
            val = health_context.get(key)
            if val is not None:
                ctx_lines.append(f"  {label}: {val}")

        if rag_evidence:
            ctx_lines.append("\n=== RELEVANT HEALTH GUIDELINES ===")
            for ev in rag_evidence[:2]:
                ctx_lines.append(f"[{ev.get('category', 'Health')}] {ev.get('content', '')[:300]}")

        system_with_context = _SYSTEM_PROMPT + "\n\n" + "\n".join(ctx_lines)

        # Build message list (cap history at last 6 turns)
        messages = [{"role": "system", "content": system_with_context}]
        for h in (conversation_history or [])[-6:]:
            role = h.get("role", "user")
            content = h.get("content", "")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": user_message})

        response = await client.chat.completions.create(
            model=_OPENAI_MODEL,
            messages=messages,
            max_tokens=_OPENAI_MAX_TOKENS,
            temperature=0.4,
        )

        return response.choices[0].message.content.strip()

    except Exception as exc:
        # Log the error type only — never log the key or full request
        logger.warning("OpenAI call failed (%s: %s) — falling back to Demo AI",
                       type(exc).__name__, str(exc)[:120])
        return None
