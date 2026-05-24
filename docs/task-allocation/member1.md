# Member 1 - Rishi Tiwari

**Roll No:** `2301641720090` · **Branch:** CS-CYS-A (Cybersecurity)
**Primary Role:** Backend, DevOps, API Design, Agent Connectors

---

## Phase 0 - Foundation & Research `May 24 - Jun 7` _(2 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Repository setup, CI/CD, Docker scaffold | Monorepo structure, linting, pre-commit hooks, GitHub Actions pipeline |
| 2 | Backend boilerplate (FastAPI + MongoDB) | API skeleton, DB schemas (threats, users, logs), auth scaffold (JWT), project config |

### TODO - Task 1: Repository setup, CI/CD, Docker scaffold

- [ ] Create monorepo directory structure: `backend/`, `frontend/`, `ml/`, `agents/`, `blockchain/`, `docs/`, `scripts/`
- [ ] Initialize `pyproject.toml` (backend) and `package.json` (frontend) with dependency management
- [ ] Set up `.gitignore` for Python, Node.js, Docker, and IDE files
- [ ] Configure pre-commit hooks: `black` (formatting), `isort` (imports), `flake8` (linting)
- [ ] Write `Dockerfile` for FastAPI backend service (Python 3.10+ base image)
- [ ] Write `docker-compose.yml` with services: `api` (FastAPI), `mongo` (MongoDB 7.0), `chromadb` (ChromaDB)
- [ ] Add volume mounts for persistent MongoDB and ChromaDB data
- [ ] Create `.env.example` with all required environment variables (DB URI, API keys, ports)
- [ ] Set up GitHub Actions CI pipeline: lint -> test -> build on every PR
- [ ] Add branch protection rules documentation (require PR reviews, passing CI)
- [ ] Write a `Makefile` or `scripts/setup.sh` for one-command local dev environment bootstrap

### TODO - Task 2: Backend boilerplate (FastAPI + MongoDB)

- [ ] Initialize FastAPI project under `backend/` with proper package structure (`app/`, `app/api/`, `app/models/`, `app/services/`, `app/core/`)
- [ ] Configure `uvicorn` as the ASGI server with hot-reload for development
- [ ] Set up MongoDB connection using `motor` (async driver) with connection pooling
- [ ] Define base MongoDB schemas/models:
  - [ ] `User` model: id, email, hashed_password, role, created_at
  - [ ] `ThreatLog` model: id, content, source, risk_score, label, timestamp
  - [ ] `AnalysisResult` model: id, input_text, risk_score, intent, explanation, created_at
- [ ] Implement JWT authentication scaffold:
  - [ ] `POST /auth/register` - user registration
  - [ ] `POST /auth/login` - returns JWT access token
  - [ ] Auth middleware to protect routes with `Depends(get_current_user)`
- [ ] Add `GET /health` endpoint returning service status, DB connection status, and uptime
- [ ] Set up structured logging with `loguru` or Python's `logging` module
- [ ] Configure CORS middleware (allow frontend origin in dev mode)
- [ ] Write initial pytest configuration (`conftest.py`, test fixtures, mock DB)

---

## Phase 1 - Detection Core `Jun 8 - Jul 12` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Detection API endpoints | `/analyze` (single text input -> risk score + explanation), `/batch-analyze` (multiple texts) |
| 2 | API integration with ML pipeline | Wire FastAPI routes to the fine-tuned RoBERTa/DeBERTa model served via PyTorch/ONNX |

### TODO - Task 1: Detection API endpoints

- [ ] Create `POST /api/v1/analyze` endpoint:
  - [ ] Define request schema: `{ text: str, options?: { include_xai: bool, include_intent: bool } }`
  - [ ] Define response schema: `{ risk_score: float, label: str, confidence: float, intent: str, explanation: dict }`
  - [ ] Add input validation: minimum text length (10 chars), maximum text length (10K chars), sanitization
  - [ ] Add rate limiting middleware (e.g., 60 requests/min per user using `slowapi`)
- [ ] Create `POST /api/v1/batch-analyze` endpoint:
  - [ ] Define request schema: `{ texts: list[str], options?: dict }` (max 50 texts per batch)
  - [ ] Return array of analysis results with individual success/error per item
  - [ ] Implement concurrent processing using `asyncio.gather` for batch items
- [ ] Add comprehensive error handling:
  - [ ] Custom exception handlers for validation errors, model errors, timeout errors
  - [ ] Structured error responses: `{ error: str, code: str, details: dict }`
- [ ] Write OpenAPI/Swagger documentation with example requests and responses
- [ ] Add request/response logging middleware for debugging and audit trail

### TODO - Task 2: API integration with ML pipeline

