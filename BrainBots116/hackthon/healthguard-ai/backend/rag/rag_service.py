"""
RAG (Retrieval-Augmented Generation) Service
Provides knowledge retrieval from health documents using TF-IDF similarity.
"""
import math
import re
import os
from pathlib import Path
from typing import List, Dict, Any, Tuple


KNOWLEDGE_BASE_PATH = Path(__file__).parent.parent.parent / "knowledge_base"


def load_knowledge_base() -> List[Dict[str, Any]]:
    """Load all documents from the knowledge base directory."""
    documents = []
    
    if not KNOWLEDGE_BASE_PATH.exists():
        return _get_fallback_knowledge()

    for category_dir in KNOWLEDGE_BASE_PATH.iterdir():
        if category_dir.is_dir():
            category = category_dir.name
            for doc_file in category_dir.glob("*.txt"):
                try:
                    content = doc_file.read_text(encoding="utf-8")
                    documents.append({
                        "id": f"{category}/{doc_file.stem}",
                        "source": doc_file.stem.replace("_", " ").title(),
                        "category": category.replace("_", " ").title(),
                        "content": content,
                        "file_path": str(doc_file),
                    })
                except Exception:
                    pass

    if not documents:
        return _get_fallback_knowledge()

    return documents


def _get_fallback_knowledge() -> List[Dict[str, Any]]:
    """In-memory fallback knowledge base."""
    return [
        {
            "id": "sleep/guidelines",
            "source": "Sleep Health Guidelines",
            "category": "Sleep",
            "content": """Adults require 7-9 hours of sleep per night for optimal health.
Sleep quality is just as important as quantity. Deep sleep (slow-wave sleep) 
is critical for physical recovery and immune function. REM sleep supports 
cognitive function and emotional processing. Consistent sleep schedules 
regulate circadian rhythms. Poor sleep (< 6 hours) increases risk of 
cardiovascular disease, obesity, diabetes, and mental health issues.
Sleep hygiene tips: dark, cool room; avoid screens 1 hour before bed;
consistent wake time; limit caffeine after 2pm.""",
        },
        {
            "id": "sleep/stages",
            "source": "Sleep Stages & Recovery",
            "category": "Sleep",
            "content": """Sleep cycles last approximately 90 minutes and include:
Stage 1 (NREM): Light sleep, transition period, 5% of night.
Stage 2 (NREM): Body temperature drops, heart rate slows, 45% of night.
Stage 3 (NREM): Deep sleep, tissue repair, immune strengthening, 25% of night.
Stage 4 (REM): Dreaming, memory consolidation, 25% of night.
Waking frequently disrupts cycles. Sleep debt accumulates and cannot 
be fully recovered on weekends. Chronic sleep deprivation impairs 
cognitive function equivalent to being legally drunk.""",
        },
        {
            "id": "heart_rate/resting",
            "source": "Heart Rate Health Guidelines",
            "category": "Heart Rate",
            "content": """Normal resting heart rate (RHR) for adults: 60-100 bpm.
Athletes may have RHR of 40-60 bpm. Lower RHR generally indicates 
better cardiovascular fitness. RHR above 80 bpm associated with 
increased risk of cardiovascular disease. Factors affecting RHR:
fitness level, stress, hydration, caffeine, illness, medications.
Heart rate variability (HRV) is a key indicator of recovery and 
autonomic nervous system health. Higher HRV = better recovery capacity.
Target heart rate zones: 50-60% max for warm-up, 60-70% for fat burning,
70-80% for aerobic fitness, 80-90% for performance.""",
        },
        {
            "id": "physical_activity/steps",
            "source": "Physical Activity & Steps Guidelines",
            "category": "Physical Activity",
            "content": """WHO recommends 150-300 minutes of moderate aerobic activity per week.
10,000 steps/day is a commonly cited goal, equivalent to ~5 miles/8km.
Research shows benefits begin at 7,000-8,000 steps/day for mortality reduction.
Sedentary behavior (< 5,000 steps) increases cardiovascular risk.
Steps distribution matters: 30-minute walks are more beneficial than 
equivalent steps spread as brief movements. Regular physical activity 
reduces risk of: heart disease (35%), type 2 diabetes (50%), 
depression (30%), certain cancers (20%). Strength training 2x/week 
recommended alongside aerobic activity.""",
        },
        {
            "id": "hydration/water_intake",
            "source": "Hydration & Water Intake Guidelines",
            "category": "Hydration",
            "content": """Adequate daily water intake: 2-3 liters for adults (varies by weight, activity).
General guideline: 35ml per kg of body weight. Dehydration signs:
dark urine, fatigue, headache, reduced cognitive performance.
Even mild dehydration (1-2% body weight) impairs physical and cognitive 
performance. Water supports: nutrient transport, temperature regulation,
joint lubrication, waste removal. Increase intake during: exercise 
(add 500ml/hour of activity), hot weather, illness, pregnancy.
Caffeine and alcohol are diuretics - compensate with extra water.
Morning hydration (500ml on waking) supports metabolism activation.""",
        },
        {
            "id": "medication/adherence",
            "source": "Medication Adherence Guidelines",
            "category": "Medication",
            "content": """Medication adherence is critical for chronic disease management.
Non-adherence causes 125,000 preventable deaths annually in the US.
Common reasons for missed doses: forgetfulness (55%), side effects (27%),
cost (16%), complex schedules (12%). Strategies to improve adherence:
pill organizers, smartphone reminders, routine integration.
Never double-dose after a missed dose without consulting healthcare provider.
Abrupt discontinuation of some medications (especially cardiovascular,
psychiatric) can cause rebound effects. Always consult prescriber 
before stopping or modifying medication regimens.""",
        },
        {
            "id": "heart_rate/variability",
            "source": "Heart Rate Variability & Recovery",
            "category": "Heart Rate",
            "content": """Heart Rate Variability (HRV) measures variation in time between heartbeats.
High HRV indicates good cardiovascular fitness and recovery.
Low HRV suggests stress, illness, or overtraining. HRV is influenced by:
sleep quality, stress, alcohol, exercise load, illness.
HRV monitoring can predict illness 1-2 days before symptoms appear.
Morning HRV measurement is most reliable (consistent conditions).
Improving HRV: regular aerobic exercise, stress management, 
quality sleep, reduced alcohol consumption, mindfulness practices.""",
        },
        {
            "id": "physical_activity/calories",
            "source": "Caloric Balance & Energy Expenditure",
            "category": "Physical Activity",
            "content": """Energy balance: calories consumed vs calories burned determines weight change.
500 calorie daily deficit = ~0.5kg weight loss per week.
Total Daily Energy Expenditure (TDEE) = BMR + activity + thermic effect.
BMR accounts for 60-75% of total calorie expenditure.
Exercise calories vary: walking burns ~100 cal/mile, running ~150 cal/mile.
NEAT (Non-Exercise Activity Thermogenesis) accounts for 15-50% of TDEE.
Crash dieting slows metabolism. Sustainable deficit of 300-500 calories 
recommended. Protein intake 1.6-2.2g/kg body weight supports muscle retention during weight loss.""",
        },
    ]


