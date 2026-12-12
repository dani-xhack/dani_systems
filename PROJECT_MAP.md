# Dani Systems — Карта проекта и памятка владельца

## 1. Стек и инфраструктура
- **Backend:** Django 6 + SQLite + Gunicorn + Nginx
- **Frontend:** Единый тёмный стиль `web/static/web/css/style.css` (`#0b1120` / `#111827`), двухколоночный макет с правым `navbar` и мобильной кнопкой (4 точки) на современном CSS `clamp()` без `@media`-запросов
- **Локально:** `~/dani_systems` (Void Linux x86_64, ветка `main`)
- **Боевой сервер:** `ssh ams` -> `/var/www/dani_systems` (`dani_systems.service`)
- **Аналитика и SEO:** Яндекс Метрика `114886431` (цели: `calc_apply`, `lead_submit`), микроразметка Schema.org JSON-LD (`FAQPage`, `ProfessionalService`, `CollectionPage`, `BlogPosting`, `BreadcrumbList`), `sitemap.xml`, `robots.txt`

## 2. Основные модули
- `core/` — настройки (`fail-closed` `DEBUG=False` и проверка `DJANGO_SECRET_KEY`), `SanitizePostMiddleware` (XSS), маршруты админки (`manage/`)
- `web/models.py` — `Lead`, `Ticket` (ограничение `time_spent <= 60000`), `ClientProfile`, `Invoice`, `BlogPost`, `RecommendedService`
- `web/views.py` — главная (`/`), блог (`/blog/`), витрина Т-Бизнес (`/recommended/`), ЛК клиента (`/cabinet/`), ЛК партнёра (`/partner/`, лимит списания `1..600` мин за раз), управление заявками (`/manage/`)
- `web/templates/web/` — шаблоны сайта, блок «Почему Dani Systems?» с портретом и лайтбоксом документов (`founder.webp`, `tbank_cert.webp`, `diplom.webp`), счёт (`invoice_print.html`), оферта (`offer.html`), ПДн (`privacy.html`)
- `teleport/` — развлекательный IT-портал (`/teleport/`), стили вынесены в `style.css`

## 3. Текущие активные режимы (важно!)
1. **1С:Фреш в режиме предзаказа:** генерация счетов (`Invoice`) в `web/views.py` временно заменена на создание лида `[Предзаказ 1С:Фреш]` до подписания партнёрского договора через дистрибьютора 1С.
2. **Агентская витрина Т-Бизнес:** встроена в первый экран `index.html` и в `cabinet.html` (22 продукта, приём заявок без внешних реферальных ссылок и без `erid`).
3. **Юридическое соответствие:** акцепт 152-ФЗ и Оферты во всех формах, cookie-баннер, полные реквизиты ИП в подвале и документах, закрытый канал исполнения заказов в мессенджере MAX.

## 4. Команды разработки, деплоя и отката
- **Тесты:** `./venv/bin/pytest web/test_suite.py` (6 автотестов)
- **Миграции на сервере:** `ssh ams "cd /var/www/dani_systems && ./venv/bin/python manage.py migrate"`
- **Деплой:** `git push && ssh ams "cd /var/www/dani_systems && git fetch origin && git reset --hard origin/main && sudo systemctl restart dani_systems.service"`
- **Откат на стабильный релиз:** `git checkout baseline-2026-12-12`
