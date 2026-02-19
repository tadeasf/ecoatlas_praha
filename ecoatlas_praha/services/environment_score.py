"""Composite environment score for Prague districts.

Weighted combination of air quality, noise, water quality, and temperature
metrics, normalized to a 0-100 scale (100 = best).

Score returns None when air OR noise data is missing — both are required
for a valid composite score.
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


def _normalize_noise_score_day(avg_db_lden: float) -> float:
    """Convert day-evening-night (Lden) noise level to 0-100 score.

    Range: 40-80 dB maps to 100-0 (quieter is better).

    Args:
        avg_db_lden: Average Lden noise level in dB.

    Returns:
        Normalized score 0-100.
    """
    return max(0.0, min(100.0, (80.0 - avg_db_lden) / 40.0 * 100.0))


def _normalize_noise_score_night(avg_db_ln: float) -> float:
    """Convert night (Ln) noise level to 0-100 score.

    Harsher range: 35-70 dB maps to 100-0 because night noise has
    severe health impact (WHO recommends Ln < 45 dB).

    Args:
        avg_db_ln: Average Ln noise level in dB.

    Returns:
        Normalized score 0-100.
    """
    return max(0.0, min(100.0, (70.0 - avg_db_ln) / 35.0 * 100.0))


def compute_noise_sub_score(
    day_db: float | None = None,
    night_db: float | None = None,
) -> float | None:
    """Compute noise sub-score from day/night dB levels.

    Uses the minimum (worst) of day and night scores so that severe
    night noise dominates the result.

    Args:
        day_db: Average Lden dB. None if no data.
        night_db: Average Ln dB. None if no data.

    Returns:
        Noise sub-score 0-100, or None if both inputs are None.
    """
    scores: list[float] = []
    if day_db is not None:
        scores.append(_normalize_noise_score_day(day_db))
    if night_db is not None:
        scores.append(_normalize_noise_score_night(night_db))

    if not scores:
        return None
    return round(min(scores), 1)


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
) -> float | None:
    """Compute weighted composite environment score for a district.

    Both air and noise are required for a valid score. If either is
    missing, returns None to signal insufficient data rather than a
    misleading number.

    Args:
        air: Average IKO index (1-6). None if no data.
        noise: Pre-normalized noise sub-score (0-100). None if no data.
        water: Water quality index (0-100). None if no data.
        temperature_deviation: Temperature deviation from ideal (°C). None if no data.

    Returns:
        Composite score 0-100, or None when air or noise is missing.
    """
    if air is None or noise is None:
        return None

    components: list[tuple[float, float]] = [
        (WEIGHT_AIR, _normalize_air_score(air)),
        (WEIGHT_NOISE, noise),
    ]

    if water is not None:
        components.append((WEIGHT_WATER, _normalize_water_score(water)))
    if temperature_deviation is not None:
        components.append((WEIGHT_TEMPERATURE, _normalize_temperature_score(temperature_deviation)))

    total_weight = sum(w for w, _ in components)
    weighted_sum = sum(w * s for w, s in components)
    return round(weighted_sum / total_weight, 1)
