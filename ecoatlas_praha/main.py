import sys

import uvicorn

from ecoatlas_praha.app import create_app

app = create_app()


def main() -> int:
    """Run the application server."""
    uvicorn.run(
        "ecoatlas_praha.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
