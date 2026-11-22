"""Локальный самотест основной логики без Telegram и API-ключей."""

import asyncio
from datetime import date

from ai_analyzer import analyzer
from database import db
from utils import format_analysis, format_day, format_week


async def main() -> None:
    await db.init()
    await db.add_user(12345, "Тест", "test_user")

    result = await analyzer.analyze_text("курица и рис")
    print("=== Анализ ===")
    print(format_analysis(result))

    await db.add_meal(
        user_id=12345,
        name="Курица, Рис",
        calories=result.total_calories,
        protein=result.total_protein,
        fat=result.total_fat,
        carbs=result.total_carbs,
        weight_g=250,
        source="text",
    )

    meals = await db.get_meals_for_date(12345, date.today())
    totals = await db.get_day_totals(12345, date.today())
    print("\n=== Дневник ===")
    print(format_day(meals, totals, 2000, "сегодня"))

    week = await db.get_recent_meals(12345, 7)
    print("\n=== Неделя ===")
    print(format_week(week))

    users = await db.count_users()
    print(f"\nПользователей в БД: {users}")
    print("SELFTEST OK")


if __name__ == "__main__":
    asyncio.run(main())
