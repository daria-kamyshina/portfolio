# Torf | Daria Kamyshina — Portfolio

Статический сайт-портфолио, собранный из Notion (**Torf — Портфолио 2.0**) и публикуемый на GitHub Pages (`https://daria-kamyshina.github.io/portfolio/`).

## Как обновлять сайт из Notion одной кнопкой

1. Создай бесплатную интеграцию в Notion: открой [notion.so/my-integrations](https://www.notion.so/my-integrations) → **New integration** → назови `Torf Portfolio` → скопируй **Internal Integration Secret** (`ntn_...` или `secret_...`).
2. Открой страницу **Torf — Портфолио 2.0 (Сайт и Мастерская)** в Notion → `...` (справа сверху) → **Connections** → подключи `Torf Portfolio`.
3. В этом репозитории на GitHub открой **Settings → Secrets and variables → Actions → New repository secret**:
   - Name: `NOTION_TOKEN`
   - Secret: вставь токен из шага 1.
4. Проверь **Settings → Pages → Build and deployment → Source**: выбери **GitHub Actions**.

После этого для обновления сайта достаточно зайти во вкладку **Actions → Sync Notion & Deploy Portfolio → Run workflow**.

## Правила синхронизации Notion → Сайт
- Публикуются только циклы и работы с галочкой **`На сайт` ✅**.
- Внутри каждой карточки сайт читает только блоки **выше** черты `---` / `🔒 Студия / Процесс / Черновики`. Всё ниже полностью игнорируется.
- Фото из **`🌐 Фото для сайта`** автоматически скачиваются и сжимаются; видео добавляются ссылкой на **Vimeo** или **YouTube (Unlisted)**.
- Поддерживаются прямые языковые ссылки: `?lang=en` и `?lang=de`.
