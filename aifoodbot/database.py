"""Работа с базой данных SQLite (асинхронно через aiosqlite)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import AsyncIterator, Optional

import aiosqlite

from config import settings


class Database:
    def __init__(self, path: str | None = None) -> None:
        self.path = path or settings.database_path
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[aiosqlite.Connection]:
        db = await aiosqlite.connect(self.path)
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON")
        try:
            yield db
        finally:
            await db.close()

    # ------------------------------------------------------------------
    # Инициализация
    # ------------------------------------------------------------------
    async def init(self) -> None:
        async with self.connect() as db:
            await db.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id     INTEGER PRIMARY KEY,
                    first_name  TEXT NOT NULL DEFAULT '',
                    username    TEXT,
                    calorie_goal INTEGER NOT NULL DEFAULT 2000,
                    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS meals (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id     INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    meal_date   TEXT NOT NULL,
                    meal_time   TEXT NOT NULL,
                    name        TEXT NOT NULL,
                    weight_g    REAL,
                    calories    REAL NOT NULL,
                    protein     REAL NOT NULL DEFAULT 0,
                    fat         REAL NOT NULL DEFAULT 0,
                    carbs       REAL NOT NULL DEFAULT 0,
                    source      TEXT NOT NULL DEFAULT 'text',
                    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_meals_user_date
                    ON meals(user_id, meal_date);
                """
            )
            await db.commit()

    # ------------------------------------------------------------------
    # Пользователи
    # ------------------------------------------------------------------
    async def add_user(
        self, user_id: int, first_name: str, username: str | None
    ) -> None:
        async with self.connect() as db:
            await db.execute(
                """INSERT INTO users (user_id, first_name, username)
                   VALUES (?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET
                       first_name = excluded.first_name,
                       username   = excluded.username""",
                (user_id, first_name, username),
            )
            await db.commit()

    async def get_user(self, user_id: int) -> Optional[dict]:
        async with self.connect() as db:
            async with db.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            ) as cur:
                row = await cur.fetchone()
                return dict(row) if row else None

    async def set_goal(self, user_id: int, calories: int) -> None:
        async with self.connect() as db:
            await db.execute(
                "UPDATE users SET calorie_goal = ? WHERE user_id = ?",
                (calories, user_id),
            )
            await db.commit()

    # ------------------------------------------------------------------
    # Приёмы пищи
    # ------------------------------------------------------------------
    async def add_meal(
        self,
        user_id: int,
        name: str,
        calories: float,
        protein: float = 0,
        fat: float = 0,
        carbs: float = 0,
        weight_g: float | None = None,
        source: str = "text",
        when: datetime | None = None,
    ) -> int:
        when = when or datetime.now()
        async with self.connect() as db:
            cur = await db.execute(
                """INSERT INTO meals
                   (user_id, meal_date, meal_time, name, weight_g,
                    calories, protein, fat, carbs, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    when.date().isoformat(),
                    when.strftime("%H:%M"),
                    name,
                    weight_g,
                    round(calories, 1),
                    round(protein, 1),
                    round(fat, 1),
                    round(carbs, 1),
                    source,
                ),
            )
            await db.commit()
            return cur.lastrowid or 0

    async def delete_meal(self, meal_id: int, user_id: int) -> bool:
        async with self.connect() as db:
            cur = await db.execute(
                "DELETE FROM meals WHERE id = ? AND user_id = ?",
                (meal_id, user_id),
            )
            await db.commit()
            return cur.rowcount > 0

    async def get_meals_for_date(self, user_id: int, day: date) -> list[dict]:
        async with self.connect() as db:
            async with db.execute(
                """SELECT * FROM meals
                   WHERE user_id = ? AND meal_date = ?
                   ORDER BY meal_time, id""",
                (user_id, day.isoformat()),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]

    async def get_day_totals(self, user_id: int, day: date) -> dict:
        async with self.connect() as db:
            async with db.execute(
                """SELECT
                       COALESCE(SUM(calories), 0) AS calories,
                       COALESCE(SUM(protein), 0)  AS protein,
                       COALESCE(SUM(fat), 0)      AS fat,
                       COALESCE(SUM(carbs), 0)    AS carbs,
                       COUNT(*)                   AS count
                   FROM meals
                   WHERE user_id = ? AND meal_date = ?""",
                (user_id, day.isoformat()),
            ) as cur:
                row = await cur.fetchone()
                return dict(row) if row else {}

    async def get_recent_meals(self, user_id: int, days: int = 7) -> dict[str, dict]:
        async with self.connect() as db:
            async with db.execute(
                """SELECT meal_date,
                          SUM(calories) AS calories,
                          SUM(protein)  AS protein,
                          SUM(fat)      AS fat,
                          SUM(carbs)    AS carbs
                   FROM meals
                   WHERE user_id = ? AND meal_date >= date('now', ?)
                   GROUP BY meal_date
                   ORDER BY meal_date""",
                (user_id, f"-{days} days"),
            ) as cur:
                return {r["meal_date"]: dict(r) for r in await cur.fetchall()}

    async def count_users(self) -> int:
        async with self.connect() as db:
            async with db.execute("SELECT COUNT(*) FROM users") as cur:
                row = await cur.fetchone()
                return row[0] if row else 0


db = Database()
