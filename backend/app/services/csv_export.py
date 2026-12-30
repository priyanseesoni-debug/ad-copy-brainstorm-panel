"""Google Ads Editor-compatible CSV export using Python's built-in csv module."""

from __future__ import annotations

import csv
import io

from app.models import Brief, Description, Headline
from app.services.validation import validate_description, validate_headline

CSV_HEADERS = [
    "Campaign Name",
    "Ad Group",
    "Headline 1",
    "Headline 2",
    "Headline 3",
    "Description 1",
    "Description 2",
    "Final URL",
]


def _chunk(items: list[str], size: int) -> list[list[str]]:
    if not items:
        return []
    return [items[i : i + size] for i in range(0, len(items), size)]


def build_google_ads_csv(
    brief: Brief,
    headlines: list[Headline],
    descriptions: list[Description],
    scope: str = "all",
) -> str:
    """Build a validated CSV export string for Google Ads Editor bulk-upload workflows.

    Never exports invalid copy (re-validates lengths with Python before writing).
    Leaves Final URL blank because the user has not supplied one.
    """
    campaign_name = f"{brief.client_name} - {brief.product_name}".strip()
    ad_group = f"{brief.product_name} ({brief.audience_location})".strip()

    valid_headline_texts = [
        h.headline_text.strip()
        for h in headlines
        if h.is_valid and validate_headline(h.headline_text)
    ]
    valid_description_texts = [
        d.description_text.strip()
        for d in descriptions
        if d.is_valid and validate_description(d.description_text)
    ]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(CSV_HEADERS)

    if scope == "descriptions":
        desc_groups = _chunk(valid_description_texts, 2)
        for dg in desc_groups:
            writer.writerow(
                [
                    campaign_name,
                    ad_group,
                    "",
                    "",
                    "",
                    dg[0] if len(dg) > 0 else "",
                    dg[1] if len(dg) > 1 else "",
                    "",
                ]
            )
        return output.getvalue()

    headline_groups = _chunk(valid_headline_texts, 3)
    desc_groups = _chunk(valid_description_texts, 2)

    if not headline_groups:
        return output.getvalue()

    for idx, hg in enumerate(headline_groups):
        dg = desc_groups[idx % len(desc_groups)] if desc_groups else []
        writer.writerow(
            [
                campaign_name,
                ad_group,
                hg[0] if len(hg) > 0 else "",
                hg[1] if len(hg) > 1 else "",
                hg[2] if len(hg) > 2 else "",
                dg[0] if len(dg) > 0 else "",
                dg[1] if len(dg) > 1 else "",
                "",
            ]
        )

    return output.getvalue()
