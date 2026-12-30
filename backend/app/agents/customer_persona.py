"""Agent 2: Customer Persona implementation."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import get_settings
from app.prompts.customer_prompt import (
    CUSTOMER_SYSTEM_PROMPT,
    build_customer_user_prompt,
)
from app.services.llm_client import LLMError, call_llm_json


@dataclass
class CustomerEvaluation:
    headline_id: int
    score: int
    reason: str


@dataclass
class CustomerPersonaOutput:
    persona: str
    evaluations: list[CustomerEvaluation]


def run_customer_persona(
    brief: dict[str, str], headlines: list[dict[str, object]]
) -> CustomerPersonaOutput:
    """Evaluate headlines from the target customer perspective using low temperature."""
    settings = get_settings()
    user_prompt = build_customer_user_prompt(brief, headlines)
    valid_ids = {int(h["id"]) for h in headlines}

    data = call_llm_json(
        agent_name="customer_persona",
        system_prompt=CUSTOMER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=settings.llm_temperature_critics,
    )

    persona = str(data.get("persona", "")).strip() or f"Target customer in {brief['audience_location']}"
    raw_evals = data.get("evaluations")
    if not isinstance(raw_evals, list) or not raw_evals:
        raise LLMError("customer_persona", "Response missing 'evaluations' list.")

    parsed: list[CustomerEvaluation] = []
    seen_ids: set[int] = set()
    for item in raw_evals:
        if not isinstance(item, dict):
            continue
        try:
            hid = int(item["id"])
            score = int(item["score"])
            reason = str(item.get("reason", "")).strip()
        except (KeyError, TypeError, ValueError) as exc:
            raise LLMError("customer_persona", f"Malformed evaluation entry: {exc}") from exc

        if hid not in valid_ids or hid in seen_ids:
            continue
        if not (1 <= score <= 10):
            raise LLMError(
                "customer_persona", f"Score {score} for headline ID {hid} is outside 1–10."
            )
        if not reason:
            raise LLMError("customer_persona", f"Missing reason for headline ID {hid}.")

        seen_ids.add(hid)
        parsed.append(CustomerEvaluation(headline_id=hid, score=score, reason=reason))

    missing = valid_ids - seen_ids
    if missing:
        raise LLMError(
            "customer_persona",
            f"Customer Persona did not return scores for headline ID(s): {sorted(missing)}",
        )

    return CustomerPersonaOutput(persona=persona, evaluations=parsed)
