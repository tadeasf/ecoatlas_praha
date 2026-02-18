"""Tests for environment score calculation."""

from ecoatlas_praha.services.environment_score import compute_district_score


class TestComputeDistrictScore:
    """Tests for composite environment scoring."""

    def test_all_components(self) -> None:
        score = compute_district_score(air=1.0, noise=40.0, water=80.0)
        assert 0 <= score <= 100

    def test_perfect_air(self) -> None:
        score = compute_district_score(air=1.0)
        assert score == 100.0

    def test_worst_air(self) -> None:
        score = compute_district_score(air=6.0)
        assert score == 0.0

    def test_moderate_air(self) -> None:
        score = compute_district_score(air=3.5)
        assert 40 < score < 60

    def test_no_data(self) -> None:
        score = compute_district_score()
        assert score == 0.0

    def test_noise_only(self) -> None:
        score = compute_district_score(noise=50.0)
        assert 50 < score < 70

    def test_water_only(self) -> None:
        score = compute_district_score(water=90.0)
        assert score == 90.0
