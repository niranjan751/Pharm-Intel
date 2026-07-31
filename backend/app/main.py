from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.config import get_settings
from app.database import init_db
from app.routers import auth, products, prescriptions, batches, customers, restock, reports, notifications, tally

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────
    logger.info("Initializing database...")
    await init_db()

    # Seed scheduled drugs from CSV
    try:
        from app.utils.schedule_loader import load_schedule_drugs
        count = await load_schedule_drugs()
        if count:
            logger.info(f"Seeded {count} scheduled drugs from CSV")
    except Exception as e:
        logger.warning(f"Schedule seed skipped: {e}")

    # Ensure at least one owner account exists
    try:
        from sqlalchemy import select
        from app.models.user import User
        from app.utils.security import get_password_hash
        from app.database import AsyncSessionLocal
        import uuid
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User).where(User.role == "owner").limit(1))
            existing_owner = result.scalars().first()
            if not existing_owner:
                owner = User(
                    id=str(uuid.uuid4()),
                    name="Admin",
                    email="admin@pharmacy.local",
                    hashed_password=get_password_hash("admin123"),
                    role="owner",
                    is_active=True,
                )
                session.add(owner)
                await session.commit()
                logger.info("Default owner created: admin@pharmacy.local / admin123")
    except Exception as e:
        logger.warning(f"Owner seed skipped: {e}")

    # Start APScheduler
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from app.services.tally_sync import sync_sales_from_tally, sync_stock_from_tally

        scheduler = AsyncIOScheduler()

        async def scheduled_tally_sync():
            try:
                await sync_stock_from_tally()
                await sync_sales_from_tally()
            except Exception as e:
                logger.error(f"Error in tally sync: {e}")

        scheduler.add_job(scheduled_tally_sync, "interval", minutes=15, id="tally_sync")
        scheduler.start()
        logger.info("APScheduler started — Tally sync every 15 min")
        app.state.scheduler = scheduler
    except Exception as e:
        logger.warning(f"Scheduler not started: {e}")

    yield

    # ── Shutdown ──────────────────────────────────────────────────────────
    if hasattr(app.state, "scheduler"):
        app.state.scheduler.shutdown()
        logger.info("APScheduler shut down")


app = FastAPI(
    title="Pharmacy Intelligence API",
    version="1.0.0",
    description="Backend API for Pharmacy Intelligence Layer — prescription compliance, "
                "batch/expiry tracking, customer history, smart restock, and Tally integration.",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────
PREFIX = "/api"
app.include_router(auth, prefix=PREFIX)
app.include_router(products, prefix=PREFIX)
app.include_router(prescriptions, prefix=PREFIX)
app.include_router(batches, prefix=PREFIX)
app.include_router(customers, prefix=PREFIX)
app.include_router(restock, prefix=PREFIX)
app.include_router(reports, prefix=PREFIX)
app.include_router(notifications, prefix=PREFIX)
app.include_router(tally, prefix=PREFIX)


@app.get("/")
def root():
    return {"message": "Pharmacy Intelligence API", "version": "1.0.0", "docs": "/docs"}


@app.get("/health")
async def health():
    try:
        from sqlalchemy import text
        from app.database import AsyncSessionLocal
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = str(e)
    return {"status": "ok", "database": db_status, "app": settings.APP_NAME}
