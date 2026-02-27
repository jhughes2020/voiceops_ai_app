from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..services.analyzer import analyze_cube_log


router = APIRouter(tags=["analyze"])


class AnalyzeRequest(BaseModel):
    log_text: str = Field(..., description="Raw Cisco CUBE log output pasted by the user")
    context: str | None = Field(
        default=None,
        description="Optional context about the environment (e.g., CUCM/Webex/ITSP, dial plan expectations)",
        max_length=4000,
    )


class AnalyzeResponse(BaseModel):
    summary: str
    why_this_happens: str
    likely_causes: list[str]
    recommended_fixes: list[str]
    suggested_commands: list[str]
    confidence: str
    used_llm: bool


@router.post("/analyze/cube-log", response_model=AnalyzeResponse)
def analyze_cube_log_endpoint(payload: AnalyzeRequest) -> AnalyzeResponse:
    log_text = (payload.log_text or "").strip()
    if not log_text:
        raise HTTPException(status_code=400, detail="log_text is required")

    result = analyze_cube_log(log_text=log_text, context=payload.context)
    return AnalyzeResponse(**result)
