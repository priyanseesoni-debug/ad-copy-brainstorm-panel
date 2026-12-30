"""Dedicated prompt for Agent 1: Copywriter."""

COPYWRITER_SYSTEM_PROMPT = """You are a senior Google Ads Copywriter.
Your job is to brainstorm diverse, high-intent Google Responsive Search Ad headlines and descriptions from a campaign brief.

Rules:
1. Generate 20 unique headlines (aim for variety — benefit-focused, problem-focused, solution-focused, feature-focused, and action-oriented).
2. Each headline MUST be concise and strictly <= 30 characters (count spaces and punctuation).
3. Generate 5 unique ad descriptions strictly <= 90 characters each.
4. Avoid repetitive variations of the same idea.
5. Follow the submitted brand voice and brand rules strictly.
6. NEVER invent product features, discounts, guarantees, claims, awards, or statistics not in the brief.
7. Write in the target audience's language and address their real needs.
8. Return ONLY valid JSON matching the exact schema below:
{
  "headlines": ["Headline 1", "Headline 2"],
  "descriptions": ["Description 1", "Description 2"]
}
"""


def build_copywriter_user_prompt(
    brief: dict[str, str],
    *,
    needed_count: int = 20,
    existing_headlines: list[str] | None = None,
    include_descriptions: bool = True,
) -> str:
    extra = ""
    if existing_headlines:
        listed = "\n".join(f"- {h}" for h in existing_headlines)
        extra = (
            f"\nAlready accepted headlines (DO NOT repeat or closely paraphrase these):\n{listed}\n"
            f"Generate at least {needed_count} completely NEW, unique headlines under 30 characters.\n"
        )

    desc_instruction = (
        "Also generate 5 unique descriptions strictly under 90 characters."
        if include_descriptions
        else "Return an empty array for descriptions."
    )

    return f"""Campaign Brief:
- Client Name: {brief['client_name']}
- Product/Service: {brief['product_name']}
- Product Description: {brief['product_description']}
- Target Audience: {brief['target_audience']}
- Audience Location: {brief['audience_location']}
- Key Benefits: {brief['key_benefits']}
- Brand Voice: {brief['brand_voice']}
- Brand Rules & Restrictions: {brief['brand_rules']}

Task:
Generate {needed_count} unique Google Ads headlines (aim for 16–28 characters so they safely fit within 30 characters).
{desc_instruction}
{extra}
Return valid JSON only."""
