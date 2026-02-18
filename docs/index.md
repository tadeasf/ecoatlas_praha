# EcoAtlas Praha

**Prague Environmental OSINT Platform** — real-time air quality, noise mapping, and water quality monitoring for the Czech capital.

## Features

- **Air Quality Monitoring** — Real-time data from 17 Prague CHMU stations, Czech IKO index (1-6)
- **Noise Mapping** — IPR Praha strategic noise zones with source classification
- **Water Quality** — CHMU hydrology station data
- **Interactive Map** — Leaflet.js with dark CARTO tiles, color-coded AQI markers
- **District Scoring** — Composite environmental scores (air 50%, noise 30%, water 20%)
- **Auto-Refresh** — HTMX-powered live updates, APScheduler ingestion jobs
- **REST API** — Full JSON API with Scalar docs at `/docs`

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Runtime | Python 3.14 |
| Framework | FastAPI + Uvicorn |
| ORM | SQLModel (SQLAlchemy + Pydantic) |
| Database | SQLite with WAL mode |
| Frontend | HTMX + Jinja2 + Leaflet.js |
| Scheduling | APScheduler 3.x |
| HTTP Client | httpx (async) |
| Migrations | Alembic |

## Quick Start

```bash
git clone <repo-url> && cd ecoatlas_praha
uv sync
cp .env.example .env  # edit with your GOLEMIO_API_KEY
uv run python -m ecoatlas_praha.main
# Visit http://localhost:8000
```

On first startup, the app automatically seeds station metadata, fetches current measurements from CHMU, and downloads noise zone data from IPR Praha.
