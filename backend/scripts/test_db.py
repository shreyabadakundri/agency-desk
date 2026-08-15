"""Quick terminal test for database connection."""

from sqlalchemy import create_engine, text

from app.config import settings

print(f"Database: {settings.database_url.split('@')[-1] if '@' in settings.database_url else settings.database_url}")

try:
    kwargs = {"pool_pre_ping": True} if "mysql" in settings.database_url else {}
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    engine = create_engine(settings.database_url, connect_args=connect_args, **kwargs)
    with engine.connect() as conn:
        if settings.database_url.startswith("sqlite"):
            rows = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()
        else:
            rows = conn.execute(text("SHOW TABLES")).fetchall()
        print("Connected OK.")
        print("Tables:", [r[0] for r in rows])
        if rows:
            if settings.database_url.startswith("sqlite"):
                users = conn.execute(text("SELECT email, full_name FROM users LIMIT 5")).fetchall()
            else:
                users = conn.execute(text("SELECT email, full_name FROM users LIMIT 5")).fetchall()
            print("Sample users:", users)
except Exception as exc:
    print("Connection failed:", exc)
