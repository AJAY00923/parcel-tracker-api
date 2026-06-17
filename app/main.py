# ============================================================
# main.py — FastAPI application entry point
# This is where everything connects together:
# — Database connection lifecycle
# — Route registration
# — App configuration
# — Logging setup
# ============================================================

# FastAPI — the web framework
from fastapi import FastAPI

# asynccontextmanager — manages startup and shutdown events
# replaces the older @app.on_event("startup") pattern
from contextlib import asynccontextmanager

# Import database connection functions
from app.database import connect_db, close_db

# Import route handlers
from app.routes import tracking, health

# logging — Python's built-in logging system
import logging


# ============================================================
# Logging configuration
# Sets up logging for the entire application
# Format: timestamp — level — module — message
# Example: 2024-01-15 10:30:00 — INFO — app.scraper — Fetching TRK123
# ============================================================
logging.basicConfig(
    # Log level — INFO means log INFO, WARNING, ERROR, CRITICAL
    # DEBUG would be too verbose for production
    level=logging.INFO,

    # Format of each log line
    format="%(asctime)s — %(levelname)s — %(name)s — %(message)s"
)

# Get logger for this specific module
logger = logging.getLogger(__name__)


# ============================================================
# Lifespan — manages application startup and shutdown
# asynccontextmanager turns this function into a context manager
# Code before yield runs on startup
# Code after yield runs on shutdown
# FastAPI calls this automatically — you never call it manually
# ============================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --------------------------------------------------------
    # STARTUP — runs when application starts
    # --------------------------------------------------------
    logger.info("Starting Parcel Tracker API...")

    # Connect to MongoDB and create indexes
    await connect_db()

    logger.info("Parcel Tracker API is ready")

    # yield hands control back to FastAPI
    # Application runs and handles requests here
    yield

    # --------------------------------------------------------
    # SHUTDOWN — runs when application stops
    # --------------------------------------------------------
    logger.info("Shutting down Parcel Tracker API...")

    # Close MongoDB connection cleanly
    await close_db()

    logger.info("Shutdown complete")


# ============================================================
# FastAPI app instance — the core application object
# All configuration goes here
# lifespan= connects our startup/shutdown handler
# ============================================================
app = FastAPI(
    # App title — appears in auto-generated /docs page
    title="Parcel Tracker API",

    # Description — appears in /docs page
    description="""
    A parcel tracking API that fetches real-time tracking data
    from external carriers via web scraping and API connectors.
    Results are cached in MongoDB to reduce scraping frequency.
    Built with FastAPI, MongoDB, BeautifulSoup, and Docker.
    """,

    # Version — appears in /docs page
    version="1.0.0",

    # Connect lifespan handler for startup and shutdown
    lifespan=lifespan
)


# ============================================================
# Route registration — connect routers to the main app
# prefix= adds a URL prefix to all routes in that router
# tags= groups endpoints in the /docs page
# ============================================================

# Health check routes — available at /health and /health/db
app.include_router(
    health.router,
    prefix="/health",
    tags=["health"]
)

# Tracking routes — available at /api/v1/track/{number} etc
app.include_router(
    tracking.router,
    prefix="/api/v1",
    tags=["tracking"]
)


# ============================================================
# Root endpoint — basic welcome message
# Available at GET /
# Good for confirming the API is running
# ============================================================
@app.get("/", tags=["root"])
async def root():
    """Welcome endpoint — confirms API is running."""
    return {
        "message": "Parcel Tracker API is running",
        "docs": "/docs",
        "health": "/health",
        "track": "/api/v1/track/{tracking_number}"
    }