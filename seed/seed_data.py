"""Idempotent seed script for the five sample Ad Copy Brainstorm Panel briefs."""

import logging
import sys
from pathlib import Path

from sqlalchemy.orm import Session

# Allow running directly as `python seed/seed_data.py` from repo root
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import get_session_factory, init_db  # noqa: E402
from app.models import Brief  # noqa: E402

logger = logging.getLogger(__name__)

SEED_BRIEFS: list[dict[str, str]] = [
    {
        "client_name": "UrbanNest Interiors",
        "product_name": "Smart Home Interior Design",
        "product_description": (
            "End-to-end residential interior design for apartments and compact urban homes, "
            "including modular kitchens, storage solutions, lighting, and custom furniture."
        ),
        "target_audience": "Homeowners aged 28–45 seeking practical, modern upgrades for urban apartments.",
        "audience_location": "Pune, India",
        "key_benefits": "Space optimization, modern design, functional interiors.",
        "brand_voice": "Modern, practical, trustworthy.",
        "brand_rules": "No discounts, no guaranteed completion dates, no exaggerated claims.",
    },
    {
        "client_name": "FitFuel Nutrition",
        "product_name": "Healthy Meal Subscriptions",
        "product_description": (
            "Chef-prepared, portion-balanced daily meal subscriptions delivered fresh to homes "
            "and offices with flexible weekly plans and rotating menus."
        ),
        "target_audience": "Working professionals aged 22–40 with busy schedules who want balanced daily meals.",
        "audience_location": "Bengaluru, India",
        "key_benefits": "Convenient meals, balanced nutrition, flexible subscriptions.",
        "brand_voice": "Energetic, friendly, informative.",
        "brand_rules": "No medical claims, no guaranteed weight loss, no superlatives.",
    },
    {
        "client_name": "BrightPath Academy",
        "product_name": "Industry-Oriented Online Courses",
        "product_description": (
            "Live and self-paced online skill programs in data analytics, full-stack development, "
            "and digital marketing featuring hands-on projects and mentor feedback."
        ),
        "target_audience": "College students and early-career professionals looking to build practical job skills.",
        "audience_location": "India",
        "key_benefits": "Practical learning, flexible classes, industry-oriented courses.",
        "brand_voice": "Encouraging, professional, approachable.",
        "brand_rules": "No guaranteed placements, no fake success statistics, no exaggerated salary claims.",
    },
    {
        "client_name": "Pawfect Care",
        "product_name": "Pet Grooming & Care Services",
        "product_description": (
            "Doorstep and studio pet grooming services for dogs and cats including bathing, "
            "coat trimming, nail care, and gentle handling by trained groomers."
        ),
        "target_audience": "Pet owners looking for reliable, stress-free grooming close to home.",
        "audience_location": "Mumbai, India",
        "key_benefits": "Convenient grooming, professional care, comfortable experience.",
        "brand_voice": "Warm, caring, friendly.",
        "brand_rules": "No fear-based advertising, no guaranteed health outcomes, no unsupported superlatives.",
    },
    {
        "client_name": "ClearView Dental Studio",
        "product_name": "Preventive & Family Dental Care",
        "product_description": (
            "Full-service neighborhood dental clinic offering routine checkups, cleanings, "
            "consultations, and modern diagnostic facilities for adults and children."
        ),
        "target_audience": "Families and working professionals seeking dependable preventive dental care.",
        "audience_location": "Pune, India",
        "key_benefits": "Dental consultations, preventive care, modern facilities.",
        "brand_voice": "Reassuring, professional, trustworthy.",
        "brand_rules": "No guaranteed treatment outcomes, no misleading medical claims, no claims of being the best.",
    },
]


def seed_briefs(db: Session) -> int:
    """Insert missing seed briefs idempotently and return count of newly inserted rows."""
    inserted = 0
    for data in SEED_BRIEFS:
        existing = (
            db.query(Brief)
            .filter(
                Brief.client_name == data["client_name"],
                Brief.product_name == data["product_name"],
            )
            .first()
        )
        if existing is None:
            db.add(Brief(**data, status="draft"))
            inserted += 1
    if inserted > 0:
        db.commit()
    return inserted


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    init_db()
    session_factory = get_session_factory()
    db = session_factory()
    try:
        count = seed_briefs(db)
        print(f"Seed complete. Inserted {count} new brief(s).")
    finally:
        db.close()


if __name__ == "__main__":
    main()
