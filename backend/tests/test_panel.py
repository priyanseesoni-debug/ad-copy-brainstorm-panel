"""Backend unit and API workflow tests for Ad Copy Brainstorm Panel."""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
for p in (str(BACKEND_DIR), str(REPO_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.agents.brand_manager import BrandEvaluation  # noqa: E402
from app.agents.copywriter import CopywriterOutput  # noqa: E402
from app.agents.customer_persona import CustomerEvaluation, CustomerPersonaOutput  # noqa: E402
from app.agents.moderator import ModeratorSelection, run_moderator  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import Brief, Description, Headline, Score, Shortlist  # noqa: E402
from app.services.csv_export import build_google_ads_csv  # noqa: E402
from app.services.llm_client import LLMError  # noqa: E402
from app.services.validation import (  # noqa: E402
    check_description,
    check_headline,
    validate_description,
    validate_headline,
)
from seed.seed_data import seed_briefs  # noqa: E402


@pytest.fixture()
def db_session():
    """Isolated in-memory database session purely for automated unit/CI tests."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    app = create_app()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with patch("app.main.init_db"), patch("app.main._run_seed_if_enabled"):
        with TestClient(app) as c:
            yield c


def _sample_brief_payload() -> dict[str, str]:
    return {
        "client_name": "UrbanNest Interiors",
        "product_name": "Smart Home Interior Design",
        "product_description": "Residential interior design for apartments in Pune.",
        "target_audience": "Homeowners aged 28–45.",
        "audience_location": "Pune, India",
        "key_benefits": "Space optimization, modern design, functional interiors.",
        "brand_voice": "Modern, practical, trustworthy.",
        "brand_rules": "No discounts, no guaranteed completion dates, no exaggerated claims.",
    }


# ---------------------------------------------------------------------------
# 1–5: Google Ads Character & Duplicate Validation
# ---------------------------------------------------------------------------

def test_headline_30_chars_accepted():
    text = "A" * 30
    assert len(text) == 30
    assert validate_headline(text) is True
    ok, count, reason = check_headline(text)
    assert ok is True
    assert count == 30
    assert reason is None


def test_headline_31_chars_rejected():
    text = "A" * 31
    assert len(text) == 31
    assert validate_headline(text) is False
    ok, count, reason = check_headline(text)
    assert ok is False
    assert count == 31
    assert reason is not None and "30" in reason


def test_description_90_chars_accepted():
    text = "B" * 90
    assert len(text) == 90
    assert validate_description(text) is True
    ok, count, reason = check_description(text)
    assert ok is True
    assert count == 90
    assert reason is None


def test_description_91_chars_rejected():
    text = "B" * 91
    assert len(text) == 91
    assert validate_description(text) is False
    ok, count, reason = check_description(text)
    assert ok is False
    assert count == 91
    assert reason is not None and "90" in reason


def test_duplicate_headlines_rejected():
    seen: set[str] = set()
    ok1, _, reason1 = check_headline("Smart Pune Home Interiors", seen)
    ok2, _, reason2 = check_headline("  smart   pune home interiors ", seen)
    assert ok1 is True
    assert reason1 is None
    assert ok2 is False
    assert reason2 is not None and "Duplicate" in reason2


# ---------------------------------------------------------------------------
# 6: Non-compliant headlines cannot be shortlisted
# ---------------------------------------------------------------------------

def test_non_compliant_headlines_cannot_be_shortlisted():
    candidates = [
        {
            "id": 1,
            "headline_text": "Guaranteed 10-Day Home Makeover",
            "customer_score": 10,
            "customer_reason": "Fast timeline sounds great.",
            "brand_score": 1,
            "brand_reason": "Violates rule: no guaranteed completion dates.",
            "is_compliant": False,
            "combined_score": 5.5,
        }
    ]
    with pytest.raises(LLMError) as exc_info:
        run_moderator(_sample_brief_payload(), candidates)
    assert exc_info.value.agent_name == "moderator"


# ---------------------------------------------------------------------------
# 7–9: Scores 1–10, Favourite Persistence, CSV Export Excludes Invalid Copy
# ---------------------------------------------------------------------------

def test_csv_export_excludes_invalid_content(db_session):
    brief = Brief(**_sample_brief_payload(), status="completed")
    db_session.add(brief)
    db_session.commit()

    h_valid = Headline(
        brief_id=brief.id,
        headline_text="Smart Pune Interiors",
        character_count=20,
        is_valid=True,
    )
    h_invalid = Headline(
        brief_id=brief.id,
        headline_text="X" * 35,
        character_count=35,
        is_valid=False,
        validation_reason="Exceeds 30-character Google Ads limit (35/30).",
    )
    d_valid = Description(
        brief_id=brief.id,
        description_text="Practical, modern apartment interiors tailored for urban homes in Pune.",
        character_count=71,
        is_valid=True,
    )
    d_invalid = Description(
        brief_id=brief.id,
        description_text="Z" * 95,
        character_count=95,
        is_valid=False,
        validation_reason="Exceeds 90-character Google Ads limit (95/90).",
    )
    db_session.add_all([h_valid, h_invalid, d_valid, d_invalid])
    db_session.commit()

    csv_text = build_google_ads_csv(brief, [h_valid, h_invalid], [d_valid, d_invalid], scope="all")
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows[0] == [
        "Campaign Name",
        "Ad Group",
        "Headline 1",
        "Headline 2",
        "Headline 3",
        "Description 1",
        "Description 2",
        "Final URL",
    ]
    assert len(rows) == 2
    assert "Smart Pune Interiors" in rows[1]
    assert ("X" * 35) not in csv_text
    assert ("Z" * 95) not in csv_text
    assert rows[1][-1] == ""  # Final URL must not be invented


def test_seed_is_idempotent(db_session):
    first = seed_briefs(db_session)
    second = seed_briefs(db_session)
    assert first == 5
    assert second == 0
    assert db_session.query(Brief).count() == 5


def test_full_api_workflow_scores_favourites_and_export(client, db_session):
    # Create brief
    res = client.post("/api/briefs", json=_sample_brief_payload())
    assert res.status_code == 201
    brief_id = res.json()["id"]

    # 15 valid unique headlines + 1 deliberately over-length (35 chars) + 1 duplicate
    generated_headlines = [
        "Smart Pune Home Interiors",
        "Maximize Apartment Space",
        "Modern Interiors For Pune",
        "Practical Home Design",
        "Custom Storage Solutions",
        "Functional Modular Kitchens",
        "Upgrade Your Compact Home",
        "Thoughtful Urban Interiors",
        "Tailored Home Furnishings",
        "Better Apartment Layouts",
        "Modern Living Made Simple",
        "Trustworthy Interior Team",
        "Smart Lighting & Storage",
        "Spaces Built For Daily Life",
        "Start Your Home Redesign",
        "This Headline Is Definitely Way Too Long For Ads",  # >30 chars
        "Smart Pune Home Interiors",  # duplicate
    ]
    generated_descriptions = [
        "Practical, modern apartment interiors designed around space optimization in Pune.",
        "Custom modular kitchens, storage, and lighting tailored to urban homes.",
        "Work with a trustworthy team focused on functional layouts for daily living.",
        "Explore end-to-end residential interiors crafted for modern Pune homeowners.",
        "D" * 95,  # >90 chars (rejected)
    ]

    def fake_copywriter(*_args, **_kwargs):
        return CopywriterOutput(headlines=generated_headlines, descriptions=generated_descriptions)

    def fake_customer(_brief, headlines):
        return CustomerPersonaOutput(
            persona="A busy 35-year-old homeowner in Pune upgrading a 2BHK apartment.",
            evaluations=[
                CustomerEvaluation(headline_id=int(h["id"]), score=8, reason="Clear and relevant.")
                for h in headlines
            ],
        )

    def fake_brand(_brief, headlines):
        evals = []
        for idx, h in enumerate(headlines):
            # Mark last headline non-compliant to verify shortlist exclusion
            is_comp = idx < len(headlines) - 1
            evals.append(
                BrandEvaluation(
                    headline_id=int(h["id"]),
                    score=9 if is_comp else 2,
                    is_compliant=is_comp,
                    reason="Matches voice and rules." if is_comp else "Tone flagged.",
                )
            )
        return evals

    def fake_moderator(_brief, candidates):
        return [
            ModeratorSelection(
                rank=i + 1,
                headline_id=int(c["id"]),
                reason=f"Strong balance and angle #{i + 1}.",
            )
            for i, c in enumerate(candidates[:5])
        ]

    with (
        patch("app.services.orchestrator.run_copywriter", side_effect=fake_copywriter),
        patch("app.services.orchestrator.run_customer_persona", side_effect=fake_customer),
        patch("app.services.orchestrator.run_brand_manager", side_effect=fake_brand),
        patch("app.services.orchestrator.run_moderator", side_effect=fake_moderator),
    ):
        run_res = client.post(f"/api/briefs/{brief_id}/run")

    assert run_res.status_code == 200
    data = run_res.json()
    assert data["brief"]["status"] == "completed"
    assert len(data["headlines"]) == 15
    assert len(data["rejected_headlines"]) == 2  # 1 over-length + 1 duplicate
    assert len(data["descriptions"]) == 4
    assert len(data["rejected_descriptions"]) == 1
    assert len(data["shortlist"]) == 5

    # Verify all scores are within 1–10
    for h in data["headlines"]:
        assert 1 <= h["customer_score"] <= 10
        assert 1 <= h["brand_score"] <= 10
        assert h["combined_score"] == round((h["customer_score"] + h["brand_score"]) / 2, 2)

    # Toggle favourite on a NON-shortlisted headline and confirm persistence
    non_shortlisted = [h for h in data["headlines"] if not h["is_shortlisted"]][0]
    fav_res = client.patch(f"/api/headlines/{non_shortlisted['id']}/favourite")
    assert fav_res.status_code == 200
    assert fav_res.json()["is_favourite"] is True

    fav_list = client.get(f"/api/briefs/{brief_id}/favourites")
    assert fav_list.status_code == 200
    assert len(fav_list.json()) == 1
    assert fav_list.json()[0]["id"] == non_shortlisted["id"]

    # Confirm moderator shortlist was not overwritten by favourite
    shortlist_res = client.get(f"/api/briefs/{brief_id}/shortlist")
    assert shortlist_res.status_code == 200
    assert len(shortlist_res.json()) == 5
    assert all(item["headline_id"] != non_shortlisted["id"] for item in shortlist_res.json())

    # Confirm CSV export works and excludes rejected content
    export_res = client.get(f"/api/briefs/{brief_id}/export?scope=favourites")
    assert export_res.status_code == 200
    assert "text/csv" in export_res.headers["content-type"]
    assert non_shortlisted["headline_text"] in export_res.text
    assert "This Headline Is Definitely Way Too Long For Ads" not in export_res.text
    assert ("D" * 95) not in export_res.text
