# Architecture Overview

EcoAtlas Praha follows a layered architecture with clear separation of concerns.

## Layer Diagram

```
┌─────────────────────────────────────────────┐
│  Frontend (HTMX + Leaflet + Jinja2)        │
├─────────────────────────────────────────────┤
│  Web Routes (pages + HTMX partials)        │
├─────────────────────────────────────────────┤
│  API Routes (JSON REST endpoints)          │
├─────────────────────────────────────────────┤
│  Services (AQI calculator, scoring, etc.)  │
├─────────────────────────────────────────────┤
│  Models (SQLModel tables)                  │
├─────────────────────────────────────────────┤
│  Database (SQLite + WAL mode)              │
└─────────────────────────────────────────────┘

        ↑ Ingestion (APScheduler cron jobs)
        │
┌───────┴─────────────────────────────────────┐
│  CHMU API │ Golemio API │ IPR Praha ArcGIS │
└─────────────────────────────────────────────┘
```

## Package Structure

```
ecoatlas_praha/
├── api/            # FastAPI JSON routers (/api/v1/*)
├── ingestion/      # Data fetching & parsing (CHMU, Golemio, IPR)
├── models/         # SQLModel table definitions
├── services/       # Pure business logic (AQI, scoring, GeoJSON)
├── utils/          # Logging setup
└── web/            # HTMX page & partial routes
```

## Key Design Decisions

### SQLite with WAL Mode
SQLite is sufficient for a single-instance deployment. WAL (Write-Ahead Logging) mode
enables concurrent readers with a single writer, which is ideal for our read-heavy workload.

### APScheduler for Ingestion
APScheduler runs cron-like jobs inside the FastAPI process:

- **CHMU hourly** — fetches air quality at `:05` past each hour
- **Golemio** — fetches every 30 minutes
- **Station sync** — updates metadata daily at 03:00

### Initial Sync on Startup
On first startup (empty database), the app automatically seeds all data sources
before starting the scheduler, so the dashboard is immediately useful.

### Czech IKO Index
The Czech Air Quality Index (Index kvality ovzdusi) uses 6 bands:

| Band | Czech | English | Color |
|------|-------|---------|-------|
| 1 | Velmi dobra | Very good | `#379711` |
| 2 | Dobra | Good | `#60c606` |
| 3 | Uspokojiva | Satisfactory | `#f9e814` |
| 4 | Vyhovujici | Acceptable | `#f27e0f` |
| 5 | Spatna | Poor | `#e8351e` |
| 6 | Velmi spatna | Very poor | `#8b1414` |
