"""FastAPI REST endpoints for Ad Copy Brainstorm Panel."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Brief, Description, Headline, Score, Shortlist
from app.schemas import (
    BriefCreate,
    BriefDetail,
    BriefSummary,
    DescriptionOut,
    FavouriteToggleResponse,
    HeadlineResultOut,
    PanelResultsOut,
    RetryAgentRequest,
    ShortlistItemOut,
    ValidateCheckRequest,
    ValidateCheckResponse,
)
from app.services.csv_export import build_google_ads_csv
from app.services.llm_client import LLMError
from app.services.orchestrator import retry_from_agent, run_panel_pipeline
from app.services.validation import (
    MAX_DESCRIPTION_LENGTH,
    MAX_HEADLINE_LENGTH,
    check_description,
    check_headline,
)

router = APIRouter(prefix="/api", tags=["Ad Copy Brainstorm Panel"])


def _get_brief_or_404(db: Session, brief_id: int) -> Brief:
    brief = db.query(Brief).filter(Brief.id == brief_id).first()
    if brief is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Campaign brief with ID {brief_id} not found.",
        )
    return brief


def _build_headline_results(db: Session, brief_id: int) -> tuple[list[HeadlineResultOut], list[HeadlineResultOut]]:
    """Build valid and rejected HeadlineResultOut lists with attached scores and shortlist data."""
    headlines = (
        db.query(Headline)
        .filter(Headline.brief_id == brief_id)
        .order_by(Headline.id.asc())
        .all()
    )
    if not headlines:
        return [], []

    headline_ids = [h.id for h in headlines]
    scores = db.query(Score).filter(Score.headline_id.in_(headline_ids)).all()
    shortlists = db.query(Shortlist).filter(Shortlist.brief_id == brief_id).all()

    customer_map: dict[int, Score] = {}
    brand_map: dict[int, Score] = {}
    for s in scores:
        if s.agent_type == "customer_persona":
            customer_map[s.headline_id] = s
        elif s.agent_type == "brand_manager":
            brand_map[s.headline_id] = s

    shortlist_map: dict[int, Shortlist] = {sl.headline_id: sl for sl in shortlists}

    valid_out: list[HeadlineResultOut] = []
    rejected_out: list[HeadlineResultOut] = []

    for h in headlines:
        c = customer_map.get(h.id)
        b = brand_map.get(h.id)
        sl = shortlist_map.get(h.id)
        combined = (
            round((c.score + b.score) / 2, 2)
            if (c is not None and b is not None)
            else None
        )
        item = HeadlineResultOut(
            id=h.id,
            brief_id=h.brief_id,
            headline_text=h.headline_text,
            character_count=h.character_count,
            is_valid=h.is_valid,
            validation_reason=h.validation_reason,
            is_favourite=h.is_favourite,
            created_at=h.created_at,
            customer_score=c.score if c else None,
            customer_reason=c.reason if c else None,
            brand_score=b.score if b else None,
            brand_reason=b.reason if b else None,
            is_compliant=b.is_compliant if b else None,
            combined_score=combined,
            is_shortlisted=sl is not None,
            shortlist_rank=sl.rank if sl else None,
            moderator_reason=sl.moderator_reason if sl else None,
        )
        if h.is_valid:
            valid_out.append(item)
        else:
            rejected_out.append(item)

    return valid_out, rejected_out


def _build_shortlist_items(valid_results: list[HeadlineResultOut]) -> list[ShortlistItemOut]:
    shortlisted = [h for h in valid_results if h.is_shortlisted and h.shortlist_rank is not None]
    shortlisted.sort(key=lambda x: x.shortlist_rank or 999)
    return [
        ShortlistItemOut(
            rank=h.shortlist_rank or idx + 1,
            headline_id=h.id,
            headline_text=h.headline_text,
            character_count=h.character_count,
            customer_score=h.customer_score,
            customer_reason=h.customer_reason,
            brand_score=h.brand_score,
            brand_reason=h.brand_reason,
            combined_score=h.combined_score,
            is_compliant=h.is_compliant,
            is_favourite=h.is_favourite,
            moderator_reason=h.moderator_reason or "",
        )
        for idx, h in enumerate(shortlisted)
    ]


@router.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verify API and PostgreSQL database connectivity."""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database health check failed: {exc}",
        ) from exc


