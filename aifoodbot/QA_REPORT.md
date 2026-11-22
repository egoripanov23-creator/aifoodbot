# QA Report — AIFoodBot
**Дата проверки:** 2026-11-22  
**Проверяющий:** QA-агент (Claude Sonnet 4.6)  
**Версия:** по состоянию после работы агентов ui-designer, visual-designer, docs-writer, web-developer

---

## 1. Результаты автоматических проверок

| Проверка | Команда | Результат |
|---|---|---|
| Компиляция Python | `python -m compileall -q .` | ✅ OK — ошибок нет |
| Импорты модулей | `import main, handlers.commands, handlers.food, handlers.callbacks` | ✅ OK |
| Самотест | `python selftest.py` | ✅ SELFTEST OK — все функции отработали корректно |

---

## 2. Найденные проблемы

### 🔴 BLOCKER

_Блокеров не обнаружено._

---

### 🟠 MAJOR

#### MAJOR-1 — `site/script.js`, строка 9: BOT_URL не заменён на реальный username бота
**Файл:** `site/script.js:9`  
**Код:** `const BOT_URL = "https://t.me/YOUR_BOT_USERNAME";`  
**Описание:** Все кнопки «Открыть бота» / «Открыть в Telegram» на лендинге ведут на заглушку `YOUR_BOT_USERNAME`. При публикации сайта пользователи не смогут перейти к боту. Это фактически делает лендинг нефункциональным с точки зрения конверсии.  
**Как воспроизвести:** Открыть `site/index.html` в браузере → нажать любую кнопку «Открыть в Telegram».

---

#### MAJOR-2 — `site/index.html`: отсутствует `og:image` / `og:url`
**Файл:** `site/index.html`, строки 8–10  
**Описание:** Open Graph-разметка содержит `og:title`, `og:description`, `og:type`, но не содержит обязательных по спецификации OG свойств `og:image` и `og:url`. При расшаривании ссылки в мессенджерах и соцсетях превью будет отображаться без картинки и корректного URL, что снижает кликабельность.  
**Файл ассета логотипа/обложки существует:** `site/assets/og-cover.svg` — но не подключён.

---

#### MAJOR-3 — `handlers/callbacks.py`, строка 95: небезопасный `int()` без try/except
**Файл:** `handlers/callbacks.py:95`  
**Код:** `value = int((callback.data or "").split("_")[1])`  
**Описание:** Если `callback.data` придёт в формате `goal_` (без числа) или `goal_abc`, вызов `int()` бросит `ValueError` и упадёт с необработанным исключением. Aiogram не поймает это автоматически — бот вернёт пустой ответ и залогирует traceback. Аналогичная проблема на строке 251 для `del_`:  
`meal_id = int((callback.data or "").split("_")[1])` — `handlers/callbacks.py:251`.  
**Вектор:** crafted/corrupted callback data от стороннего клиента или ошибка в коде клавиатуры.

---

#### MAJOR-4 — `handlers/callbacks.py`, строка 29: `assert` в продакшн-коде
**Файл:** `handlers/callbacks.py:29`  
**Код:** `assert isinstance(callback.message, Message)`  
**Описание:** В Python `assert` снимается при запуске с флагом `-O` (оптимизация). Если `callback.message` окажется `None` (например, у очень старых inline-сообщений Telegram удаляет их через 48 ч) или `InaccessibleMessage`, будет `AssertionError` или `AttributeError`. Следует заменить на явную проверку с `return` / `await callback.answer(...)`.

---

### 🟡 MINOR

#### MINOR-1 — `site/index.html`: favicon через `data:` URI не работает в Safari и старых Chromium
**Файл:** `site/index.html:15`  
**Код:** `<link rel="icon" href="data:image/svg+xml,<svg ...">` (с emoji внутри)  
**Описание:** Data URI favicon с эмодзи не поддерживается в Safari (игнорируется) и ряде старых браузеров. В `site/assets/` уже лежит `favicon.svg` — он не подключён. Следует использовать `href="assets/favicon.svg"`.

---

#### MINOR-2 — `utils.py`, строка 85: деление на `len(data)` без проверки на пустоту
**Файл:** `utils.py:85`  
**Код:** `avg = sum(r["calories"] for r in data.values()) / len(data)`  
**Описание:** Формально защита есть (`if not data: return ...` на строке 79), но если `data` придёт с нулевым `len` по какому-то другому пути в будущем — будет `ZeroDivisionError`. На текущий момент безопасно, но хрупко.

---

