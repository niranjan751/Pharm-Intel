from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

engine = None
AsyncSessionLocal = None
Base = declarative_base()

async def init_db():
    global engine, AsyncSessionLocal
    logger.info("Initializing MySQL database engine...")
    engine = create_async_engine(settings.MYSQL_URL, echo=False)
    AsyncSessionLocal = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

async def get_db():
    if AsyncSessionLocal is None:
        await init_db()
    async with AsyncSessionLocal() as session:
        yield session
