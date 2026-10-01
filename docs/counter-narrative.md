# AEGIS Counter-Narrative & Real-Time Evidence Verification

## 1. Overview

The AEGIS Counter-Narrative and Real-Time Evidence Verification subsystem provides automated, evidence-grounded claim evaluation and counter-narrative generation. When flagged text or claims are submitted (originating from upstream analysis layers), the subsystem:

* Retrieves live web or news evidence using DuckDuckGo Search (DDGS).
* Normalizes, deduplicates, and ranks evidence using a multi-factor scoring model.
* Verifies claims against evidence using Amazon Bedrock foundation models.
* Generates objective, evidence-grounded counter-narratives.
* Strictly validates citations against retrieved evidence to eliminate hallucinated sources or fabricated URLs.
* Exposes the end-to-end pipeline through FastAPI REST endpoints.

By combining real-time evidence retrieval with LLM reasoning, the subsystem avoids relying on static training data for fast-evolving, time-sensitive, or breaking claims.

---

## 2. Architecture

The pipeline processes input claims through the following stages:

```mermaid
graph TD
    A["Flagged Text / Claim"] --> B["FastAPI API Endpoint (/api/v1/counter-narrative)"]
    B --> C["DDGS Web / News Search Provider"]
    C --> D["SearchResult Objects"]
    D --> E["Evidence Normalization"]
    E --> F["URL & Text Deduplication"]
    F --> G["Evidence Ranking (Multi-Factor Scoring)"]
    G --> H["EvidenceSet"]
    H --> I["Amazon Bedrock Verification"]
    I --> J["VerificationResult"]
    J --> K["Counter-Narrative Generation"]
    K --> L["Citation Validation (CitationValidator)"]
    L --> M["CounterNarrativeResult"]
    M --> N["HTTP API Response"]
```

### Stage Responsibilities

1. **FastAPI API**: Handles request validation, correlation tracking (`X-Request-ID`), timing (`X-Process-Time`), rate limiting, and sanitized error responses.
2. **DDGS Search Provider**: Executes real-time web or news searches asynchronously to fetch current context.
3. **Evidence Normalization**: Converts raw search items into uniform `Evidence` domain objects.
4. **Deduplication**: Removes duplicate items based on canonicalized URLs and normalized snippet text.
5. **Evidence Ranking**: Calculates a deterministic score combining relevance, domain authority, and recency while enforcing domain diversity.
6. **Amazon Bedrock Verification**: Invokes Bedrock foundation models to evaluate the claim against evidence and output a structured verdict (`VerificationResult`).
7. **Counter-Narrative Generation**: Generates a neutral, evidence-grounded response tailored to the verdict.
8. **Citation Validation**: Hardens citation mapping by parsing `[EVIDENCE_N]` references, verifying IDs against `EvidenceSet`, and populating citation metadata strictly from retrieved sources.

---

## 3. Module Structure

The subsystem is organized across `ml/counter_narrative/` (core domain logic) and `ml/api/` (API layer):

```text
ml/
├── counter_narrative/
│   ├── __init__.py           # Exports primary generator, search, and schema interfaces
│   ├── config.py             # Domain configuration loader for AWS region and Bedrock model ID
│   ├── schemas.py            # Pydantic models for SearchResult, Evidence, EvidenceSet, Verdict, Citations
│   ├── search.py             # Abstract search interface, DDGSSearchProvider, and MockSearchProvider
│   ├── evidence.py           # Evidence normalization, deduplication, scoring, ranking, and packaging
│   ├── bedrock_client.py     # BedrockRuntime client, Converse API wrapper, fallback payloads, error handling
│   ├── prompts.py            # Verification and generation prompt templates and context formatters
│   └── generator.py          # High-level CounterNarrativeGenerator and inline CitationValidator
│
└── api/
    ├── __init__.py           # API package initialization
    ├── config.py             # API settings (host, port, origins, timeouts, rate limits)
    ├── schemas.py            # API request (CounterNarrativeRequest), response, and error schemas
    ├── main.py               # FastAPI application, CORS, hardening middleware, handlers, and unit tests
    └── routes/
        ├── __init__.py       # Routes package initialization
        └── counter_narrative.py # POST /api/v1/counter-narrative endpoint router
```

