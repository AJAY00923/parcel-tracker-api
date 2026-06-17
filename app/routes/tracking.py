# ============================================================
# tracking.py — Parcel tracking API endpoints
# This is the core of the application
# Handles: lookup by tracking number, cache check, scraping
# Pattern: check MongoDB cache first → scrape if not found
# ============================================================

# APIRouter — creates router for tracking endpoints
from fastapi import APIRouter, HTTPException, Query

# datetime — for cache expiry checking
from datetime import datetime, timedelta

# Import database helper
from app.database import get_db

# Import our data models
from app.models import TrackingResponse, TrackingRecord

# Import the scraper function
from app.scraper import scrape_tracking

# logging — for recording what happens
import logging

# Create router instance
router = APIRouter()

# Get logger for this module
logger = logging.getLogger(__name__)

# ============================================================
# Cache expiry time — how long before we re-scrape
# 30 minutes — balances freshness vs scraping load
# Parcel status doesn't change every second
# ============================================================
CACHE_EXPIRY_MINUTES = 30


# ============================================================
# GET /api/v1/track/{tracking_number}
# Main endpoint — looks up a parcel by tracking number
#
# Flow:
# 1. Check MongoDB for cached result
# 2. If found and fresh — return from cache (fast)
# 3. If not found or stale — scrape fresh data
# 4. Store scraped result in MongoDB
# 5. Return result to user
# ============================================================
@router.get("/track/{tracking_number}", response_model=TrackingResponse)
async def get_tracking(
    # Path parameter — tracking number from the URL
    # Example: GET /api/v1/track/TRK123456
    tracking_number: str,

    # Query parameter — which carrier to use
    # Example: GET /api/v1/track/TRK123456?carrier=ups
    # Default is "demo" for testing without real carrier
    carrier: str = Query(default="demo", description="Carrier name e.g. ups fedex usps"),

    # Query parameter — force fresh scrape even if cached
    # Example: GET /api/v1/track/TRK123456?refresh=true
    # Default is False — use cache when available
    refresh: bool = Query(default=False, description="Force re-scrape ignoring cache")
):
    """
    Look up parcel tracking information by tracking number.
    Returns cached result if available and fresh.
    Scrapes fresh data if cache is empty or stale.
    """

    # Get database reference
    db = get_db()
    collection = db.tracking

    # --------------------------------------------------------
    # STEP 1 — Check MongoDB cache first
    # Skip cache check if refresh=True was passed
    # --------------------------------------------------------
    if not refresh:
        # Find document where tracking_number matches
        # find_one returns None if not found
        cached = await collection.find_one(
            {"tracking_number": tracking_number}
        )

        if cached:
            # Check if cache is still fresh
            # last_updated is stored as datetime in MongoDB
            last_updated = cached.get("last_updated", datetime.utcnow())

            # Calculate how old the cached data is
            age = datetime.utcnow() - last_updated

            # If data is less than 30 minutes old — use cache
            if age < timedelta(minutes=CACHE_EXPIRY_MINUTES):

                # Remove MongoDB internal _id field
                # _id is a MongoDB ObjectId — not JSON serializable
                cached.pop("_id", None)

                logger.info(f"Cache hit for {tracking_number} — age {age}")

                # Return cached data
                return TrackingResponse(
                    success=True,
                    tracking_number=tracking_number,
                    data=TrackingRecord(**cached),
                    source="cache"   # tells caller data came from cache
                )

    # --------------------------------------------------------
    # STEP 2 — Cache miss or refresh requested
    # Scrape fresh data from carrier
    # --------------------------------------------------------
    try:
        logger.info(f"Scraping fresh data for {tracking_number}")

        # Call scraper — returns TrackingRecord object
        record = scrape_tracking(tracking_number, carrier)

        # Convert Pydantic model to dictionary for MongoDB storage
        # model_dump() is Pydantic v2 — replaces .dict() from v1
        record_dict = record.model_dump()

        # --------------------------------------------------------
        # STEP 3 — Store in MongoDB
        # upsert=True means:
        # — if tracking_number exists → update the document
        # — if tracking_number does not exist → insert new document
        # This prevents duplicate records
        # --------------------------------------------------------
        await collection.update_one(
            # Filter — find document with this tracking number
            {"tracking_number": tracking_number},

            # Update — set all fields to new values
            {"$set": record_dict},

            # upsert — insert if not found
            upsert=True
        )

        logger.info(f"Stored tracking data for {tracking_number}")

        # Return freshly scraped data
        return TrackingResponse(
            success=True,
            tracking_number=tracking_number,
            data=record,
            source="scraped"   # tells caller data was freshly scraped
        )

    except Exception as e:
        # Something went wrong with scraping
        # Log the full error for debugging
        logger.error(f"Error tracking {tracking_number}: {e}")

        # Return proper error response — never crash the API
        # HTTPException sends the right HTTP status code
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch tracking data: {str(e)}"
        )


# ============================================================
# GET /api/v1/history/{tracking_number}
# Returns full event history for a tracking number
# Only looks in MongoDB — no scraping
# ============================================================
@router.get("/history/{tracking_number}")
async def get_tracking_history(tracking_number: str):
    """
    Returns the full event history for a tracking number.
    Only reads from MongoDB cache — does not scrape.
    """
    db = get_db()

    # Look up the tracking record
    result = await db.tracking.find_one(
        {"tracking_number": tracking_number}
    )

    # If not found — return 404 Not Found
    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No history found for tracking number {tracking_number}"
        )

    # Remove MongoDB internal _id before returning
    result.pop("_id", None)

    return result


# ============================================================
# GET /api/v1/recent
# Returns the 10 most recently tracked parcels
# Useful for testing and admin purposes
# ============================================================
@router.get("/recent")
async def get_recent_tracking():
    """Returns the 10 most recently updated tracking records."""
    db = get_db()

    # Find all documents, sort by last_updated descending
    # -1 means descending — most recent first
    # limit(10) — only return 10 results
    cursor = db.tracking.find().sort(
        "last_updated", -1
    ).limit(10)

    # Convert cursor to list
    # Remove _id from each document
    results = []
    async for doc in cursor:
        doc.pop("_id", None)
        results.append(doc)

    return {
        "count": len(results),
        "results": results
    }