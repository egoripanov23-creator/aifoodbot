"""Обработчики ввода еды: фото, голосовые и текстовые сообщения."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from ai_analyzer import analyzer
from keyboards import analyze_confirm, main_reply_keyboard
from states import FoodStates
from utils import format_analysis

router = Router()


async def _process(
    message: Message,
    state: FSMContext,
    result,
    source: str,
) -> None:
    """Сохраняет результат в FSM и отправляет пользователю."""
    await state.set_state(FoodStates.waiting_confirm)
    await state.update_data(
        pending_items=[item.model_dump() for item in result.items],
        pending_total={
            "calories": result.total_calories,
            "protein": result.total_protein,
            "fat": result.total_fat,
            "carbs": result.total_carbs,
        },
        pending_source=source,
    )
    await message.answer(
        format_analysis(result),
        reply_markup=analyze_confirm(),
    )


# ----------------------------------------------------------------------
# Фото
# ----------------------------------------------------------------------
@router.message(F.photo)
async def handle_photo(message: Message, state: FSMContext) -> None:
    thinking = await message.answer("🔍 Анализирую фото…")
    try:
        photo = message.photo[-1]  # самое большое разрешение
        file = await message.bot.get_file(photo.file_id)
        image_bytes = await message.bot.download_file(file.file_path)
        raw = image_bytes.read() if hasattr(image_bytes, "read") else image_bytes
        result = await analyzer.analyze_photo(raw, caption=message.caption or "")
        await message.bot.delete_message(message.chat.id, thinking.message_id)
        await _process(message, state, result, source="photo")
    except Exception as exc:  # noqa: BLE001
        await message.bot.edit_message_text(
            f"😕 Ошибка при обработке фото: {exc}",
            chat_id=message.chat.id,
            message_id=thinking.message_id,
        )


# ----------------------------------------------------------------------
# Голосовые сообщения
# ----------------------------------------------------------------------
@router.message(F.voice)
async def handle_voice(message: Message, state: FSMContext) -> None:
    thinking = await message.answer("🎤 Расшифровываю голос…")
    try:
        file = await message.bot.get_file(message.voice.file_id)
        voice_bytes = await message.bot.download_file(file.file_path)
        raw = voice_bytes.read() if hasattr(voice_bytes, "read") else voice_bytes
        text = await analyzer.transcribe_voice(raw, filename="voice.ogg")
        result = await analyzer.analyze_text(text)
        result.comment = f"Расшифровано: «{text}». " + result.comment
        await message.bot.delete_message(message.chat.id, thinking.message_id)
        await _process(message, state, result, source="voice")
    except Exception as exc:  # noqa: BLE001
        await message.bot.edit_message_text(
            f"😕 Ошибка при обработке голоса: {exc}",
            chat_id=message.chat.id,
            message_id=thinking.message_id,
        )


# ----------------------------------------------------------------------
# Неподдерживаемые типы: стикеры, документы, видео, анимации
# ----------------------------------------------------------------------
@router.message(F.sticker)
async def handle_sticker(message: Message, state: FSMContext) -> None:
    """Вежливо отклоняет стикеры, не мешая другим состояниям."""
    current = await state.get_state()
    if current is not None:
        return
    await message.answer(
        "😄 Стикер получен, но я умею считать только калории!\n\n"
        "Отправьте 📸 фото блюда, 🎤 голосовое или ⌨️ напишите, что съели."
    )


@router.message(F.document)
async def handle_document(message: Message, state: FSMContext) -> None:
    """Вежливо отклоняет документы и предлагает правильный способ ввода."""
    current = await state.get_state()
    if current is not None:
        return
    await message.answer(
        "📎 Документы я не обрабатываю.\n\n"
        "Чтобы добавить приём пищи, отправьте:\n"
        "• 📸 фото тарелки\n"
        "• 🎤 голосовое сообщение\n"
        "• ⌨️ текстовое описание блюда"
    )


@router.message(F.video | F.video_note)
async def handle_video(message: Message, state: FSMContext) -> None:
    """Вежливо отклоняет видео."""
    current = await state.get_state()
    if current is not None:
        return
    await message.answer(
        "🎥 Видео пока не поддерживается.\n\n"
        "Сделайте фото блюда и отправьте его — я мгновенно посчитаю калории 📸"
    )


@router.message(F.animation)
async def handle_animation(message: Message, state: FSMContext) -> None:
    """Вежливо отклоняет GIF-анимации."""
    current = await state.get_state()
    if current is not None:
        return
    await message.answer(
        "🎞️ GIF-анимации я не распознаю.\n\n"
        "Отправьте обычное фото блюда, голосовое или напишите текстом 👇"
    )


# ----------------------------------------------------------------------
# Текст (но не команды и не кнопки меню)
# ----------------------------------------------------------------------
@router.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()
    if current_state is not None:
        # Находимся в другом диалоге (например, ввод цели) — не перехватываем
        return

    skip_words = {
        "📊 день", "📈 неделя", "🎯 цель", "❓ помощь",
    }
    if message.text in skip_words:
        return

    thinking = await message.answer("🔍 Считаю калории…")
    try:
        result = await analyzer.analyze_text(message.text)
        await message.bot.delete_message(message.chat.id, thinking.message_id)
        await _process(message, state, result, source="text")
    except Exception as exc:  # noqa: BLE001
        await message.bot.edit_message_text(
            f"😕 Ошибка при обработке: {exc}",
            chat_id=message.chat.id,
            message_id=thinking.message_id,
        )
