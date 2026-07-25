from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ml.api.routes.counter_narrative import router as counter_narrative_router

app = FastAPI(
    title="AEGIS Counter-Narrative API",
    version="1.0.0",
    description="Real-time evidence verification and evidence-grounded counter-narrative generation pipeline for the AEGIS platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    msg = errors[0].get("msg", "Invalid request data.") if errors else "Invalid request data."
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "code": "INVALID_REQUEST",
                "message": msg,
            }
        },
    )


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}


app.include_router(counter_narrative_router)


def _run_api_tests() -> None:
    from fastapi.testclient import TestClient
    from ml.api.routes.counter_narrative import get_generator, get_search_provider
    from ml.counter_narrative.bedrock_client import BedrockInvocationError
    from ml.counter_narrative.schemas import (
        Citation,
        CounterNarrativeResult,
        SearchResult,
        VerificationVerdict,
    )

    client = TestClient(app)

    # Test A: GET /health -> 200 {"status": "ok"}
    res_a = client.get("/health")
    assert res_a.status_code == 200, f"Test A failed status: {res_a.status_code}"
    assert res_a.json() == {"status": "ok"}, f"Test A failed body: {res_a.json()}"

    # Test B: POST /api/v1/counter-narrative with empty text -> 400/422 validation response
    res_b = client.post("/api/v1/counter-narrative", json={"text": "   "})
    assert res_b.status_code in (400, 422), f"Test B failed status: {res_b.status_code}"
    assert "error" in res_b.json(), f"Test B failed body: {res_b.json()}"

    # Test C: POST with valid text and mocked search/generator -> Success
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
        async def generate_counter_narrative(self, flagged_text: str, retrieved_evidence=None):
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

    app.dependency_overrides[get_search_provider] = lambda: DummySearchProvider()
    app.dependency_overrides[get_generator] = lambda: DummyGenerator()

    res_c = client.post(
        "/api/v1/counter-narrative",
        json={"text": "Earth orbits the sun", "search_type": "web", "max_results": 5},
    )
    assert res_c.status_code == 200, f"Test C failed status: {res_c.status_code}"
    body_c = res_c.json()
    assert body_c["flagged_text"] == "Earth orbits the sun"
    assert body_c["verdict"] == "SUPPORTED"
    assert body_c["counter_narrative"] == "Confirmed by evidence."
    assert len(body_c["citations"]) == 1
    assert body_c["citations"][0]["url"] == "https://example.com/facts"

    # Test D: Mock search provider failure -> 502 UPSTREAM_ERROR
    class FailingSearchProvider:
        async def search(self, query: str, **kwargs):
            raise RuntimeError("DDGS network timeout")

    app.dependency_overrides[get_search_provider] = lambda: FailingSearchProvider()
    res_d = client.post("/api/v1/counter-narrative", json={"text": "Test claim"})
    assert res_d.status_code == 502, f"Test D failed status: {res_d.status_code}"
    assert res_d.json()["error"]["code"] == "UPSTREAM_ERROR"

    # Test E: Mock Bedrock failure -> 502 UPSTREAM_ERROR
    class FailingGenerator:
        async def generate_counter_narrative(self, flagged_text: str, retrieved_evidence=None):
            raise BedrockInvocationError("Bedrock connection timeout")

    app.dependency_overrides[get_search_provider] = lambda: DummySearchProvider()
    app.dependency_overrides[get_generator] = lambda: FailingGenerator()

    res_e = client.post("/api/v1/counter-narrative", json={"text": "Test claim"})
    assert res_e.status_code == 502, f"Test E failed status: {res_e.status_code}"
    assert res_e.json()["error"]["code"] == "UPSTREAM_ERROR"

    # Test F: Verify AWS credentials/secrets never appear in API responses
    for res in (res_a, res_b, res_c, res_d, res_e):
        text_repr = str(res.json()).lower()
        assert "aws_secret_access_key" not in text_repr
        assert "aws_access_key_id" not in text_repr
        assert "secret" not in text_repr

    # Clean dependency overrides
    app.dependency_overrides.clear()

    print("All API layer tests passed successfully.")


if __name__ == "__main__":
    _run_api_tests()
