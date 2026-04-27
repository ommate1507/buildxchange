from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from core.config import settings


engine = create_async_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=settings.DEBUG,
)

SessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=engine, 
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()


async def get_db():
    async with SessionLocal() as db:
        try:
            yield db
        finally:
            await db.close()


async def create_tables():
    try:
        # Import all models here so Base.metadata knows about every table
        # before create_all() is called. Without these imports the tables
        # are never registered and create_all() silently does nothing.
        import models.user        # noqa: F401
        import models.category    # noqa: F401
        import models.listing     # noqa: F401
        import models.order       # noqa: F401
        import models.order_item  # noqa: F401
        import models.delivery    # noqa: F401
        import models.site        # noqa: F401
        import models.otp         # noqa: F401

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("Database tables created / verified successfully")
    except Exception as e:
        print(f"Warning: Could not create tables: {e}")
        import traceback
        traceback.print_exc()
