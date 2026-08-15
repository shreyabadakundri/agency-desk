from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

connect_args: dict = {}
engine_kwargs: dict = {}

if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif "mysql" in settings.database_url:
    engine_kwargs["pool_pre_ping"] = True

engine = create_engine(settings.database_url, connect_args=connect_args, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
