"""Agent 1: Copywriter implementation."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import get_settings
from app.prompts.copywriter_prompt import (
    COPYWRITER_SYSTEM_PROMPT,
    build_copywriter_user_prompt,
)
from app.services.llm_client import LLMError, call_llm_json


@dataclass
class CopywriterOutput:
    headlines: list[str]
    descriptions: list[str]


def run_copywriter(
    brief: dict[str, str],
    *,
    needed_count: int = 20,
    existing_headlines: list[str] | None = None,
    include_descriptions: bool = True,
) -> CopywriterOutput:
    """Call the Copywriter Agent using a higher temperature for creative variety."""
    settings = get_settings()
    user_prompt = build_copywriter_user_prompt(
        brief,
        needed_count=needed_count,
        existing_headlines=existing_headlines,
        include_descriptions=include_descriptions,
    )

    data = call_llm_json(
        agent_name="copywriter",
        system_prompt=COPYWRITER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=settings.llm_temperature_copywriter,
    )

    raw_headlines = data.get("headlines")
    if not isinstance(raw_headlines, list):
        raise LLMError("copywriter", "Response missing 'headlines' list.")

    headlines = [str(item) for item in raw_headlines if item is not None]

    raw_descriptions = data.get("descriptions", [])
    descriptions = (
        [str(item) for item in raw_descriptions if item is not None]
        if isinstance(raw_descriptions, list)
        else []
    )

    if not headlines:
        raise LLMError("copywriter", "Copywriter returned an empty list of headlines.")

    return CopywriterOutput(headlines=headlines, descriptions=descriptions)