#### MINOR-3 — `database.py`, строка 184: передача строки `f"-{days} days"` в SQL без валидации
**Файл:** `database.py:184`  
**Код:** `(user_id, f"-{days} days")`  
**Описание:** Параметр `days` приходит как `int` из внутреннего кода, так что SQL-инъекции нет. Однако если `days` будет отрицательным (например, `days=-7`), строка станет `"--7 days"` — это валидный SQLite комментарий, и фильтр `meal_date >= date('now', '--7 days')` вернёт все записи без ограничения по дате. Следует добавить `days = max(1, days)` перед использованием.

---

#### MINOR-4 — `handlers/food.py`, строка 48: `message.photo[-1]` без проверки на пустой список
**Файл:** `handlers/food.py:48`  
**Код:** `photo = message.photo[-1]`  
**Описание:** Aiogram гарантирует непустой список для `F.photo`-фильтра, однако явная проверка длины списка защитила бы от неожиданных изменений API. Риск минимален, но стоит зафиксировать.

---

#### MINOR-5 — `handlers/commands.py`, строка 172: проверка `admin_ids` неполная
**Файл:** `handlers/commands.py:172`  
**Код:** `if settings.admin_ids and message.from_user.id not in settings.admin_ids: return`  
**Описание:** Если `ADMIN_IDS` не задан (пустой кортеж), условие `settings.admin_ids` — `False`, и команда `/stats` доступна **любому пользователю**. Это скорее всего намеренный дизайн (открытая статистика при незаданных admin_ids), но может быть утечкой данных о числе пользователей. Рекомендуется инвертировать логику: закрывать по умолчанию, открывать при наличии явных admin_ids.

---

#### MINOR-6 — `site/assets/og-cover.svg`: файл существует, но не используется
**Файл:** `site/assets/og-cover.svg` (не прочитан — файл присутствует в директории)  
**Описание:** Файл `og-cover.svg` создан visual-designer-агентом, но не подключён ни в `<meta property="og:image">`, ни где-либо ещё в `index.html`. Работа агента не применена.

---

#### MINOR-7 — `site/assets/logo.svg` и `bg-pattern.svg` не используются в `index.html`
**Файл:** `site/index.html`  
**Описание:** Оба SVG-ассета созданы visual-designer-агентом, но `index.html` не ссылается на них. Логотип в шапке реализован через emoji + текст, а не через `logo.svg`. Фоновый паттерн `bg-pattern.svg` не подключён ни через CSS `background-image`, ни через `<img>`.

---

#### MINOR-8 — `site/index.html`: отсутствует `<meta name="robots">` и `<link rel="canonical">`
**Файл:** `site/index.html`  
**Описание:** Нет директив для поисковых роботов и канонического URL. Некритично для прототипа, но необходимо перед SEO-индексацией.

---

#### MINOR-9 — `site/styles.css`: `-webkit-background-clip` без стандартного `background-clip` перед ним
**Файл:** `site/styles.css:108–110`  
**Код:**
```css
-webkit-background-clip: text;
background-clip: text;
```
**Описание:** Порядок правильный (вендорный префикс перед стандартным), проблем нет. Однако `.grad` использует `color: transparent` — если браузер не поддерживает `background-clip: text`, текст станет невидимым. Следует добавить фолбэк: `color: var(--accent)` перед блоком градиентного текста.

---

#### MINOR-10 — `config.py`: `DEMO_MODE` парсится только как `"1"`, не как `"true"`/`"yes"`
**Файл:** `config.py:43`  
**Код:** `demo_mode: bool = os.getenv("DEMO_MODE", "0") == "1"`  
**Описание:** Общепринятые значения `true`, `yes`, `True` не распознаются — бот останется в боевом режиме. Следует добавить `.lower() in ("1", "true", "yes")`.

---

## 3. Проверка безопасности

| Пункт | Результат |
|---|---|
| `.env` в `.gitignore` | ✅ Да, строка 1 файла `.gitignore` |
| `*.db` в `.gitignore` | ✅ Да |
| `.venv/` в `.gitignore` | ✅ Да |
| Секреты в `.env.example` | ⚠️ Содержит пример-токен `123456789:ABCdefGHIjklMNOpqrSTUvwxYZ` и пример-ключ `sk-proj-xxx...` — это шаблонные значения, не реальные секреты. OK. |
| Секреты в отслеживаемых файлах | ✅ Не обнаружены |
| SQL-инъекции в `database.py` | ✅ Все запросы используют параметризованные `?`-плейсхолдеры |
| SQL через `executescript` в `db.init()` | ✅ Статичный DDL без пользовательских данных — безопасно |
| Параметр `days` в `get_recent_meals` | ⚠️ См. MINOR-3 — возможен обход фильтра при отрицательном значении |

