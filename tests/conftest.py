import os


os.environ.setdefault("APP_SECRET", "test-only-internal-token-32-bytes")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://test-only:test-only@127.0.0.1:55433/test-only",
)
os.environ.setdefault("S3_ACCESS_KEY", "test-only")
os.environ.setdefault("S3_SECRET_KEY", "test-only-secret-not-for-runtime")
os.environ.setdefault("WEB_ORIGIN", "http://127.0.0.1:13115")
