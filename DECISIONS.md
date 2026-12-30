# Technical Decisions — Ad Copy Brainstorm Panel

## Why a multi-agent system was used

Generating great Google Ads copy requires competing priorities: creative variety, customer empathy, and strict brand compliance. Asking a single LLM prompt to maximize creativity *and* enforce strict compliance rules *and* self-critique results in diluted output and frequent rule violations. Separating these responsibilities into focused agents with distinct system prompts produces more transparent, debuggable, and trustworthy results.

## Why four specialized agents were selected

1. **Copywriter:** Generates breadth (20 headlines + 5 descriptions) across benefit, problem, solution, feature, and action angles.
2. **Customer Persona:** Represents the actual audience from the brief and scores appeal/clarity without worrying about legal/brand rules.
3. **Brand Manager:** Acts as a strict compliance reviewer enforcing brand voice, product accuracy, and prohibited claims without worrying about click appeal.
4. **Moderator:** Resolves trade-offs between the two critics, ensures messaging diversity across the top 5, and writes clear selection rationales.

Each agent outputs structured JSON matched strictly by stable numeric database headline IDs (never text matching alone).

## Why Python handles character validation

LLMs are notoriously unreliable at counting characters because they operate on tokens rather than characters. Therefore:
- Central validation functions live in `backend/app/services/validation.py` (`MAX_HEADLINE_LENGTH = 30`, `MAX_DESCRIPTION_LENGTH = 90`).
- Invalid copy is **rejected and persisted** with `is_valid = False` and a descriptive `validation_reason` so the UI visibly proves Python rejected it.
- Invalid copy is **never silently truncated** and **never exported** in CSV files.
- If fewer than 15 unique valid headlines survive validation, the orchestrator automatically retries the Copywriter up to 2 times.

## Why separate temperatures are used

- **Copywriter (`0.9`):** Higher temperature encourages creative variety and distinct messaging angles.
- **Customer Persona & Brand Manager (`0.2`):** Low temperature produces consistent, repeatable scores and compliance judgments.
- **Moderator (`0.2`):** Low temperature keeps top-5 selection analytical and grounded in the critics' scores.

## Why PostgreSQL (Neon) stores campaign history

Hosted Neon PostgreSQL provides durable relational persistence for briefs, headlines, descriptions, critic scores, moderator shortlists, and human favourites using foreign keys and unique constraints (preventing duplicate shortlist entries and duplicate agent scores per headline). Using Neon also avoids running a local database container in Docker Compose while supporting `sslmode=require` and connection pooling via SQLAlchemy (`pool_pre_ping=True`, `pool_recycle=300`).

## Why the moderator cannot override hard brand restrictions

Brand compliance is a hard gate, not a weighted preference. Both the orchestrator and `run_moderator()` defensively filter out any headline where `is_compliant` is not `True`. Even if a non-compliant headline receives a 10/10 from the Customer Persona agent, it can never enter the shortlist.

## Why human favourites are stored separately from AI recommendations

The `is_favourite` boolean lives on the `headlines` table, completely independent of the `shortlists` table. A marketer may prefer a headline the Moderator didn't pick — starring it persists in PostgreSQL without overwriting or falsifying the AI recommendation.

## Why simple sequential orchestration was selected

This workflow is a deterministic 4-step pipeline (`Copywriter → Validation → Customer Persona → Brand Manager → Moderator`). A readable Python orchestrator in `backend/app/services/orchestrator.py` is easier to understand, debug, retry per-agent, and test than introducing a heavyweight agent framework.

---

## What I built

- **Full-stack multi-agent app:** React + Vite + TypeScript + Tailwind CSS frontend connected to a FastAPI + SQLAlchemy backend and hosted Neon PostgreSQL.
- **Four real AI agents:** Separate implementations and dedicated prompt files for Copywriter, Customer Persona, Brand Manager, and Moderator using the Google Gemini REST API (`httpx`), with configurable model and per-agent temperatures.
- **Central Python validation:** Strict 30-char headline, 90-char description, empty-string, and duplicate checks. Rejected items are stored with reasons and shown in the UI rather than truncated.
- **Live validation tester:** Dashboard widget calling `POST /api/validate-check` to visibly prove Python rejects over-length headlines (pre-filled with a 32-character example).
- **Sequential orchestrator & agent retry:** Automatically retries Copywriter if fewer than 15 valid unique headlines remain; records failures per agent and exposes `POST /api/briefs/{id}/retry-agent` so users can retry without starting over.
- **Human-in-the-loop favourites:** Persistent star toggles on every headline across both Results Board and Moderator Shortlist views.
- **Stretch Goal 1 — Ad Descriptions:** Generates, validates (≤90 chars), stores, and displays descriptions per campaign.
- **Stretch Goal 2 — Google Ads CSV Export:** Uses Python's built-in `csv` module to export `all`, `shortlisted`, `favourites`, or `descriptions` in Google Ads Editor columns, re-validating copy and leaving `Final URL` blank.
- **Five idempotent seed briefs:** UrbanNest Interiors, FitFuel Nutrition, BrightPath Academy, Pawfect Care, and ClearView Dental Studio.
- **Testing, CI & Docker:** `pytest` suite covering all required validation, compliance, favourite, seed, and CSV rules; GitHub Actions CI workflow; Docker Compose starting only frontend + backend connected to Neon.