def tokenize(text: str) -> List[str]:
    """Simple tokenizer for TF-IDF."""
    text = text.lower()
    tokens = re.findall(r'\b[a-z]{2,}\b', text)
    stopwords = {"the", "a", "an", "in", "on", "at", "to", "for", "of", "and", 
                 "or", "is", "are", "was", "were", "be", "been", "being",
                 "have", "has", "had", "do", "does", "did", "will", "would",
                 "could", "should", "may", "might", "can", "this", "that",
                 "these", "those", "with", "from", "by", "as", "it", "its"}
    return [t for t in tokens if t not in stopwords]


def compute_tf(tokens: List[str]) -> Dict[str, float]:
    tf = {}
    total = len(tokens)
    if total == 0:
        return tf
    for token in tokens:
        tf[token] = tf.get(token, 0) + 1
    for token in tf:
        tf[token] /= total
    return tf


def compute_idf(documents: List[List[str]]) -> Dict[str, float]:
    n = len(documents)
    idf = {}
    all_tokens = set(t for doc in documents for t in doc)
    for token in all_tokens:
        df = sum(1 for doc in documents if token in doc)
        idf[token] = math.log((n + 1) / (df + 1)) + 1
    return idf


def cosine_similarity(vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
    intersection = set(vec1.keys()) & set(vec2.keys())
    dot = sum(vec1[t] * vec2[t] for t in intersection)
    mag1 = math.sqrt(sum(v**2 for v in vec1.values()))
    mag2 = math.sqrt(sum(v**2 for v in vec2.values()))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot / (mag1 * mag2)


class RAGService:
    def __init__(self):
        self.documents = load_knowledge_base()
        self._build_index()

    def _build_index(self):
        """Build TF-IDF index for all documents."""
        self.tokenized_docs = [tokenize(doc["content"]) for doc in self.documents]
        self.idf = compute_idf(self.tokenized_docs)
        self.doc_vectors = []
        for tokens in self.tokenized_docs:
            tf = compute_tf(tokens)
            tfidf = {t: tf[t] * self.idf.get(t, 1.0) for t in tf}
            self.doc_vectors.append(tfidf)

    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Search knowledge base using TF-IDF similarity."""
        query_tokens = tokenize(query)
        query_tf = compute_tf(query_tokens)
        query_vector = {t: query_tf[t] * self.idf.get(t, 1.0) for t in query_tf}

        scores = []
        for i, doc_vector in enumerate(self.doc_vectors):
            score = cosine_similarity(query_vector, doc_vector)
            scores.append((i, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for idx, score in scores[:top_k]:
            if score > 0:
                doc = self.documents[idx]
                # Extract most relevant sentences
                relevant_content = self._extract_relevant_sentences(
                    doc["content"], query_tokens, max_sentences=3
                )
                results.append({
                    "source": doc["source"],
                    "content": relevant_content,
                    "relevance_score": round(score * 100, 1),
                    "category": doc["category"],
                    "full_content": doc["content"][:500],
                })
        
        if not results:
            results = [{
                "source": "General Health Guidelines",
                "content": "Maintain consistent healthy habits: 7-9 hours sleep, 8000+ daily steps, 2L+ water, medication adherence.",
                "relevance_score": 30.0,
                "category": "General",
            }]
        
        return results

    def _extract_relevant_sentences(self, text: str, query_tokens: List[str], max_sentences: int = 3) -> str:
        """Extract most relevant sentences from document."""
        sentences = [s.strip() for s in re.split(r'[.!?]\s+', text) if len(s.strip()) > 20]
        if not sentences:
            return text[:300]
        
        query_set = set(query_tokens)
        scored_sentences = []
        for sentence in sentences:
            sent_tokens = set(tokenize(sentence))
            overlap = len(query_set & sent_tokens)
            scored_sentences.append((overlap, sentence))
        
        scored_sentences.sort(key=lambda x: x[0], reverse=True)
        top_sentences = [s for _, s in scored_sentences[:max_sentences]]
        return ". ".join(top_sentences) + "."

    def generate_interpretation(self, query: str, results: List[Dict[str, Any]], 
                                 health_context: Dict[str, Any] = None) -> str:
        """Generate AI interpretation of retrieved evidence."""
        if not results:
            return "No specific evidence found. Please consult a healthcare provider."
        
        query_lower = query.lower()
        context_parts = []
        
        for r in results[:2]:
            context_parts.append(f"[{r['category']}] {r['content'][:200]}")
        
        evidence_summary = " | ".join(context_parts)
        
        # Generate contextual interpretation
        if "sleep" in query_lower:
            if health_context and health_context.get("sleep_hours", 7) < 6:
                return (f"Based on retrieved evidence: Your current sleep of {health_context.get('sleep_hours', 'N/A')} hours "
                        f"is below the recommended 7-9 hours. {results[0]['content'][:200]} "
                        f"Improving sleep quality should be a priority for your overall health score.")
            return f"Sleep evidence: {results[0]['content'][:250]} Maintaining consistent sleep schedules is key."
        
        elif "heart" in query_lower or "heart rate" in query_lower:
            if health_context and health_context.get("heart_rate_resting", 70) > 80:
                return (f"Your elevated resting heart rate of {health_context.get('heart_rate_resting')} bpm "
                        f"warrants attention. {results[0]['content'][:200]} "
                        f"Regular aerobic exercise and stress reduction can help lower resting heart rate.")
            return f"Heart rate evidence: {results[0]['content'][:250]}"
        
        elif "water" in query_lower or "hydrat" in query_lower:
            return f"Hydration evidence: {results[0]['content'][:250]} Consider tracking your daily intake consistently."
        
        elif "step" in query_lower or "activit" in query_lower or "walk" in query_lower:
            return f"Activity evidence: {results[0]['content'][:250]} Consistent movement throughout the day is beneficial."
        
        elif "medic" in query_lower:
            return f"Medication evidence: {results[0]['content'][:250]} Adherence is critical for treatment effectiveness."
        
        else:
            return (f"Based on health guidelines: {results[0]['content'][:200]} "
                    f"Your health data should be reviewed in the context of these evidence-based guidelines.")


# Singleton instance
_rag_service = None

def get_rag_service() -> RAGService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
