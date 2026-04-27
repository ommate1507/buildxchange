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
    title    = settings.APP_NAME,
    version  = settings.APP_VERSION,
    lifespan = lifespan,
    docs_url = "/docs",
    redoc_url= "/redoc",
)

# ── CORS Middleware ───────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],
    allow_credentials = False,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── Manual CORS headers on EVERY response ────────────────────
# This runs even if CORSMiddleware misses something
@app.middleware("http")
async def force_cors(request: Request, call_next):
    # Handle OPTIONS preflight immediately
    if request.method == "OPTIONS":
        return JSONResponse(
            status_code = 200,
            content     = {},
            headers     = {
                "Access-Control-Allow-Origin":  "*",
                "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, Authorization, Accept",
                "Access-Control-Max-Age":       "86400",
            },
        )

    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, Accept"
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

# ── Static file serving for uploads ───────────────────────────
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/health")
async def health():
    return {
        "status":  "ok",
        "app":     settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
