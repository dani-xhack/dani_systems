# Dani Systems — Карта проекта и памятка владельца

## 1. Стек и инфраструктура
- **Backend:** Django 6 + SQLite + Gunicorn + Nginx
- **Локально:** `~/dani_systems` (Void Linux x86_64, ветка `main`)
- **Боевой сервер:** `ssh ams` -> `/var/www/dani_systems` (`dani_systems.service`)
- **Аналитика:** Яндекс Метрика `114886431` (цели: `calc_apply`, `lead_submit`)

## 2. Основные модули
- `core/` — настройки, `SanitizePostMiddleware` (XSS), маршруты админки
- `web/models.py` — `Lead`, `Ticket`, `ClientProfile`, `Invoice`, `BlogPost`, `RecommendedService`
- `web/views.py` — главная (`/`), блог (`/blog/`), витрина Т-Бизнес (`/recommended/`), ЛК клиента (`/cabinet/`), ЛК партнёра (`/partner/`), управление заявками (`/manage/`)
- `web/templates/web/` — шаблоны сайта, счёта (`invoice_print.html`), оферты (`offer.html`), ПДн (`privacy.html`)
- `teleport/` — развлекательный портал (`/teleport/`)

## 3. Текущие активные режимы (важно!)
1. **1С:Фреш в режиме предзаказа:** генерация счетов (`Invoice`) в `web/views.py` временно заменена на создание лида `[Предзаказ 1С:Фреш]` до подписания партнёрского договора с 1С.
2. **Агентская витрина Т-Бизнес:** встроена в верх `index.html` и в `cabinet.html` (22 продукта, приём заявок без внешних реферальных ссылок и без `erid`).

## 4. Команды разработки, деплоя и отката
- **Тесты:** `./venv/bin/pytest web/test_suite.py`
- **Миграции на сервере:** `ssh ams "cd /var/www/dani_systems && ./venv/bin/python manage.py migrate"`
- **Деплой:** `git push && ssh ams "cd /var/www/dani_systems && git pull && sudo systemctl restart dani_systems.service"`
- **Откат на стабильный релиз:** `git checkout baseline-2026-12-07`
