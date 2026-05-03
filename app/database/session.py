from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

#syn for alembic
from sqlalchemy import create_engine

from sqlalchemy.ext.declarative import declarative_base
from app.core.config import settings

# Database ENGINE - Configure async connection
async_database_url = settings.DATABASE_URL
engine = create_async_engine(async_database_url, pool_size=10, max_overflow=20)


SYNC_DATABASE_URL = settings.DATABASE_URL.replace("aiomysql", "pymysql")
sync_engine = create_engine(SYNC_DATABASE_URL, pool_size=10, max_overflow=20)

# AsyncSessionLocal
AsyncSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()