@router.post("/briefs", response_model=BriefDetail, status_code=status.HTTP_201_CREATED)
def create_brief(payload: BriefCreate, db: Session = Depends(get_db)) -> Brief:
    """Create and persist a new campaign brief."""
    brief = Brief(**payload.model_dump(), status="draft")
    db.add(brief)
    db.commit()
    db.refresh(brief)
    return brief


@router.get("/briefs", response_model=list[BriefSummary])
def list_briefs(db: Session = Depends(get_db)) -> list[BriefSummary]:
    """List all campaign briefs with headline, shortlist, and favourite counts."""
    briefs = db.query(Brief).order_by(Brief.created_at.desc(), Brief.id.desc()).all()
    summaries: list[BriefSummary] = []

    for b in briefs:
        headlines = db.query(Headline).filter(Headline.brief_id == b.id).all()
        valid_count = sum(1 for h in headlines if h.is_valid)
        rejected_count = sum(1 for h in headlines if not h.is_valid)
        fav_count = sum(1 for h in headlines if h.is_favourite)
        shortlist_count = db.query(Shortlist).filter(Shortlist.brief_id == b.id).count()

        summaries.append(
            BriefSummary(
                id=b.id,
                client_name=b.client_name,
                product_name=b.product_name,
                audience_location=b.audience_location,
                status=b.status,
                failed_agent=b.failed_agent,
                error_message=b.error_message,
                created_at=b.created_at,
                headline_count=len(headlines),
                valid_headline_count=valid_count,
                rejected_headline_count=rejected_count,
                shortlisted_count=shortlist_count,
                favourite_count=fav_count,
            )
        )

    return summaries


@router.get("/briefs/{brief_id}", response_model=BriefDetail)
def get_brief(brief_id: int, db: Session = Depends(get_db)) -> Brief:
    """Return full details of a single campaign brief."""
    return _get_brief_or_404(db, brief_id)


@router.post("/briefs/{brief_id}/run", response_model=PanelResultsOut)
def run_brief_panel(brief_id: int, db: Session = Depends(get_db)) -> PanelResultsOut:
    """Execute all four AI agents sequentially for the given campaign brief."""
    brief = _get_brief_or_404(db, brief_id)
    try:
        run_panel_pipeline(db, brief)
    except LLMError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"agent": exc.agent_name, "message": str(exc)},
        ) from exc

    return get_brief_results(brief_id, db)


@router.post("/briefs/{brief_id}/retry-agent", response_model=PanelResultsOut)
def retry_brief_agent(
    brief_id: int, payload: RetryAgentRequest, db: Session = Depends(get_db)
) -> PanelResultsOut:
    """Retry a failed agent (and any downstream dependent agents)."""
    brief = _get_brief_or_404(db, brief_id)
    try:
        retry_from_agent(db, brief, payload.agent)
    except LLMError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"agent": exc.agent_name, "message": str(exc)},
        ) from exc

    return get_brief_results(brief_id, db)


@router.get("/briefs/{brief_id}/results", response_model=PanelResultsOut)
def get_brief_results(brief_id: int, db: Session = Depends(get_db)) -> PanelResultsOut:
    """Return all valid and rejected headlines, descriptions, scores, shortlist, and favourites."""
    brief = _get_brief_or_404(db, brief_id)
    valid_results, rejected_results = _build_headline_results(db, brief_id)
    descriptions = (
        db.query(Description)
        .filter(Description.brief_id == brief_id)
        .order_by(Description.id.asc())
        .all()
    )
    valid_desc = [DescriptionOut.model_validate(d) for d in descriptions if d.is_valid]
    rejected_desc = [DescriptionOut.model_validate(d) for d in descriptions if not d.is_valid]
    shortlist = _build_shortlist_items(valid_results)
    favourites = [h for h in valid_results if h.is_favourite]

    return PanelResultsOut(
        brief=BriefDetail.model_validate(brief),
        headlines=valid_results,
        rejected_headlines=rejected_results,
        descriptions=valid_desc,
        rejected_descriptions=rejected_desc,
        shortlist=shortlist,
        favourites=favourites,
    )


