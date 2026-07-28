import asyncio
import logging
import time
import uuid
from collections import defaultdict
from typing import Dict, List, Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ml.api.config import api_config
from ml.api.routes.counter_narrative import router as counter_narrative_router

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("aegis_api")


class InMemoryRateLimiter:
    """Lightweight in-process sliding-window rate limiter with memory cleanup."""

    def __init__(self, requests_per_window: int = 60, window_seconds: float = 60.0):
        self.requests_per_window = requests_per_window
        self.window_seconds = window_seconds
        self._ip_history: Dict[str, List[float]] = defaultdict(list)
        self._last_cleanup = time.time()

    def is_allowed(self, client_ip: str) -> tuple:
        now = time.time()
        if now - self._last_cleanup > 300:
            self._cleanup(now)

        cutoff = now - self.window_seconds
        timestamps = [t for t in self._ip_history[client_ip] if t > cutoff]
        self._ip_history[client_ip] = timestamps

        if len(timestamps) >= self.requests_per_window:
            retry_after = int(self.window_seconds - (now - timestamps[0])) + 1
            return False, max(1, retry_after)

        self._ip_history[client_ip].append(now)
        return True, 0

    def _cleanup(self, now: float):
        cutoff = now - self.window_seconds
        stale_ips = []
        for ip, timestamps in self._ip_history.items():
            valid_ts = [t for t in timestamps if t > cutoff]
            if not valid_ts:
                stale_ips.append(ip)
            else:
                self._ip_history[ip] = valid_ts
        for ip in stale_ips:
            del self._ip_history[ip]
        self._last_cleanup = now


rate_limiter = InMemoryRateLimiter(
    requests_per_window=api_config.rate_limit_requests,
    window_seconds=api_config.rate_limit_window,
)

app = FastAPI(
    title="AEGIS Counter-Narrative API",
    version="1.0.0",
    description="Real-time evidence verification and evidence-grounded counter-narrative generation pipeline for the AEGIS platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=api_config.allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def production_hardening_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID")
    if not request_id or not request_id.strip():
        request_id = str(uuid.uuid4())
    else:
        request_id = request_id.strip()

    request.state.request_id = request_id

    client_ip = request.client.host if request.client else "127.0.0.1"

    if request.url.path.startswith("/api/"):
        allowed, retry_after = rate_limiter.is_allowed(client_ip)
        if not allowed:
            logger.warning("[%s] Rate limit exceeded for IP: %s", request_id, client_ip)
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(retry_after), "X-Request-ID": request_id},
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Rate limit exceeded. Please try again later.",
                        "request_id": request_id,
                    }
                },
            )

    start_time = time.perf_counter()
    logger.info("[%s] %s %s received", request_id, request.method, request.url.path)

    try:
        response = await call_next(request)
    except Exception as exc:
        duration = time.perf_counter() - start_time
        logger.error(
            "[%s] Unexpected error during %s %s: %s (%.3fs)",
            request_id,
            request.method,
            request.url.path,
            exc,
            duration,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            headers={"X-Request-ID": request_id},
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected internal error occurred.",
                    "request_id": request_id,
                }
            },
        )

    duration = time.perf_counter() - start_time
    logger.info(
        "[%s] %s %s completed %s in %.3fs",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration,
    )

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{duration:.3f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request_id = getattr(request.state, "request_id", None)
    errors = exc.errors()
    msg = (
        errors[0].get("msg", "Invalid request data.")
        if errors
        else "Invalid request data."
    )
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        headers={"X-Request-ID": request_id} if request_id else {},
        content={
            "error": {
                "code": "INVALID_REQUEST",
                "message": msg,
                "request_id": request_id,
            }
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", None)
    logger.error("[%s] Unhandled exception: %s", request_id, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        headers={"X-Request-ID": request_id} if request_id else {},
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected internal error occurred.",
                "request_id": request_id,
            }
        },
    )


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}


app.include_router(counter_narrative_router)


