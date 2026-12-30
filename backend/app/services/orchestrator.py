"""Sequential multi-agent orchestration service."""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.agents.brand_manager import run_brand_manager
from app.agents.copywriter import run_copywriter
from app.agents.customer_persona import run_customer_persona
from app.agents.moderator import run_moderator
from app.models import Brief, Description, Headline, Score, Shortlist
from app.services.llm_client import LLMError
from app.services.validation import check_description, check_headline, normalize_text

logger = logging.getLogger(__name__)

MIN_VALID_HEADLINES = 15
TARGET_HEADLINES = 20
MAX_COPYWRITER_RETRIES = 2


def brief_to_dict(brief: Brief) -> dict[str, str]:
    """Convert Brief ORM row to prompt dictionary."""
    return {
        "client_name": brief.client_name,
        "product_name": brief.product_name,
        "product_description": brief.product_description,
        "target_audience": brief.target_audience,
        "audience_location": brief.audience_location,
        "key_benefits": brief.key_benefits,
        "brand_voice": brief.brand_voice,
        "brand_rules": brief.brand_rules,
    }


def _set_failure(db: Session, brief: Brief, agent_name: str, message: str) -> None:
    brief.status = "failed"
    brief.failed_agent = agent_name
    brief.error_message = message
    db.commit()


def _execute_copywriter_stage(db: Session, brief: Brief) -> list[Headline]:
    """Run Copywriter with Python validation and retry up to MAX_COPYWRITER_RETRIES."""
    # Clear previous run artifacts for a fresh copywriter run
    db.query(Shortlist).filter(Shortlist.brief_id == brief.id).delete()
    db.query(Description).filter(Description.brief_id == brief.id).delete()
    db.query(Headline).filter(Headline.brief_id == brief.id).delete()
    brief.customer_persona_profile = None
    db.commit()

    brief_data = brief_to_dict(brief)
    seen_headlines: set[str] = set()
    seen_descriptions: set[str] = set()
    valid_headlines: list[Headline] = []

    for attempt in range(MAX_COPYWRITER_RETRIES + 1):
        needed = max(TARGET_HEADLINES - len(valid_headlines), 10 if attempt > 0 else TARGET_HEADLINES)
        existing_texts = [h.headline_text for h in valid_headlines]
        include_desc = attempt == 0

        output = run_copywriter(
            brief_data,
            needed_count=needed,
            existing_headlines=existing_texts or None,
            include_descriptions=include_desc,
        )

        for raw_h in output.headlines:
            cleaned = (raw_h or "").strip()
            is_valid, char_count, reason = check_headline(cleaned, seen_headlines)
            record = Headline(
                brief_id=brief.id,
                headline_text=cleaned,
                character_count=char_count,
                is_valid=is_valid,
                validation_reason=reason,
                is_favourite=False,
            )
            db.add(record)
            db.flush()
            if is_valid:
                valid_headlines.append(record)

        if include_desc and output.descriptions:
            for raw_d in output.descriptions:
                cleaned_d = (raw_d or "").strip()
                is_valid_d, char_count_d, reason_d = check_description(cleaned_d, seen_descriptions)
                desc_record = Description(
                    brief_id=brief.id,
                    headline_id=None,
                    description_text=cleaned_d,
                    character_count=char_count_d,
                    is_valid=is_valid_d,
                    validation_reason=reason_d,
                )
                db.add(desc_record)

        db.commit()

        if len(valid_headlines) >= MIN_VALID_HEADLINES:
            break

        logger.info(
            "Brief %s: %s valid unique headlines after attempt %s; retrying copywriter.",
            brief.id,
            len(valid_headlines),
            attempt + 1,
        )

    if len(valid_headlines) < MIN_VALID_HEADLINES:
        raise LLMError(
            "copywriter",
            f"Only {len(valid_headlines)} valid unique headlines (≤30 chars) were generated "
            f"after {MAX_COPYWRITER_RETRIES + 1} attempts (minimum required: {MIN_VALID_HEADLINES}).",
        )

    return valid_headlines


def _execute_customer_stage(db: Session, brief: Brief, valid_headlines: list[Headline]) -> None:
    """Run Customer Persona agent and persist scores."""
    headline_payload = [
        {"id": h.id, "headline_text": h.headline_text} for h in valid_headlines
    ]
    output = run_customer_persona(brief_to_dict(brief), headline_payload)
    brief.customer_persona_profile = output.persona

    valid_ids = [h.id for h in valid_headlines]
    db.query(Score).filter(
        Score.headline_id.in_(valid_ids), Score.agent_type == "customer_persona"
    ).delete(synchronize_session=False)

    for ev in output.evaluations:
        db.add(
            Score(
                headline_id=ev.headline_id,
                agent_type="customer_persona",
                score=ev.score,
                reason=ev.reason,
                is_compliant=None,
            )
        )
    db.commit()


