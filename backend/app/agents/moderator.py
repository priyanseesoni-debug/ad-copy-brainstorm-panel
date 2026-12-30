"""Agent 4: Moderator implementation."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import get_settings
from app.prompts.moderator_prompt import (
    MODERATOR_SYSTEM_PROMPT,
    build_moderator_user_prompt,
)
from app.services.llm_client import LLMError, call_llm_json


@dataclass
class ModeratorSelection:
    rank: int
    headline_id: int
    reason: str


def run_moderator(
    brief: dict[str, str], candidates: list[dict[str, object]]
) -> list[ModeratorSelection]:
    """Select the top 5 compliant headlines with diversity and clear rationale."""
    if not candidates:
        raise LLMError("moderator", "No brand-compliant headlines available to shortlist.")

    # Defensive guard: never pass non-compliant candidates to the moderator
    compliant_candidates = [c for c in candidates if c.get("is_compliant") is True]
    if not compliant_candidates:
        raise LLMError("moderator", "Zero brand-compliant headlines passed Brand Manager review.")

    settings = get_settings()
    user_prompt = build_moderator_user_prompt(brief, compliant_candidates)
    allowed_ids = {int(c["id"]) for c in compliant_candidates}
    expected_count = min(5, len(compliant_candidates))

    data = call_llm_json(
        agent_name="moderator",
        system_prompt=MODERATOR_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=settings.llm_temperature_moderator,
    )

    raw_shortlist = data.get("shortlist")
    if not isinstance(raw_shortlist, list) or not raw_shortlist:
        raise LLMError("moderator", "Response missing 'shortlist' array.")

    selections: list[ModeratorSelection] = []
    seen_ids: set[int] = set()
    for item in raw_shortlist:
        if not isinstance(item, dict):
            continue
        try:
            hid = int(item["headline_id"])
            reason = str(item.get("reason", "")).strip()
        except (KeyError, TypeError, ValueError) as exc:
            raise LLMError("moderator", f"Malformed shortlist entry: {exc}") from exc

        if hid not in allowed_ids:
            raise LLMError(
                "moderator",
                f"Moderator attempted to select disallowed/non-compliant headline ID {hid}.",
            )
        if hid in seen_ids:
            continue
        if not reason:
            raise LLMError("moderator", f"Missing selection reason for headline ID {hid}.")

        seen_ids.add(hid)
        selections.append(
            ModeratorSelection(
                rank=len(selections) + 1,
                headline_id=hid,
                reason=reason,
            )
        )
        if len(selections) >= expected_count:
            break

    if len(selections) < expected_count:
        raise LLMError(
            "moderator",
            f"Moderator returned only {len(selections)} valid unique compliant headline(s); "
            f"expected {expected_count}.",
        )

    return selections
