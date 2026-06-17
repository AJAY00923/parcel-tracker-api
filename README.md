# Parcel Tracker API

A real-time parcel tracking API built with FastAPI, MongoDB, BeautifulSoup, and Docker.
Demonstrates web scraping, API data connectors, MongoDB caching, and containerized deployment.

Built as a personal project to mirror the architecture of enterprise parcel tracking systems
similar to logistics platforms used in production environments.

---

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Core language |
| FastAPI | REST API framework with async support |
| MongoDB | Document storage and response caching |
| Motor | Async MongoDB driver for FastAPI |
| BeautifulSoup | HTML parsing for web scraping |
| Requests | HTTP client for external API calls |
| Pydantic | Data validation and serialization |
| Docker | Application containerization |
| Docker Compose | Multi-container orchestration |
| Uvicorn | ASGI server for FastAPI |

---

## Architecture

```
User Request
      ↓
FastAPI Backend (port 8000)
      ↓
Check MongoDB Cache
      ↓
Cache hit (< 30 min old)?
   ↓ YES                        ↓ NO
Return cached data          Scrape / fetch fresh data
source = "cache"                   ↓
                            Store in MongoDB
                            source = "scraped"
                                   ↓
                            Return to user
```

### Why this architecture?

- **Cache first** — repeat lookups are instant, no scraping needed
- **30 minute TTL** — parcel status doesn't change every second
- **MongoDB upsert** — atomically handles new and existing records
- **Async throughout** — Motor + FastAPI handle concurrent requests without blocking

---

## Project Structure

```
parcel-tracker/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point, lifespan, route registration
│   ├── models.py            # Pydantic data models — TrackingStatus, TrackingEvent,
│   │                        # TrackingRecord, TrackingResponse
│   ├── database.py          # Async MongoDB connection, index creation, get_db helper
│   ├── scraper.py           # Web scraping with BeautifulSoup and Requests
│   └── routes/
│       ├── __init__.py
│       ├── tracking.py      # /api/v1/track, /api/v1/history, /api/v1/recent
│       └── health.py        # /health, /health/db
├── sample_data/
│   └── mock_tracking.json   # Sample tracking numbers and example requests
├── Dockerfile               # Python 3.11-slim image, layered for fast rebuilds
├── docker-compose.yml       # API + MongoDB services, named volume, private network
├── requirements.txt         # Pinned dependencies for reproducible builds
├── .env.example             # Environment variable template
├── .gitignore               # Excludes .env, __pycache__, .DS_Store
└── README.md                # This file
```

---

## Quick Start

### Prerequisites
- Docker Desktop installed and running
- Git

### 1. Clone the repository
```bash
git clone https://github.com/AJAY00923/parcel-tracker.git
cd parcel-tracker
```

### 2. Copy environment file
```bash
cp .env.example .env
```

### 3. Start with Docker Compose
```bash
docker-compose up --build
```

This command:
- Builds the FastAPI application image from Dockerfile
- Pulls the official MongoDB 7.0 image
- Creates a private Docker network between containers
- Creates a named volume for MongoDB data persistence
- Starts both containers and connects them automatically

### 4. Verify it is running
```
http://localhost:8000          — Welcome message
http://localhost:8000/docs     — Interactive API documentation
http://localhost:8000/health   — Health check
```

---

## API Endpoints

### Root
```
GET /
Returns welcome message and available endpoints
```

### Health Checks
```
GET /health
Basic health check — confirms FastAPI is running
Returns: { status, service, version }

GET /health/db
Deep health check — confirms MongoDB is connected
Returns: { status, service, database, version }
```

### Parcel Tracking
```
GET /api/v1/track/{tracking_number}
Track a parcel by tracking number

Parameters:
  tracking_number  (path)   required   Parcel tracking ID e.g. TRK123456
  carrier          (query)  optional   Carrier name e.g. ups, fedex, usps (default: demo)
  refresh          (query)  optional   Force re-scrape ignoring cache (default: false)

Returns: TrackingResponse with success, tracking_number, data, source

GET /api/v1/history/{tracking_number}
Returns full event history for a tracking number from MongoDB cache

GET /api/v1/recent
Returns the 10 most recently updated tracking records
```

### Interactive Documentation
```
GET /docs      Swagger UI — test all endpoints in browser
GET /redoc     ReDoc documentation
```

---

## Example Requests

### Track a parcel (first request — scrapes fresh data)
```bash
curl http://localhost:8000/api/v1/track/TRK123456?carrier=ups
```

Response:
```json
{
  "success": true,
  "tracking_number": "TRK123456",
  "source": "scraped",
  "data": {
    "tracking_number": "TRK123456",
    "carrier": "ups",
    "origin": "Chicago, IL",
    "destination": "Columbus, OH",
    "current_status": "out_for_delivery",
    "estimated_delivery": "2024-06-13T20:00:00",
    "events": [
      {
        "timestamp": "2024-06-10T08:00:00",
        "location": "Chicago, IL",
        "status": "in_transit",
        "description": "Package picked up from sender"
      },
      {
        "timestamp": "2024-06-12T07:00:00",
        "location": "Columbus, OH",
        "status": "out_for_delivery",
        "description": "Out for delivery — expected by end of day"
      }
    ]
  }
}
```

### Same parcel again (returns from cache)
```bash
curl http://localhost:8000/api/v1/track/TRK123456?carrier=ups
```

Response has `"source": "cache"` — returned instantly from MongoDB

### Force fresh scrape
```bash
curl http://localhost:8000/api/v1/track/TRK123456?refresh=true
```

### Get full event history
```bash
curl http://localhost:8000/api/v1/history/TRK123456
```

