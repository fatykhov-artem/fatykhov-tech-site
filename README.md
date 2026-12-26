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

## Проверки

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic current
```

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
│   ├── alembic.ini
│   ├── requirements.txt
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
