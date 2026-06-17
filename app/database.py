# ============================================================
# database.py — MongoDB connection and database setup
# Uses Motor — the async MongoDB driver for FastAPI
# Async means FastAPI can handle other requests while waiting
# for MongoDB to respond — much better performance under load
# ============================================================

# AsyncIOMotorClient — async MongoDB client for FastAPI
from motor.motor_asyncio import AsyncIOMotorClient

# ASCENDING — used for index creation, sorts A to Z / 1 to 9
from pymongo import ASCENDING

# os — to read environment variables
import os

# load_dotenv — loads variables from .env file into environment
from dotenv import load_dotenv

# Load the .env file so os.getenv can read our secrets
load_dotenv()


# ============================================================
# Configuration — read from environment variables
# Never hardcode connection strings in code
# .env file holds the real values locally
# Azure environment variables hold them in production
# ============================================================

# MongoDB connection string
# Default is localhost for local development
# In production this will be a real MongoDB Atlas URI
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

# Database name inside MongoDB
# All our collections live inside this database
DB_NAME = os.getenv("DB_NAME", "parcel_tracker")


# ============================================================
# Global client variable
# Starts as None — gets set when app starts up
# Stays alive for the entire lifetime of the application
# One connection shared across all requests — efficient
# ============================================================
client: AsyncIOMotorClient = None


# ============================================================
# connect_db — called once when FastAPI app starts
# Creates the MongoDB connection
# Creates an index on tracking_number for fast lookups
# ============================================================
async def connect_db():
    # global keyword lets us modify the module-level client variable
    global client

    # Create the async MongoDB client
    # This opens the connection to MongoDB
    client = AsyncIOMotorClient(MONGO_URI)

    # Get reference to our specific database
    db = client[DB_NAME]

    # Create an index on tracking_number field in tracking collection
    # unique=True means no two documents can have the same tracking_number
    # Without index — MongoDB scans every document to find one record
    # With index — MongoDB finds it instantly like a book index
    await db.tracking.create_index(
        [("tracking_number", ASCENDING)],
        unique=True
    )

    print("✅ Connected to MongoDB")


# ============================================================
# close_db — called once when FastAPI app shuts down
# Cleanly closes the MongoDB connection
# Prevents connection leaks
# ============================================================
async def close_db():
    global client
    if client:
        client.close()
        print("❌ MongoDB connection closed")


# ============================================================
# get_db — called by routes to get database reference
# Returns the database object so routes can query collections
# Usage in routes: db = get_db()
#                  result = await db.tracking.find_one(...)
# ============================================================
def get_db():
    # Return the database object from the active client
    return client[DB_NAME]