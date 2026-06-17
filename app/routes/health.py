# ============================================================
# health.py — Health check endpoint
# Every production API needs a health check
# Load balancers and Azure ping this to know if app is alive
# If this returns 200 — app is healthy
# If this times out — Azure restarts the container
# ============================================================

# APIRouter — creates a mini router for this group of endpoints
# We attach it to the main app in main.py
from fastapi import APIRouter

# Get database reference to check MongoDB is connected
from app.database import get_db

# Create router instance for health endpoints
router = APIRouter()


# ============================================================
# GET /health — basic health check
# Returns 200 OK if API is running
# No database check — just confirms FastAPI is alive
# ============================================================
@router.get("/")
async def health_check():
    """Basic health check — confirms API is running."""
    return {
        "status": "healthy",
        "service": "parcel-tracker-api",
        "version": "1.0.0"
    }


# ============================================================
# GET /health/db — deep health check
# Checks that MongoDB connection is also working
# Returns status of both API and database
# ============================================================
@router.get("/db")
async def database_health_check():
    """Deep health check — confirms MongoDB is connected."""
    try:
        # Try to ping MongoDB
        # If this succeeds — database is connected and responding
        db = get_db()

        # ping command sends a simple request to MongoDB
        # raises exception if connection is broken
        await db.command("ping")

        return {
            "status": "healthy",
            "service": "parcel-tracker-api",
            "database": "connected",
            "version": "1.0.0"
        }

    except Exception as e:
        # Database is not responding
        # Return 503 Service Unavailable
        return {
            "status": "unhealthy",
            "service": "parcel-tracker-api",
            "database": "disconnected",
            "error": str(e)
        }