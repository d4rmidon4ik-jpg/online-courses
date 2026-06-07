#!/bin/sh
set -e

echo "Ожидание PostgreSQL на ${POSTGRES_HOST}:${POSTGRES_PORT}..."
while ! nc -z "${POSTGRES_HOST}" "${POSTGRES_PORT}"; do
  sleep 0.5
done
echo "PostgreSQL доступен."

python manage.py migrate --noinput
python manage.py collectstatic --noinput || true

# Демо-данные: создаётся суперпользователь и пример курса (идемпотентно)
python manage.py seed_demo || true

exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --timeout 300 \
    --access-logfile - \
    --error-logfile -
