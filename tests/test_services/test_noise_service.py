"""Tests for noise service day/night split."""

from ecoatlas_praha.models.noise import NoiseZone
from ecoatlas_praha.services.noise_service import get_noise_stats_by_period


class TestGetNoiseStatsByPeriod:
    """Tests for day/night noise period splitting."""

    def test_empty_db(self, session) -> None:
        result = get_noise_stats_by_period(session)
        assert result["day"] is None
        assert result["night"] is None

    def test_day_only(self, session, sample_noise_zone: NoiseZone) -> None:
        """Lden zone appears in day, night stays None."""
        result = get_noise_stats_by_period(session)
        assert result["day"] is not None
        assert result["day"]["zone_count"] == 1
        assert result["day"]["avg_db_high"] == 65.0
        assert result["night"] is None

    def test_night_only(self, session, sample_noise_zone_night: NoiseZone) -> None:
        """Ln zone appears in night, day stays None."""
        result = get_noise_stats_by_period(session)
        assert result["day"] is None
        assert result["night"] is not None
        assert result["night"]["zone_count"] == 1
        assert result["night"]["avg_db_high"] == 55.0

    def test_both_periods(
        self,
        session,
        sample_noise_zone: NoiseZone,
        sample_noise_zone_night: NoiseZone,
    ) -> None:
        """Both Lden and Ln data present."""
        result = get_noise_stats_by_period(session)
        assert result["day"] is not None
        assert result["night"] is not None
        assert result["day"]["avg_db_high"] == 65.0
        assert result["night"]["avg_db_high"] == 55.0

    def test_district_filter(
        self,
        session,
        sample_noise_zone: NoiseZone,
        sample_noise_zone_night: NoiseZone,
    ) -> None:
        """Filtering by district returns matching zones."""
        result = get_noise_stats_by_period(session, district="Praha 4")
        assert result["day"] is not None
        assert result["night"] is not None

        # Non-existent district returns None for both
        result_empty = get_noise_stats_by_period(session, district="Praha 99")
        assert result_empty["day"] is None
        assert result_empty["night"] is None
