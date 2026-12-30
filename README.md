# Ad Copy Brainstorm Panel

A multi-agent AI application built for **E2M AI Training (Project #20)** where four specialized agents collaborate to generate, evaluate, compliance-check, and shortlist Google Responsive Search Ad headlines and descriptions — backed by **FastAPI**, **React + TypeScript + Tailwind CSS**, and hosted **Neon PostgreSQL**.

---

## 1. Business Problem

Writing high-performing Google Ads copy is challenging because marketers must simultaneously satisfy:
- Strict Google Ads character limits (30 characters per headline, 90 characters per description).
- Genuine target-customer relevance and clarity.
- Client brand voice, factual accuracy, and prohibited-claim rules.
- Messaging diversity across headlines rather than repetitive variations.

Single-prompt LLM outputs frequently exceed character limits, slip in banned superlatives/discounts, or produce repetitive phrasing.

## 2. Solution & Multi-Agent Architecture

**Ad Copy Brainstorm Panel** splits the work across **four specialized AI agents** orchestrated sequentially in FastAPI:

```text
Campaign Brief (saved in Neon PostgreSQL)
        │
        ▼
1. Copywriter Agent (higher temp: 0.9)
   → Generates ~20 unique headlines + 5 descriptions (JSON)
        │
        ▼
   Python Validation Layer (never trusts LLM character counting)
   → Rejects >30-char headlines, >90-char descriptions, empty & duplicate copy
   → Retries Copywriter (up to 2x) if <15 unique valid headlines remain
        │
        ▼
2. Customer Persona Agent (low temp: 0.2)
   → Builds a specific target-customer persona from the brief
   → Scores every valid headline 1–10 on relevance, clarity & fit + reason
        │
        ▼
3. Brand Manager Agent (low temp: 0.2)
   → Evaluates every valid headline against voice, facts & strict rules
   → Scores 1–10, gives reason & sets is_compliant (true/false)
        │
        ▼
4. Moderator Agent (low temp: 0.2)
   → Reviews all compliant candidates + both critics' scores & reasons
   → Selects the top 5 diverse, brand-safe headlines with clear rationale
   → Never allowed to invent copy or shortlist non-compliant headlines
        │
        ▼
Results Board + Moderator Shortlist + Human Favourites + CSV Export
```

## 3. Agent Responsibilities

| Agent | File | Prompt | Default Temp | Responsibility |
| --- | --- | --- | --- | --- |
| Copywriter | `backend/app/agents/copywriter.py` | `backend/app/prompts/copywriter_prompt.py` | `0.9` | Creative variety: 20 unique headlines + 5 descriptions |
| Customer Persona | `backend/app/agents/customer_persona.py` | `backend/app/prompts/customer_prompt.py` | `0.2` | Specific persona + customer appeal scores (1–10) & reasons |
| Brand Manager | `backend/app/agents/brand_manager.py` | `backend/app/prompts/brand_prompt.py` | `0.2` | Strict compliance & voice scores (1–10), reason, `is_compliant` |
| Moderator | `backend/app/agents/moderator.py` | `backend/app/prompts/moderator_prompt.py` | `0.2` | Top 5 compliant, diverse shortlist with rationale & trade-offs |

## 4. Technology Stack

- **Frontend:** React, Vite, TypeScript, Tailwind CSS, Lucide React
- **Backend:** Python 3.12, FastAPI, Pydantic, SQLAlchemy 2, httpx
- **AI Provider:** Google Gemini API (`gemini-3.5-flash-lite` default, configurable via env vars)
- **Database:** **Neon PostgreSQL** (hosted serverless PostgreSQL with `sslmode=require`)
- **Containers:** Docker & Docker Compose (frontend + backend only — no local Postgres container)
- **CI:** GitHub Actions (`.github/workflows/ci.yml`)
- **Deployment Target:** Vercel (frontend), Railway (backend), Neon (PostgreSQL)

## 5. Project Structure

```text
ad-copy-brainstorm-panel/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   ├── hooks/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile
│   ├── package.json
│   └── .env.example
├── backend/
│   ├── app/
│   │   ├── api/routes.py
│   │   ├── agents/{copywriter,customer_persona,brand_manager,moderator}.py
│   │   ├── prompts/{copywriter_prompt,customer_prompt,brand_prompt,moderator_prompt}.py
│   │   ├── models/models.py
│   │   ├── schemas/schemas.py
│   │   ├── services/{validation,llm_client,orchestrator,csv_export}.py
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── tests/test_panel.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── seed/seed_data.py
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── DECISIONS.md
└── .github/workflows/ci.yml
```

## 6. Neon PostgreSQL Setup

This project uses **Neon** as its hosted PostgreSQL database. Do **not** create a local PostgreSQL container.

1. Create a free account at https://neon.tech and create a new project (e.g., `ad-copy-brainstorm-panel`).
2. Copy the **Connection string** from the Neon dashboard (pooled or direct). It looks like:
   ```text
   postgresql://USER:PASSWORD@HOST/DATABASE?sslmode=require
   ```
3. Ensure `sslmode=require` is present in the URL. (The backend also auto-appends `sslmode=require` for `neon.tech` hosts if omitted.)
4. Set that value as `DATABASE_URL` in your `.env` file.
5. On backend startup, SQLAlchemy automatically verifies connectivity, initializes all tables (`briefs`, `headlines`, `descriptions`, `scores`, `shortlists`), and idempotently inserts the five seed briefs.

## 7. Environment Configuration

Copy `.env.example` to `.env` in the repository root and fill in your credentials:

```bash
cp .env.example .env
```

Required variables:

| Variable | Description |
| --- | --- |
| `DATABASE_URL` | Your Neon PostgreSQL connection string (`?sslmode=require`) |
| `LLM_API_KEY` | Your Google Gemini API key from Google AI Studio |
| `LLM_MODEL` | Model name (default: `gemini-3.5-flash-lite`) |
| `LLM_TEMPERATURE_COPYWRITER` | Higher temperature for variety (default: `0.9`) |
| `LLM_TEMPERATURE_CRITICS` | Low temperature for consistent scoring (default: `0.2`) |
| `LLM_TEMPERATURE_MODERATOR` | Low temperature for consistent ranking (default: `0.2`) |
| `FRONTEND_URL` | Allowed CORS origin for frontend (default: `http://localhost:5173`) |
| `BACKEND_URL` | Backend base URL (default: `http://localhost:8000`) |
| `VITE_API_URL` | API base URL used by the React frontend (default: `http://localhost:8000`) |

Never commit `.env` or real API keys to Git.

## 8. Running with Docker Compose (Recommended)

Docker Compose starts **only** the React frontend and FastAPI backend, connected to your configured Neon PostgreSQL database:

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs
- Health check (verifies Neon DB connectivity): http://localhost:8000/api/health

## 9. Running Locally Without Docker

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Seed Data (Standalone)
The backend automatically runs the idempotent seed on startup. You can also run it manually anytime:
```bash
python seed/seed_data.py
```
This safely inserts the 5 fictional clients without duplicating existing rows:
1. UrbanNest Interiors
2. FitFuel Nutrition
3. BrightPath Academy
4. Pawfect Care
5. ClearView Dental Studio

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## 10. Running Tests

```bash
cd backend
pytest -v
```

Tests cover:
- 30-char headline acceptance & 31-char rejection
- 90-char description acceptance & 91-char rejection
- Duplicate headline rejection
- Non-compliant headline shortlist exclusion
- Score bounds (1–10)
- Favourite persistence (independent of AI shortlist)
- Google Ads CSV export excluding invalid content
- Idempotent seed script
- Full API workflow test

## 11. API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | API + Neon PostgreSQL health check |
| `POST` | `/api/briefs` | Create a campaign brief |
| `GET` | `/api/briefs` | List all briefs with counts |
| `GET` | `/api/briefs/{id}` | Get full brief details |
| `POST` | `/api/briefs/{id}/run` | Run all 4 AI agents sequentially |
| `POST` | `/api/briefs/{id}/retry-agent` | Retry a failed agent (`copywriter`, `customer_persona`, `brand_manager`, `moderator`) |
| `GET` | `/api/briefs/{id}/results` | Get valid & rejected headlines, descriptions, scores, shortlist, favourites |
| `GET` | `/api/briefs/{id}/shortlist` | Get Moderator top 5 shortlist |
| `PATCH` | `/api/headlines/{id}/favourite` | Toggle human favourite star (persisted) |
| `GET` | `/api/briefs/{id}/favourites` | List user-favourited headlines |
| `GET` | `/api/briefs/{id}/export?scope=...` | Download Google Ads Editor CSV (`all`, `shortlisted`, `favourites`, `descriptions`) |
| `POST` | `/api/validate-check` | Live Python character-limit validation demo |

Interactive OpenAPI documentation is served at `/docs`.

## 12. Deployment Instructions

> **Note:** Live URLs should only be reported once deployed and verified.

### Database: Neon PostgreSQL
1. Keep your Neon project running and copy its `sslmode=require` connection string.

### Backend: Railway
1. Connect your GitHub repository to a new Railway service (root directory or Dockerfile path `backend/Dockerfile`, build context `.`).
2. Set environment variables: `DATABASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_TEMPERATURE_COPYWRITER`, `LLM_TEMPERATURE_CRITICS`, `LLM_TEMPERATURE_MODERATOR`, `FRONTEND_URL` (your deployed Vercel URL), and `CORS_ORIGINS`.
3. Railway provides `PORT` automatically; the backend Dockerfile runs `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`.
4. Verify `https://<your-railway-url>/api/health` returns `{"status": "ok", "database": "connected"}`.

### Frontend: Vercel
1. Import the repository into Vercel and set the Root Directory to `frontend`.
2. Set environment variable `VITE_API_URL` to your deployed Railway backend URL.
3. Build command: `npm run build`, Output directory: `dist`.
4. After deployment, update `FRONTEND_URL` in Railway to match the Vercel URL so CORS allows requests.

## 13. Limitations & Future Improvements

- **Synchronous run endpoint:** Currently `POST /api/briefs/{id}/run` awaits all four sequential LLM calls in a single HTTP request (typically 15–40s). For higher traffic, adding background job polling or server-sent events would provide real-time agent-by-agent progress.
- **No user authentication:** Intentionally omitted per project scope to keep the training project focused.
- **Single LLM provider default:** Configured for Google Gemini REST API via `httpx`. An OpenAI/Anthropic adapter can easily be added inside `llm_client.py`.
- **Headline-to-description linking:** `descriptions.headline_id` exists in the schema as nullable so descriptions can be linked to specific headlines in future iterations.
