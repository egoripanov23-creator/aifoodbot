"""Обработчики нажатий на inline-кнопки."""

from __future__ import annotations

from datetime import date, timedelta

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database import db
from keyboards import (
    back_to_day,
    back_to_help,
    day_stats_keyboard,
    goal_keyboard,
    help_keyboard,
    main_reply_keyboard,
)
from states import FoodStates, GoalStates
from utils import format_day

router = Router()


def _chat(callback: CallbackQuery) -> Message:
    """Возвращает сообщение для ответа (может быть в сообщении или нет)."""
    if not isinstance(callback.message, Message):
        raise RuntimeError("Callback без сообщения")
    return callback.message


# ----------------------------------------------------------------------
# Главное меню / помощь
# ----------------------------------------------------------------------
@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
    """Возврат в главное меню: убираем inline, показываем reply-клавиатуру."""
    await state.clear()
    await _chat(callback).edit_text(
        "🏠 Главное меню.\n\nОтправьте фото еды, голосовое или напишите блюдо — я посчитаю калории 👇"
    )
    await callback.message.answer(
        "Используйте кнопки меню:", reply_markup=main_reply_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "help")
@router.callback_query(F.data.startswith("help_"))
async def cb_help(callback: CallbackQuery) -> None:
    data = callback.data or ""
    hints = {
        "help_photo": (
            "📸 <b>Фото</b>\n\n"
            "Сфотографируйте блюдо сверху, чтобы были видны все компоненты. "
            "Рядом можно положить вилку — поможет определить размер порции. "
            "В подписи к фото укажите вес, если знаете."
        ),
        "help_voice": (
            "🎤 <b>Голос</b>\n\n"
            "Нажмите на микрофон и скажите, что съели.\n"
            "Например: «двести грамм куриной грудки и сто грамм риса»."
        ),
        "help_text": (
            "⌨️ <b>Текст</b>\n\n"
            "Напишите описание блюда и порцию.\n"
            "Например: «2 яйца, тост с маслом, капучино».\n"
            "Чем точнее вес — тем точнее результат."
        ),
    }
    if data in hints:
        await _chat(callback).edit_text(hints[data], reply_markup=back_to_help())
    else:
        await _chat(callback).edit_text(
            "❓ <b>Как добавить приём пищи?</b>\n\nВыберите способ ввода:",
            reply_markup=help_keyboard(),
        )
    await callback.answer()


# ----------------------------------------------------------------------
# Цели
# ----------------------------------------------------------------------
@router.callback_query(F.data == "goal")
async def cb_goal(callback: CallbackQuery) -> None:
    await _chat(callback).edit_text(
        "🎯 <b>Цель по калориям</b>\n\nВыберите готовое значение или введите своё:",
        reply_markup=goal_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("goal_"), F.data != "goal_custom")
async def cb_goal_preset(callback: CallbackQuery, state: FSMContext) -> None:
    try:
        value = int((callback.data or "").split("_")[1])
    except (ValueError, IndexError):
        await callback.answer("Некорректное значение", show_alert=True)
        return
    await db.set_goal(callback.from_user.id, value)
    await state.clear()
    await _chat(callback).edit_text(
        f"✅ Цель установлена: {value} ккал/день",
        reply_markup=main_reply_keyboard(),
    )
    await callback.answer("Цель сохранена")


