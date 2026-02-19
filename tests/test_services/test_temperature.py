"""Tests for temperature service."""

from sqlmodel import Session

from ecoatlas_praha.models.temperature import TemperatureHourly, TemperatureMonthlyNorm
from ecoatlas_praha.services.temperature_service import (
    get_city_temperature_overview,
    get_temperature_deviation,
    seed_monthly_norms,
)


def test_seed_monthly_norms(session: Session) -> None:
    inserted = seed_monthly_norms(session)
    assert inserted == 12

    # Seeding again should insert 0
    inserted_again = seed_monthly_norms(session)
    assert inserted_again == 0


def test_temperature_deviation_with_data(
    session: Session,
    sample_temperature: TemperatureHourly,
    sample_temperature_norms: list[TemperatureMonthlyNorm],
) -> None:
    result = get_temperature_deviation(session, "Praha 1", month=2)
    assert result["current_avg"] == 3.5
    assert result["ideal_range"] == [-2.0, 4.0]
    assert result["status"] == "comfortable"
    assert result["deviation"] is not None


def test_temperature_deviation_no_data(session: Session) -> None:
    result = get_temperature_deviation(session, "Praha 1", month=2)
    assert result["status"] == "no_data"
    assert result["current_avg"] is None


def test_city_temperature_overview_empty(session: Session) -> None:
    result = get_city_temperature_overview(session)
    assert result == []


def test_city_temperature_overview_with_data(
    session: Session,
    sample_temperature: TemperatureHourly,
    sample_temperature_norms: list[TemperatureMonthlyNorm],
) -> None:
    result = get_city_temperature_overview(session)
    assert len(result) >= 1
    assert result[0]["district"] == "Praha 1"
    assert "temperature_c" in result[0]
    assert "status" in result[0]