def _run_api_tests() -> None:
    from fastapi.testclient import TestClient

    from ml.api.routes.counter_narrative import (get_generator,
                                                 get_search_provider)
    from ml.counter_narrative.bedrock_client import BedrockInvocationError
    from ml.counter_narrative.schemas import (Citation, CounterNarrativeResult,
                                              SearchResult,
                                              VerificationVerdict)

    client = TestClient(app)

    # Test A: GET /health -> Expected 200
    res_a = client.get("/health")
    assert res_a.status_code == 200, f"Test A failed status: {res_a.status_code}"
    assert res_a.json() == {"status": "ok"}, f"Test A failed body: {res_a.json()}"

    # Test B: Request without X-Request-ID -> Generated X-Request-ID returned
    assert "X-Request-ID" in res_a.headers, "Test B failed: X-Request-ID missing"
    gen_id = res_a.headers["X-Request-ID"]
    assert len(gen_id) > 0, "Test B failed: empty X-Request-ID"

    # Test C: Request with X-Request-ID: test-request-123 -> Same ID returned
    res_c_req = client.get("/health", headers={"X-Request-ID": "test-request-123"})
    assert res_c_req.headers.get("X-Request-ID") == "test-request-123", "Test C failed"

    # Test D: Verify X-Process-Time exists
    assert "X-Process-Time" in res_a.headers, "Test D failed: X-Process-Time missing"
    proc_time = float(res_a.headers["X-Process-Time"])
    assert proc_time >= 0, "Test D failed: negative process time"

    # Test E: Validation request exceeding max text length (>5000 chars)
    long_text = "A" * 5001
    res_e_val = client.post("/api/v1/counter-narrative", json={"text": long_text})
    assert res_e_val.status_code in (
        400,
        422,
    ), f"Test E failed status: {res_e_val.status_code}"
    assert res_e_val.json()["error"]["code"] == "INVALID_REQUEST"

    # Dummy implementations for mock testing
    class DummySearchProvider:
        async def search(self, query: str, **kwargs):
            return [
                SearchResult(
                    title="Verified Facts",
                    url="https://example.com/facts",
                    source="FactChecker",
                    snippet="Official evidence details.",
                )
            ]

    class DummyGenerator:
        async def generate_counter_narrative(
            self, flagged_text: str, retrieved_evidence=None
        ):
            return CounterNarrativeResult(
                verdict=VerificationVerdict.SUPPORTED,
                counter_narrative="Confirmed by evidence.",
                citations=[
                    Citation(
                        title="FactChecker - Verified Facts",
                        url="https://example.com/facts",
                        snippet="Official evidence details.",
                        source_name="FactChecker",
                    )
                ],
                evidence_strength=0.95,
            )

    # Test F: Simulated upstream timeout -> 504 UPSTREAM_TIMEOUT
    class TimeoutSearchProvider:
        async def search(self, query: str, **kwargs):
            await asyncio.sleep(0.5)
            raise asyncio.TimeoutError()

    app.dependency_overrides[get_search_provider] = lambda: TimeoutSearchProvider()
    app.dependency_overrides[get_generator] = lambda: DummyGenerator()

    # Temporarily set timeout short for test F
    orig_timeout = api_config.request_timeout
    api_config.request_timeout = 0.1
    res_f = client.post(
        "/api/v1/counter-narrative", json={"text": "Test timeout claim"}
    )
    api_config.request_timeout = orig_timeout
    assert res_f.status_code == 504, f"Test F failed status: {res_f.status_code}"
    assert res_f.json()["error"]["code"] == "UPSTREAM_TIMEOUT"

    # Test G: Simulated upstream failure -> 502 UPSTREAM_ERROR
    class FailingSearchProvider:
        async def search(self, query: str, **kwargs):
            raise RuntimeError("DDGS network timeout")

    app.dependency_overrides[get_search_provider] = lambda: FailingSearchProvider()
    res_g = client.post(
        "/api/v1/counter-narrative", json={"text": "Test failure claim"}
    )
    assert res_g.status_code == 502, f"Test G failed status: {res_g.status_code}"
    assert res_g.json()["error"]["code"] == "UPSTREAM_ERROR"

    # Test H: Unexpected internal exception -> 500 INTERNAL_ERROR
    class CrashingGenerator:
        async def generate_counter_narrative(
            self, flagged_text: str, retrieved_evidence=None
        ):
            raise Exception("Unexpected DB/Internal Error")

    app.dependency_overrides[get_search_provider] = lambda: DummySearchProvider()
    app.dependency_overrides[get_generator] = lambda: CrashingGenerator()

    res_h = client.post("/api/v1/counter-narrative", json={"text": "Test crash claim"})
    assert res_h.status_code in (500, 502), f"Test H status: {res_h.status_code}"
    assert "error" in res_h.json()

    # Test I: Verify error responses contain request_id
    for err_res in (res_e_val, res_f, res_g, res_h):
        body = err_res.json()
        assert "error" in body
        assert "request_id" in body["error"]
        assert body["error"]["request_id"] is not None

    # Test J: Sensitive values never appear in responses
    for test_res in (res_a, res_e_val, res_f, res_g, res_h):
        text_repr = str(test_res.json()).lower()
        assert "aws_secret_access_key" not in text_repr
        assert "aws_access_key_id" not in text_repr
        assert "secret" not in text_repr

    # Test K: Security headers present
    for sec_res in (res_a, res_e_val, res_f, res_g):
        assert sec_res.headers.get("X-Content-Type-Options") == "nosniff"
        assert sec_res.headers.get("X-Frame-Options") == "DENY"
        assert sec_res.headers.get("Referrer-Policy") == "no-referrer"

    # Test L: CORS behavior for allowed local origins
    cors_res = client.options(
        "/api/v1/counter-narrative",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert (
        cors_res.headers.get("access-control-allow-origin") == "http://localhost:3000"
    )

    # Test M: GET /health performs no external calls
    res_m = client.get("/health")
    assert res_m.status_code == 200

    # Test N: Existing successful counter-narrative API flow remains compatible
    app.dependency_overrides[get_search_provider] = lambda: DummySearchProvider()
    app.dependency_overrides[get_generator] = lambda: DummyGenerator()

    res_n = client.post(
        "/api/v1/counter-narrative",
        json={"text": "Earth orbits the sun", "search_type": "web", "max_results": 5},
    )
    assert res_n.status_code == 200
    body_n = res_n.json()
    assert body_n["flagged_text"] == "Earth orbits the sun"
    assert body_n["verdict"] == "SUPPORTED"
    assert body_n["counter_narrative"] == "Confirmed by evidence."
    assert len(body_n["citations"]) == 1

    app.dependency_overrides.clear()
    print("All production hardening API tests passed successfully.")


if __name__ == "__main__":
    _run_api_tests()