---

## 4. Анализ граничных случаев

| Место | Случай | Вывод |
|---|---|---|
| `utils.py:10` `progress_bar` | `goal <= 0` | ✅ Защищено: возвращает пустой бар |
| `utils.py:64` `format_day` | `totals` пустой dict | ✅ `.get(..., 0) or 0` обрабатывает корректно |
| `utils.py:19` `format_analysis` | `result.items` пустой | ✅ Выводит сообщение «не смог распознать» |
| `database.py:88` `get_user` | пользователь не в БД | ✅ Возвращает `None`; вызывающий код проверяет `if user` |
| `database.py:135` `add_meal` | `lastrowid` = `None` | ✅ Защита `or 0` |
| `ai_analyzer.py:240` `_as_float` | `None`, нечисловая строка | ✅ try/except возвращает `0.0` |
| `ai_analyzer.py:191` `_parse` | невалидный JSON от модели | ✅ Двойной try/except с fallback |
| `handlers/commands.py:131` `goal_custom` | нечисловой ввод | ✅ `isdigit()` + диапазон 800–10000 |
| `handlers/callbacks.py:95` `cb_goal_preset` | `callback.data = "goal_"` | ❌ `int("")` → `ValueError` (см. MAJOR-3) |
| `handlers/callbacks.py:251` `cb_delete` | `callback.data = "del_abc"` | ❌ `int("abc")` → `ValueError` (см. MAJOR-3) |
| `handlers/food.py:143` `handle_text` | пустая строка (`""`) | ✅ Не попадает под фильтр `~F.text.startswith("/")` при пустом тексте |

---

## 5. Проверка сайта

| Пункт | Результат |
|---|---|
| HTML валидность (структура) | ✅ Корректный DOCTYPE, lang, charset, viewport |
| Семантика | ✅ Используются `<header>`, `<nav>`, `<section>`, `<article>`, `<footer>`, `<details>`/`<summary>` |
| Доступность (базовая) | ✅ `aria-label`, `aria-controls`, `aria-expanded` на бургер-кнопке; `<noscript>` фолбэк для `.reveal` |
| Битые внутренние ссылки | ✅ `#features`, `#how`, `#demo`, `#faq` — все якоря существуют в HTML |
| Внешние ссылки | ⚠️ Все кнопки «Открыть бота» ведут на `YOUR_BOT_USERNAME` (см. MAJOR-1) |
| Google Fonts подключение | ✅ `preconnect` + stylesheet |
| `script.js` подключён | ✅ `<script src="script.js">` перед `</body>` |
| `styles.css` подключён | ✅ |
| Адаптивность | ✅ Медиа-запросы на 1024px и 760px; мобильное меню; 2-колоночный → 1-колоночный hero |
| `prefers-reduced-motion` | ✅ Обрабатывается в CSS и JS |
| `IntersectionObserver` фолбэк | ✅ Показывает контент сразу при отсутствии поддержки |
| SVG ассеты валидность | ✅ `bg-pattern.svg`, `logo.svg` — валидный SVG с `xmlns`, корректные `viewBox` |
| `og-cover.svg` | ⚠️ Файл не прочитан (не включён в HTML), см. MINOR-6 |
| favicon | ⚠️ Data URI emoji вместо `assets/favicon.svg` (см. MINOR-1) |

---

## 6. Итоговая сводка

| Severity | Количество | Статус |
|---|---|---|
| 🔴 Blocker | 0 | — |
| 🟠 Major | 4 | Требуют исправления до релиза |
| 🟡 Minor | 10 | Желательно исправить |

**Критический путь к релизу:**
1. **MAJOR-1** — подставить реальный username бота в `site/script.js:9`
2. **MAJOR-3** — обернуть `int(...)` в try/except в `callbacks.py:95` и `callbacks.py:251`
3. **MAJOR-4** — заменить `assert` на явную проверку с ранним возвратом в `callbacks.py:29`
4. **MAJOR-2** — добавить `og:image` и `og:url` в `index.html`

**Что работает хорошо:**
- Компиляция, импорты и самотест проходят без ошибок
- Все SQL-запросы параметризованы — SQL-инъекций нет
- Секреты не попадают в git-отслеживаемые файлы
- Граничные случаи в `utils.py` и `ai_analyzer.py` обработаны
- Лендинг адаптивен, имеет семантическую разметку и a11y-атрибуты
- FSM-состояния корректно изолируют диалоги между собой
