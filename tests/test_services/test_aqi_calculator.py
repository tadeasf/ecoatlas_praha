import pytest

from ecoatlas_praha.services.aqi_calculator import (
    calculate_iko,
    calculate_pollutant_index,
    get_iko_color,
    get_iko_label,
)


class TestCalculatePollutantIndex:
    """Tests for individual pollutant IKO band calculation."""

    @pytest.mark.parametrize(
        ("pollutant", "value", "expected_band"),
        [
            ("PM10", 10, 1),
            ("PM10", 20, 1),
            ("PM10", 21, 2),
            ("PM10", 40, 2),
            ("PM10", 70, 3),
            ("PM10", 90, 4),
            ("PM10", 180, 5),
            ("PM10", 181, 6),
            ("PM2.5", 5, 1),
            ("PM2.5", 10, 1),
            ("PM2.5", 25, 3),
            ("PM2.5", 76, 6),
            ("NO2", 0, 1),
            ("NO2", 50, 2),
            ("NO2", 200, 4),
            ("O3", 33, 1),
            ("O3", 65, 2),
            ("O3", 120, 3),
            ("SO2", 25, 1),
            ("SO2", 501, 6),
        ],
    )
    def test_known_values(self, pollutant: str, value: float, expected_band: int) -> None:
        assert calculate_pollutant_index(pollutant, value) == expected_band

    def test_zero_value(self) -> None:
        assert calculate_pollutant_index("PM10", 0) == 1

    def test_case_insensitive(self) -> None:
        assert calculate_pollutant_index("pm10", 50) == calculate_pollutant_index("PM10", 50)

    def test_unknown_pollutant_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown pollutant"):
            calculate_pollutant_index("CO2", 100)

    def test_negative_value_raises(self) -> None:
        with pytest.raises(ValueError, match="Negative"):
            calculate_pollutant_index("PM10", -1)


class TestCalculateIko:
    """Tests for overall IKO calculation."""

    def test_single_pollutant(self) -> None:
        result = calculate_iko({"PM10": 30})
        assert result.overall_index == 2
        assert result.dominant_pollutant == "PM10"

    def test_worst_wins(self) -> None:
        result = calculate_iko({"PM10": 10, "NO2": 300})
        assert result.overall_index == 5
        assert result.dominant_pollutant == "NO2"

    def test_all_pollutants(self) -> None:
        result = calculate_iko(
            {
                "PM10": 10,
                "PM2.5": 5,
                "NO2": 10,
                "O3": 20,
                "SO2": 10,
            }
        )
        assert result.overall_index == 1
        assert len(result.per_pollutant) == 5

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="No measurements"):
            calculate_iko({})

    def test_unrecognized_pollutants_ignored(self) -> None:
        with pytest.raises(ValueError, match="No recognized"):
            calculate_iko({"CO2": 400})

    def test_result_has_color(self) -> None:
        result = calculate_iko({"PM10": 100})
        assert result.color.startswith("#")

    def test_result_labels(self) -> None:
        result = calculate_iko({"PM10": 10})
        assert result.category_cz == "Velmi dobrá"
        assert result.category_en == "Very good"


class TestIkoLabelsAndColors:
    """Tests for label and color lookups."""

    @pytest.mark.parametrize("index", [1, 2, 3, 4, 5, 6])
    def test_valid_labels(self, index: int) -> None:
        cz, en = get_iko_label(index)
        assert isinstance(cz, str) and len(cz) > 0
        assert isinstance(en, str) and len(en) > 0

    @pytest.mark.parametrize("index", [1, 2, 3, 4, 5, 6])
    def test_valid_colors(self, index: int) -> None:
        color = get_iko_color(index)
        assert color.startswith("#")
        assert len(color) == 7

    def test_invalid_label_raises(self) -> None:
        with pytest.raises(ValueError):
            get_iko_label(0)

    def test_invalid_color_raises(self) -> None:
        with pytest.raises(ValueError):
            get_iko_color(7)
