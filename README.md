# Fatykhov Tech

Базовый сайт-портфолио: backend на Python 3.10 / FastAPI и frontend на Nuxt 4 / Vue 3 / TypeScript. Backend и frontend — самостоятельные приложения, взаимодействующие через REST API. Главная страница рендерится на сервере Nuxt.

## Стек

- Backend: Python 3.10, FastAPI, PostgreSQL, SQLAlchemy 2, Alembic, psycopg 3.
- Frontend: Nuxt 4, Vue 3, TypeScript.
- Локальный запуск: Docker Compose.

## Запуск

Из корня проекта:

```powershell
docker compose up -d --build
```

Сервисы:

- Главная страница: <http://localhost:3000/>
- Административная панель: <http://localhost:3000/admin>
- Swagger UI: <http://localhost:8000/docs>
- Backend API: <http://localhost:8000/>
- Health check: <http://localhost:8000/health>
- PostgreSQL: `localhost:5432`

Остановка:

```powershell
docker compose down
```

Остановка с удалением локальной базы:

```powershell
docker compose down -v
```

Логи:

```powershell
docker compose logs -f
```

## Локальная разработка без Docker

Backend (Python 3.10):

```powershell
cd backend
python3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Frontend (Node.js):

```powershell
cd frontend
npm install
npm run dev
```

Для локального backend нужен PostgreSQL на `localhost:5432`; параметры подключения задаются в `backend/.env` (шаблон — `backend/.env.example`).

## Авторизация администратора

Вход выполняется по одноразовому пятизначному коду из Telegram-бота. Код действует 30 секунд, привязан к браузеру через HttpOnly cookie, хранится только в памяти backend и не возвращается в API. После входа создаётся административная сессия (in-memory), защищённая HttpOnly cookie и CSRF-токеном.

Заполните в `backend/.env`:

- `TELEGRAM_BOT_TOKEN` — токен Telegram-бота.
- `TELEGRAM_ADMIN_CHAT_ID` — ID личного чата администратора (именно он используется как получатель).
- `TELEGRAM_ADMIN_USERNAME` — необязательное имя для справки, не используется для проверки личности.
- `CORS_ORIGINS` — разрешённый origin frontend (локально `http://localhost:3000`).
- `AUTH_COOKIE_SECURE=true` и `AUTH_COOKIE_SAMESITE` — для production-окружения.

Остальные параметры TTL, попыток, частоты отправки и сессии имеют значения по умолчанию и перечислены в `backend/.env.example`. Файл `backend/.env` исключён из Git. Docker Compose подхватывает его в backend-контейнер; секреты не попадают в frontend и логи.

## Обложки публикаций и типы

Обложки публикаций можно задать внешней ссылкой или загрузить через административную панель. Загрузка доступна только администратору:

- `POST /api/admin/uploads/images` — принимает JPEG, PNG, WebP и GIF (формат определяется по сигнатуре файла), проверяет размер и сохраняет файл под случайным именем в `MEDIA_ROOT`.
- `GET /media/{filename}` — публичная выдача загруженных изображений.

В Docker каталог хранилища подключён как volume `media_data` (`/app/media`), поэтому файлы сохраняются после перезапуска контейнеров. Параметры `MEDIA_ROOT`, `MEDIA_PUBLIC_BASE_URL` (публичный адрес backend, используемый в сохранённых URL) и `MEDIA_MAX_UPLOAD_BYTES` задаются в `backend/.env` (шаблон — `backend/.env.example`).

Типы публикаций (`publication_types`: название и цвет) и публикации (`publications.type_id`) хранятся в PostgreSQL. Миграция Alembic `0003_publication_types` переносит существующие типы и привязывает к ним публикации. Цвет типа используется для акцентной линии карточки и предзаголовка; смена цвета типа сразу отражается на всех связанных публикациях. Типы создаются и редактируются через защищённые маршруты `/api/admin/publication-types`.

## Проверки

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Автотесты используют fake Telegram API и fake clock, поэтому не отправляют реальные сообщения и не зависят от PostgreSQL.

```powershell
cd frontend
npm run typecheck
npm run build
```

## Структура

```text
.
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── assets/styles/
│   │   ├── components/
│   │   ├── pages/
│   │   └── utils/
│   ├── public/
│   ├── server/api/
│   ├── shared/types/
│   ├── nuxt.config.ts
│   ├── package.json
│   ├── .env.example
│   └── Dockerfile
├── web-components/          # исходная компонентная база, не изменяется
├── docker-compose.yml
├── .env.example
└── README.md
```

## Данные и дизайн

Демонстрационные публикации хранятся в PostgreSQL (миграция Alembic `0002_publications`) и отдаются через `GET /api/publications`; frontend получает их через серверный прокси Nuxt. Hero и футер главной страницы отдаются через `GET /api/home`.

Главная страница использует согласованную компонентную базу из `web-components/`: токены, стили, шрифт Inter, SVG-иконки и Canvas-анимацию. Исходная директория `web-components/` не изменялась.
