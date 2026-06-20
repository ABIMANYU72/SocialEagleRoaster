import json
import logging
from openai import OpenAI
from app.core.config import settings
from app.services.github_service import RepoData
from app.services.roast_service import build_review_prompt

logger = logging.getLogger("app.services.ai")


def get_openai_client() -> OpenAI:
    return OpenAI(api_key=settings.OPENAI_API_KEY)


async def generate_review(
    repo_data: RepoData,
    week_number: int,
    assignment_title: str,
    custom_rubric: str | None = None,
) -> dict:
    """
    Call OpenAI GPT-4o-mini with a repo-specific roast prompt and return parsed JSON.

    Returns: {score, roast, what_worked, what_must_die, your_mission, technical_summary}
    """
    prompt = build_review_prompt(repo_data, week_number, assignment_title, custom_rubric)

    client = get_openai_client()

    logger.info(
        "Calling OpenAI for week=%d repo=%s/%s",
        week_number, repo_data.owner, repo_data.repo,
    )

    # OpenAI SDK is synchronous; safe to call directly inside a background task thread
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are Social Eagle AI — a technical code reviewer who gives savage but "
                    "educational feedback. Always respond with valid JSON only."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.8,
        max_tokens=1500,
        response_format={"type": "json_object"},
    )

    raw_content = response.choices[0].message.content
    logger.info(
        "OpenAI response received, tokens=%d",
        response.usage.total_tokens if response.usage else 0,
    )

    try:
        result = json.loads(raw_content)
    except json.JSONDecodeError as e:
        logger.error(
            "Failed to parse OpenAI JSON response: %s | raw: %s", e, raw_content[:500]
        )
        raise ValueError(f"AI returned invalid JSON: {e}")

    # Validate required fields
    required = ["score", "roast", "what_worked", "what_must_die", "your_mission"]
    for field in required:
        if field not in result:
            raise ValueError(f"AI response missing required field: {field}")

    # Clamp score to valid range
    score = int(result["score"])
    if not 1 <= score <= 10:
        score = max(1, min(10, score))
    result["score"] = score

    # Normalise lists in case the model returned a plain string
    if isinstance(result["what_worked"], str):
        result["what_worked"] = [result["what_worked"]]
    if isinstance(result["what_must_die"], str):
        result["what_must_die"] = [result["what_must_die"]]

    return result
