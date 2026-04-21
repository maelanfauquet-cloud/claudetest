import os

# Les tests n'ont pas besoin d'une vraie config : on fixe des valeurs dummy
# avant que app.config ne soit importé.
os.environ.setdefault("APP_SECRET_KEY", "test-secret-please-ignore-000000")
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost/test")
os.environ.setdefault("INSEE_API_KEY", "test-key")
