import json
import logging
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict

from openai import AsyncOpenAI

from app.config import settings


logger = logging.getLogger(__name__)
client = AsyncOpenAI(api_key=settings.openai_api_key)
PROMPT_PATH = Path(__file__).resolve().parents[2] / "prompts" / "expense_ingestion.md"


def _load_prompt() -> str:
    prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
    moscow_tz = timezone(timedelta(hours=3))
    today = datetime.now(moscow_tz).date()
    return (
        prompt_template
        .replace("{current_date}", today.isoformat())
        .replace("{current_year}", str(today.year))
    )


async def parse_expense(user_text: str) -> Dict[str, Any]:
    """
    Call LLM to parse expense fields from user text.
    Returns a dict with keys: amount, merchant, date, currency.
    On error returns dict with key "error".
    """
    system_prompt = _load_prompt()
    logger.info("Sending to LLM: %s", user_text)

    try:
        response = await client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
            response_format={"type": "json_object"},
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("OpenAI API call failed")
        return {"error": str(exc)}

    message_content = response.choices[0].message.content
    logger.info("LLM raw response: %s", message_content)

    try:
        parsed = json.loads(message_content or "{}")
    except json.JSONDecodeError as exc:
        logger.exception("Failed to decode LLM JSON")
        return {"error": f"invalid JSON from model: {exc}"}

    moscow_tz = timezone(timedelta(hours=3))
    today = datetime.now(moscow_tz).date()
    if parsed.get("date") is None:
        parsed["date"] = today

    return parsed
