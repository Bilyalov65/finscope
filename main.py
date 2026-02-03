import asyncio
import logging

from app.bot import create_bot, create_dispatcher
from app.config import settings
from app.database import init_db


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    bot = create_bot()
    dispatcher = create_dispatcher()

    await init_db()
    logging.info("Starting polling")
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
