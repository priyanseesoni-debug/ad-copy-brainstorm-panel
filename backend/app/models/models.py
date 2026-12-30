"""SQLAlchemy ORM models for Ad Copy Brainstorm Panel."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class Brief(Base):
    """Campaign brief submitted by the user or seeded as sample data."""

    __tablename__ = "briefs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_name: Mapped[str] = mapped_column(String(200), nullable=False)
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    product_description: Mapped[str] = mapped_column(Text, nullable=False)
    target_audience: Mapped[str] = mapped_column(Text, nullable=False)
    audience_location: Mapped[str] = mapped_column(String(200), nullable=False)
    key_benefits: Mapped[str] = mapped_column(Text, nullable=False)
    brand_voice: Mapped[str] = mapped_column(Text, nullable=False)
    brand_rules: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="draft")
    failed_agent: Mapped[str | None] = mapped_column(String(50), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    customer_persona_profile: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    headlines: Mapped[list["Headline"]] = relationship(
        "Headline", back_populates="brief", cascade="all, delete-orphan"
    )
    descriptions: Mapped[list["Description"]] = relationship(
        "Description", back_populates="brief", cascade="all, delete-orphan"
    )
    shortlists: Mapped[list["Shortlist"]] = relationship(
        "Shortlist", back_populates="brief", cascade="all, delete-orphan"
    )


class Headline(Base):
    """Generated Google Ads headline with Python character validation status."""

    __tablename__ = "headlines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    brief_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("briefs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    headline_text: Mapped[str] = mapped_column(Text, nullable=False)
    character_count: Mapped[int] = mapped_column(Integer, nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    validation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_favourite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    brief: Mapped["Brief"] = relationship("Brief", back_populates="headlines")
    scores: Mapped[list["Score"]] = relationship(
        "Score", back_populates="headline", cascade="all, delete-orphan"
    )
    shortlist_entry: Mapped["Shortlist | None"] = relationship(
        "Shortlist", back_populates="headline", uselist=False, cascade="all, delete-orphan"
    )
    descriptions: Mapped[list["Description"]] = relationship(
        "Description", back_populates="headline"
    )


class Description(Base):
    """Generated Google Ads description (max 90 chars, stretch goal)."""

    __tablename__ = "descriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    brief_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("briefs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    headline_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("headlines.id", ondelete="SET NULL"), nullable=True
    )
    description_text: Mapped[str] = mapped_column(Text, nullable=False)
    character_count: Mapped[int] = mapped_column(Integer, nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    validation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    brief: Mapped["Brief"] = relationship("Brief", back_populates="descriptions")
    headline: Mapped["Headline | None"] = relationship("Headline", back_populates="descriptions")


class Score(Base):
    """Evaluation score from Customer Persona or Brand Manager agent."""

    __tablename__ = "scores"
    __table_args__ = (
        UniqueConstraint("headline_id", "agent_type", name="uq_scores_headline_agent"),
        CheckConstraint("score >= 1 AND score <= 10", name="ck_scores_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    headline_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("headlines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_type: Mapped[str] = mapped_column(String(50), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    is_compliant: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    headline: Mapped["Headline"] = relationship("Headline", back_populates="scores")


class Shortlist(Base):
    """Moderator Agent top-5 shortlisted headline for a campaign brief."""

    __tablename__ = "shortlists"
    __table_args__ = (
        UniqueConstraint("brief_id", "headline_id", name="uq_shortlist_brief_headline"),
        UniqueConstraint("brief_id", "rank", name="uq_shortlist_brief_rank"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    brief_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("briefs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    headline_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("headlines.id", ondelete="CASCADE"), nullable=False
    )
    moderator_reason: Mapped[str] = mapped_column(Text, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    brief: Mapped["Brief"] = relationship("Brief", back_populates="shortlists")
    headline: Mapped["Headline"] = relationship("Headline", back_populates="shortlist_entry")
