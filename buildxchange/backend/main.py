"""
main.py - FastAPI application entry point.

CORS is configured to allow ALL origins with ALL methods.
This resolves "Failed to fetch" errors from the browser.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import os

from core.config   import settings
from core.database import create_tables
from routers import auth, listings, orders, transport, sites, categories, payments, analytics, ai


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    yield


app = FastAPI(
    title     = settings.APP_NAME,
    version   = settings.APP_VERSION,
    lifespan  = lifespan,
    docs_url  = "/docs",
    redoc_url = "/redoc",
)

# ── Layer 1: CORSMiddleware ───────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],
    allow_credentials = False,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Layer 2: Manual CORS on every response ────────────────────
@app.middleware("http")
async def cors_everywhere(request: Request, call_next):
    # Answer OPTIONS preflight immediately without hitting routes
    if request.method == "OPTIONS":
        return JSONResponse(
            content = {},
            headers = {
                "Access-Control-Allow-Origin":  "*",
                "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type,Authorization,Accept,X-Requested-With",
                "Access-Control-Max-Age":       "86400",
            },
        )

    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,PATCH,DELETE,OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization,Accept"
    return response


# ── Routers ───────────────────────────────────────────────────
app.include_router(auth.router,       prefix="/api/auth",       tags=["Auth"])
app.include_router(listings.router,   prefix="/api/listings",   tags=["Listings"])
app.include_router(orders.router,     prefix="/api/orders",     tags=["Orders"])
app.include_router(transport.router,  prefix="/api/transport",  tags=["Transport"])
app.include_router(sites.router,      prefix="/api/sites",      tags=["Sites"])
app.include_router(categories.router, prefix="/api/categories", tags=["Categories"])
app.include_router(payments.router,   prefix="/api/payments",   tags=["Payments"])
app.include_router(analytics.router,  prefix="/api/analytics",  tags=["Analytics"])
app.include_router(ai.router,         prefix="/api/ai",         tags=["AI"])

# ── Static uploads ────────────────────────────────────────────
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/", include_in_schema=False)
async def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/docs")


@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}
