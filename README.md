# Family Finance Agent

An AI-agent-driven family finance management system built as a portfolio project.
The system supports multi-modal transaction recording (text / screenshot), intelligent
monthly reports, conversational financial analysis, and automated savings allocation.

## Architecture

**Backend**: Python 3.11 · FastAPI · LangGraph multi-agent · DDD four-layer +
Hexagonal Architecture · SQLAlchemy 2.0 async · PostgreSQL + pgvector · Redis

**Frontend**: Next.js 15 App Router · TypeScript strict · Tailwind + shadcn/ui ·
TanStack Query · Zustand

**AI stack**: Anthropic Claude (VLM + complex reasoning) · DeepSeek V3 (fast tasks) ·
Qwen Embedding (semantic dedup) · Langfuse (observability)

---

## Pre-Sprint Spike Phase

Before writing production code, five technical spikes were conducted to de-risk the
most uncertain parts of the system. Each spike produced a concrete artefact that was
migrated into the production codebase in Task 0.6.

| Spike | Question validated | Key finding |
|---|---|---|
| **S1 · VLM Screenshot** | Can Claude reliably extract structured data from Alipay screenshots? | ≥ 90% accuracy; confidence scoring calibrated |
| **S2 · Text Extraction** | Can DeepSeek V3 parse natural-language transaction descriptions? | ≥ 92% on 50-sentence test set with 5-shot prompting |
| **S3 · Embedding Dedup** | What cosine similarity threshold minimises false-positive duplicates? | **0.83** threshold on Qwen text-embedding-v3 |
| **S4 · NL2SQL** | Can Claude safely translate financial questions to SQL? | ≥ 85% execution accuracy; 3-layer sandbox blocks all injection attacks |
| **S5 · LangGraph** | Does AsyncPostgresSaver work for multi-turn agent memory? | Confirmed; thread naming `{family_id}:{user_id}:{type}` provides tenant isolation |

Spike source code is preserved read-only under `spikes/`.

---

## Quick Start (local development)

### Prerequisites

- Docker Desktop ≥ 4.x
- `uv` (Python package manager) — `curl -LsSf https://astral.sh/uv/install.sh | sh`
- `pnpm` — `npm install -g pnpm`

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env — fill in ANTHROPIC_API_KEY, DEEPSEEK_API_KEY, DASHSCOPE_API_KEY
# Generate secrets: openssl rand -hex 32
```

### 2. Start infrastructure services

```bash
docker-compose up -d postgres redis langfuse
```

This starts:
- **PostgreSQL** (with pgvector) on `:5432`
- **Redis** on `:6379`
- **Langfuse** observability dashboard on `:3001`

### 3. Run database migrations

```bash
cd backend
uv sync
uv run alembic upgrade head
```

### 4. Start backend

```bash
uv run python -m src.presentation.main
# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### 5. Start frontend

```bash
cd frontend
pnpm install
pnpm dev
# App available at http://localhost:3000
```

### One-command startup (after Task 0.4)

```bash
docker-compose --profile app up
```

---

## Documentation

| Document | Description |
|---|---|
| [PRD](docs/PRD.md) | Product requirements and feature priorities |
| [Architecture](docs/ARCHITECTURE.md) | DDD four-layer + Hexagonal design, sequence diagrams |
| [Data Model](docs/DATA_MODEL.md) | 31-table schema, ORM mapping |
| [API Spec](docs/API_SPEC.md) | All REST endpoints with request/response schemas |
| [Tech Stack](docs/TECH_STACK.md) | Technology choices and rationale |
| [Spike Plan](docs/SPIKE_PLAN.md) | Pre-sprint spike results |
| [Sprint Plan](docs/SPRINT_PLAN.md) | Sprint breakdown and milestones |

---

## Project Status

| Milestone | Sprint | Status |
|---|---|---|
| M0 · Engineering Foundation | Sprint 0 | 🔄 In progress |
| M1 · Transaction Closed Loop | Sprint 1–2 | ⏳ Not started |
| M2 · Analysis Capabilities | Sprint 3–4 | ⏳ Not started |
| M3 · Savings Intelligence | Sprint 5–6 | ⏳ Not started |
| M4 · Demo Ready | Sprint 7 | ⏳ Not started |

---

## License

Personal portfolio project — all rights reserved.
