# Planetarium API Service

Django REST API for booking tickets to Planetarium ShowSessions.

## Prerequisites

- Python 3.11+
- Docker & Docker Compose (for Docker setup)
- PostgreSQL (only needed for non-Docker setup)

## Running with Docker

1. Build and start the containers:

```bash
docker compose up -d --build
```

2. (Optional) Create a superuser for the Django admin:

```bash
docker compose exec app python manage.py createsuperuser
```

3. Access the API at:

- API: http://localhost:8000/api/planetarium/
- Swagger docs: http://localhost:8000/api/doc/swagger/
- Redoc: http://localhost:8000/api/doc/redoc/
- Django admin: http://localhost:8000/admin/

4. View logs:

```bash
docker compose logs -f app
```

5. Stop the containers:

```bash
docker compose down
```

## Running without Docker

1. Create a virtual environment and activate it:

```bash
python -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run migrations:

```bash
python manage.py migrate
```

4. (Optional) Create a superuser:

```bash
python manage.py createsuperuser
```

5. Start the development server:

```bash
python manage.py runserver
```

6. Access the API at http://localhost:8000/api/planetarium/

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/planetarium/planetarium_domes/` | List planetarium domes |
| `GET /api/planetarium/show_themes/` | List show themes |
| `GET /api/planetarium/astronomy_shows/` | List astronomy shows |
| `GET /api/planetarium/astronomy_shows/{id}/` | Retrieve astronomy show |
| `POST /api/planetarium/astronomy_shows/{id}/upload-image/` | Upload show image (admin only) |
| `GET /api/planetarium/show_sessions/` | List show sessions |
| `GET /api/planetarium/show_sessions/{id}/` | Retrieve show session |
| `GET /api/planetarium/reservations/` | List current user's reservations |
| `POST /api/planetarium/reservations/` | Create a reservation |
| `POST /api/token/` | Obtain JWT token |
| `POST /api/token/refresh/` | Refresh JWT token |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_DB` | `postgres` | PostgreSQL database name |
| `POSTGRES_USER` | `postgres` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `postgres` | PostgreSQL password |
| `POSTGRES_HOST` | `db` | PostgreSQL host |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `DEBUG` | `True` | Django debug mode |
| `SECRET_KEY` | *(default)* | Django secret key |
| `ALLOWED_HOSTS` | `*` | Comma-separated allowed hosts |

## Model Schema

| Model | Fields |
|-------|--------|
| `PlanetariumDome` | name, rows, seats_in_row, capacity |
| `ShowTheme` | name (unique) |
| `AstronomyShow` | title, description, image, themes (M2M) |
| `ShowSession` | show_time, astronomy_show (FK), planetarium_dome (FK) |
| `Reservation` | created_at, user (FK) |
| `Ticket` | row, seat, show_session (FK), reservation (FK) |
