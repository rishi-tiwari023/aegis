import asyncio
from typing import List

from fastapi import APIRouter, Request

from app.core.limiter import limiter
from app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    BatchAnalyzeRequest,
    BatchAnalyzeResponseItem,
)

router = APIRouter(tags=["Detection"])


# Simulate analysis for now, real ML integration comes in Task 2
async def _process_analysis(text: str, options) -> AnalyzeResponse:
    # Dummy logic to simulate latency and result
    await asyncio.sleep(0.1)
    return AnalyzeResponse(
        risk_score=0.05,
        label="SAFE",
        confidence=0.98,
        intent="informative",
        explanation={"detail": "Simulated safe text analysis"},
    )


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="Analyze a single text for threats",
)
@limiter.limit("60/minute")
async def analyze_text(request: Request, payload: AnalyzeRequest):
    """
    Analyzes a single text string for potential threats.
    Requires minimum 10 characters and maximum 10,000 characters.
    """
    result = await _process_analysis(payload.text, payload.options)
    return result


@router.post(
    "/batch-analyze",
    response_model=List[BatchAnalyzeResponseItem],
    summary="Analyze multiple texts for threats in batch",
)
@limiter.limit("60/minute")
async def batch_analyze_text(request: Request, payload: BatchAnalyzeRequest):
    """
    Analyzes a batch of texts concurrently.
    Accepts up to 50 texts per request.
    """

    async def _process_item(text: str) -> BatchAnalyzeResponseItem:
        try:
            res = await _process_analysis(text, payload.options)
            return BatchAnalyzeResponseItem(success=True, result=res)
        except Exception as e:
            # In a real scenario, you'd log the error here
            return BatchAnalyzeResponseItem(
                success=False,
                error=str(e),
                code="PROCESSING_ERROR",
                details={"text_preview": text[:50]},
            )

    results = await asyncio.gather(*(_process_item(t) for t in payload.texts))
    return list(results)
