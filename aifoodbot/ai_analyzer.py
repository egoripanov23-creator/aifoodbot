"""AI-анализ еды: распознавание по фото, тексту и расшифровка голоса.

Использует OpenAI API (gpt-4o-mini + whisper-1). При отсутствии ключа
или в DEMO_MODE работает заглушкой, чтобы бот можно было протестировать.
"""

from __future__ import annotations

import base64
import json
from typing import Any

from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from config import settings


# ----------------------------------------------------------------------
# Схемы ответов
# ----------------------------------------------------------------------
class FoodItem(BaseModel):
    name: str = Field(description="Название продукта/блюда на русском")
    weight_g: float | None = Field(default=None, description="Оценочный вес в граммах")
    calories: float = Field(description="Калории (ккал)")
    protein: float = Field(default=0, description="Белки в граммах")
    fat: float = Field(default=0, description="Жиры в граммах")
    carbs: float = Field(default=0, description="Углеводы в граммах")


class AnalysisResult(BaseModel):
    items: list[FoodItem] = Field(default_factory=list)
    total_calories: float = 0
    total_protein: float = 0
    total_fat: float = 0
    total_carbs: float = 0
    comment: str = ""

    def finalized(self) -> "AnalysisResult":
        """Пересчитывает итоги, чтобы они всегда соответствовали списку."""
        self.total_calories = round(sum(i.calories for i in self.items), 1)
        self.total_protein = round(sum(i.protein for i in self.items), 1)
        self.total_fat = round(sum(i.fat for i in self.items), 1)
        self.total_carbs = round(sum(i.carbs for i in self.items), 1)
        return self


