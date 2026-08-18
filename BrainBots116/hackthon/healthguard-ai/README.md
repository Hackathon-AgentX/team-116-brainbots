# HealthGuard AI — Complete Project README

## 🏥 HealthGuard AI — From Health Data to Intelligent Action

A polished AI-agent hackathon project that turns wearable health data into intelligent, personalized health guidance using RAG, AI agents, and automated workflows.

---

## 🚀 Quick Start

### 1. Start the Backend
```bash
cd healthguard-ai/backend
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```
The backend starts with **30 days of demo health data** automatically loaded.

### 2. Start the Frontend
```bash
cd healthguard-ai/frontend
npm install
npm run dev
```
Visit: **http://localhost:5173**

---

## 🏗️ Architecture

```
healthguard-ai/
├── backend/              ← FastAPI Python backend
│   ├── main.py           ← App entry point
│   ├── api/routes.py     ← All REST API endpoints
│   ├── agents/           ← HealthGuard AI Agent
│   ├── rag/              ← Retrieval-Augmented Generation (TF-IDF)
│   ├── models/           ← Pydantic data models
│   ├── database/         ← SQLite database + seed data
│   └── data/             ← SQLite database file (auto-created)
│
├── frontend/             ← React + TypeScript + Vite frontend
│   └── src/
│       ├── pages/        ← 7 application pages
│       ├── components/   ← Reusable UI components
│       ├── services/     ← API service layer (Axios)
│       └── types/        ← TypeScript type definitions
│
├── knowledge_base/       ← Health knowledge documents for RAG
│   ├── sleep/
│   ├── hydration/
│   ├── physical_activity/
│   ├── heart_rate/
│   └── medication/
│
└── n8n/                  ← n8n workflow integration docs
```

---

## 📱 Application Pages

| Page | Description |
|------|-------------|
| **Dashboard** | Health Priority Score, all metrics, 7-day averages, recent alerts, mini charts |
| **AI Health Agent** | Conversational AI chat with RAG-backed responses |
| **Health Trends** | Line/area charts for all metrics over 7/14/30 days |
| **RAG Evidence** | Search health knowledge base, view retrieved evidence and AI interpretation |
| **Automation Center** | Trigger n8n workflows, view execution log |
| **What Changed Today** | Today vs Yesterday vs 7-day baseline comparison |
| **Why Did My Score Change** | AI analysis: score change, contributing factors, trends, recommendations |

---

## 🤖 AI Agent Capabilities

The HealthGuard AI Agent answers questions like:
- "Why did my health score change?"
- "What changed today compared to yesterday?"
- "What trends do you see in my data?"
- "What should I pay attention to?"
- "How is my sleep pattern looking?"
- "Am I drinking enough water?"
- "What are my top recommendations?"

### How it works:
1. **Health Data Analysis** — reads latest SQLite records
2. **RAG Search** — TF-IDF semantic search over 8+ health documents
3. **Intent Detection** — routes to specialized response handlers
4. **Evidence Grounding** — responses backed by clinical guidelines

---

## 🔬 RAG System

- **Knowledge Base**: 5 categories, 8+ documents with clinical health guidelines
- **Retrieval**: TF-IDF cosine similarity (no external ML dependencies)
- **Categories**: Sleep, Hydration, Heart Rate, Physical Activity, Medication
- **Response**: Top-K retrieved passages + AI-generated interpretation

---

## 📊 Health Scoring Algorithm

| Metric | Weight | Criteria |
|--------|--------|----------|
| Sleep | 25 pts | 7-9 hrs = 25pts, <5hrs = 5pts |
| Heart Rate | 20 pts | RHR 60-70 = 20pts, >90 = 5pts |
| Steps | 20 pts | ≥10,000 = 20pts, <5,000 = 5pts |
| Hydration | 15 pts | ≥2,500ml = 15pts, <1,000ml = 3pts |
| Medication | 10 pts | Taken = 10pts, Missed = 0pts |
| Stress/Quality | 10 pts | Inversely proportional to stress level |

---

## 🔗 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/dashboard` | Full dashboard data |
| GET | `/api/health-data` | Historical records |
| POST | `/api/health-data` | Submit new data |
| GET | `/api/trends` | Trend analysis |
| GET | `/api/baseline` | Baseline comparison |
| GET | `/api/risk` | Risk assessment |
| POST | `/api/agent/analyze` | Full AI analysis |
| POST | `/api/agent/chat` | AI chat response |
| POST | `/api/rag/search` | Knowledge base search |
| POST | `/api/n8n/trigger` | Trigger automation |
| GET | `/api/alerts` | Health alerts |

Interactive API docs: **http://localhost:8000/docs**

---

## 🔧 n8n Integration

Set `N8N_WEBHOOK_URL` in `.env` to enable live automations:
- Critical health alerts → Email + SMS
- Medication reminders → Push notifications
- Weekly reports → Email summaries
- Doctor alerts → Healthcare provider notifications

See `n8n/README.md` for workflow configuration.

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript, Vite, Recharts, Lucide Icons |
| Backend | Python 3.11+, FastAPI, Pydantic v2 |
| Database | SQLite (embedded, zero config) |
| RAG | TF-IDF cosine similarity (pure Python, no ML deps) |
| AI Agent | Rule-based with health data context |
| Automation | n8n webhook integration |
| Styling | Custom CSS variables, dark theme |

---

## 📝 Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

| Variable | Description | Default |
|----------|-------------|---------|
| `BACKEND_PORT` | Backend server port | 8000 |
| `N8N_WEBHOOK_URL` | n8n webhook URL | (demo mode) |
| `OPENAI_API_KEY` | Optional: Enhanced AI responses | (built-in) |

---

## 🏆 Hackathon Highlights

- ✅ **Zero external AI dependencies** — works fully offline
- ✅ **30-day demo data** auto-seeded on first run
- ✅ **RAG with evidence** — every AI response is evidence-backed
- ✅ **7 complete UI pages** — production-quality dark UI
- ✅ **Live charts** — Recharts with 7/14/30 day views
- ✅ **n8n automation** — ready for live webhook integration
- ✅ **Health scoring algorithm** — scientifically grounded
- ✅ **Risk assessment** — multi-factor health risk analysis
