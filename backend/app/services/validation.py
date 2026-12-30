"""Central Google Ads character validation utility.

All character counting is performed in Python — never trust an LLM to count characters.
Invalid headlines and descriptions are rejected with clear reasons and never truncated.
"""

from __future__ import annotations

MAX_HEADLINE_LENGTH = 30
MAX_DESCRIPTION_LENGTH = 90


def normalize_text(text: str) -> str:
    """Normalize copy for duplicate detection (trim, collapse spaces, lowercase)."""
    return " ".join((text or "").strip().split()).lower()


def validate_headline(text: str) -> bool:
    """Return True if headline is non-empty and within the 30-character Google Ads limit."""
    if not isinstance(text, str):
        return False
    cleaned = text.strip()
    return 0 < len(cleaned) <= MAX_HEADLINE_LENGTH


def validate_description(text: str) -> bool:
    """Return True if description is non-empty and within the 90-character Google Ads limit."""
    if not isinstance(text, str):
        return False
    cleaned = text.strip()
    return 0 < len(cleaned) <= MAX_DESCRIPTION_LENGTH


def check_headline(
    text: str, seen_normalized: set[str] | None = None
) -> tuple[bool, int, str | None]:
    """Validate a headline and return (is_valid, character_count, rejection_reason)."""
    cleaned = (text or "").strip()
    char_count = len(cleaned)

    if not cleaned:
        return False, 0, "Empty headline."

    if char_count > MAX_HEADLINE_LENGTH:
        return (
            False,
            char_count,
            f"Exceeds {MAX_HEADLINE_LENGTH}-character Google Ads limit ({char_count}/{MAX_HEADLINE_LENGTH}).",
        )

    norm = normalize_text(cleaned)
    if seen_normalized is not None:
        if norm in seen_normalized:
            return False, char_count, "Duplicate headline."
        seen_normalized.add(norm)

    return True, char_count, None


def check_description(
    text: str, seen_normalized: set[str] | None = None
) -> tuple[bool, int, str | None]:
    """Validate a description and return (is_valid, character_count, rejection_reason)."""
    cleaned = (text or "").strip()
    char_count = len(cleaned)

    if not cleaned:
        return False, 0, "Empty description."

    if char_count > MAX_DESCRIPTION_LENGTH:
        return (
            False,
            char_count,
            f"Exceeds {MAX_DESCRIPTION_LENGTH}-character Google Ads limit ({char_count}/{MAX_DESCRIPTION_LENGTH}).",
        )

    norm = normalize_text(cleaned)
    if seen_normalized is not None:
        if norm in seen_normalized:
            return False, char_count, "Duplicate description."
        seen_normalized.add(norm)

    return True, char_count, None
