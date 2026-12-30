"""Agent 3: Brand Manager implementation."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import get_settings
from app.prompts.brand_prompt import BRAND_SYSTEM_PROMPT, build_brand_user_prompt
from app.services.llm_client import LLMError, call_llm_json


@dataclass
class BrandEvaluation:
    headline_id: int
    score: int
    is_compliant: bool
    reason: str


def run_brand_manager(
    brief: dict[str, str], headlines: list[dict[str, object]]
) -> list[BrandEvaluation]:
    """Evaluate headlines for strict brand compliance using low temperature."""
    settings = get_settings()
    user_prompt = build_brand_user_prompt(brief, headlines)
    valid_ids = {int(h["id"]) for h in headlines}

    data = call_llm_json(
        agent_name="brand_manager",
        system_prompt=BRAND_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=settings.llm_temperature_critics,
    )

    raw_evals = data.get("evaluations")
    if not isinstance(raw_evals, list) or not raw_evals:
        raise LLMError("brand_manager", "Response missing 'evaluations' list.")

    parsed: list[BrandEvaluation] = []
    seen_ids: set[int] = set()
    for item in raw_evals:
        if not isinstance(item, dict):
            continue
        try:
            hid = int(item["id"])
            score = int(item["score"])
            raw_compliant = item["is_compliant"]
            if not isinstance(raw_compliant, bool):
                is_compliant = str(raw_compliant).strip().lower() == "true"
            else:
                is_compliant = raw_compliant
            reason = str(item.get("reason", "")).strip()
        except (KeyError, TypeError, ValueError) as exc:
            raise LLMError("brand_manager", f"Malformed evaluation entry: {exc}") from exc

        if hid not in valid_ids or hid in seen_ids:
            continue
        if not (1 <= score <= 10):
            raise LLMError(
                "brand_manager", f"Score {score} for headline ID {hid} is outside 1–10."
            )
        if not reason:
            raise LLMError("brand_manager", f"Missing reason for headline ID {hid}.")

        seen_ids.add(hid)
        parsed.append(
            BrandEvaluation(
                headline_id=hid,
                score=score,
                is_compliant=is_compliant,
                reason=reason,
            )
        )

    missing = valid_ids - seen_ids
    if missing:
        raise LLMError(
            "brand_manager",
            f"Brand Manager did not return scores for headline ID(s): {sorted(missing)}",
        )

    return parsed