### Get recent tracked parcels
```bash
curl http://localhost:8000/api/v1/recent
```

### Health check
```bash
curl http://localhost:8000/health/db
```

---

## Data Models

### TrackingStatus (Enum)
```
in_transit          Parcel is moving between locations
out_for_delivery    On the delivery truck right now
delivered           Successfully delivered
exception           Problem — lost, damaged, or delayed
pending             Picked up but not yet moving
```

### TrackingEvent
```
timestamp           When this event happened (datetime UTC)
location            Where the parcel was (string)
status              TrackingStatus at this event
description         Human readable description (string)
```

### TrackingRecord
```
tracking_number     Unique parcel ID (string, indexed, unique)
carrier             Shipping company (string)
origin              Where it started (string)
destination         Where it is going (string)
estimated_delivery  Expected delivery datetime (optional)
current_status      Most recent TrackingStatus
events              List of TrackingEvent — complete journey timeline
last_updated        When record was last updated (auto-set UTC)
```

### TrackingResponse (API response wrapper)
```
success             True if request succeeded (bool)
tracking_number     Echoed back for confirmation (string)
data                TrackingRecord if success (optional)
error               Error message if failure (optional)
source              "cache" or "scraped" (string)
```

---

## Key Design Decisions

### Why FastAPI over Flask?
FastAPI provides automatic request/response validation via Pydantic, auto-generated
interactive documentation at /docs, and native async support. For an API making
concurrent database and HTTP calls, async is essential for performance.

### Why Motor over PyMongo?
FastAPI is async. PyMongo is synchronous — every database call would block the
entire server. Motor is the official async MongoDB driver — database calls run
without blocking other requests.

### Why MongoDB over PostgreSQL?
Parcel tracking data is document-shaped — each record is a self-contained object
with nested events, varying carrier-specific fields, and no relational joins needed.
MongoDB's flexible schema handles varying carrier data formats without schema migrations.

### Why cache for 30 minutes?
Parcel status updates are infrequent — a package does not move every second.
Caching reduces external scraping frequency, prevents carrier websites from rate
limiting or blocking our IP, and dramatically improves response time for repeat
lookups. The refresh=true parameter allows bypassing cache when fresh data is needed.

### Why upsert instead of separate insert/update?
Upsert atomically handles both new and existing tracking numbers in one MongoDB
operation. It eliminates the race condition of checking existence then inserting —
which could create duplicates under concurrent load.

### Why pin dependency versions?
Pinning with == ensures identical environments across local development, Docker
containers, and cloud deployment. Unpinned dependencies can silently break when
packages release new versions with breaking changes.

### Why copy requirements.txt before code in Dockerfile?
Docker caches each layer. If requirements.txt has not changed, Docker reuses the
cached pip install layer and skips reinstalling packages — saving minutes on every
rebuild. Copying code after dependencies ensures code changes do not invalidate
the dependency cache.

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| MONGO_URI | mongodb://localhost:27017 | MongoDB connection string |
| DB_NAME | parcel_tracker | MongoDB database name |

For local development the defaults work as-is.
For production set MONGO_URI to your MongoDB Atlas connection string.

---

## Running Without Docker (Local Development)

### 1. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Start MongoDB locally
```bash
brew services start mongodb-community
```

### 4. Run the API
```bash
uvicorn app.main:app --reload --port 8000
```

`--reload` enables hot reload — code changes restart the server automatically.

---

## Production Scraping Notes

The current scraper returns mock data for demonstration purposes.
In production it would:

1. Build carrier-specific tracking URLs
2. Send HTTP GET requests with browser User-Agent headers
3. Parse HTML responses with BeautifulSoup
4. Extract status, events, timestamps, and locations
5. Handle rate limiting with request delays and retry logic
6. Fall back to official carrier APIs where available

Example production scraper pattern:
```python
url = f"https://www.carrier.com/track?id={tracking_number}"
headers = {"User-Agent": "Mozilla/5.0 (compatible browser string)"}
response = requests.get(url, headers=headers, timeout=10)
response.raise_for_status()
soup = BeautifulSoup(response.text, "html.parser")
status = soup.find("div", class_="tracking-status").text
```

---

## Extending This Project

### Add a real carrier scraper
Replace the mock in `scraper.py` with real HTTP requests and HTML parsing
for specific carriers like UPS, FedEx, or USPS.

### Add authentication
Add JWT authentication to FastAPI endpoints using `python-jose` and
OAuth2PasswordBearer dependency injection.

### Deploy to Azure
Build and push the Docker image to Azure Container Registry, then deploy
to Azure Container Apps with MongoDB Atlas as the managed database.

### Add LLM chatbot layer
Integrate LangChain and OpenAI to add a natural language interface —
users ask "where is my package TRK123456" and the chatbot queries the
API and responds conversationally. This mirrors the Tenjumps parcel
tracking chatbot architecture.

---

## Sample Tracking Numbers for Testing

```
TRK123456    Chicago, IL → Columbus, OH
TRK789012    Chicago, IL → Columbus, OH
TRK345678    Chicago, IL → Columbus, OH
```

All return mock data with a realistic multi-event journey timeline.

---

## Author

**Ajay Gopavarapu** — AI Engineer / Python Developer

- GitHub: [github.com/AJAY00923](https://github.com/AJAY00923)
- LinkedIn: [linkedin.com/in/ajay-gopavarapu](https://linkedin.com/in/ajay-gopavarapu)
- Email: ajay.gopavarapu.de@gmail.com
- Location: Buffalo Grove, IL (Chicago area)

---

## License

MIT License — free to use, modify, and distribute.