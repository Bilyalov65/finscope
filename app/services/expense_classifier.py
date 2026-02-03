import json
import logging
from pathlib import Path
from typing import Any, Dict

from openai import AsyncOpenAI

from app.config import settings


logger = logging.getLogger(__name__)
client = AsyncOpenAI(api_key=settings.openai_api_key)
PROMPT_PATH = Path(__file__).resolve().parents[2] / "prompts" / "expense_categorization.md"


def _load_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


async def classify_expense(user_text: str, parsed: Dict[str, Any]) -> str:
    """
    Classify expense into a category using LLM.
    Returns category key string. On error returns "other".
    """
    system_prompt = _load_prompt()
    payload = {
        "user_text": user_text,
        "amount": parsed.get("amount"),
        "merchant": parsed.get("merchant"),
    }
    logger.info("Sending to LLM (category): %s", payload)

    try:
        response = await client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            response_format={"type": "json_object"},
        )
    except Exception:  # noqa: BLE001
        logger.exception("OpenAI API call failed (category)")
        return "other"

    content = response.choices[0].message.content
    logger.info("LLM raw response (category): %s", content)

    try:
        data = json.loads(content or "{}")
    except json.JSONDecodeError:
        logger.exception("Failed to decode LLM JSON (category)")
        return "other"

    category = data.get("category")
    if isinstance(category, str):
        return category
    return "other"
