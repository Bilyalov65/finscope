from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message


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
    await message.answer(
        f"Записал трату: {message.text}\n"
        "Сейчас это заглушка — добавьте валидацию и сохранение в хранилище."
    )