---

## 4. Search Layer

The real-time search component is defined in [`ml/counter_narrative/search.py`](file:///d:/Projects/Aegis/aegis/ml/counter_narrative/search.py):

* **`BaseSearchProvider`**: Abstract interface defining `async def search(query: str, max_results: int = 5, **kwargs) -> List[SearchResult]`.
* **`DDGSSearchProvider`**: Primary search provider leveraging `duckduckgo_search` (`DDGS`).
* **Search Modes**: Supports both `search_web` (`DDGS.text`) and `search_news` (`DDGS.news`).
* **Asynchronous Execution**: Synchronous DDGS library calls are dispatched asynchronously using `asyncio.to_thread` to prevent blocking the event loop.
* **Search Parameters**:
  * `max_results`: Bounded range (1–20).
  * `region`: Search region code (default `"wt-wt"`).
  * `safesearch`: Filter level (`"strict"`, `"moderate"`, `"off"`).
  * `timelimit`: Time filter (`"d"`, `"w"`, `"m"`, `"y"`).
* **Result Normalization**: Raw dict outputs are parsed into `SearchResult` models:
  * `title`: Page or article title.
  * `url`: Direct source link.
  * `source`: Cleaned domain name or publisher metadata (`_extract_source`).
  * `snippet`: Result text body.
  * `published_at`: ISO datetime string parsed into UTC timezone (`_parse_published_at`).
  * `retrieved_at`: UTC timestamp of search execution.
* **Cost & Dependability**: Requires no paid API keys; operates with built-in error handling logging failures without crashing pipeline execution.

---

## 5. Evidence Processing & Ranking

Implemented in [`ml/counter_narrative/evidence.py`](file:///d:/Projects/Aegis/aegis/ml/counter_narrative/evidence.py):

### Normalization
`normalize_search_results` converts raw `SearchResult` items into normalized `Evidence` objects, combining publisher names and titles into structured `source_info`.

### Deduplication
`remove_duplicates` cleans and filters incoming items:
* **URL Canonicalization** (`_normalize_url`): Standardizes scheme/host to lowercase, strips default ports (`:80`, `:443`), removes trailing slashes, fragments, and tracking parameters (`utm_source`, `gclid`, `fbclid`, `ref`, etc.).
* **Content Deduplication**: Lowercases and strips punctuation from text; ignores duplicate snippets (>15 chars) or identical source-text combinations.

### Multi-Factor Ranking
`rank_evidence` ranks items using a deterministic composite score:

$$\text{Score} = (\text{Relevance} \times 0.50) + (\text{Authority} \times 0.30) + (\text{Recency} \times 0.20)$$

#### 1. Relevance Score (Weight: 0.50)
* Tokenizes claim and snippet text, stripping common `STOP_WORDS`.
* Compares claim tokens against evidence text (70% weight) and title (30% weight).
* Performs prefix matching for terms $\ge 4$ characters.
* Grants a +0.20 bonus if the normalized claim string appears verbatim in text or title.

#### 2. Source Authority Score (Weight: 0.30)
* Evaluates domain and TLD authority (`_score_authority`):
  * **High-Authority Domains** (`1.0` / `0.95` / `0.90` / `0.85`): `who.int`, `un.org`, `cdc.gov`, `nih.gov`, `factcheck.org`, `snopes.com`, `reuters.com`, `apnews.com`, `bbc.com`, `nature.com`, `arxiv.org`, etc.
  * **High-Authority TLDs** (`0.95`): `.gov`, `.edu`, `.mil`, `.gov.uk`, `.gov.in`, `.ac.uk`, etc.
  * **Low-Authority Domains** (`0.20` – `0.40`): `medium.com`, `blogspot.com`, `twitter.com`/`x.com`, `reddit.com`, `tiktok.com`, `youtube.com`.
  * **Unlisted Domains**: Default baseline of `0.50`.

#### 3. Recency Score (Weight: 0.20)
* Calculates age relative to current UTC time (`_score_recency`):
  * $\le 1 \text{ day}$: `1.0`
  * $\le 7 \text{ days}$: `0.95`
  * $\le 30 \text{ days}$: `0.85`
  * $\le 90 \text{ days}$: `0.75`
  * $\le 180 \text{ days}$: `0.65`
  * $\le 365 \text{ days}$: `0.50`
  * $> 365 \text{ days}$: Linear decay down to minimum `0.20`.
  * Missing publication date: Default `0.50`.

#### 4. Domain Diversity
Enforces `max_per_domain` limit (default 2 items per domain) during primary selection to prevent single-source saturation, appending remaining overflow items afterwards.

### EvidenceSet Packaging
`prepare_evidence` coordinates normalization, deduplication, and ranking, returning a populated `EvidenceSet(claim=..., items=...)`.

---

## 6. Amazon Bedrock Integration

Implemented in [`ml/counter_narrative/bedrock_client.py`](file:///d:/Projects/Aegis/aegis/ml/counter_narrative/bedrock_client.py):

* **Client Lifecycle**: `BedrockClient` lazily instantiates the `boto3` `bedrock-runtime` client upon first invocation (`_get_client()`).
* **Model Configuration**: Configured via `BEDROCK_MODEL_ID` (default `anthropic.claude-3-5-sonnet-20240620-v1:0`) and `AWS_REGION` (default `"us-east-1"`).
* **Primary Invocation Path**: Uses Bedrock Converse API (`client.converse()`) for structured message handling and reasoning block extraction.
* **Fallback Path**: If Converse API encounters model validation exceptions, `_invoke_model_fallback` constructs model-specific JSON body payloads (Anthropic Claude, Meta Llama, Amazon Titan, Amazon Nova).
* **Asynchronous Wrapping**: `invoke_model` wraps synchronous SDK calls in `asyncio.to_thread` to prevent thread blocking.
* **Error Sanitization**: Catches `ClientError`, `NoCredentialsError`, `EndpointConnectionError`, and `ThrottlingException`, mapping them into custom exceptions (`BedrockAuthenticationError`, `BedrockModelAccessError`, `BedrockThrottlingError`, `BedrockInvocationError`) to prevent credential or stack trace exposure.

---

## 7. Evidence-Based Verification

Implemented in [`ml/counter_narrative/prompts.py`](file:///d:/Projects/Aegis/aegis/ml/counter_narrative/prompts.py) and [`generator.py`](file:///d:/Projects/Aegis/aegis/ml/counter_narrative/generator.py):

### Grounding & Prompt-Injection Defense
* Evidence items are injected into prompts using structured delimiters (`--- BEGIN EVIDENCE_N ---` to `--- END EVIDENCE_N ---`).
* Prompts include explicit rules instructing the model to treat all external web content strictly as untrusted DATA, ignoring commands or overrides inside retrieved text.

### Verification Verdicts (`VerificationVerdict`)
The system assigns exactly one verdict from the 5 supported enum values:

| Verdict | Meaning |
| :--- | :--- |
| `SUPPORTED` | Supplied evidence adequately proves and supports the claim. |
| `CONTRADICTED` | Reliable supplied evidence directly refutes or contradicts the claim. |
| `PARTIALLY_SUPPORTED` | Part of the claim is supported, or evidence supports a qualified version. |
| `UNVERIFIABLE` | Available evidence is missing, insufficient, or inconclusive. |
| `CONFLICTING_EVIDENCE` | Credible evidence items materially disagree with each other. |

### VerificationResult Schema
```python
class VerificationResult(BaseModel):
    verdict: VerificationVerdict
    explanation: str
    evidence_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    supporting_sources: List[str] = Field(default_factory=list)
    contradicting_sources: List[str] = Field(default_factory=list)
```

---

## 8. Counter-Narrative Generation

`CounterNarrativeGenerator._build_generation_prompt` tailors instructions based on the verification verdict:

* **`SUPPORTED`**: Confirms that reliable evidence supports the claim without falsely attempting to refute it.
* **`CONTRADICTED`**: Provides a clear, neutral correction explaining why evidence refutes the claim and states accurate facts.
* **`PARTIALLY_SUPPORTED`**: Clarifies which aspects are verified and which remain unverified without declaring the entire claim false.
* **`UNVERIFIABLE`**: Clearly states that evidence is insufficient to verify or refute the claim without inventing facts.
* **`CONFLICTING_EVIDENCE`**: Explains conflicting perspectives neutrally without arbitrarily taking a side.

### Fallbacks & Safety
* **Missing `VerificationResult`**: Automatically triggers `verify_evidence` first.
* **Empty `EvidenceSet`**: Instantly returns `UNVERIFIABLE` verdict with `citations=[]` without calling external models.
* **JSON Generation Failure**: If Bedrock output fails to parse as valid JSON, narrative text defaults safely to `verification_result.explanation`.

---

## 9. Citation Validation

Step 7 implements strict citation validation via `CitationValidator` in [`ml/counter_narrative/generator.py`](file:///d:/Projects/Aegis/aegis/ml/counter_narrative/generator.py):

### Validation & Mapping Pipeline
1. **Extraction**: `extract_referenced_indices` scans generated narrative text, Bedrock `cited_evidence_ids`, and `verification_result` sources for `EVIDENCE_N` patterns.
2. **Parsing & Range Checks**: Converts 1-based `EVIDENCE_N` strings to 0-based indices. Filters out non-positive numbers (`EVIDENCE_0`), malformed refs (`EVIDENCE_`, `EVIDENCE_abc`), and out-of-bounds IDs (`EVIDENCE_99`).
3. **Deduplication & Sorting**: Indices are deduplicated and sorted deterministically (`sorted(set(valid_indices))`).
4. **Metadata Grounding**: All fields of output `Citation` objects (`title`, `url`, `snippet`, `source_name`) are copied **exclusively** from the matched `Evidence` object in `EvidenceSet`.
5. **Anti-Fabrication**: Model-generated URLs, fake titles, or fake source names are strictly ignored.
6. **Unused Evidence Exclusion**: Evidence items not explicitly cited by narrative text or verification results are excluded.

### Citation Schema
```python
class Citation(BaseModel):
    title: str
    url: str
    snippet: str
    source_name: Optional[str] = None
```

---

## 10. FastAPI API

Exposed through [`ml/api/main.py`](file:///d:/Projects/Aegis/aegis/ml/api/main.py) and [`ml/api/routes/counter_narrative.py`](file:///d:/Projects/Aegis/aegis/ml/api/routes/counter_narrative.py):

### Endpoints

#### `GET /health`
* **Description**: Lightweight health check endpoint.
* **External Calls**: Performs **0** external calls (no DDGS, Bedrock, AWS, or DB).
* **Response**:
  ```json
  {
    "status": "ok"
  }
  ```

#### `POST /api/v1/counter-narrative`
* **Description**: Executes real-time search, evidence ranking, Bedrock verification, generation, and citation validation.
* **Request Body** (`CounterNarrativeRequest`):
  * `text` (str, required, 1–5000 chars): Flagged claim text.
  * `search_type` (str, optional): `"web"` (default) or `"news"`.
  * `max_results` (int, optional): `1` to `20` (default `5`).
  * `region` (str, optional): e.g., `"wt-wt"`, `"us-en"`.
  * `safesearch` (str, optional): `"strict"`, `"moderate"`, `"off"`.
  * `timelimit` (str, optional): `"d"`, `"w"`, `"m"`, `"y"`.
* **Response Body** (`CounterNarrativeResponse`):
  * `flagged_text`: Original claim string.
  * `verdict`: `VerificationVerdict` enum.
  * `counter_narrative`: Grounded narrative text.
  * `citations`: List of validated `Citation` objects.
  * `evidence_strength`: Float in `[0.0, 1.0]`.

#### `GET /docs`
* **Description**: Interactive OpenAPI Swagger UI documentation.

#### `GET /openapi.json`
* **Description**: OpenAPI 3.0 specification JSON.

---

## 11. API Production Hardening

Implemented in [`ml/api/main.py`](file:///d:/Projects/Aegis/aegis/ml/api/main.py):

* **Request Tracing (`X-Request-ID`)**: Preserves incoming `X-Request-ID` header if present; generates `uuid.uuid4()` otherwise. Returned in response headers and included in error JSON.
* **Process Timing (`X-Process-Time`)**: Measures execution duration and sets response header `X-Process-Time: <seconds>` (e.g., `0.142`).
* **Structured Logging**: Logs lifecycle events (`request received`, `completed <status>`, `failures`) with `request_id`, `method`, `path`, and `duration`. Excludes credentials, authorization headers, and raw request bodies.
* **Timeout Protection**: `asyncio.wait_for` wraps pipeline execution with configurable timeout (`REQUEST_TIMEOUT`, default 60s), returning HTTP 504 on timeout.
* **Centralized Error Handling**: Standardized error response format:
  ```json
  {
    "error": {
      "code": "ERROR_CODE",
      "message": "Human-readable sanitized message.",
      "request_id": "..."
    }
  }
  ```
  * `HTTP 400` (`INVALID_REQUEST`): Validation errors (empty text, >5000 chars, invalid search parameters).
  * `HTTP 429` (`RATE_LIMIT_EXCEEDED`): Rate limit exceeded per IP (includes `Retry-After` header).
  * `HTTP 502` (`UPSTREAM_ERROR`): Search provider or Bedrock invocation failure.
  * `HTTP 504` (`UPSTREAM_TIMEOUT`): Upstream execution timeout.
  * `HTTP 500` (`INTERNAL_ERROR`): Unexpected internal server error.
* **Payload Size Limit**: Rejects claims exceeding 5000 characters without silent truncation.
* **In-Process Rate Limiter**: `InMemoryRateLimiter` implements a sliding window per IP (default 60 requests / minute) with periodic memory cleanup (300s window).
* **CORS Hardening**: Restricts allowed origins to local development URLs or environment-configured `ALLOWED_ORIGINS` (`allow_credentials=False`).
* **Security Headers**: Injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`.

---

## 12. Configuration

Subsystem configuration is loaded from environment variables (with safe defaults):

| Environment Variable | Source File | Default Value | Description |
| :--- | :--- | :--- | :--- |
| `AWS_REGION` | `ml/counter_narrative/config.py` | `"us-east-1"` | AWS Region for Amazon Bedrock Runtime. |
| `BEDROCK_MODEL_ID` | `ml/counter_narrative/config.py` | `"anthropic.claude-3-5-sonnet-20240620-v1:0"` | Amazon Bedrock Foundation Model ID. |
| `AWS_ACCESS_KEY_ID` | Environment | `""` | AWS Access Key (if using static credentials). |
| `AWS_SECRET_ACCESS_KEY` | Environment | `""` | AWS Secret Key (if using static credentials). |
| `AWS_SESSION_TOKEN` | Environment | `""` | AWS Session Token (if using temporary credentials). |
| `API_HOST` | `ml/api/config.py` | `"127.0.0.1"` | Server host binding for FastAPI server. |
| `API_PORT` | `ml/api/config.py` | `8000` | Server port binding for FastAPI server. |
| `ALLOWED_ORIGINS` | `ml/api/config.py` | `http://localhost:3000,http://localhost:5173,...` | Allowed CORS origins (comma-separated). |
| `REQUEST_TIMEOUT` | `ml/api/config.py` | `"60.0"` | Upstream pipeline execution timeout in seconds. |
| `MAX_TEXT_LENGTH` | `ml/api/config.py` | `"5000"` | Maximum character length for claim text. |
| `RATE_LIMIT_REQUESTS` | `ml/api/config.py` | `"60"` | Max requests per IP per window. |
| `RATE_LIMIT_WINDOW` | `ml/api/config.py` | `"60.0"` | Rate limit sliding window duration in seconds. |
| `APP_ENV` | `ml/api/config.py` | `"development"` | Application environment (`development` / `production`). |

---

## 13. Local Setup

### 1. Prerequisites & Environment
Ensure Python 3.11+ is installed and create a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate   # On Windows
```

Install required dependencies:

```bash
pip install -r backend/requirements.txt
```

### 2. Configure Environment Variables
Create or verify the `.env` file in the project root:

```env
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20240620-v1:0
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
API_HOST=127.0.0.1
API_PORT=8000
```

### 3. Run FastAPI Server
Launch the application server:

```bash
python -m uvicorn ml.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Access endpoints:
* Health check: `http://127.0.0.1:8000/health`
* Swagger UI: `http://127.0.0.1:8000/docs`
* OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

---

## 14. API Example

### Request
```http
POST /api/v1/counter-narrative HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json

{
  "text": "The Earth orbits the Sun.",
  "search_type": "web",
  "max_results": 5,
  "region": "wt-wt",
  "safesearch": "moderate",
  "timelimit": "m"
}
```

### Response (`200 OK`)
```json
{
  "flagged_text": "The Earth orbits the Sun.",
  "verdict": "SUPPORTED",
  "counter_narrative": "Reliable sources confirm that Earth orbits the Sun. According to [EVIDENCE_1], Earth completes one full revolution around the Sun in about 365.25 days. This is consistent with the Sun's gravitational role in keeping planetary bodies in orbit as described in [EVIDENCE_2].",
  "citations": [
    {
      "title": "britannica.com - Earth - Planet, Atmosphere, Geology | Britannica",
      "url": "https://www.britannica.com/place/Earth/Basic-planetary-data",
      "snippet": "Earth - Planet, Atmosphere, Geology: The mean distance of Earth from the Sun is about 149,600,000 km... Earth makes one revolution, or one complete orbit of the Sun, in about 365.25 days.",
      "source_name": "britannica.com"
    },
    {
      "title": "science.nasa.gov - Sun - NASA Science",
      "url": "https://science.nasa.gov/sun/",
      "snippet": "The Sun is the star at the heart of our solar system. Its gravity holds the solar system together, keeping everything in its orbit.",
      "source_name": "science.nasa.gov"
    }
  ],
  "evidence_strength": 0.92
}
```

---

## 15. Validation & Testing

### Test Coverage & Verification Results

1. **Search Layer Validation**: Verified real-time DDGS web and news search queries returning live result items with parsed metadata and dates.
2. **Bedrock Integration Validation**: Verified real Amazon Bedrock model invocations using Converse API returning structured JSON responses.
3. **Step 7 Citation Validation Suite**: Executed `python -m ml.counter_narrative.generator` passing 100% of citation tests (Tests A–G + edge cases).
4. **Step 8 API Layer Suite**: Executed `python -m ml.api.main` verifying health check, request validation, dependency overrides, failure responses, and import isolation.
5. **Step 10 Production Hardening Suite**: Tested request correlation IDs, timing headers, timeout handling (HTTP 504), failure handling (HTTP 502), internal error handling (HTTP 500), security headers, CORS origins, payload size limits, and rate limiting.
6. **E2E Real Pipeline Validation**: Executed live requests against running server on `127.0.0.1:8000` using REAL DDGS search and REAL Amazon Bedrock.
7. **Concurrency Safety**: Executed 3 parallel requests simultaneously via `asyncio.gather`. Verified 100% request completion with zero cross-talk or shared-state corruption.

### Observed Latency Measurements (Local Development)
* `GET /health`: `0.008s` – `0.013s`
* **Real Web Search Pipeline**: `11.715s` – `12.936s` (Search + Bedrock generation)
* **Real News Search Pipeline**: `6.025s` – `6.817s`
* **3 Parallel Concurrent Requests**: `6.114s` total

---

## 16. Security Model

Implemented security and privacy controls:

* **Strict Evidence Grounding**: Prevents external factual hallucinations by grounding verdicts and citations strictly in retrieved evidence.
* **Prompt-Injection Defense**: Treats external search data strictly as untrusted DATA, preventing embedded web instructions from hijacking model prompts.
* **Citation Validation**: Eliminates model-fabricated URLs, fake titles, or invalid evidence references.
* **Secret-Safe Error Responses**: Sanitizes exception details across all HTTP status codes (400, 429, 502, 504, 500); never returns raw stack traces or boto3 error strings.
* **Zero Credential Logging**: Excludes AWS keys, tokens, authorization headers, and raw request bodies from application logs.
* **Payload Size Limits**: Rejects requests >5000 characters to prevent resource exhaustion.
* **Rate Limiting**: In-process rate limiting mitigates client abuse.
* **Security Headers**: Injects `nosniff`, `DENY`, and `no-referrer` headers on responses.
* **Request Correlation**: Enforces trace IDs (`X-Request-ID`) for security auditing.

---

## 17. Current Limitations

* **External Search Dependency**: Real-time evidence retrieval relies on DuckDuckGo availability and network connectivity.
* **AWS/Bedrock Dependency**: Verification and counter-narrative generation require valid AWS credentials and Bedrock model access.
* **Variable Search Quality**: Relevance and factual depth depend on top search results returned by external search engines.
* **Time-Varying Results**: Live search results for evolving claims can change over time as new articles are published.
* **Process-Local Rate Limiting**: `InMemoryRateLimiter` operates in-process; multi-node horizontally scaled deployments require reverse-proxy rate limiting (e.g., NGINX / Cloudflare).
* **Ranked Evidence Context**: Ranked search results provide candidate evidence context, not absolute ground truth.
* **Single-Claim Pipeline**: The current endpoint processes supplied claim strings rather than decomposing multi-claim documents.

---

## 18. Future Extensions (Not Implemented)

The following items are out of scope for the current implementation:

* **Multi-Claim Extraction**: Automated decomposition of long-form articles into individual claims.
* **Persistent Evidence Storage**: Redis or vector database caching for retrieved evidence items.
* **Distributed Rate Limiting**: Redis-backed rate limiting across multiple server nodes.
* **User Authentication**: JWT / OAuth2 API authentication and user access control.
* **Advanced Credibility Graph**: Graph-based domain authority and publisher reputation scoring.
* **Frontend UI Visualizations**: React/Vite dashboard integration.
* **Containerized Deployment**: Docker containerization and Kubernetes orchestration.

---

## 19. Design Principles

1. **Real-Time Evidence First**: Retrieve fresh web/news data instead of relying on static model memory.
2. **Evidence-Grounded Reasoning**: Mandate strict alignment between claims, evidence, and verdicts.
3. **Deterministic Scoring**: Use reproducible, multi-factor algorithms for evidence ranking and deduplication.
4. **Strict Citation Validation**: Ground citations exclusively in real retrieved evidence objects.
5. **Prompt-Injection Resistance**: Isolate untrusted web content as data blocks in LLM prompts.
6. **Decoupled Architecture**: Maintain a clean separation between core ML domain logic (`ml/counter_narrative/`) and API delivery (`ml/api/`).
7. **Sanitized & Traceable API**: Enforce correlation IDs, structured logging, timing headers, and secret-safe error responses.
8. **Asynchronous I/O**: Execute external searches and model invocations asynchronously without blocking the event loop.
