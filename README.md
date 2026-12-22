# Turf Booking System

Django + DRF backend. Part 1: models, role-based users, JWT login.

## Run (Windows)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py test
    python manage.py createsuperuser
    python manage.py runserver

SQLite is used by default. Set DB_NAME, DB_USER, DB_PASSWORD (and DB_HOST) to use PostgreSQL.


## API
- POST /api/register/  {username, password, role: customer|owner}
- POST /api/login/     {username, password}
- POST /api/token/refresh/  {refresh}
- GET  /api/me/        header: Authorization: Bearer <access>
