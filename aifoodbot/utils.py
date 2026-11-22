"""Вспомогательные функции форматирования."""

from __future__ import annotations

from ai_analyzer import AnalysisResult


def progress_bar(current: float, goal: int, width: int = 12) -> str:
    """Текстовый прогресс-бар."""
    if goal <= 0:
        return "░" * width
    ratio = max(0.0, min(1.0, current / goal))
    filled = int(round(ratio * width))
    return "█" * filled + "░" * (width - filled)


def format_analysis(result: AnalysisResult) -> str:
    """Форматирует результат анализа для отправки пользователю."""
    if not result.items:
        return (
            "🤔 Не смог распознать еду.\n\n"
            + (result.comment or "Попробуйте другое фото или опишите блюдо текстом.")
        )

    lines = ["🍽 <b>Что я нашёл:</b>\n"]
    for item in result.items:
        weight = f" · {item.weight_g:g} г" if item.weight_g else ""
        lines.append(
            f"• <b>{item.name}</b>{weight}\n"
            f"  🔥 {item.calories:g} ккал · "
            f"Б {item.protein:g} · Ж {item.fat:g} · У {item.carbs:g}"
        )

    lines.append(
        "\n<b>Итого:</b> "
        f"{result.total_calories:g} ккал · "
        f"Б {result.total_protein:g} · Ж {result.total_fat:g} · У {result.total_carbs:g}"
    )
    if result.comment:
        lines.append(f"\n💬 {result.comment}")
    lines.append("\nСохранить в дневник?")
    return "\n".join(lines)


def format_day(meals: list[dict], totals: dict, goal: int, day_label: str) -> str:
    """Форматирует дневник за день."""
    lines = [f"📊 <b>Дневник · {day_label}</b>\n"]

    if not meals:
        lines.append(
            "Пока ничего не записано.\n\n"
            "Отправьте 📸 фото блюда, 🎤 голосовое или ⌨️ напишите, что съели."
        )
        return "\n".join(lines)

    for meal in meals:
        weight = f", {meal['weight_g']:g} г" if meal["weight_g"] else ""
        lines.append(
            f"<b>{meal['meal_time']}</b> · {meal['name']}{weight}\n"
            f"  🔥 {meal['calories']:g} ккал · "
            f"Б {meal['protein']:g} · Ж {meal['fat']:g} · У {meal['carbs']:g}"
        )

    calories = totals.get("calories", 0) or 0
    bar = progress_bar(calories, goal)
    left = goal - calories
    lines.append(
        f"\n<b>Итого за день:</b> {calories:g} / {goal} ккал\n"
        f"<code>{bar}</code>\n"
        f"Осталось: {left:g} ккал\n"
        f"Б {totals.get('protein', 0):g} · "
        f"Ж {totals.get('fat', 0):g} · У {totals.get('carbs', 0):g}"
    )
    return "\n".join(lines)


def format_week(data: dict[str, dict]) -> str:
    """Форматирует недельную статистику."""
    if not data:
        return "📈 За последние 7 дней записей нет."

    lines = ["📈 <b>Статистика за 7 дней</b>\n"]
    for day, row in data.items():
        lines.append(f"• <b>{day}</b> — {row['calories']:g} ккал")
    avg = sum(r["calories"] for r in data.values()) / len(data)
    lines.append(f"\nСреднее: {avg:g} ккал/день")
    return "\n".join(lines)
