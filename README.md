# 🥗 AIFoodBot

AI-бот для подсчёта калорий в Telegram + лендинг для него.

Создан по образцу [@aiffoodbot](https://t.me/aiffoodbot): распознаёт еду по фото,
голосу и тексту, считает калории и БЖУ, ведёт дневник питания.

## 📁 Структура репозитория

```
.
├── aifoodbot/                  # Telegram-бот (Python 3.12 + aiogram 3)
│   ├── main.py                 # Точка входа
│   ├── config.py               # Настройки из .env
│   ├── database.py             # SQLite: пользователи и приёмы пищи
│   ├── ai_analyzer.py          # AI-анализ (OpenAI-совместимый провайдер)
│   ├── keyboards.py            # Клавиатуры
│   ├── handlers/               # Команды, еда, callbacks
│   ├── site/                   # Лендинг (HTML/CSS/JS)
│   ├── setup.bat / start.bat   # Установка и запуск (Windows)
│   └── README.md               # Подробная инструкция по боту
├── .opencode/agents/           # Команда AI-агентов проекта
├── .github/workflows/pages.yml # Автодеплой лендинга на GitHub Pages
└── README.md
```

## 🚀 Быстрый старт бота

1. Получите токен у [@BotFather](https://t.me/BotFather) (`/newbot`).
2. Вставьте его в `aifoodbot/.env` → `BOT_TOKEN=...`.
3. Запустите `aifoodbot/setup.bat` (первый раз), затем `aifoodbot/start.bat`.

Подробности — в [aifoodbot/README.md](aifoodbot/README.md).

## 🌐 Лендинг

- Исходники: `aifoodbot/site/` (копия для Pages — в папке `docs/`)
- Локальный просмотр: `cd aifoodbot/site; python -m http.server 8080`
- Деплой: GitHub Pages из папки `docs/` на ветке `main`
  (Settings → Pages → Source: **Deploy from a branch** → `main` → `/docs`).
- Не забудьте заменить `YOUR_BOT_USERNAME` в `aifoodbot/site/script.js`
  (и в `docs/script.js`).

## 🤖 Команда агентов

| Агент | Роль |
|---|---|
| `ui-designer` | Тексты, клавиатуры и сценарии бота |
| `web-developer` | Лендинг: JS, адаптивность, анимации |
| `visual-designer` | SVG-ассеты: логотип, фон, обложка |
| `qa-engineer` | Тесты и отчёт о багах |
| `docs-writer` | README и инструкции |

## 🔒 Безопасность

- `.env` с токенами и ключами **не коммитится** (см. `.gitignore`).
- База данных `foodbot.db` и `.venv` также исключены.
- Если ключ утёк — отзовите его у провайдера и в @BotFather (`/revoke`).

## ⚠️ Дисклеймер

Бот не является медицинским продуктом. Все расчёты калорий и БЖУ приблизительные (±20%).
