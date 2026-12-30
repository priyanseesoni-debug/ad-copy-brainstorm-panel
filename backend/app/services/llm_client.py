"""Configurable LLM API client (Google Gemini REST API) with structured JSON parsing."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """Raised when an LLM request fails or returns unusable output."""

    def __init__(self, agent_name: str, message: str) -> None:
        self.agent_name = agent_name
        super().__init__(f"[{agent_name}] {message}")


def _extract_json(raw_text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from model output, stripping code fences if present."""
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("Model returned empty text.")

    # Strip ```json ... ``` fences if model wrapped the JSON
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fence_match:
        text = fence_match.group(1)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No valid JSON object found in model output.")
        parsed = json.loads(text[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("Expected top-level JSON object from model output.")
    return parsed


def call_llm_json(
    *,
    agent_name: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    timeout_seconds: float = 60.0,
) -> dict[str, Any]:
    """Call the configured Gemini model and return the parsed JSON dictionary."""
    settings = get_settings()
    api_key = settings.llm_api_key.strip()
    model = settings.llm_model.strip() or "gemini-3.5-flash-lite"

    if not api_key or api_key == "your_gemini_api_key_here":
        raise LLMError(
            agent_name,
            "LLM_API_KEY is missing or still set to the placeholder value. "
            "Configure a valid Gemini API key in your .env file.",
        )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
        },
    }

    response: httpx.Response | None = None
    max_attempts = 3
    for attempt in range(max_attempts):
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                response = client.post(
                    url,
                    params={"key": api_key},
                    json=payload,
                )
        except httpx.TimeoutException as exc:
            if attempt < max_attempts - 1:
                time.sleep(2 * (attempt + 1))
                continue
            raise LLMError(agent_name, f"Request to Gemini model '{model}' timed out.") from exc
        except httpx.HTTPError as exc:
            raise LLMError(agent_name, f"Network error calling Gemini API: {exc}") from exc

        if response.status_code in (429, 503) and attempt < max_attempts - 1:
            wait_s = 2 * (attempt + 1)
            logger.warning(
                "Gemini returned HTTP %s for %s (attempt %s/%s); retrying in %ss.",
                response.status_code,
                agent_name,
                attempt + 1,
                max_attempts,
                wait_s,
            )
            time.sleep(wait_s)
            continue
        break

    assert response is not None

    if response.status_code >= 400:
        detail = response.text[:300]
        raise LLMError(
            agent_name,
            f"Gemini API returned HTTP {response.status_code}: {detail}",
        )

    try:
        body = response.json()
        candidates = body.get("candidates") or []
        if not candidates:
            block_reason = body.get("promptFeedback", {}).get("blockReason", "no candidates")
            raise LLMError(agent_name, f"Gemini returned no candidates ({block_reason}).")
        parts = candidates[0].get("content", {}).get("parts") or []
        raw_text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
        return _extract_json(raw_text)
    except LLMError:
        raise
    except (KeyError, ValueError, TypeError) as exc:
        logger.warning("Failed to parse LLM JSON for %s: %s", agent_name, exc)
        raise LLMError(agent_name, f"Invalid structured JSON response: {exc}") from exc
