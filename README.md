# EcoAtlas Praha

Prague Environmental OSINT Platform — real-time air quality, noise mapping, and water quality monitoring for the Czech capital.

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
| Package Manager | uv |
| Linting | Ruff |

## Quick Start

```bash
# Clone and install
git clone <repo-url> && cd ecoatlas_praha
uv sync

# Configure
cp .env.example .env
# Edit .env with your GOLEMIO_API_KEY

# Run
uv run python -m ecoatlas_praha.main

# Visit http://localhost:8000
# On first startup, the app auto-seeds stations, measurements, and noise data
```

## Configuration

Create a `.env` file with:

```env
DATABASE_URL=sqlite:///data/ecoatlas.db
GOLEMIO_API_KEY=your-key-here
CHMU_BASE_URL=https://data-provider.chmi.cz/api
LOG_LEVEL=INFO
DEBUG=false
```

## API Endpoints

All JSON endpoints are under `/api/v1`:

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/health` | Health check |
| `GET /api/v1/stations` | List Prague air quality stations |
| `GET /api/v1/stations/{id}` | Station detail |
| `GET /api/v1/measurements` | Historical measurements |
| `GET /api/v1/measurements/current` | Latest readings |
| `GET /api/v1/aqi` | Current AQI for all stations |
| `GET /api/v1/aqi/history` | AQI time series |
| `GET /api/v1/map/air` | GeoJSON for map layer |
| `GET /api/v1/noise/zones` | Noise zone polygons |
| `GET /api/v1/noise/stats` | Noise statistics |
| `GET /api/v1/water/stations` | Water monitoring stations |
| `GET /api/v1/water/stats` | Water statistics |
| `GET /api/v1/environment/score` | Composite environment score |
| `GET /api/v1/environment/alerts` | Active limit exceedances |
| `GET /api/v1/environment/trends` | Multi-day trends |

Interactive API docs: [http://localhost:8000/docs](http://localhost:8000/docs) (Scalar)

## Web Pages

| Path | Description |
|------|-------------|
| `/` | Dashboard with live AQI overview |
| `/map` | Interactive Leaflet map |
| `/station/{id}` | Station detail page |
| `/districts` | District comparison table |
| `/alerts` | Active exceedance alerts |
| `/about` | Data sources and methodology |

## Development

```bash
# Format
uv run ruff format .

# Lint with auto-fix
uv run ruff check --fix .

# Run tests (unit only)
uv run pytest -m "not integration" --cov -q

# Run a specific test
uv run pytest tests/test_services/test_aqi_calculator.py -v
```

## Data Sources

| Source | Type | Frequency |
|--------|------|-----------|
| [CHMU](https://data-provider.chmi.cz/api) | Air quality (PM10, PM2.5, NO2, O3, SO2, CO) | Hourly |
| [Golemio](https://api.golemio.cz/v2/airqualitystations) | Air quality stations (Prague open data) | 30 min |
| [IPR Praha](https://mp.iprpraha.cz/arcgis/rest/services/Hosted) | Strategic noise maps (ArcGIS API) | On startup |
| [CHMU Hydrology](https://data-provider.chmi.cz/api) | Water quality | Daily |

### Noise Data (IPR Praha)

Noise zones are downloaded automatically on first startup from the IPR Praha ArcGIS Feature Service:

- **Day (Lden)**: `HM_CUR_HM_EKOLA_DEN_P/FeatureServer/0`
- **Night (Ln)**: `HM_CUR_HM_EKOLA_NOC_P/FeatureServer/0`

You can also download manually:

```bash
# Download via API
curl "https://mp.iprpraha.cz/arcgis/rest/services/Hosted/HM_CUR_HM_EKOLA_DEN_P/FeatureServer/0/query?where=1%3D1&outFields=*&f=geojson" > noise_day.geojson

# Or browse: https://geoportalpraha.cz/data-a-sluzby/otevrena-data
```

Source: [Geoportal Praha Open Data](https://geoportalpraha.cz/en/data-and-services/open-data) (CC BY licence)

## Czech IKO (Air Quality Index)

| Band | Label (CZ) | Label (EN) | Color |
|------|-----------|------------|-------|
| 1 | Velmi dobra | Very good | #379711 |
| 2 | Dobra | Good | #60c606 |
| 3 | Uspokojiva | Satisfactory | #f9e814 |
| 4 | Vyhovujici | Acceptable | #f27e0f |
| 5 | Spatna | Poor | #e8351e |
| 6 | Velmi spatna | Very poor | #8b1414 |

## Scripts

These scripts are optional — the app auto-seeds on first startup.

```bash
# Seed station metadata from CHMU
uv run python scripts/seed_stations.py

# Import noise data (downloads from IPR Praha API)
uv run python scripts/import_noise.py

# Or import from a local GeoJSON file
uv run python scripts/import_noise.py path/to/noise.geojson
```

## Docker

```bash
# Build and run
docker compose up --build

# The app will be available at http://localhost:8000
```

## Project Structure

```
ecoatlas_praha/
  api/          — FastAPI JSON routers
  ingestion/    — Data fetching and parsing
  models/       — SQLModel table definitions
  services/     — Business logic (AQI, scoring)
  utils/        — Logging setup
  web/          — HTMX page and partial routes
templates/      — Jinja2 templates
static/         — CSS, JS, images
tests/          — pytest test suite
scripts/        — One-time import scripts
alembic/        — Database migrations
```

## Documentation

Full docs (auto-generated API reference + architecture guide), powered by [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/):

```bash
# Install docs deps
uv sync --group docs

# Serve locally (port 8200 to avoid conflict with app)
uv run mkdocs serve --dev-addr localhost:8200

# Build static site
uv run mkdocs build --clean
```

Deployed automatically to GitHub Pages on push to `main`.

## License

MIT
