# ============================================================
# scraper.py — Fetches parcel tracking data
# In production this would scrape real carrier websites
# For this project we use mock data to demonstrate the pattern
# The architecture is identical — swap mock for real scraper
# ============================================================

# requests — makes HTTP calls to external websites and APIs
import requests

# BeautifulSoup — parses HTML from scraped web pages
from bs4 import BeautifulSoup

# datetime — for creating realistic timestamps on events
from datetime import datetime, timedelta

# logging — records what the scraper is doing
# better than print() in production code
import logging

# Import our data models so scraper returns typed objects
from app.models import TrackingRecord, TrackingEvent, TrackingStatus

# Get a logger for this specific module
# __name__ gives it the name "app.scraper" automatically
logger = logging.getLogger(__name__)


# ============================================================
# scrape_tracking — main function called by the API routes
# Takes a tracking number and carrier name
# Returns a fully populated TrackingRecord object
# Raises an exception if fetching fails — route handles error
# ============================================================
def scrape_tracking(tracking_number: str, carrier: str) -> TrackingRecord:
    """
    Fetches tracking data for a given tracking number.

    In production this would:
    1. Build the carrier-specific tracking URL
    2. Send HTTP GET request with proper headers
    3. Parse the HTML response with BeautifulSoup
    4. Extract status, events, timestamps, locations
    5. Return structured TrackingRecord

    For this demo we return realistic mock data
    so you can run the project without real carrier access.
    """

    # Log that we are starting a scrape
    # This appears in application logs for debugging
    logger.info(f"Fetching tracking data for {tracking_number} via {carrier}")

    try:
        # --------------------------------------------------------
        # PRODUCTION CODE WOULD LOOK LIKE THIS:
        #
        # url = f"https://www.ups.com/track?tracknum={tracking_number}"
        #
        # headers = {
        #     "User-Agent": "Mozilla/5.0 (compatible browser string)"
        # }
        # User-Agent header makes request look like a real browser
        # Without it many sites block the request
        #
        # response = requests.get(url, headers=headers, timeout=10)
        # timeout=10 means give up after 10 seconds
        # prevents the scraper hanging forever if site is slow
        #
        # response.raise_for_status()
        # raises exception if status code is 4xx or 5xx
        #
        # soup = BeautifulSoup(response.text, "html.parser")
        # html.parser is Python built-in — no extra install needed
        #
        # status = soup.find("div", class_="tracking-status").text
        # finds the HTML element containing the status text
        # --------------------------------------------------------

        # For this demo — return structured mock data
        # Mock data follows the exact same structure as real data
        return _build_mock_record(tracking_number, carrier)

    except requests.RequestException as e:
        # RequestException covers all requests library errors:
        # connection timeout, DNS failure, HTTP error codes etc
        logger.error(f"Failed to fetch tracking for {tracking_number}: {e}")

        # Re-raise so the calling route can handle it properly
        # Route will catch this and return a proper error response
        raise


# ============================================================
# _build_mock_record — creates realistic fake tracking data
# Underscore prefix means this is a private helper function
# Not called directly from outside this module
# ============================================================
def _build_mock_record(tracking_number: str, carrier: str) -> TrackingRecord:
    """
    Builds a realistic mock tracking record for demonstration.
    Simulates a parcel traveling from Chicago to Columbus.
    """

    # Base time for events — 3 days ago
    # timedelta lets us do date arithmetic
    base_time = datetime.utcnow() - timedelta(days=3)

    # Build a list of events — the parcel's full journey
    # Each event has timestamp, location, status, description
    events = [
        TrackingEvent(
            # Day 0 — parcel picked up
            timestamp=base_time,
            location="Chicago, IL",
            status=TrackingStatus.IN_TRANSIT,
            description="Package picked up from sender"
        ),
        TrackingEvent(
            # Day 1 — arrived at sorting facility
            timestamp=base_time + timedelta(hours=8),
            location="Chicago Sorting Facility, IL",
            status=TrackingStatus.IN_TRANSIT,
            description="Arrived at sorting facility"
        ),
        TrackingEvent(
            # Day 2 — departed toward destination
            timestamp=base_time + timedelta(hours=20),
            location="Indianapolis, IN",
            status=TrackingStatus.IN_TRANSIT,
            description="Departed facility — in transit to destination"
        ),
        TrackingEvent(
            # Day 3 — out for delivery
            timestamp=base_time + timedelta(hours=60),
            location="Columbus, OH",
            status=TrackingStatus.OUT_FOR_DELIVERY,
            description="Out for delivery — expected by end of day"
        ),
    ]

    # Build and return the complete TrackingRecord
    return TrackingRecord(
        tracking_number=tracking_number,
        carrier=carrier,

        # Where it started
        origin="Chicago, IL",

        # Where it is going
        destination="Columbus, OH",

        # Expected delivery — tomorrow from base_time
        estimated_delivery=base_time + timedelta(days=1),

        # Most recent status — last event's status
        current_status=TrackingStatus.OUT_FOR_DELIVERY,

        # Full list of events — complete journey timeline
        events=events
    )