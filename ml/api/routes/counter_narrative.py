import asyncio
import logging
from typing import Optional

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from ml.api.config import api_config
from ml.api.schemas import (CounterNarrativeRequest, CounterNarrativeResponse,
                            ErrorResponse)
from ml.counter_narrative.bedrock_client import BedrockError
from ml.counter_narrative.evidence import prepare_evidence
from ml.counter_narrative.generator import CounterNarrativeGenerator
from ml.counter_narrative.search import BaseSearchProvider, DDGSSearchProvider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Counter-Narrative"])


def get_search_provider() -> BaseSearchProvider:
    return DDGSSearchProvider()


def get_generator() -> CounterNarrativeGenerator:
    return CounterNarrativeGenerator()


async def _execute_pipeline(
    request: CounterNarrativeRequest,
    search_provider: BaseSearchProvider,
    generator: CounterNarrativeGenerator,
):
    search_type = (
        request.search_type.value
        if hasattr(request.search_type, "value")
        else str(request.search_type)
    )
    search_results = await search_provider.search(
        query=request.text,
        max_results=request.max_results or 5,
        search_type=search_type,
        region=request.region,
        safesearch=request.safesearch,
        timelimit=request.timelimit,
    )

    evidence_set = prepare_evidence(
        results=search_results,
        claim=request.text,
        max_items=request.max_results,
    )

    result = await generator.generate_counter_narrative(
        flagged_text=request.text,
        retrieved_evidence=evidence_set,
    )
    return result


@router.post(
    "/counter-narrative",
    response_model=CounterNarrativeResponse,
    responses={
        400: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def generate_counter_narrative(
    request: CounterNarrativeRequest,
    raw_request: Request,
    search_provider: BaseSearchProvider = Depends(get_search_provider),
    generator: CounterNarrativeGenerator = Depends(get_generator),
):
    request_id: Optional[str] = getattr(raw_request.state, "request_id", None)

    try:
        result = await asyncio.wait_for(
            _execute_pipeline(request, search_provider, generator),
            timeout=api_config.request_timeout,
        )

        return CounterNarrativeResponse(
            flagged_text=request.text,
            verdict=result.verdict,
            counter_narrative=result.counter_narrative,
            citations=result.citations,
            evidence_strength=result.evidence_strength,
        )

    except asyncio.TimeoutError:
        logger.warning("[%s] Upstream operation timed out.", request_id)
        return JSONResponse(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            content={
                "error": {
                    "code": "UPSTREAM_TIMEOUT",
                    "message": "Upstream service timed out.",
                    "request_id": request_id,
                }
            },
        )
    except BedrockError as exc:
        logger.error("[%s] Bedrock failure: %s", request_id, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={
                "error": {
                    "code": "UPSTREAM_ERROR",
                    "message": "Unable to retrieve evidence or generate the response.",
                    "request_id": request_id,
                }
            },
        )
    except Exception as exc:
        logger.error("[%s] Upstream failure: %s", request_id, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={
                "error": {
                    "code": "UPSTREAM_ERROR",
                    "message": "Unable to retrieve evidence or generate the response.",
                    "request_id": request_id,
                }
            },
        )
