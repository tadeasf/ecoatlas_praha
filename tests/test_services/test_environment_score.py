"""Tests for environment score calculation."""

from ecoatlas_praha.services.environment_score import (
    compute_district_score,
    compute_noise_sub_score,
)


class TestComputeDistrictScore:
    """Tests for composite environment scoring."""

    def test_air_only_returns_none(self) -> None:
        """Air without noise yields None (insufficient data)."""
        assert compute_district_score(air=1.0) is None

    def test_noise_only_returns_none(self) -> None:
        """Noise without air yields None (insufficient data)."""
        assert compute_district_score(noise=80.0) is None

    def test_no_data_returns_none(self) -> None:
        """No data at all yields None."""
        assert compute_district_score() is None

    def test_air_and_noise(self) -> None:
        """Both air and noise present yields a valid score."""
        score = compute_district_score(air=1.0, noise=80.0)
        assert score is not None
        assert 0 <= score <= 100

    def test_all_components(self) -> None:
        """All four components present yields a valid score."""
        score = compute_district_score(air=1.0, noise=80.0, water=90.0, temperature_deviation=2.0)
        assert score is not None
        assert 0 <= score <= 100

    def test_perfect_inputs(self) -> None:
        """Perfect air (IKO=1) and max noise sub-score (100) yields 100."""
        score = compute_district_score(air=1.0, noise=100.0)
        assert score == 100.0

    def test_worst_inputs(self) -> None:
        """Worst air (IKO=6) and zero noise sub-score yields 0."""
        score = compute_district_score(air=6.0, noise=0.0)
        assert score == 0.0


class TestComputeNoiseSubScore:
    """Tests for noise sub-score from day/night dB levels."""

    def test_day_only(self) -> None:
        """Day-only data returns a valid score."""
        score = compute_noise_sub_score(day_db=55.0)
        assert score is not None
        assert 0 <= score <= 100

    def test_night_only(self) -> None:
        """Night-only data returns a valid score."""
        score = compute_noise_sub_score(night_db=50.0)
        assert score is not None
        assert 0 <= score <= 100

    def test_both_returns_min(self) -> None:
        """When both present, returns the worse (minimum) score."""
        score = compute_noise_sub_score(day_db=50.0, night_db=60.0)
        assert score is not None
        # Night 60 dB on 35-70 range = (70-60)/35*100 ≈ 28.6
        # Day 50 dB on 40-80 range = (80-50)/40*100 = 75.0
        # Min should be the night score
        assert score < 50

    def test_none_returns_none(self) -> None:
        """No data at all returns None."""
        assert compute_noise_sub_score() is None

    def test_night_worse_dominates(self) -> None:
        """Night noise penalty dominates due to harsher scale."""
        day_score = compute_noise_sub_score(day_db=55.0)
        night_score = compute_noise_sub_score(night_db=55.0)
        assert day_score is not None
        assert night_score is not None
        # Same dB, but night scale is harsher (35-70 vs 40-80)
        assert night_score < day_score
