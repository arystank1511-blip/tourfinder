import asyncio
import contextlib
import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .config import Settings, get_settings
from .db import Base, make_engine, make_sessionmaker
from .deps import utcnow
from .errors import DomainError
from .routers import bookings, payments, tours
from .seed import seed_if_empty
from .services.bookings import release_expired_holds

logger = logging.getLogger("tourfinder")


async def init_state(app: FastAPI, settings: Settings) -> None:
    engine = make_engine(settings.database_url)
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessionmaker = make_sessionmaker(engine)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    if settings.seed_demo_data:
        async with app.state.sessionmaker() as session:
            if await seed_if_empty(session, utcnow().date()):
                logger.info("demo data seeded")


async def _expire_loop(app: FastAPI, interval: int) -> None:
    """Background job: return seats of unpaid bookings once their hold runs out."""
    while True:
        await asyncio.sleep(interval)
        try:
            async with app.state.sessionmaker() as session:
                await release_expired_holds(session, utcnow())
        except Exception:  # keep the job alive, the error is in the log
            logger.exception("expire_loop failed")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await init_state(app, settings)
        task = None
        if settings.expire_interval_seconds > 0:
            task = asyncio.create_task(_expire_loop(app, settings.expire_interval_seconds))
        yield
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        await app.state.engine.dispose()

    app = FastAPI(title="TourFinder API", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def access_log(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request method=%s path=%s status=%d duration_ms=%.1f request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - started) * 1000,
            request_id,
        )
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.get("/api/health", tags=["health"])
    async def health(request: Request) -> dict[str, str]:
        async with request.app.state.sessionmaker() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok"}

    app.include_router(tours.router, prefix="/api")
    app.include_router(bookings.router, prefix="/api")
    app.include_router(payments.router, prefix="/api")
    app.include_router(payments.fake_router, prefix="/api")
    return app


app = create_app()