@router.get("/briefs/{brief_id}/shortlist", response_model=list[ShortlistItemOut])
def get_brief_shortlist(brief_id: int, db: Session = Depends(get_db)) -> list[ShortlistItemOut]:
    """Return the Moderator Agent's top-five shortlisted headlines."""
    _get_brief_or_404(db, brief_id)
    valid_results, _ = _build_headline_results(db, brief_id)
    return _build_shortlist_items(valid_results)


@router.patch("/headlines/{headline_id}/favourite", response_model=FavouriteToggleResponse)
def toggle_headline_favourite(
    headline_id: int, db: Session = Depends(get_db)
) -> FavouriteToggleResponse:
    """Toggle the human favourite star on a headline and persist to PostgreSQL."""
    headline = db.query(Headline).filter(Headline.id == headline_id).first()
    if headline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Headline with ID {headline_id} not found.",
        )

    headline.is_favourite = not headline.is_favourite
    db.commit()
    db.refresh(headline)

    return FavouriteToggleResponse(
        id=headline.id,
        brief_id=headline.brief_id,
        headline_text=headline.headline_text,
        is_favourite=headline.is_favourite,
    )


@router.get("/briefs/{brief_id}/favourites", response_model=list[HeadlineResultOut])
def get_brief_favourites(brief_id: int, db: Session = Depends(get_db)) -> list[HeadlineResultOut]:
    """Return all user-favourited headlines for a brief."""
    _get_brief_or_404(db, brief_id)
    valid_results, _ = _build_headline_results(db, brief_id)
    return [h for h in valid_results if h.is_favourite]


@router.get("/briefs/{brief_id}/export")
def export_brief_csv(
    brief_id: int,
    scope: str = Query(
        default="all",
        pattern="^(all|shortlisted|favourites|descriptions)$",
        description="What copy to include in the Google Ads Editor CSV export.",
    ),
    db: Session = Depends(get_db),
) -> Response:
    """Export validated Google Ads copy as a downloadable CSV file."""
    brief = _get_brief_or_404(db, brief_id)

    headlines_query = db.query(Headline).filter(
        Headline.brief_id == brief_id, Headline.is_valid.is_(True)
    )
    if scope == "shortlisted":
        shortlist_ids = [
            sl.headline_id
            for sl in db.query(Shortlist)
            .filter(Shortlist.brief_id == brief_id)
            .order_by(Shortlist.rank.asc())
            .all()
        ]
        headlines = (
            headlines_query.filter(Headline.id.in_(shortlist_ids)).all()
            if shortlist_ids
            else []
        )
        # Preserve rank order
        id_order = {hid: idx for idx, hid in enumerate(shortlist_ids)}
        headlines.sort(key=lambda h: id_order.get(h.id, 999))
    elif scope == "favourites":
        headlines = headlines_query.filter(Headline.is_favourite.is_(True)).order_by(Headline.id.asc()).all()
    else:
        headlines = headlines_query.order_by(Headline.id.asc()).all()

    descriptions = (
        db.query(Description)
        .filter(Description.brief_id == brief_id, Description.is_valid.is_(True))
        .order_by(Description.id.asc())
        .all()
    )

    csv_content = build_google_ads_csv(brief, headlines, descriptions, scope=scope)
    safe_client = re.sub(r"[^a-zA-Z0-9_-]+", "_", brief.client_name.strip()).strip("_").lower()
    filename = f"{safe_client or 'campaign'}_{scope}_google_ads.csv"

    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/validate-check", response_model=ValidateCheckResponse)
def validate_copy_check(payload: ValidateCheckRequest) -> ValidateCheckResponse:
    """Live Python Google Ads character-limit validation endpoint for the UI validator."""
    if payload.kind == "description":
        is_valid, char_count, reason = check_description(payload.text)
        max_len = MAX_DESCRIPTION_LENGTH
    else:
        is_valid, char_count, reason = check_headline(payload.text)
        max_len = MAX_HEADLINE_LENGTH

    return ValidateCheckResponse(
        text=payload.text.strip(),
        kind=payload.kind,
        character_count=char_count,
        max_length=max_len,
        is_valid=is_valid,
        reason=reason,
    )