@router.callback_query(F.data == "goal_custom")
async def cb_goal_custom(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(GoalStates.waiting_custom)
    await _chat(callback).edit_text(
        "✏️ Введите вашу цель по калориям — число от 800 до 10 000.\n\n"
        "Например: <code>1800</code>"
    )
    await callback.answer()


# ----------------------------------------------------------------------
# Подтверждение сохранения еды
# ----------------------------------------------------------------------
@router.callback_query(F.data == "save_meal")
async def cb_save_meal(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    items = data.get("pending_items", [])
    total = data.get("pending_total", {})
    source = data.get("pending_source", "text")

    if not items:
        await callback.answer("Нет данных для сохранения", show_alert=True)
        return

    name = ", ".join(item["name"] for item in items)
    weight = items[0].get("weight_g") if len(items) == 1 else None
    await db.add_meal(
        user_id=callback.from_user.id,
        name=name,
        calories=total.get("calories", 0),
        protein=total.get("protein", 0),
        fat=total.get("fat", 0),
        carbs=total.get("carbs", 0),
        weight_g=weight,
        source=source,
    )
    await state.clear()
    await _chat(callback).edit_text(
        f"✅ Сохранено в дневник: <b>{name}</b> · {total.get('calories', 0):g} ккал",
        reply_markup=main_reply_keyboard(),
    )
    await callback.answer("В дневнике!")


@router.callback_query(F.data == "cancel")
async def cb_cancel_meal(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await _chat(callback).edit_text(
        "❌ Запись отменена.\n\nОтправьте фото, голосовое или напишите блюдо, чтобы добавить новый приём пищи.",
    )
    await callback.message.answer("Готов к работе 👇", reply_markup=main_reply_keyboard())
    await callback.answer()


@router.callback_query(F.data == "redo")
async def cb_redo(callback: CallbackQuery, state: FSMContext) -> None:
    """Просит пользователя отправить фото/описание заново."""
    await state.clear()
    await _chat(callback).edit_text(
        "Хорошо, отправьте фото или напишите описание ещё раз 👇",
        reply_markup=main_reply_keyboard(),
    )
    await callback.answer()


# ----------------------------------------------------------------------
# Дневник: навигация по дням и удаление
# ----------------------------------------------------------------------
async def _show_day(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    offset = data.get("day_offset", 0)
    user = await db.get_user(callback.from_user.id)
    goal = user["calorie_goal"] if user else 2000
    day = date.today() + timedelta(days=offset)
    label = (
        "сегодня"
        if offset == 0
        else "вчера" if offset == -1 else "завтра" if offset == 1 else day.isoformat()
    )
    meals = await db.get_meals_for_date(callback.from_user.id, day)
    totals = await db.get_day_totals(callback.from_user.id, day)
    await _chat(callback).edit_text(
        format_day(meals, totals, goal, label),
        reply_markup=day_stats_keyboard(),
    )


@router.callback_query(F.data == "day_today")
async def cb_day_today(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(day_offset=0)
    await _show_day(callback, state)
    await callback.answer()


@router.callback_query(F.data == "day_prev")
async def cb_day_prev(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.update_data(day_offset=data.get("day_offset", 0) - 1)
    await _show_day(callback, state)
    await callback.answer()


@router.callback_query(F.data == "day_next")
async def cb_day_next(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.update_data(day_offset=data.get("day_offset", 0) + 1)
    await _show_day(callback, state)
    await callback.answer()


@router.callback_query(F.data == "delete_mode")
async def cb_delete_mode(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    offset = data.get("day_offset", 0)
    day = date.today() + timedelta(days=offset)
    meals = await db.get_meals_for_date(callback.from_user.id, day)
    if not meals:
        await callback.answer("Записей нет — нечего удалять", show_alert=True)
        return

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    buttons = [
        [InlineKeyboardButton(text=f"🗑️ {m['meal_time']} — {m['name'][:30]}", callback_data=f"del_{m['id']}")]
        for m in meals
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="day_today")])
    await _chat(callback).edit_text(
        "🗑️ <b>Удаление записи</b>\n\nВыберите приём пищи, который хотите удалить:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await state.set_state(FoodStates.choosing_delete)
    await callback.answer()


@router.message(FoodStates.choosing_delete)
async def choosing_delete_text(message: Message, state: FSMContext) -> None:
    """Пользователь написал текст вместо того, чтобы нажать кнопку удаления."""
    await message.answer(
        "👆 Пожалуйста, нажмите на кнопку с записью выше, чтобы удалить её.\n\n"
        "Или нажмите <b>◀️ Назад</b>, чтобы вернуться в дневник."
    )


@router.callback_query(F.data.startswith("del_"))
async def cb_delete(callback: CallbackQuery, state: FSMContext) -> None:
    try:
        meal_id = int((callback.data or "").split("_")[1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная запись", show_alert=True)
        return
    ok = await db.delete_meal(meal_id, callback.from_user.id)
    await state.update_data(day_offset=0)
    await _show_day(callback, state)
    await state.clear()
    await callback.answer("Удалено" if ok else "Не найдено")
