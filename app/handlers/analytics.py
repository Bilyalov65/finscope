import logging
from datetime import date, timedelta
from typing import Dict, List, Tuple

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.database import get_expenses_by_period, get_total_by_category
from app.services.categories import CATEGORY_LABELS


router = Router()
logger = logging.getLogger(__name__)

MONTH_NAMES = {
    1: "январь",
    2: "февраль",
    3: "март",
    4: "апрель",
    5: "май",
    6: "июнь",
    7: "июль",
    8: "август",
    9: "сентябрь",
    10: "октябрь",
    11: "ноябрь",
    12: "декабрь",
}


def format_amount(value: float, currency: str | None = "RUB") -> str:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    formatted = f"{num:,.2f}".rstrip("0").rstrip(".").replace(",", " ")
    symbol_map = {"RUB": "₽", "USD": "$", "EUR": "€"}
    symbol = symbol_map.get(currency or "RUB", currency or "")
    return f"{formatted} {symbol}".strip()


def format_date(iso_date: str | None) -> str:
    if not iso_date:
        return "—"
    try:
        d = date.fromisoformat(str(iso_date))
        return d.strftime("%d.%m")
    except ValueError:
        return str(iso_date)


def get_month_range(today: date | None = None) -> Tuple[str, str]:
    today = today or date.today()
    start = today.replace(day=1)
    if start.month == 12:
        next_month = start.replace(year=start.year + 1, month=1)
    else:
        next_month = start.replace(month=start.month + 1)
    end = next_month - timedelta(days=1)
    return start.isoformat(), end.isoformat()


def sort_totals(totals: Dict[str, float]) -> List[Tuple[str, float]]:
    return sorted(totals.items(), key=lambda item: item[1], reverse=True)


async def _send_stats(message: Message) -> None:
    if not message.from_user:
        await message.answer("Не удалось определить пользователя.")
        return
    user_id = message.from_user.id
    start, end = get_month_range()

    try:
        totals = await get_total_by_category(user_id, start, end)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to fetch stats")
        await message.answer("Ошибка при получении статистики. Попробуй позже.")
        return

    if not totals:
        await message.answer("Нет данных за текущий месяц.")
        return

    total_sum = sum(totals.values())
    top_items = sort_totals(totals)[:5]
    month_name = MONTH_NAMES.get(date.fromisoformat(start).month, "").capitalize()
    year = date.fromisoformat(start).year

    lines = [
        f"📊 Статистика за {month_name} {year}:",
        f"Всего потрачено: {format_amount(total_sum)}",
        "",
    ]
    for category, amount in top_items:
        label = CATEGORY_LABELS.get(category, category or "—")
        lines.append(f"{label}: {format_amount(amount)}")

    await message.answer("\n".join(lines))


@router.message(Command("stats"))
@router.message(Command("month"))
async def handle_stats(message: Message) -> None:
    await _send_stats(message)


@router.message(Command("history"))
async def handle_history(message: Message) -> None:
    if not message.from_user:
        await message.answer("Не удалось определить пользователя.")
        return
    user_id = message.from_user.id
    try:
        expenses = await get_expenses_by_period(user_id, "0001-01-01", "9999-12-31")
    except Exception:  # noqa: BLE001
        logger.exception("Failed to fetch history")
        await message.answer("Ошибка при получении истории. Попробуй позже.")
        return

    if not expenses:
        await message.answer("Пока нет расходов.")
        return

    lines = ["📋 Последние расходы:"]
    for exp in expenses[:10]:
        dt = format_date(exp.get("date"))
        amt = format_amount(exp.get("amount"), exp.get("currency"))
        merchant = exp.get("merchant") or "—"
        cat_label = CATEGORY_LABELS.get(exp.get("category"), CATEGORY_LABELS["other"])
        lines.append(f"• {dt} — {amt} — {merchant} — {cat_label}")

    await message.answer("\n".join(lines))


@router.message(Command("all"))
async def handle_all(message: Message) -> None:
    if not message.from_user:
        await message.answer("Не удалось определить пользователя.")
        return
    user_id = message.from_user.id
    try:
        totals = await get_total_by_category(user_id, "0001-01-01", "9999-12-31")
    except Exception:  # noqa: BLE001
        logger.exception("Failed to fetch totals")
        await message.answer("Ошибка при получении статистики. Попробуй позже.")
        return

    if not totals:
        await message.answer("Пока нет расходов.")
        return

    total_sum = sum(totals.values())
    sorted_totals = sort_totals(totals)

    lines = [
        "📊 Сумма по категориям за всё время:",
        f"Всего: {format_amount(total_sum)}",
        "",
    ]
    for category, amount in sorted_totals:
        label = CATEGORY_LABELS.get(category, category or "—")
        lines.append(f"{label}: {format_amount(amount)}")

    await message.answer("\n".join(lines))
