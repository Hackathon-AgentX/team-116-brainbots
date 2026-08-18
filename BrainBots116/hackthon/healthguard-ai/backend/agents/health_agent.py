"""
HealthGuard AI Agent
Analyzes health data, generates insights, and makes recommendations.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import statistics
from database.db import (
    get_all_metrics, get_latest_metrics, get_metrics_by_date,
    calculate_health_score_raw, insert_alert, get_alerts
)
from rag.rag_service import get_rag_service
from services.openai_service import openai_chat, get_ai_mode, is_openai_enabled


class HealthAgent:
    """AI Agent that analyzes health data and generates intelligent insights."""

    THRESHOLDS = {
        "sleep_hours": {"low": 6.0, "optimal": 7.5, "high": 9.0},
        "heart_rate_resting": {"low": 50, "optimal": 65, "high": 80},
        "steps": {"low": 5000, "optimal": 10000},
        "water_ml": {"low": 1500, "optimal": 2000, "high": 3000},
        "medication_taken": {"required": True},
    }

    def analyze(self, metrics_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Full health analysis with scoring and insights."""
        rag = get_rag_service()
        
        if not metrics_data:
            metrics_data = get_latest_metrics()
        
        if not metrics_data:
            return self._empty_analysis()
        
        all_metrics = get_all_metrics(limit=30)
        
        # Calculate scores
        current_score = metrics_data.get("health_score") or calculate_health_score_raw(
            metrics_data.get("sleep_hours", 7),
            metrics_data.get("sleep_quality", 7),
            metrics_data.get("heart_rate_avg", 72),
            metrics_data.get("heart_rate_resting", 65),
            metrics_data.get("steps", 8000),
            metrics_data.get("water_ml", 2000),
            metrics_data.get("calories_burned", 500),
            metrics_data.get("medication_taken", True),
            metrics_data.get("stress_level", 5),
        )
        
        previous_score = 0.0
        if len(all_metrics) > 1:
            prev = all_metrics[1]
            previous_score = prev.get("health_score") or calculate_health_score_raw(
                prev.get("sleep_hours", 7), prev.get("sleep_quality", 7),
                prev.get("heart_rate_avg", 72), prev.get("heart_rate_resting", 65),
                prev.get("steps", 8000), prev.get("water_ml", 2000),
                prev.get("calories_burned", 500), prev.get("medication_taken", True),
                prev.get("stress_level", 5),
            )
        
        score_change = round(current_score - previous_score, 1)
        
        # Analyze contributing factors
        factors = self._analyze_contributing_factors(metrics_data, all_metrics)
        insights = self._generate_insights(metrics_data, all_metrics)
        recommendations = self._generate_recommendations(metrics_data, factors)
        trends = self._detect_trends(all_metrics)
        risk_level = self._assess_risk(current_score, factors)
        
        # Get RAG evidence
        primary_concern = self._get_primary_concern(factors)
        evidence_results = rag.search(primary_concern, top_k=2)
        
        # Generate alerts if needed
        self._check_and_generate_alerts(metrics_data)
        
        return {
            "health_score": round(current_score, 1),
            "previous_score": round(previous_score, 1),
            "score_change": score_change,
            "risk_level": risk_level,
            "summary": self._generate_summary(metrics_data, current_score, risk_level),
            "insights": insights,
            "recommendations": recommendations,
            "contributing_factors": factors,
            "detected_trends": trends,
            "evidence": evidence_results,
            "timestamp": datetime.now().isoformat(),
        }

    async def chat(self, message: str, conversation_history: List[Dict] = None,
                   health_context: Dict = None) -> Dict[str, Any]:
        """
        Respond to user health questions.
        Tries OpenAI first (if key is configured), falls back to Demo AI silently.
        The AI mode is reported in the response but the key is never exposed.
        """
        rag = get_rag_service()

        if not health_context:
            health_context = get_latest_metrics() or {}

        all_metrics = get_all_metrics(limit=7)
        sources = rag.search(message, top_k=3)
        ai_mode = get_ai_mode()

        # ── Try OpenAI first ─────────────────────────────────
        openai_response = await openai_chat(
            user_message=message,
            health_context=health_context,
            rag_evidence=sources,
            conversation_history=conversation_history or [],
        )

        if openai_response:
            # OpenAI succeeded — use its response directly
            interpretation = rag.generate_interpretation(message, sources, health_context)
            return {
                "response": openai_response,
                "sources": sources[:2],
                "interpretation": interpretation,
                "ai_mode": "openai",
                "timestamp": datetime.now().isoformat(),
            }

        # ── Demo AI fallback ─────────────────────────────────
        message_lower = message.lower()

        if any(w in message_lower for w in ["score", "change", "why", "different", "lower", "higher"]):
            response = self._explain_score_change(health_context, all_metrics, sources)
        elif any(w in message_lower for w in ["today", "what changed", "compared", "yesterday"]):
            response = self._explain_today_changes(health_context, all_metrics, sources)
        elif any(w in message_lower for w in ["trend", "pattern", "week", "7 day", "over time"]):
            response = self._explain_trends(all_metrics, sources)
        elif any(w in message_lower for w in ["attention", "concern", "worry", "focus", "improve"]):
            response = self._explain_priorities(health_context, sources)
        elif any(w in message_lower for w in ["sleep", "rest", "insomnia", "tired"]):
            response = self._answer_sleep_question(health_context, all_metrics, sources)
        elif any(w in message_lower for w in ["heart", "pulse", "bpm", "cardiac"]):
            response = self._answer_heart_question(health_context, all_metrics, sources)
        elif any(w in message_lower for w in ["step", "walk", "exercise", "active", "activity"]):
            response = self._answer_activity_question(health_context, all_metrics, sources)
        elif any(w in message_lower for w in ["water", "hydrat", "drink", "fluid"]):
            response = self._answer_hydration_question(health_context, all_metrics, sources)
        elif any(w in message_lower for w in ["medic", "pill", "dose", "prescription"]):
            response = self._answer_medication_question(health_context, sources)
        elif any(w in message_lower for w in ["recommend", "suggest", "should", "advice", "tip"]):
            response = self._generate_recommendations_response(health_context, sources)
        else:
            response = self._general_health_response(health_context, message, sources)

        interpretation = rag.generate_interpretation(message, sources, health_context)

        return {
            "response": response,
            "sources": sources[:2],
            "interpretation": interpretation,
            "ai_mode": "demo",
            "timestamp": datetime.now().isoformat(),
        }

    def _explain_score_change(self, current: Dict, history: List[Dict], sources: List) -> str:
        if not current:
            return "I don't have enough data to explain your score change yet. Please log your health metrics."
        
        curr_score = current.get("health_score", 0)
        
        if len(history) < 2:
            return f"Your current health score is **{curr_score:.1f}/100**. Keep logging data for trend analysis."
        
        prev = history[1] if len(history) > 1 else history[0]
        prev_score = prev.get("health_score", curr_score)
        change = curr_score - prev_score
        direction = "improved" if change > 0 else "declined" if change < 0 else "stayed stable"
        
        factors = []
        
        sleep_diff = current.get("sleep_hours", 7) - prev.get("sleep_hours", 7)
        if abs(sleep_diff) > 0.5:
            factors.append(f"Sleep {'increased' if sleep_diff > 0 else 'decreased'} by {abs(sleep_diff):.1f} hours")
        
        hr_diff = current.get("heart_rate_resting", 65) - prev.get("heart_rate_resting", 65)
        if abs(hr_diff) > 3:
            factors.append(f"Resting heart rate {'increased' if hr_diff > 0 else 'decreased'} by {abs(hr_diff)} bpm")
        
        steps_diff = current.get("steps", 8000) - prev.get("steps", 8000)
        if abs(steps_diff) > 500:
            factors.append(f"Steps {'increased' if steps_diff > 0 else 'decreased'} by {abs(steps_diff):,}")
        
        water_diff = current.get("water_ml", 2000) - prev.get("water_ml", 2000)
        if abs(water_diff) > 200:
            factors.append(f"Hydration {'improved' if water_diff > 0 else 'decreased'} by {abs(water_diff)}ml")
        
        if not current.get("medication_taken") and prev.get("medication_taken"):
            factors.append("Missed medication dose (significant negative impact)")
        
        factors_text = "\n• ".join(factors) if factors else "No major single factor — multiple small changes accumulated"
        
        return (f"Your health score **{direction}** from **{prev_score:.1f}** to **{curr_score:.1f}** "
                f"({'↑' if change > 0 else '↓'}{abs(change):.1f} points).\n\n"
                f"**Key contributing factors:**\n• {factors_text}\n\n"
                f"Based on health evidence: {sources[0]['content'][:150] if sources else 'Consistent healthy habits drive score improvements.'}")

    def _explain_today_changes(self, current: Dict, history: List[Dict], sources: List) -> str:
        if not current or len(history) < 2:
            return "I need at least 2 days of data to compare. Please log today's metrics."
        
        prev = history[1]
        lines = ["**Today vs Yesterday comparison:**\n"]
        
        metrics_to_compare = [
            ("Sleep", "sleep_hours", "hrs", 1),
            ("Resting HR", "heart_rate_resting", "bpm", 0),
            ("Steps", "steps", "", 0),
            ("Water", "water_ml", "ml", 0),
            ("Calories Burned", "calories_burned", "kcal", 0),
        ]
        
        for label, key, unit, decimals in metrics_to_compare:
            curr_val = current.get(key, 0)
            prev_val = prev.get(key, 0)
            diff = curr_val - prev_val
            if decimals:
                diff_str = f"{diff:+.1f}"
                curr_str = f"{curr_val:.1f}"
            else:
                diff_str = f"{diff:+,}"
                curr_str = f"{curr_val:,}"
            arrow = "↑" if diff > 0 else "↓" if diff < 0 else "→"
            lines.append(f"• **{label}:** {curr_str}{unit} ({arrow}{diff_str}{unit})")
        
        score_change = current.get("health_score", 0) - prev.get("health_score", 0)
        lines.append(f"\n**Health Score:** {current.get('health_score', 0):.1f} ({score_change:+.1f} from yesterday)")
        
        return "\n".join(lines)

    def _explain_trends(self, history: List[Dict], sources: List) -> str:
        if len(history) < 5:
            return "I need at least 5 days of data for meaningful trend analysis. Keep logging!"
        
        history_reversed = list(reversed(history))
        
        def trend_direction(values):
            if len(values) < 2:
                return "stable"
            first_half = statistics.mean(values[:len(values)//2])
            second_half = statistics.mean(values[len(values)//2:])
            diff_pct = (second_half - first_half) / (first_half + 0.001) * 100
            if diff_pct > 5:
                return "improving ↑"
            elif diff_pct < -5:
                return "declining ↓"
            return "stable →"
        
        sleep_vals = [d.get("sleep_hours", 7) for d in history_reversed]
        hr_vals = [d.get("heart_rate_resting", 65) for d in history_reversed]
        steps_vals = [d.get("steps", 8000) for d in history_reversed]
        water_vals = [d.get("water_ml", 2000) for d in history_reversed]
        score_vals = [d.get("health_score", 70) for d in history_reversed]
        
        med_adherence = sum(1 for d in history if d.get("medication_taken")) / len(history) * 100
        
        response = f"""**7-Day Health Trends:**

• **Sleep:** {statistics.mean(sleep_vals):.1f} hrs avg — {trend_direction(sleep_vals)}
• **Resting HR:** {statistics.mean(hr_vals):.0f} bpm avg — {trend_direction([-(v) for v in hr_vals]).replace('improving', 'decreasing (good)').replace('declining', 'increasing (concern)')}
• **Steps:** {statistics.mean(steps_vals):,.0f}/day avg — {trend_direction(steps_vals)}
• **Hydration:** {statistics.mean(water_vals):.0f}ml/day avg — {trend_direction(water_vals)}
• **Health Score:** {statistics.mean(score_vals):.1f} avg — {trend_direction(score_vals)}
• **Medication Adherence:** {med_adherence:.0f}%

**Evidence-backed insight:** {sources[0]['content'][:200] if sources else 'Consistent improvements take 2-3 weeks to show significant impact.'}"""
        
        return response

    def _explain_priorities(self, current: Dict, sources: List) -> str:
        if not current:
            return "Log your health data first so I can identify areas needing attention."
        
        priorities = []
        
        sleep = current.get("sleep_hours", 7)
        if sleep < 6:
            priorities.append(("🔴 Critical", "Sleep", f"Only {sleep:.1f} hrs — target 7-9 hrs"))
        elif sleep < 7:
            priorities.append(("🟡 Important", "Sleep", f"{sleep:.1f} hrs — slightly below optimal"))
        
        hr = current.get("heart_rate_resting", 65)
        if hr > 85:
            priorities.append(("🔴 Critical", "Heart Rate", f"Resting HR {hr} bpm — above normal range"))
        elif hr > 75:
            priorities.append(("🟡 Important", "Heart Rate", f"Resting HR {hr} bpm — slightly elevated"))
        
        steps = current.get("steps", 8000)
        if steps < 5000:
            priorities.append(("🔴 Critical", "Activity", f"Only {steps:,} steps — well below 8,000 target"))
        elif steps < 8000:
            priorities.append(("🟡 Important", "Activity", f"{steps:,} steps — below optimal"))
        
        water = current.get("water_ml", 2000)
        if water < 1500:
            priorities.append(("🔴 Critical", "Hydration", f"Only {water}ml — below minimum 1,500ml"))
        elif water < 2000:
            priorities.append(("🟡 Important", "Hydration", f"{water}ml — below optimal 2,000ml"))
        
        if not current.get("medication_taken"):
            priorities.append(("🔴 Critical", "Medication", "Missed today's dose"))
        
        if not priorities:
            return ("🟢 **Great job!** All your health metrics are within healthy ranges today.\n\n"
                    "**Maintain:** Your current sleep schedule, activity level, and hydration.\n"
                    "**Optimize:** Consider tracking stress and mood for deeper insights.")
        
        lines = ["**Areas requiring your attention:**\n"]
        for severity, area, detail in priorities:
            lines.append(f"{severity} **{area}:** {detail}")
        
        if sources:
            lines.append(f"\n**Health evidence:** {sources[0]['content'][:180]}")
        
        return "\n".join(lines)

    def _answer_sleep_question(self, current: Dict, history: List[Dict], sources: List) -> str:
        sleep = current.get("sleep_hours", 7)
        quality = current.get("sleep_quality", 7)
        
        avg_sleep = statistics.mean([d.get("sleep_hours", 7) for d in history]) if history else sleep
        
        status = "excellent" if sleep >= 8 else "good" if sleep >= 7 else "slightly low" if sleep >= 6 else "concerning"
        
        return (f"**Sleep Analysis:**\n"
                f"• Last night: **{sleep:.1f} hours** (Quality: {quality}/10) — {status}\n"
                f"• 7-day average: **{avg_sleep:.1f} hours**\n"
                f"• Target: 7-9 hours for adults\n\n"
                f"**Evidence:** {sources[0]['content'][:200] if sources else ''}\n\n"
                f"{'✅ Your sleep is on track!' if sleep >= 7 else '⚠️ Consider improving sleep hygiene — consistent bedtime, dark room, no screens before bed.'}")

    def _answer_heart_question(self, current: Dict, history: List[Dict], sources: List) -> str:
        hr_avg = current.get("heart_rate_avg", 72)
        hr_rest = current.get("heart_rate_resting", 65)
        avg_rest = statistics.mean([d.get("heart_rate_resting", 65) for d in history]) if history else hr_rest
        
        status = "excellent" if hr_rest < 60 else "normal" if hr_rest <= 70 else "slightly elevated" if hr_rest <= 80 else "elevated"
        
        return (f"**Heart Rate Analysis:**\n"
                f"• Average today: **{hr_avg} bpm**\n"
                f"• Resting heart rate: **{hr_rest} bpm** — {status}\n"
                f"• 7-day resting avg: **{avg_rest:.0f} bpm**\n"
                f"• Normal range: 60-100 bpm (athletes: 40-60 bpm)\n\n"
                f"**Evidence:** {sources[0]['content'][:200] if sources else ''}")

    def _answer_activity_question(self, current: Dict, history: List[Dict], sources: List) -> str:
        steps = current.get("steps", 8000)
        cal = current.get("calories_burned", 500)
        avg_steps = statistics.mean([d.get("steps", 8000) for d in history]) if history else steps
        
        remaining = max(0, 10000 - steps)
        
        return (f"**Activity Analysis:**\n"
                f"• Steps today: **{steps:,}** {'✅' if steps >= 8000 else '⚠️'}\n"
                f"• Calories burned: **{cal} kcal**\n"
                f"• 7-day average: **{avg_steps:,.0f} steps/day**\n"
                f"• {'🎯 Target reached!' if steps >= 10000 else f'Need {remaining:,} more steps to reach 10,000 daily goal'}\n\n"
                f"**Evidence:** {sources[0]['content'][:200] if sources else ''}")

    def _answer_hydration_question(self, current: Dict, history: List[Dict], sources: List) -> str:
        water = current.get("water_ml", 2000)
        avg_water = statistics.mean([d.get("water_ml", 2000) for d in history]) if history else water
        remaining = max(0, 2000 - water)
        
        return (f"**Hydration Analysis:**\n"
                f"• Today: **{water}ml** {'✅' if water >= 2000 else '⚠️'}\n"
                f"• 7-day average: **{avg_water:.0f}ml/day**\n"
                f"• Daily target: 2,000ml (2 liters)\n"
                f"• {'🎯 Target reached!' if water >= 2000 else f'Drink {remaining}ml more to meet your daily goal'}\n\n"
                f"**Evidence:** {sources[0]['content'][:200] if sources else ''}")

    def _answer_medication_question(self, current: Dict, sources: List) -> str:
        taken = current.get("medication_taken", True)
        return (f"**Medication Status:**\n"
                f"• Today's dose: {'✅ Taken' if taken else '❌ MISSED — take as soon as possible'}\n\n"
                f"**Evidence:** {sources[0]['content'][:200] if sources else ''}\n\n"
                f"{'Never skip medication without consulting your healthcare provider.' if not taken else 'Great adherence — consistency is key for effectiveness.'}")

    def _generate_recommendations_response(self, current: Dict, sources: List) -> str:
        recs = self._generate_recommendations(current, self._analyze_contributing_factors(current, []))
        lines = ["**Personalized Health Recommendations:**\n"]
        for i, rec in enumerate(recs[:5], 1):
            lines.append(f"{i}. {rec}")
        if sources:
            lines.append(f"\n**Supporting evidence:** {sources[0]['content'][:200]}")
        return "\n".join(lines)

    def _general_health_response(self, current: Dict, message: str, sources: List) -> str:
        score = current.get("health_score", 70) if current else 70
        return (f"**Health Overview:**\n"
                f"Your current health score is **{score:.1f}/100**.\n\n"
                f"I can help you understand:\n"
                f"• Why your score changed\n"
                f"• Today's metric changes vs yesterday\n"
                f"• Weekly health trends\n"
                f"• Sleep, heart rate, steps, hydration, or medication\n"
                f"• What to prioritize\n\n"
                f"**Retrieved evidence:** {sources[0]['content'][:200] if sources else 'Ask me anything about your health data!'}")

    def _analyze_contributing_factors(self, metrics: Dict, history: List[Dict]) -> List[Dict]:
        factors = []
        
        if not metrics:
            return factors
        
        sleep = metrics.get("sleep_hours", 7)
        if sleep < 6:
            factors.append({"factor": "Sleep Deprivation", "impact": "negative", "weight": "high",
                            "detail": f"{sleep:.1f} hrs (below 6hr minimum)", "score_impact": -15})
        elif sleep >= 8:
            factors.append({"factor": "Optimal Sleep", "impact": "positive", "weight": "high",
                            "detail": f"{sleep:.1f} hrs (optimal range)", "score_impact": 5})
        
        hr = metrics.get("heart_rate_resting", 65)
        if hr > 85:
            factors.append({"factor": "Elevated Heart Rate", "impact": "negative", "weight": "high",
                            "detail": f"{hr} bpm resting (above 80)", "score_impact": -10})
        elif hr < 65:
            factors.append({"factor": "Excellent Cardiovascular Fitness", "impact": "positive", "weight": "medium",
                            "detail": f"{hr} bpm resting (athletic range)", "score_impact": 5})
        
        steps = metrics.get("steps", 8000)
        if steps < 5000:
            factors.append({"factor": "Low Physical Activity", "impact": "negative", "weight": "medium",
                            "detail": f"{steps:,} steps (below 5,000)", "score_impact": -10})
        elif steps >= 10000:
            factors.append({"factor": "High Activity Level", "impact": "positive", "weight": "medium",
                            "detail": f"{steps:,} steps (target achieved)", "score_impact": 5})
        
        water = metrics.get("water_ml", 2000)
        if water < 1500:
            factors.append({"factor": "Dehydration Risk", "impact": "negative", "weight": "medium",
                            "detail": f"{water}ml (below 1,500ml minimum)", "score_impact": -7})
        
        if not metrics.get("medication_taken", True):
            factors.append({"factor": "Missed Medication", "impact": "negative", "weight": "critical",
                            "detail": "Dose not recorded", "score_impact": -10})
        
        stress = metrics.get("stress_level", 5)
        if stress and stress >= 8:
            factors.append({"factor": "High Stress Level", "impact": "negative", "weight": "medium",
                            "detail": f"Stress {stress}/10", "score_impact": -5})
        
        return factors

    def _generate_insights(self, metrics: Dict, history: List[Dict]) -> List[str]:
        insights = []
        if not metrics:
            return ["Log your health data to receive personalized insights."]
        
        sleep = metrics.get("sleep_hours", 7)
        if sleep < 6:
            insights.append(f"⚠️ Sleep deficit detected ({sleep:.1f} hrs). Sleep deprivation increases cardiovascular risk and impairs cognition.")
        elif sleep >= 8:
            insights.append(f"✅ Excellent sleep duration ({sleep:.1f} hrs). Your body recovery is optimized.")
        
        hr = metrics.get("heart_rate_resting", 65)
        if hr > 80:
            insights.append(f"⚠️ Elevated resting heart rate ({hr} bpm). May indicate stress, dehydration, or reduced fitness.")
        elif hr < 60:
            insights.append(f"✅ Athletic resting heart rate ({hr} bpm). Excellent cardiovascular fitness indicator.")
        
        steps = metrics.get("steps", 8000)
        if steps >= 10000:
            insights.append(f"✅ Daily step goal achieved ({steps:,} steps). Reducing all-cause mortality risk.")
        elif steps < 5000:
            insights.append(f"⚠️ Low activity day ({steps:,} steps). Sedentary behavior increases health risks.")
        
        water = metrics.get("water_ml", 2000)
        if water >= 2500:
            insights.append(f"✅ Excellent hydration ({water}ml). Supporting optimal cellular function.")
        elif water < 1500:
            insights.append(f"⚠️ Low hydration ({water}ml). May impact energy, cognition, and heart rate.")
        
        if len(history) >= 7:
            sleep_trend = [d.get("sleep_hours", 7) for d in history[:7]]
            if all(s < 7 for s in sleep_trend):
                insights.append("📊 Pattern: Sleep has been consistently below 7 hours for the past week. Consider a sleep improvement plan.")
        
        return insights if insights else ["Your health metrics are within normal ranges. Keep maintaining these habits!"]

    def _generate_recommendations(self, metrics: Dict, factors: List[Dict]) -> List[str]:
        recs = []
        if not metrics:
            return ["Start logging your daily health metrics to receive personalized recommendations."]
        
        sleep = metrics.get("sleep_hours", 7)
        if sleep < 7:
            recs.append(f"🛏️ Increase sleep by {7 - sleep:.1f} hours. Set a consistent bedtime 30 min earlier this week.")
        
        steps = metrics.get("steps", 8000)
        if steps < 8000:
            recs.append(f"👟 Add {8000 - steps:,} more steps. Try a 20-minute evening walk ({(8000-steps)*0.012:.0f} min at average pace).")
        
        water = metrics.get("water_ml", 2000)
        if water < 2000:
            recs.append(f"💧 Drink {2000 - water}ml more water today. Set hourly reminders for a glass of water.")
        
        hr = metrics.get("heart_rate_resting", 65)
        if hr > 75:
            recs.append("❤️ Incorporate 20 min of moderate cardio (brisk walk, cycling) to help lower resting heart rate over time.")
        
        if not metrics.get("medication_taken", True):
            recs.append("💊 URGENT: Take your medication as soon as possible. Set a daily alarm at a consistent time.")
        
        stress = metrics.get("stress_level")
        if stress and stress >= 7:
            recs.append("🧘 Practice 10 min of deep breathing or mindfulness today to manage elevated stress levels.")
        
        if not recs:
            recs.append("🌟 Maintain your current healthy routine — you're on track!")
            recs.append("💪 Consider adding one new healthy habit this week to further improve your score.")
        
        return recs[:5]

    def _detect_trends(self, history: List[Dict]) -> List[str]:
        trends = []
        if len(history) < 5:
            return ["Insufficient data for trend analysis. Continue logging for 5+ days."]
        
        recent = history[:5]
        
        sleep_values = [d.get("sleep_hours", 7) for d in recent]
        if all(s < 6.5 for s in sleep_values):
            trends.append("Persistent sleep deficit over 5 days — chronic sleep deprivation risk")
        elif sleep_values[0] > sleep_values[-1]:
            trends.append("Sleep duration improving over the past 5 days")
        
        hr_values = [d.get("heart_rate_resting", 65) for d in recent]
        if hr_values[0] < hr_values[-1]:
            trends.append("Resting heart rate decreasing — cardiovascular fitness improving")
        elif hr_values[0] > hr_values[-1] + 5:
            trends.append("Resting heart rate trending upward — monitor for stress or illness")
        
        steps_values = [d.get("steps", 8000) for d in recent]
        avg_steps = statistics.mean(steps_values)
        if avg_steps >= 9000:
            trends.append("Consistently high step count — excellent activity maintenance")
        elif avg_steps < 5000:
            trends.append("Consistently low activity level — consider increasing daily movement")
        
        med_adherence = sum(1 for d in recent if d.get("medication_taken")) / len(recent)
        if med_adherence < 0.8:
            trends.append(f"Low medication adherence ({med_adherence*100:.0f}%) — risk of treatment ineffectiveness")
        
        return trends if trends else ["No concerning trends detected in the past 5 days."]

    def _assess_risk(self, score: float, factors: List[Dict]) -> str:
        critical_factors = [f for f in factors if f.get("weight") == "critical"]
        high_factors = [f for f in factors if f.get("weight") == "high" and f.get("impact") == "negative"]
        
        if critical_factors or score < 40:
            return "critical"
        elif len(high_factors) >= 2 or score < 55:
            return "high"
        elif high_factors or score < 70:
            return "moderate"
        else:
            return "low"

    def _generate_summary(self, metrics: Dict, score: float, risk_level: str) -> str:
        if score >= 80:
            emoji = "🟢"
            status = "excellent"
        elif score >= 65:
            emoji = "🟡"
            status = "good"
        elif score >= 50:
            emoji = "🟠"
            status = "fair"
        else:
            emoji = "🔴"
            status = "needs attention"
        
        return (f"{emoji} Health score {score:.1f}/100 — {status}. "
                f"Risk level: {risk_level.upper()}. "
                f"Today: {metrics.get('sleep_hours', 0):.1f}h sleep, "
                f"{metrics.get('steps', 0):,} steps, "
                f"{metrics.get('water_ml', 0)}ml water, "
                f"HR {metrics.get('heart_rate_resting', 0)}bpm resting.")

    def _get_primary_concern(self, factors: List[Dict]) -> str:
        neg_factors = [f for f in factors if f.get("impact") == "negative"]
        if not neg_factors:
            return "maintaining optimal health habits"
        
        top = sorted(neg_factors, key=lambda x: abs(x.get("score_impact", 0)), reverse=True)[0]
        concern = top.get("factor", "").lower()
        
        if "sleep" in concern:
            return "sleep deprivation health effects"
        elif "heart" in concern:
            return "elevated heart rate management"
        elif "medication" in concern:
            return "medication adherence importance"
        elif "activity" in concern or "step" in concern:
            return "physical activity health benefits"
        elif "hydrat" in concern or "water" in concern:
            return "dehydration health effects"
        else:
            return "general health optimization"

    def _check_and_generate_alerts(self, metrics: Dict):
        if not metrics:
            return
        
        new_alerts = []
        
        if metrics.get("sleep_hours", 7) < 5.5:
            new_alerts.append({
                "type": "low_sleep", "severity": "high",
                "message": f"Critical sleep deficit: {metrics['sleep_hours']:.1f} hours",
                "metric": "sleep_hours", "value": metrics["sleep_hours"], "threshold": 5.5
            })
        
        if metrics.get("heart_rate_resting", 65) > 90:
            new_alerts.append({
                "type": "high_heart_rate", "severity": "critical",
                "message": f"Critical: Resting HR {metrics['heart_rate_resting']} bpm — consult doctor",
                "metric": "heart_rate_resting", "value": metrics["heart_rate_resting"], "threshold": 90
            })
        
        if metrics.get("water_ml", 2000) < 1000:
            new_alerts.append({
                "type": "severe_dehydration", "severity": "high",
                "message": f"Severe dehydration risk: only {metrics['water_ml']}ml consumed",
                "metric": "water_ml", "value": metrics["water_ml"], "threshold": 1000
            })
        
        if not metrics.get("medication_taken", True):
            new_alerts.append({
                "type": "missed_medication", "severity": "high",
                "message": "Medication dose missed — take immediately or consult provider",
                "metric": "medication_taken", "value": False, "threshold": True
            })
        
        for alert in new_alerts:
            try:
                insert_alert(alert)
            except Exception:
                pass

    def _empty_analysis(self) -> Dict:
        return {
            "health_score": 0.0,
            "previous_score": 0.0,
            "score_change": 0.0,
            "risk_level": "unknown",
            "summary": "No health data available. Please log your first entry.",
            "insights": ["Start logging your health data to receive AI-powered insights."],
            "recommendations": ["Log today's health metrics: sleep, steps, water, heart rate, and medication."],
            "contributing_factors": [],
            "detected_trends": [],
            "evidence": [],
            "timestamp": datetime.now().isoformat(),
        }


# Singleton
_agent = None

def get_health_agent() -> HealthAgent:
    global _agent
    if _agent is None:
        _agent = HealthAgent()
    return _agent
