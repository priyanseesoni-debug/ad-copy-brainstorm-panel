"""Pydantic request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BriefCreate(BaseModel):
    client_name: str = Field(..., min_length=1, max_length=200)
    product_name: str = Field(..., min_length=1, max_length=200)
    product_description: str = Field(..., min_length=1)
    target_audience: str = Field(..., min_length=1)
    audience_location: str = Field(..., min_length=1, max_length=200)
    key_benefits: str = Field(..., min_length=1)
    brand_voice: str = Field(..., min_length=1)
    brand_rules: str = Field(..., min_length=1)


class BriefSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_name: str
    product_name: str
    audience_location: str
    status: str
    failed_agent: str | None = None
    error_message: str | None = None
    created_at: datetime
    headline_count: int = 0
    valid_headline_count: int = 0
    rejected_headline_count: int = 0
    shortlisted_count: int = 0
    favourite_count: int = 0


class BriefDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    client_name: str
    product_name: str
    product_description: str
    target_audience: str
    audience_location: str
    key_benefits: str
    brand_voice: str
    brand_rules: str
    status: str
    failed_agent: str | None = None
    error_message: str | None = None
    customer_persona_profile: str | None = None
    created_at: datetime


class ScoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    headline_id: int
    agent_type: str
    score: int
    reason: str
    is_compliant: bool | None = None
    created_at: datetime


class HeadlineResultOut(BaseModel):
    id: int
    brief_id: int
    headline_text: str
    character_count: int
    is_valid: bool
    validation_reason: str | None = None
    is_favourite: bool
    created_at: datetime
    customer_score: int | None = None
    customer_reason: str | None = None
    brand_score: int | None = None
    brand_reason: str | None = None
    is_compliant: bool | None = None
    combined_score: float | None = None
    is_shortlisted: bool = False
    shortlist_rank: int | None = None
    moderator_reason: str | None = None


class DescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    brief_id: int
    headline_id: int | None = None
    description_text: str
    character_count: int
    is_valid: bool
    validation_reason: str | None = None
    created_at: datetime


class ShortlistItemOut(BaseModel):
    rank: int
    headline_id: int
    headline_text: str
    character_count: int
    customer_score: int | None = None
    customer_reason: str | None = None
    brand_score: int | None = None
    brand_reason: str | None = None
    combined_score: float | None = None
    is_compliant: bool | None = None
    is_favourite: bool
    moderator_reason: str


class PanelResultsOut(BaseModel):
    brief: BriefDetail
    headlines: list[HeadlineResultOut]
    rejected_headlines: list[HeadlineResultOut]
    descriptions: list[DescriptionOut]
    rejected_descriptions: list[DescriptionOut]
    shortlist: list[ShortlistItemOut]
    favourites: list[HeadlineResultOut]


class FavouriteToggleResponse(BaseModel):
    id: int
    brief_id: int
    headline_text: str
    is_favourite: bool


class RetryAgentRequest(BaseModel):
    agent: Literal["copywriter", "customer_persona", "brand_manager", "moderator"]


class ValidateCheckRequest(BaseModel):
    text: str
    kind: Literal["headline", "description"] = "headline"


class ValidateCheckResponse(BaseModel):
    text: str
    kind: str
    character_count: int
    max_length: int
    is_valid: bool
    reason: str | None = None
