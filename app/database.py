import logging
from pathlib import Path
from typing import Any, Dict, List

import aiosqlite


DB_PATH = Path(__file__).resolve().parents[1] / "data" / "expenses.db"
logger = logging.getLogger(__name__)


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    amount REAL,
    currency TEXT,
    merchant TEXT,
    category TEXT,
    date TEXT,
    raw_text TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


async def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute(CREATE_TABLE_SQL)
        await conn.commit()
    logger.info("Database initialized at %s", DB_PATH)


async def save_expense(
    user_id: int,
    amount: float,
    currency: str,
    merchant: str | None,
    category: str | None,
    date: str,
    raw_text: str,
) -> None:
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute(
            """
            INSERT INTO expenses (user_id, amount, currency, merchant, category, date, raw_text)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, amount, currency, merchant, category, date, raw_text),
        )
        await conn.commit()


async def get_expenses_by_period(user_id: int, start_date: str, end_date: str) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(
            """
            SELECT * FROM expenses
            WHERE user_id = ?
              AND date BETWEEN ? AND ?
            ORDER BY date DESC, created_at DESC
            """,
            (user_id, start_date, end_date),
        )
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_expenses_by_category(
    user_id: int, category: str, start_date: str, end_date: str
) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(
            """
            SELECT * FROM expenses
            WHERE user_id = ?
              AND category = ?
              AND date BETWEEN ? AND ?
            ORDER BY date DESC, created_at DESC
            """,
            (user_id, category, start_date, end_date),
        )
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_total_by_category(user_id: int, start_date: str, end_date: str) -> Dict[str, float]:
    async with aiosqlite.connect(DB_PATH) as conn:
        conn.row_factory = aiosqlite.Row
        cursor = await conn.execute(
            """
            SELECT category, SUM(amount) as total
            FROM expenses
            WHERE user_id = ?
              AND date BETWEEN ? AND ?
            GROUP BY category
            """,
            (user_id, start_date, end_date),
        )
        rows = await cursor.fetchall()
    totals: Dict[str, float] = {}
    for row in rows:
        totals[row["category"] or "other"] = row["total"] or 0.0
    return totals