- [ ] Create a `ModelService` class in `app/services/model_service.py` to abstract ML model loading and inference
- [ ] Load the fine-tuned RoBERTa/DeBERTa model checkpoint (from Member 2/4) on server startup
- [ ] Implement model warm-up: run a dummy inference on startup to pre-load model weights into GPU/CPU memory
- [ ] Add model versioning support: load model by version tag, support hot-swapping models without restart
- [ ] Implement inference timeout (default 30s) with graceful error handling
- [ ] Add model health check: verify model is loaded and responsive via `/health` endpoint
- [ ] Benchmark inference latency: measure p50, p95, p99 for single-text analysis
- [ ] Write integration tests: mock model -> API endpoint -> validate response format
- [ ] Document the model serving architecture (how model files are loaded, expected directory structure)

---

## Phase 2 - RAG Fact-Verification & Counter-Narratives `Jul 13 - Aug 9` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Verification API endpoints | `/verify` (text -> fact-check report), `/counter-narrative` (text -> evidence-based rebuttal) |
| 2 | RAG pipeline backend integration | Connect ChromaDB retrieval + LLM generation to API layer, response caching |

### TODO - Task 1: Verification API endpoints

- [ ] Create `POST /api/v1/verify` endpoint:
  - [ ] Request schema: `{ claim: str, context?: str, max_sources?: int }`
  - [ ] Response schema: `{ verdict: str, confidence: float, evidence: list[dict], sources: list[dict] }`
  - [ ] Verdict values: "TRUE", "FALSE", "UNVERIFIED", "PARTIALLY_TRUE"
- [ ] Create `POST /api/v1/counter-narrative` endpoint:
  - [ ] Request schema: `{ flagged_text: str, context?: str, tone?: str }`
  - [ ] Response schema: `{ counter_narrative: str, citations: list[dict], evidence_strength: float }`
  - [ ] Tone options: "formal", "neutral", "persuasive" (default: "neutral")
- [ ] Add input validation specific to claims (non-empty, reasonable length, language detection)
- [ ] Implement request queuing for LLM-heavy operations (counter-narrative generation may be slow)
- [ ] Add async task status endpoint: `GET /api/v1/tasks/{task_id}` for long-running generations
- [ ] Write OpenAPI docs with example claims and expected verification outputs

### TODO - Task 2: RAG pipeline backend integration

- [ ] Create `RAGService` class in `app/services/rag_service.py` to wrap ChromaDB queries and LLM calls
- [ ] Integrate with Member 3's ChromaDB vector store:
  - [ ] Configure ChromaDB client connection (host, port, collection name)
  - [ ] Implement similarity search: query embedding -> top-K retrieval -> re-ranking
- [ ] Wire RAG retrieval results into the Fact-Shield report generator (from Member 4)
- [ ] Wire RAG context into the counter-narrative generator (from Member 2)
- [ ] Implement response caching layer:
  - [ ] Cache key: hash of input claim text
  - [ ] Cache store: Redis (preferred) or in-memory LRU cache with TTL (default 1 hour)
  - [ ] Cache hit/miss logging for performance monitoring
- [ ] Add fallback behavior: if ChromaDB is unavailable, return graceful degradation response
- [ ] Write end-to-end integration tests: claim input -> ChromaDB query -> LLM generation -> API response

---

## Phase 3 - Agentic Monitoring System `Aug 10 - Sep 6` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | LangGraph multi-agent architecture | Co-design with Member 2: Observer Agent, Risk Agent, Forensic Agent orchestration graph |
| 2 | Data stream connectors | JSON feed ingestion, Telegram scraper, Twitter/X API connector, email (IMAP) connector |
| 3 | MongoDB logging & alert persistence | Store threat events, agent decisions, audit trail; TTL indexes for log rotation |

### TODO - Task 1: LangGraph multi-agent architecture

- [ ] Install and configure LangGraph + LangChain dependencies
- [ ] Define the agent state schema (shared state passed between agents):
  - [ ] Fields: `content`, `source`, `risk_score`, `intent`, `attribution`, `decision`, `metadata`
- [ ] Implement **Observer Agent** node: receives raw data from connectors, normalizes format, passes to Risk Agent
- [ ] Implement **Risk Agent** node: calls the detection API, attaches risk score and intent label to state
- [ ] Implement **Forensic Agent** node: runs model fingerprinting (from Member 2/3), attaches attribution info
- [ ] Define conditional edges:
  - [ ] If risk_score < 0.3 -> archive (low risk, log and skip)
  - [ ] If risk_score >= 0.3 and < 0.7 -> flag for review
  - [ ] If risk_score >= 0.7 -> trigger alert + forensic analysis
