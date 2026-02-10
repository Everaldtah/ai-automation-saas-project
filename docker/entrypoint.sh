#!/bin/bash
set -e

echo "=== AI Business Automation Backend ==="
echo "Waiting for database to be ready..."

# Wait for postgres
until python -c "
import sqlalchemy
engine = sqlalchemy.create_engine('$DATABASE_URL')
conn = engine.connect()
conn.close()
print('Database is ready!')
" 2>/dev/null; do
    echo "Database not ready yet, retrying in 2s..."
    sleep 2
done

echo "Running database migrations..."
alembic upgrade head 2>/dev/null || echo "No migrations to run (using create_all fallback)"

echo "Starting uvicorn server on port 8000..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
