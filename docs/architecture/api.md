# API Reference

All JSON endpoints are under `/api/v1`. Interactive docs available at `/docs` (Scalar).

## Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health` | Health check |

## Stations

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/stations` | List all Prague air quality stations |
| GET | `/api/v1/stations/{id}` | Station detail by CHMU code |

## Measurements

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/measurements` | Historical measurements (filterable) |
| GET | `/api/v1/measurements/current` | Latest readings for all stations |

## Air Quality Index (AQI)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/aqi` | Current AQI for all stations |
| GET | `/api/v1/aqi/history` | AQI time series |

## Map

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/map/air` | GeoJSON FeatureCollection for map layer |

## Noise

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/noise/zones` | Noise zone polygons |
| GET | `/api/v1/noise/map` | Noise GeoJSON for map layer |
| GET | `/api/v1/noise/stats` | Noise statistics |
| GET | `/api/v1/noise/by-source` | Zones grouped by noise source |

## Water

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/water/stations` | Water monitoring stations |
| GET | `/api/v1/water/measurements` | Water quality measurements |
| GET | `/api/v1/water/stats` | Water statistics |

## Environment

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/environment/score` | Composite environmental score |
| GET | `/api/v1/environment/alerts` | Active limit exceedances |
| GET | `/api/v1/environment/trends` | Multi-day pollution trends |
