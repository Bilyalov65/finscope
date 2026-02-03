import logging

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.database import save_expense
from app.services.categories import CATEGORY_LABELS
from app.services.expense_classifier import classify_expense
from app.services.expense_parser import parse_expense


router = Router()


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    await message.answer(
        "Привет! Я помогу трекать расходы. "
        "Отправь сумму и категорию, например: 450 кафе"
    )


@router.message(Command("help"))
async def handle_help(message: Message) -> None:
    await message.answer(
        "Примеры:\n"
        "- 450 кафе\n"
        "- 1200 продукты\n"
        "Я запишу и покажу сводки (пока заглушка)."
    )


@router.message()
async def handle_expense(message: Message) -> None:
    logger = logging.getLogger(__name__)
    if message.text and message.text.startswith("/"):
        return
    if not message.from_user:
        await message.answer("Не удалось определить пользователя.")
        return

    try:
        parsed = await parse_expense(message.text or "")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error during parsing")
        await message.answer("Ошибка, попробуй позже")
        return

    if parsed.get("error"):
        await message.answer("Ошибка, попробуй позже")
        return

    amount = parsed.get("amount")
    if amount is None:
        await message.answer("Не удалось распознать сумму. Попробуй написать иначе.")
        return

    currency = parsed.get("currency") or "RUB"
    merchant = parsed.get("merchant") or "—"
    expense_date = parsed.get("date") or "—"

    try:
        amount_value = float(amount)
        amount_text = f"{amount_value:,.2f}".rstrip("0").rstrip(".").replace(",", " ")
    except (TypeError, ValueError):
        amount_text = str(amount)

    try:
        category_key = await classify_expense(message.text or "", parsed)
    except Exception:  # noqa: BLE001
        logger.exception("Unexpected error during classification")
        category_key = "other"

    category_label = CATEGORY_LABELS.get(category_key, CATEGORY_LABELS["other"])

    try:
        await save_expense(
            user_id=message.from_user.id,
            amount=float(amount_value),
            currency=currency,
            merchant=parsed.get("merchant"),
            category=category_key,
            date=str(expense_date),
            raw_text=message.text or "",
        )
    except Exception:  # noqa: BLE001
        logger.exception("Failed to save expense")

    await message.answer(
        "✅ Записано:\n"
        f"💰 Сумма: {amount_text} {currency}\n"
        f"🏪 Получатель: {merchant}\n"
        f"📅 Дата: {expense_date}\n"
        f"🏷 Категория: {category_label}"
    )
