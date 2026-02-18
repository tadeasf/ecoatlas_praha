"""Shared API dependencies."""

from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Query, Request
from sqlmodel import Session


def get_session(request: Request) -> Generator[Session]:
    """Yield a database session from the app engine."""
    with Session(request.app.state.engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def pagination_params(
    offset: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
) -> dict[str, int]:
    """Return pagination parameters."""
    return {"offset": offset, "limit": limit}


PaginationDep = Annotated[dict[str, int], Depends(pagination_params)]
