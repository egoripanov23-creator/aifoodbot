"""Обработчики команд: /start, /help, /day, /week, /goal и др."""

from __future__ import annotations

from datetime import date, timedelta

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import settings
from database import db
from keyboards import (
    goal_keyboard,
    help_keyboard,
    main_reply_keyboard,
    welcome_inline,
    day_stats_keyboard,
)
from states import GoalStates
from utils import format_day, format_week

router = Router()


# ----------------------------------------------------------------------
# /start
# ----------------------------------------------------------------------
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = message.from_user
    await db.add_user(user.id, user.first_name, user.username)

    name = user.first_name or "друг"
    demo = " (демо-режим)" if settings.demo_mode else ""
    text = (
        f"👋 Здравствуйте, {name}!{demo}\n\n"
        "Я <b>AIFoodBot</b> — считаю калории и БЖУ по фото, голосу или тексту.\n\n"
        "📸 Просто отправьте фото блюда — я распознаю продукты и посчитаю "
        "калории, белки, жиры и углеводы.\n"
        "🎤 Можно записать голосом: «двести грамм курицы и сто грамм риса».\n"
        "⌨️ Или написать текстом: «2 яйца и тост».\n\n"
        "Всё автоматически попадёт в ваш дневник. Пользуясь ботом, вы принимаете "
        "условия использования и политику конфиденциальности."
    )
    await message.answer(text, reply_markup=main_reply_keyboard())
    await message.answer("Начнём с настройки цели 👇", reply_markup=welcome_inline())


# ----------------------------------------------------------------------
# /help
# ----------------------------------------------------------------------
@router.message(Command("help"))
@router.message(F.text == "❓ Помощь")
async def cmd_help(message: Message) -> None:
    text = (
        "❓ <b>Как пользоваться ботом</b>\n\n"
        "Отправьте один из типов сообщений:\n"
        "• 📸 <b>Фото</b> — сфотографируйте тарелку сверху, я определю блюда и порции.\n"
        "• 🎤 <b>Голос</b> — скажите, что съели, я расшифрую и посчитаю.\n"
        "• ⌨️ <b>Текст</b> — напишите «300 г гречки с курицей».\n\n"
        "<b>Команды:</b>\n"
        "/start — запуск бота\n"
        "/day — дневник на сегодня\n"
        "/week — статистика за неделю\n"
        "/goal — установить цель по калориям\n"
        "/bots — другие проекты\n"
        "/cancel — отменить действие\n\n"
        "Кнопки под сообщением позволяют сохранить результат, пересчитать "
        "или удалить запись."
    )
    await message.answer(text, reply_markup=help_keyboard())


# ----------------------------------------------------------------------
# /day и кнопка «День»
# ----------------------------------------------------------------------
@router.message(Command("day"))
@router.message(F.text == "📊 День")
async def cmd_day(message: Message, state: FSMContext) -> None:
    await state.update_data(day_offset=0)
    await _render_day(message, user_id=message.from_user.id, offset=0)


async def _render_day(message: Message, user_id: int, offset: int) -> None:
    user = await db.get_user(user_id)
    goal = user["calorie_goal"] if user else 2000
    day = date.today() + timedelta(days=offset)
    label = (
        "сегодня"
        if offset == 0
        else "вчера" if offset == -1 else "завтра" if offset == 1 else day.isoformat()
    )
    meals = await db.get_meals_for_date(user_id, day)
    totals = await db.get_day_totals(user_id, day)
    await message.answer(
        format_day(meals, totals, goal, label),
        reply_markup=day_stats_keyboard(),
    )


# ----------------------------------------------------------------------
# /week и кнопка «Неделя»
# ----------------------------------------------------------------------
@router.message(Command("week"))
@router.message(F.text == "📈 Неделя")
async def cmd_week(message: Message) -> None:
    data = await db.get_recent_meals(message.from_user.id, days=7)
    await message.answer(format_week(data))


# ----------------------------------------------------------------------
# /goal и кнопка «Цель»
# ----------------------------------------------------------------------
@router.message(Command("goal"))
@router.message(F.text == "🎯 Цель")
async def cmd_goal(message: Message) -> None:
    user = await db.get_user(message.from_user.id)
    current = user["calorie_goal"] if user else 2000
    await message.answer(
        f"🎯 <b>Ваша цель: {current} ккал/день</b>\n\n"
        "Выберите новую цель или введите своё значение:",
        reply_markup=goal_keyboard(),
    )


@router.message(GoalStates.waiting_custom)
async def goal_custom(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text.isdigit() or not (800 <= int(text) <= 10000):
        await message.answer("Введите число от 800 до 10000 (например, 1800):")
        return
    await db.set_goal(message.from_user.id, int(text))
    await state.clear()
    await message.answer(
        f"✅ Цель обновлена: {text} ккал/день",
        reply_markup=main_reply_keyboard(),
    )


# ----------------------------------------------------------------------
# /bots — другие проекты (как у оригинального бота)
# ----------------------------------------------------------------------
@router.message(Command("bots"))
async def cmd_bots(message: Message) -> None:
    await message.answer(
        "🤖 <b>Наши другие проекты:</b>\n\n"
        "• @aiffoodbot — AI-подсчёт калорий по фото\n"
        "• @calories_by_photo_bot — калории по фото, голосу и тексту\n\n"
        "Разработано с заботой о вашем питании 💚"
    )


# ----------------------------------------------------------------------
# /cancel
# ----------------------------------------------------------------------
@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Действие отменено.", reply_markup=main_reply_keyboard()
    )


# ----------------------------------------------------------------------
# /stats (админка)
# ----------------------------------------------------------------------
@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if settings.admin_ids and message.from_user.id not in settings.admin_ids:
        return
    count = await db.count_users()
    await message.answer(f"👥 Всего пользователей: {count}")
