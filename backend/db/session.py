from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from core.config import settings
from typing import Generator

database_url = settings.DATABASE_URL
connect_args = {"check_same_thread": False} if database_url.get_backend_name() == "sqlite" else {}
engine = create_engine(database_url, connect_args=connect_args)


SessionLocal = sessionmaker(autocommit = False,autoflush=False,bind=engine)


def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db 
    finally:
        db.close()