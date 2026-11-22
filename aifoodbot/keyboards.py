"""Клавиатуры бота (inline и reply)."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)


# ----------------------------------------------------------------------
# Reply-клавиатура (постоянная панель кнопок)
# ----------------------------------------------------------------------
def main_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 День"), KeyboardButton(text="📈 Неделя")],
            [KeyboardButton(text="🎯 Цель"), KeyboardButton(text="❓ Помощь")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Отправьте фото еды или опишите блюдо…",
    )


def remove_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


# ----------------------------------------------------------------------
# Inline-клавиатуры
# ----------------------------------------------------------------------
def welcome_inline() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎯 Указать цель", callback_data="goal")],
            [InlineKeyboardButton(text="📖 Как пользоваться", callback_data="help")],
        ]
    )


def analyze_confirm() -> InlineKeyboardMarkup:
    """Кнопки под результатом анализа."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ В дневник", callback_data="save_meal"),
                InlineKeyboardButton(text="🔄 Пересчитать", callback_data="redo"),
            ],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")],
        ]
    )


def day_stats_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="◀️ Вчера", callback_data="day_prev"),
                InlineKeyboardButton(text="📅 Сегодня", callback_data="day_today"),
                InlineKeyboardButton(text="Завтра ▶️", callback_data="day_next"),
            ],
            [InlineKeyboardButton(text="🗑️ Удалить запись", callback_data="delete_mode")],
        ]
    )


def goal_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1200", callback_data="goal_1200"),
                InlineKeyboardButton(text="1500", callback_data="goal_1500"),
                InlineKeyboardButton(text="1800", callback_data="goal_1800"),
            ],
            [
                InlineKeyboardButton(text="2000", callback_data="goal_2000"),
                InlineKeyboardButton(text="2500", callback_data="goal_2500"),
                InlineKeyboardButton(text="3000", callback_data="goal_3000"),
            ],
            [InlineKeyboardButton(text="✏️ Своё значение", callback_data="goal_custom")],
        ]
    )


def help_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📸 Фото", callback_data="help_photo"),
                InlineKeyboardButton(text="🎤 Голос", callback_data="help_voice"),
                InlineKeyboardButton(text="⌨️ Текст", callback_data="help_text"),
            ],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
        ]
    )


def back_to_help() -> InlineKeyboardMarkup:
    """Кнопка возврата в меню помощи."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="help")],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
        ]
    )


def back_to_day() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="◀️ К дневнику", callback_data="day_today")]
        ]
    )