- [ ] Implement the LangGraph `StateGraph` compilation and runner
- [ ] Add agent retry logic and error boundaries (if one agent fails, don't crash the whole pipeline)
- [ ] Co-review the architecture with Member 2 and iterate on agent responsibilities

### TODO - Task 2: Data stream connectors

- [ ] Define a common `DataConnector` abstract base class with methods: `connect()`, `stream()`, `disconnect()`
- [ ] Implement `TelegramConnector` (`connectors/telegram.py`):
  - [ ] Use Telethon or Pyrogram library to connect to Telegram channels
  - [ ] Stream new messages from configured channels/groups
  - [ ] Normalize output to common schema: `{ source: "telegram", content: str, author: str, timestamp: str, metadata: dict }`
- [ ] Implement `TwitterConnector` (`connectors/twitter.py`):
  - [ ] Use Twitter/X API v2 (filtered stream or search endpoint)
  - [ ] Stream tweets matching configured keywords/hashtags
  - [ ] Handle rate limits and pagination gracefully
- [ ] Implement `EmailConnector` (`connectors/email.py`):
  - [ ] Use `imaplib` or `aiohttp` IMAP client for email ingestion
  - [ ] Parse email body (HTML -> plain text), extract subject, sender, attachments metadata
- [ ] Implement `JSONFeedConnector` for generic webhook/JSON file ingestion (for testing and custom sources)
- [ ] Add connector configuration via YAML/env: which connectors to enable, API keys, target channels
- [ ] Write unit tests for each connector with mock data sources

### TODO - Task 3: MongoDB logging & alert persistence

- [ ] Design `ThreatEvent` MongoDB collection schema:
  - [ ] Fields: `_id`, `source`, `content`, `risk_score`, `intent`, `attribution`, `agent_decisions[]`, `status`, `created_at`, `updated_at`
  - [ ] Indexes: compound index on `(risk_score, created_at)`, text index on `content`
- [ ] Design `AlertLog` collection schema:
  - [ ] Fields: `_id`, `threat_event_id`, `alert_type`, `severity`, `message`, `acknowledged`, `created_at`
- [ ] Set up TTL indexes for automatic log rotation (e.g., delete logs older than 90 days)
- [ ] Create `PersistenceService` class with methods: `save_threat()`, `save_alert()`, `query_threats()`, `get_stats()`
- [ ] Implement aggregation queries for dashboard stats (threats/hour, risk distribution, top sources)
- [ ] Add MongoDB change streams listener for real-time push notifications on new high-risk events
- [ ] Write tests for persistence layer with a test MongoDB instance (use `mongomock` or testcontainers)

---

## Phase 4 - Dashboard & Integration `Sep 7 - Sep 27` _(3 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | SOC alert engine (risk-based notifications) | Threshold-based alerting, recommended actions, WebSocket push to dashboard |
| 2 | Full API integration & end-to-end wiring | Co-work with Member 5: connect all backend services (detection, RAG, agents, alerts) to the React dashboard |

### TODO - Task 1: SOC alert engine (risk-based notifications)

- [ ] Create `AlertEngine` class in `app/services/alert_engine.py`:
  - [ ] Configure risk thresholds via environment/config: LOW (0-29), MEDIUM (30-69), HIGH (70-89), CRITICAL (90-100)
  - [ ] Map each severity to actions: LOW -> log only, MEDIUM -> dashboard notification, HIGH -> email alert, CRITICAL -> immediate push + email
- [ ] Implement WebSocket endpoint (`/ws/alerts`) for real-time push to frontend:
  - [ ] Broadcast new threat events to all connected dashboard clients
  - [ ] Support per-user subscription filters (e.g., only CRITICAL alerts)
  - [ ] Handle WebSocket connection lifecycle (connect, disconnect, heartbeat)
- [ ] Implement email notification sender (using `aiosmtplib` or SendGrid API)
- [ ] Add alert acknowledgment API: `PATCH /api/v1/alerts/{alert_id}/acknowledge`
- [ ] Add recommended actions per alert type (e.g., "Block sender", "Escalate to analyst", "Auto-quarantine")
- [ ] Write tests for alert triggering logic with mock threat events at various risk levels

### TODO - Task 2: Full API integration & end-to-end wiring

- [ ] Create a unified API router that aggregates all service endpoints under `/api/v1/`:
  - [ ] `/analyze`, `/batch-analyze` (detection)
  - [ ] `/verify`, `/counter-narrative` (RAG)
  - [ ] `/agents/status`, `/agents/start`, `/agents/stop` (monitoring)
  - [ ] `/alerts`, `/alerts/{id}`, `/alerts/{id}/acknowledge` (alerts)
  - [ ] `/dashboard/stats`, `/dashboard/threats`, `/dashboard/trends` (dashboard data)
- [ ] Finalize CORS configuration for production (whitelist frontend domain)
- [ ] Finalize authentication middleware: protect all routes except `/health` and `/auth/*`
- [ ] Add request ID tracking: generate unique ID per request, pass through all service calls for tracing
- [ ] Co-work with Member 5: test every API endpoint against the React frontend
  - [ ] Verify request/response format compatibility
  - [ ] Fix any serialization issues (dates, enums, nested objects)
  - [ ] Ensure WebSocket connection works from React client
- [ ] Run end-to-end smoke tests: submit text -> detect -> verify -> alert -> dashboard update
- [ ] Write API integration documentation for Member 5 (endpoint list, auth headers, example payloads)

---

## Phase 5 - Testing, Documentation & Submission `Sep 28 - Oct 31` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Unit & integration testing | pytest (backend), API contract tests, coverage >= 80% |
| 2 | Security audit & edge-case hardening | Input sanitization, SQL/NoSQL injection prevention, rate limiting, error handling |
| 3 | Docker production build & deployment | Multi-stage Dockerfile, docker-compose.prod.yml, environment configs |
| 4 | Demo preparation & dry runs | End-to-end demo walkthrough with all team members |

### TODO - Task 1: Unit & integration testing

- [ ] Write unit tests for all service classes: `ModelService`, `RAGService`, `AlertEngine`, `PersistenceService`
- [ ] Write API contract tests for every endpoint (validate request/response schemas)
- [ ] Write integration tests for the full pipeline: text input -> detection -> verification -> alert
- [ ] Set up test fixtures: mock MongoDB, mock ChromaDB, mock ML model, mock connectors
- [ ] Configure `pytest-cov` and generate coverage report; target >= 80% line coverage
- [ ] Add CI step to fail builds if coverage drops below threshold
- [ ] Test WebSocket connections using `pytest-asyncio` and `websockets` library

### TODO - Task 2: Security audit & edge-case hardening

- [ ] Audit all API endpoints for input sanitization (strip HTML, prevent script injection)
- [ ] Test for NoSQL injection vulnerabilities in MongoDB queries (use parameterized queries)
- [ ] Verify rate limiting is enforced correctly (test with burst requests)
- [ ] Ensure all error responses don't leak internal details (stack traces, DB structure)
- [ ] Add request size limits (reject payloads > 1MB)
- [ ] Review JWT implementation: token expiry, refresh flow, secret rotation
- [ ] Run through OWASP Top 10 checklist and document findings
- [ ] Fix all identified vulnerabilities and document mitigations

### TODO - Task 3: Docker production build & deployment

- [ ] Create multi-stage `Dockerfile.prod` (build stage + slim runtime stage) for smaller image size
- [ ] Create `docker-compose.prod.yml` with production configurations:
  - [ ] Remove volume mounts for source code (use COPY instead)
  - [ ] Set resource limits (CPU, memory) for each service
  - [ ] Configure restart policies (`restart: unless-stopped`)
  - [ ] Add health checks for each service
- [ ] Create `.env.production` template with all required production environment variables
- [ ] Test the full production stack locally: `docker-compose -f docker-compose.prod.yml up`
- [ ] Write deployment guide: prerequisites, env setup, build commands, verification steps
- [ ] Optimize image sizes (use `python:3.10-slim`, multi-stage builds, `.dockerignore`)

### TODO - Task 4: Demo preparation & dry runs

- [ ] Co-ordinate with all members to ensure all services are running and connected
- [ ] Prepare a demo script: sequence of actions to show during presentation
  - [ ] Step 1: Submit suspicious text -> show detection results
  - [ ] Step 2: Run fact-verification -> show Fact-Shield report
  - [ ] Step 3: Show agent monitoring live feed
  - [ ] Step 4: Trigger a high-risk alert -> show dashboard notification
  - [ ] Step 5: Show blockchain audit trail
- [ ] Prepare sample data: pre-crafted AI-generated and human-written texts for demo
- [ ] Run 2-3 dry runs with the full team to identify and fix any issues
- [ ] Have a fallback plan: pre-recorded video in case of live demo failure

---

## Summary of Key Responsibilities

```
Phase 0 > Repo setup, CI/CD, Docker, FastAPI + MongoDB boilerplate
Phase 1 > Detection API endpoints (/analyze, /batch-analyze)
Phase 2 > Verification API endpoints (/verify, /counter-narrative)
Phase 3 > LangGraph agents, data connectors, MongoDB logging
Phase 4 > SOC alert engine, full API integration with dashboard
Phase 5 > Testing, security audit, Docker production build
```