class FoodAnalyzer:
    def __init__(self) -> None:
        self.client: AsyncOpenAI | None = None
        if settings.ai_available:
            self.client = AsyncOpenAI(
                api_key=settings.ai_api_key,
                base_url=settings.ai_base_url,
            )

    # ------------------------------------------------------------------
    def _system_prompt(self) -> str:
        return (
            "Ты — эксперт по питанию и диетологии. Твоя задача — проанализировать "
            "фото или текстовое описание еды и вернуть структурированный JSON.\n\n"
            "Правила:\n"
            "1. Определи каждый отдельный продукт/блюдо на изображении или в тексте.\n"
            "2. Оцени порцию в граммах по размеру тарелки/вилки/ложки или по указанию "
            "пользователя. Если пользователь указал вес — используй его.\n"
            "3. Рассчитай калории и БЖУ (белки, жиры, углеводы) для каждой позиции, "
            "используя стандартные таблицы состава продуктов (USDA).\n"
            "4. Ответь ТОЛЬКО валидным JSON без обёрток в markdown.\n"
            "5. Названия и комментарий — на русском языке.\n"
            "6. Если на фото нет еды — верни пустой items и пояснение в comment.\n\n"
            "Формат JSON:\n"
            '{\n'
            '  "items": [\n'
            '    {"name": "...", "weight_g": 150, "calories": 250, '
            '"protein": 30, "fat": 10, "carbs": 20}\n'
            '  ],\n'
            '  "comment": "Краткое пояснение или предположения"\n'
            '}\n'
        )

    # ------------------------------------------------------------------
    async def analyze_photo(
        self, image_bytes: bytes, caption: str = ""
    ) -> AnalysisResult:
        """Распознаёт еду на фото. image_bytes — содержимое JPEG/PNG."""
        if not self.client:
            return self._demo_result(
                "Анализ фото (демо)", "photo", caption_hint=caption
            )

        b64 = base64.b64encode(image_bytes).decode("ascii")
        user_text = "Что изображено на этом фото? Оцени калории и БЖУ."
        if caption.strip():
            user_text += f"\nДополнительное описание от пользователя: {caption}"

        try:
            response = await self.client.chat.completions.create(
                model=settings.ai_model,
                temperature=0.2,
                max_tokens=1200,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": self._system_prompt()},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_text},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{b64}",
                                    "detail": "high",
                                },
                            },
                        ],
                    },
                ],
            )
            return self._parse(response.choices[0].message.content or "{}")
        except Exception as exc:  # noqa: BLE001
            # Многие OpenAI-совместимые провайдеры не поддерживают vision.
            # Если есть подпись — анализируем её как текст.
            if caption.strip():
                result = await self.analyze_text(caption)
                result.comment = (
                    "Провайдер не поддерживает анализ фото, поэтому использована "
                    f"подпись. ({result.comment})"
                )
                return result
            return AnalysisResult(
                comment=(
                    "Провайдер не поддерживает распознавание фото. "
                    "Напишите описание блюда текстом — я посчитаю калории и БЖУ. "
                    f"Техническая подробность: {exc}"
                )
            )

    # ------------------------------------------------------------------
    async def analyze_text(self, text: str) -> AnalysisResult:
        """Распознаёт еду по текстовому описанию."""
        if not self.client:
            return self._demo_result(text[:60], "text")

        try:
            response = await self.client.chat.completions.create(
                model=settings.ai_model,
                temperature=0.2,
                max_tokens=1200,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": self._system_prompt()},
                    {
                        "role": "user",
                        "content": f"Опиши питание и посчитай калории/БЖУ: {text}",
                    },
                ],
            )
            return self._parse(response.choices[0].message.content or "{}")
        except Exception as exc:  # noqa: BLE001
            return AnalysisResult(
                comment=f"Не удалось проанализировать описание: {exc}"
            )

    # ------------------------------------------------------------------
    async def transcribe_voice(self, voice_bytes: bytes, filename: str = "voice.ogg") -> str:
        """Расшифровывает голосовое сообщение в текст (Whisper)."""
        if not self.client:
            # В демо-режиме возвращаем правдоподобную заглушку
            return "двести грамм куриной грудки и сто грамм риса"

        try:
            transcript = await self.client.audio.transcriptions.create(
                model=settings.whisper_model,
                file=(filename, voice_bytes),
                language="ru",
            )
            return transcript.text
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                "Провайдер не поддерживает расшифровку голоса. "
                "Напишите описание блюда текстом."
            ) from exc

    # ------------------------------------------------------------------
    def _parse(self, raw: str) -> AnalysisResult:
        """Безопасно разбирает JSON от модели."""
        try:
            data: dict[str, Any] = json.loads(raw)
        except json.JSONDecodeError:
            # Иногда модель оборачивает JSON в ```json ... ```
            cleaned = raw.strip().strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
            try:
                data = json.loads(cleaned)
            except json.JSONDecodeError:
                return AnalysisResult(comment="Модель вернула некорректный ответ.")

        items: list[FoodItem] = []
        for entry in data.get("items", []):
            try:
                items.append(
                    FoodItem(
                        name=str(entry.get("name", "Неизвестный продукт")),
                        weight_g=_as_float(entry.get("weight_g")),
                        calories=_as_float(entry.get("calories", 0)),
                        protein=_as_float(entry.get("protein", 0)),
                        fat=_as_float(entry.get("fat", 0)),
                        carbs=_as_float(entry.get("carbs", 0)),
                    )
                )
            except Exception:  # noqa: BLE001
                continue

        return AnalysisResult(
            items=items,
            comment=str(data.get("comment", "")),
        ).finalized()

    # ------------------------------------------------------------------
    @staticmethod
    def _demo_result(name: str, source: str, caption_hint: str = "") -> AnalysisResult:
        """Демо-ответ, когда OpenAI не настроен."""
        items = [
            FoodItem(
                name=name or "Пример блюда",
                weight_g=250,
                calories=320,
                protein=25,
                fat=12,
                carbs=28,
            )
        ]
        comment = "ДЕМО-РЕЖИМ: задайте OPENAI_API_KEY в .env для реального анализа."
        if caption_hint:
            comment += f" Учтено описание: {caption_hint}"
        return AnalysisResult(items=items, comment=comment).finalized()


def _as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


analyzer = FoodAnalyzer()
