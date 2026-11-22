"""Состояния FSM для диалогов бота."""

from aiogram.fsm.state import State, StatesGroup


class FoodStates(StatesGroup):
    """Состояние ожидания подтверждения сохранения приёма пищи."""

    waiting_confirm = State()
    choosing_delete = State()


class GoalStates(StatesGroup):
    """Состояние ввода собственной цели по калориям."""

    waiting_custom = State()
