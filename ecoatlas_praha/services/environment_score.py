"""Composite environment score for Prague districts.

Weighted combination of air quality, noise, water quality, and temperature
metrics, normalized to a 0-100 scale (100 = best).
"""

WEIGHT_AIR = 0.40
WEIGHT_NOISE = 0.25
WEIGHT_WATER = 0.15
WEIGHT_TEMPERATURE = 0.20


def _normalize_air_score(avg_iko: float) -> float:
    """Convert average IKO (1-6) to 0-100 score (higher is better).

    Args:
        avg_iko: Average IKO index value (1.0-6.0).

    Returns:
        Normalized score 0-100.
    """
    return max(0.0, min(100.0, (6.0 - avg_iko) / 5.0 * 100.0))


def _normalize_noise_score(avg_db: float) -> float:
    """Convert average noise level (dB) to 0-100 score.

    Assumes a range of 30-80 dB for normalization.

    Args:
        avg_db: Average noise level in dB.

    Returns:
        Normalized score 0-100.
    """
    return max(0.0, min(100.0, (80.0 - avg_db) / 50.0 * 100.0))


def _normalize_water_score(quality_index: float) -> float:
    """Convert water quality index to 0-100 score.

    Input is already assumed to be on a 0-100 scale.

    Args:
        quality_index: Water quality index 0-100.

    Returns:
        Normalized score 0-100.
    """
    return max(0.0, min(100.0, quality_index))


def _normalize_temperature_score(deviation: float) -> float:
    """Convert temperature deviation from ideal to 0-100 score.

    A deviation of 0 gives 100 (perfect). Deviations up to ±15°C
    linearly reduce the score to 0.

    Args:
        deviation: Temperature deviation from ideal midpoint (°C).

    Returns:
        Normalized score 0-100.
    """
    return max(0.0, min(100.0, (15.0 - abs(deviation)) / 15.0 * 100.0))


def compute_district_score(
    air: float | None = None,
    noise: float | None = None,
    water: float | None = None,
    temperature_deviation: float | None = None,
) -> float:
    """Compute weighted composite environment score for a district.

    Args:
        air: Average IKO index (1-6). None if no data.
        noise: Average noise in dB. None if no data.
        water: Water quality index (0-100). None if no data.
        temperature_deviation: Temperature deviation from ideal (°C). None if no data.

    Returns:
        Composite score 0-100. Only components with data are included.
    """
    components: list[tuple[float, float]] = []

    if air is not None:
        components.append((WEIGHT_AIR, _normalize_air_score(air)))
    if noise is not None:
        components.append((WEIGHT_NOISE, _normalize_noise_score(noise)))
    if water is not None:
        components.append((WEIGHT_WATER, _normalize_water_score(water)))
    if temperature_deviation is not None:
        components.append((WEIGHT_TEMPERATURE, _normalize_temperature_score(temperature_deviation)))

    if not components:
        return 0.0

    total_weight = sum(w for w, _ in components)
    weighted_sum = sum(w * s for w, s in components)
    return round(weighted_sum / total_weight, 1)
