from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
import os

# Docker internal URL or Localhost depending on where it runs.
# backend service in docker sees 'db'. Local runs see 'localhost'.
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "db" if os.getenv("DOCKER_ENV") else "localhost")
DB_NAME = os.getenv("POSTGRES_DB", "cert_monitor")
DB_PORT = os.getenv("DB_PORT", "5432" if os.getenv("DOCKER_ENV") else "5434")

DATABASE_URL = (
    f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
