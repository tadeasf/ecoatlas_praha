# Configuration

All settings are managed via environment variables, loaded from a `.env` file.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///data/ecoatlas.db` | SQLite database path |
| `GOLEMIO_API_KEY` | *(required for Golemio)* | API key from [api.golemio.cz](https://api.golemio.cz) |
| `CHMU_BASE_URL` | `https://data-provider.chmi.cz/api` | CHMU data provider API |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `DEBUG` | `false` | Enable debug mode |

## Example `.env`

```env
DATABASE_URL=sqlite:///data/ecoatlas.db
GOLEMIO_API_KEY=your-key-here
CHMU_BASE_URL=https://data-provider.chmi.cz/api
LOG_LEVEL=INFO
DEBUG=false
```

## Golemio API Key

To get a Golemio API key:

1. Register at [api.golemio.cz](https://api.golemio.cz)
2. Create a new application
3. Copy the API key to your `.env` file

!!! note
    The Golemio API key is optional. Without it, only CHMU data will be ingested.
