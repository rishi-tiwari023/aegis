import asyncio
from typing import Dict

from fastapi import APIRouter, BackgroundTasks

from app.schemas.tasks import TaskStatusResponse
from app.schemas.verification import CounterNarrativeRequest, VerifyRequest
from app.services.task_service import task_service

router = APIRouter()


async def mock_verify_logic(claim: str) -> Dict:
    # Mock LLM processing time
    await asyncio.sleep(2)
    return {
        "verdict": "PARTIALLY_TRUE",
        "confidence": 0.85,
        "evidence": [
            {"text": "Found some supporting info", "source_id": "doc1"}
        ],
        "sources": [{"id": "doc1", "url": "https://example.com"}],
    }


async def mock_counter_narrative_logic(text: str, tone: str) -> Dict:
    await asyncio.sleep(3)
    return {
        "counter_narrative": f"Here is a {tone} counter narrative to the text.",
        "citations": [{"id": "doc2", "url": "https://example.com/2"}],
        "evidence_strength": 0.92,
    }


@router.post("/verify", response_model=TaskStatusResponse)
async def verify_claim(
    request: VerifyRequest, background_tasks: BackgroundTasks
):
    """
    Submits a claim for verification. This is an async operation that returns a task_id.
    Poll the /tasks/{task_id} endpoint to get the result.
    """
    task_id = task_service.create_task()
    background_tasks.add_task(
        task_service.run_task_async, task_id, mock_verify_logic, request.claim
    )
    return task_service.get_task(task_id)


@router.post("/counter-narrative", response_model=TaskStatusResponse)
async def generate_counter_narrative(
    request: CounterNarrativeRequest, background_tasks: BackgroundTasks
):
    """
    Submits flagged text to generate a counter-narrative. Returns a task_id.
    Poll the /tasks/{task_id} endpoint to get the result.
    """
    task_id = task_service.create_task()
    background_tasks.add_task(
        task_service.run_task_async,
        task_id,
        mock_counter_narrative_logic,
        request.flagged_text,
        request.tone,
    )
    return task_service.get_task(task_id)
