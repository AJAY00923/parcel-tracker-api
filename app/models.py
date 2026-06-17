# ============================================================
# models.py — Data models for the Parcel Tracker API
# Pydantic models handle validation automatically
# Wrong types or missing fields are rejected before code runs
# ============================================================

# BaseModel — parent class that activates auto validation
# Field — lets us add extra config like default values
from pydantic import BaseModel, Field

# datetime — used for timestamps on events and records
from datetime import datetime

# Optional — means a field can be None (not required)
from typing import Optional

# Enum — creates a fixed set of allowed values like a dropdown
from enum import Enum


# ============================================================
# TrackingStatus — the only allowed parcel status values
# Inherits from str so it serializes to JSON automatically
# If anyone passes "shipped" or "flying" — auto rejected
# ============================================================
class TrackingStatus(str, Enum):
    IN_TRANSIT = "in_transit"           # parcel is moving between locations
    OUT_FOR_DELIVERY = "out_for_delivery" # on the delivery truck right now
    DELIVERED = "delivered"             # successfully delivered
    EXCEPTION = "exception"             # problem — lost, damaged, delayed
    PENDING = "pending"                 # picked up but not yet moving


# ============================================================
# TrackingEvent — one thing that happened to the parcel
# A parcel has many events — picked up, sorted, delivered etc
# Each event has its own timestamp, location, and status
# ============================================================
class TrackingEvent(BaseModel):

    # When this event happened — must be a real datetime, not a string
    timestamp: datetime

    # Where the parcel was when this event happened
    # Example: "Chicago, IL" or "Indianapolis Sorting Facility"
    location: str

    # What status the parcel had at this event
    # Must be one of the 5 allowed TrackingStatus values
    status: TrackingStatus

    # Human readable description of what happened
    # Example: "Package arrived at sorting facility"
    description: str


# ============================================================
# TrackingRecord — the full parcel record
# Contains everything we know about a parcel
# events is a list of all TrackingEvents — the full timeline
# ============================================================
class TrackingRecord(BaseModel):

    # The unique ID users search by — example: "TRK123456"
    tracking_number: str

    # Which shipping company — example: "UPS", "FedEx", "USPS"
    carrier: str

    # Where the parcel started — example: "Chicago, IL"
    origin: str

    # Where it is going — example: "Columbus, OH"
    destination: str

    # When delivery is expected
    # Optional because some carriers don't provide ETA immediately
    # Default is None so the field is not required
    estimated_delivery: Optional[datetime] = None

    # The most recent status of the parcel right now
    # Must be one of the 5 allowed TrackingStatus values
    current_status: TrackingStatus

    # Full history of everything that happened to this parcel
    # list[TrackingEvent] means a list of TrackingEvent objects
    # Default is empty list — events get added as parcel moves
    events: list[TrackingEvent] = []

    # When this record was last updated
    # default_factory=datetime.utcnow means it auto-sets to right now
    # You never have to pass this manually — Pydantic handles it
    # utcnow uses UTC timezone — standard in production systems
    last_updated: datetime = Field(default_factory=datetime.utcnow)


# ============================================================
# TrackingResponse — what the API always returns to the caller
# Every endpoint returns this exact structure — consistent API
# Either data has content OR error has content — never both
# ============================================================
class TrackingResponse(BaseModel):

    # True if request worked, False if something went wrong
    # Caller always checks this first
    success: bool

    # Echo back the tracking number that was searched
    # Confirms the caller got the right result
    tracking_number: str

    # The actual tracking data if request succeeded
    # Optional because it will be None if there is an error
    data: Optional[TrackingRecord] = None

    # Error message if something went wrong
    # None when everything is fine
    error: Optional[str] = None

    # Where the data came from
    # "cache" — came from MongoDB, fast, no scraping needed
    # "scraped" — freshly fetched, took longer but guaranteed fresh
    source: str