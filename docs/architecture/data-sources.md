# Data Sources

## CHMU (Czech Hydrometeorological Institute)

**API Base**: `https://data-provider.chmi.cz/api`

### Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/stations/data/ovzdusi/{CODE}` | Station metadata (name, coordinates, type) |
| `GET /api/graphs/graf.ovzdusi-kvalita/{CODE}` | Hourly pollutant measurements |

### Prague Stations (17)

ABRE, AHOL, ACHO, AKAL, AKOB, ALEG, ALER, ALIB, APRU, AREP, ARER, ARIE, ASRO, ASTO, ASUC, AVRS, AVYN

### Pollutants

| CHMU Key | Mapped Name | Unit |
|----------|-------------|------|
| `SO2_1H` | SO2 | ug/m3 |
| `NO2_1H` | NO2 | ug/m3 |
| `CO_1H` | CO | mg/m3 |
| `PM10_1H` | PM10 | ug/m3 |
| `PM2_5_1H` | PM2.5 | ug/m3 |
| `O3_1H` | O3 | ug/m3 |

## IPR Praha (Noise Data)

**Source**: IPR Praha ArcGIS Feature Services at `mp.iprpraha.cz`

### Endpoints

| Endpoint | Indicator |
|----------|-----------|
| `HM_CUR_HM_EKOLA_DEN_P/FeatureServer/0` | Lden (day-evening-night) |
| `HM_CUR_HM_EKOLA_NOC_P/FeatureServer/0` | Ln (night) |

Additional road-specific layers:

| Endpoint | Indicator |
|----------|-----------|
| `HM_CUR_HM_EKOLA_ADP_PASMA_DEN_P/FeatureServer/0` | Lden (road traffic only) |
| `HM_CUR_HM_EKOLA_ADP_PASMA_NOC_P/FeatureServer/0` | Ln (road traffic only) |

### GeoJSON Properties

| Field | Description |
|-------|-------------|
| `objectid` | Unique zone identifier |
| `db_lo` | Lower noise level bound (dB) |
| `db_hi` | Upper noise level bound (dB) |
| `poskyt` | Data provider (e.g. "HMP-IPR") |

### Manual Download

You can also download noise data manually from [Geoportal Praha](https://geoportalpraha.cz/data-a-sluzby/otevrena-data) in GeoJSON, GeoPackage, KML, or CSV format.

Query the API directly:

```bash
# Day noise zones (GeoJSON)
curl "https://mp.iprpraha.cz/arcgis/rest/services/Hosted/HM_CUR_HM_EKOLA_DEN_P/FeatureServer/0/query?where=1%3D1&outFields=*&f=geojson" > noise_day.geojson

# Night noise zones (GeoJSON)
curl "https://mp.iprpraha.cz/arcgis/rest/services/Hosted/HM_CUR_HM_EKOLA_NOC_P/FeatureServer/0/query?where=1%3D1&outFields=*&f=geojson" > noise_night.geojson
```

## Golemio (Prague Open Data)

**API Base**: `https://api.golemio.cz/v2`

| Endpoint | Description |
|----------|-------------|
| `GET /v2/airqualitystations` | Air quality station data |

Requires an API key (`X-Access-Token` header). Register at [api.golemio.cz](https://api.golemio.cz).

## Data Ingestion Schedule

| Source | Schedule | Trigger |
|--------|----------|---------|
| CHMU measurements | Hourly at :05 | APScheduler cron |
| Golemio | Every 30 min | APScheduler cron |
| Station metadata | Daily at 03:00 | APScheduler cron |
| Noise zones | On first startup | Initial sync |