def _execute_brand_stage(db: Session, brief: Brief, valid_headlines: list[Headline]) -> None:
    """Run Brand Manager agent and persist compliance scores."""
    headline_payload = [
        {"id": h.id, "headline_text": h.headline_text} for h in valid_headlines
    ]
    evaluations = run_brand_manager(brief_to_dict(brief), headline_payload)

    valid_ids = [h.id for h in valid_headlines]
    db.query(Score).filter(
        Score.headline_id.in_(valid_ids), Score.agent_type == "brand_manager"
    ).delete(synchronize_session=False)

    for ev in evaluations:
        db.add(
            Score(
                headline_id=ev.headline_id,
                agent_type="brand_manager",
                score=ev.score,
                reason=ev.reason,
                is_compliant=ev.is_compliant,
            )
        )
    db.commit()


def _execute_moderator_stage(db: Session, brief: Brief, valid_headlines: list[Headline]) -> None:
    """Build candidate summaries from persisted scores and run Moderator."""
    headline_ids = [h.id for h in valid_headlines]
    scores = db.query(Score).filter(Score.headline_id.in_(headline_ids)).all()

    customer_map: dict[int, Score] = {}
    brand_map: dict[int, Score] = {}
    for s in scores:
        if s.agent_type == "customer_persona":
            customer_map[s.headline_id] = s
        elif s.agent_type == "brand_manager":
            brand_map[s.headline_id] = s

    candidates: list[dict[str, object]] = []
    for h in valid_headlines:
        c_score = customer_map.get(h.id)
        b_score = brand_map.get(h.id)
        if not c_score or not b_score:
            raise LLMError(
                "moderator",
                f"Cannot run moderator: missing critic score(s) for headline ID {h.id}.",
            )
        if b_score.is_compliant is not True:
            # Never allow non-compliant headlines to enter shortlist
            continue
        combined = round((c_score.score + b_score.score) / 2, 2)
        candidates.append(
            {
                "id": h.id,
                "headline_text": h.headline_text,
                "customer_score": c_score.score,
                "customer_reason": c_score.reason,
                "brand_score": b_score.score,
                "brand_reason": b_score.reason,
                "is_compliant": True,
                "combined_score": combined,
            }
        )

    selections = run_moderator(brief_to_dict(brief), candidates)

    db.query(Shortlist).filter(Shortlist.brief_id == brief.id).delete()
    for sel in selections:
        db.add(
            Shortlist(
                brief_id=brief.id,
                headline_id=sel.headline_id,
                moderator_reason=sel.reason,
                rank=sel.rank,
            )
        )
    db.commit()


def run_panel_pipeline(db: Session, brief: Brief) -> None:
    """Run the full 4-agent sequential pipeline for a campaign brief."""
    brief.status = "running"
    brief.failed_agent = None
    brief.error_message = None
    db.commit()

    current_agent = "copywriter"
    try:
        valid_headlines = _execute_copywriter_stage(db, brief)

        current_agent = "customer_persona"
        _execute_customer_stage(db, brief, valid_headlines)

        current_agent = "brand_manager"
        _execute_brand_stage(db, brief, valid_headlines)

        current_agent = "moderator"
        _execute_moderator_stage(db, brief, valid_headlines)

        brief.status = "completed"
        brief.failed_agent = None
        brief.error_message = None
        db.commit()
    except LLMError as exc:
        _set_failure(db, brief, exc.agent_name, str(exc))
        raise
    except Exception as exc:
        _set_failure(db, brief, current_agent, f"[{current_agent}] Unexpected error: {exc}")
        raise LLMError(current_agent, str(exc)) from exc


def retry_from_agent(db: Session, brief: Brief, agent: str) -> None:
    """Retry a specific failed agent (and any downstream dependent agents)."""
    if agent == "copywriter":
        run_panel_pipeline(db, brief)
        return

    valid_headlines = (
        db.query(Headline)
        .filter(Headline.brief_id == brief.id, Headline.is_valid.is_(True))
        .order_by(Headline.id.asc())
        .all()
    )
    if not valid_headlines:
        raise LLMError("copywriter", "No valid headlines exist yet. Run Copywriter first.")

    brief.status = "running"
    brief.failed_agent = None
    brief.error_message = None
    db.commit()

    current_agent = agent
    try:
        if agent == "customer_persona":
            _execute_customer_stage(db, brief, valid_headlines)
            # If brand scores are missing, run brand manager too before moderator
            brand_count = (
                db.query(Score)
                .filter(
                    Score.headline_id.in_([h.id for h in valid_headlines]),
                    Score.agent_type == "brand_manager",
                )
                .count()
            )
            if brand_count < len(valid_headlines):
                current_agent = "brand_manager"
                _execute_brand_stage(db, brief, valid_headlines)
            current_agent = "moderator"
            _execute_moderator_stage(db, brief, valid_headlines)
        elif agent == "brand_manager":
            _execute_brand_stage(db, brief, valid_headlines)
            current_agent = "moderator"
            _execute_moderator_stage(db, brief, valid_headlines)
        elif agent == "moderator":
            _execute_moderator_stage(db, brief, valid_headlines)
        else:
            raise LLMError(agent, f"Unknown agent '{agent}'.")

        brief.status = "completed"
        brief.failed_agent = None
        brief.error_message = None
        db.commit()
    except LLMError as exc:
        _set_failure(db, brief, exc.agent_name, str(exc))
        raise
    except Exception as exc:
        _set_failure(db, brief, current_agent, f"[{current_agent}] Unexpected error: {exc}")
        raise LLMError(current_agent, str(exc)) from exc
