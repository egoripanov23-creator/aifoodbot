# Лендинг AIFoodBot

Статический сайт без сборки и зависимостей:

- `index.html` — разметка;
- `styles.css` — стили;
- `script.js` — ссылки на бота, меню и анимации.

## 1. Укажите username бота

В `script.js` есть константа:

```js
const BOT_URL = "https://t.me/YOUR_BOT_USERNAME";
```

Замените `YOUR_BOT_USERNAME` на username бота **без `@`**:

```js
const BOT_URL = "https://t.me/my_aifood_bot";
```

Скрипт подставляет этот адрес во все кнопки с классом `js-open-bot`.

Проверка:

```powershell
Select-String -Path .\script.js -Pattern "YOUR_BOT_USERNAME"
```

Команда ничего не должна найти. Username можно посмотреть у [@BotFather](https://t.me/BotFather)
(`/mybots`) или в ссылке на бота.

## 2. Локальный просмотр

Из папки `site`:

```powershell
cd aifoodbot\site
python -m http.server 8080
```

Откройте http://localhost:8080. Остановить сервер — `Ctrl+C`.

Не открывайте `index.html` двойным кликом (`file://`): относительные пути и
скрипты могут работать иначе.

## 3. Деплой на GitHub Pages

### Вариант A — отдельный репозиторий (проще)

`site/` должен быть корнем публикации. Создайте на GitHub пустой репозиторий
(например, `aifoodbot-landing`), затем:

```bash
cd aifoodbot/site
git init
git add .
git commit -m "AIFoodBot landing"
git branch -M main
git remote add origin https://github.com/USERNAME/aifoodbot-landing.git
git push -u origin main
```

В GitHub откройте **Settings → Pages → Build and deployment**:

- Source: **Deploy from a branch**;
- Branch: **main**, folder **/ (root)**;
- **Save**.

Через 1–2 минуты сайт будет доступен:

```
https://USERNAME.github.io/aifoodbot-landing/
```

### Вариант B — общий репозиторий + GitHub Actions

Если бот и лендинг лежат в одном репозитории, опубликовать произвольную папку
`site/` из ветки нельзя (доступны только `/` и `/docs`). Используйте Actions.

В корне репозитория создайте `.github/workflows/pages.yml`:

```yaml
name: Deploy landing

on:
  push:
    branches: [main]
    paths:
      - "site/**"
      - ".github/workflows/pages.yml"
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: site
      - id: deployment
        uses: actions/deploy-pages@v4
```

Затем в GitHub: **Settings → Pages → Source: GitHub Actions**. Запушьте
изменения:

```bash
git add .
git commit -m "Deploy landing"
git push
```

Workflow опубликует **содержимое** `site/` в корень сайта.

### Вариант C — папка /docs

Если нужен деплой из ветки в общем репозитории:

1. Скопируйте содержимое `site/` в `docs/`.
2. **Settings → Pages → Deploy from a branch → main → /docs**.
3. При изменениях лендинга обновляйте `docs/` вручную.

> Для приватного репозитория GitHub Pages требует платный план GitHub
> (Pro/Team/Enterprise). Публичный репозиторий — бесплатно.

## 4. Проверка

- Откройте URL из GitHub Pages.
- Нажмите «Открыть бота» — должна открыться страница `https://t.me/<username>`.
- Нет стилей → опубликован не тот корень. Публикуйте содержимое `site/`, а не
  папку репозитория.
- Старая версия → обновите страницу с `Ctrl+F5` или дождитесь пересборки.
- 404 → проверьте настройки Pages и статус сборки во вкладке **Actions**.

## 5. Обновление сайта

```bash
git add .
git commit -m "Update landing"
git push
```

GitHub Pages пересоберёт сайт автоматически.

## Важно: относительные пути

В `index.html` подключены `styles.css` и `script.js` без ведущего `/`. Поэтому
**корнем публикации должно быть содержимое папки `site/`**, а не корень
репозитория. Иначе стили и скрипты могут не загрузиться.
