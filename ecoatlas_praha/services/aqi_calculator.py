"""Czech Air Quality Index (IKO — Index kvality ovzdusi) calculator.

IKO uses 6 bands (1=very good, 6=very poor). The overall index is the worst
(highest) band across all measured pollutants.

Breakpoint tables sourced from CHMU methodology.
"""

from dataclasses import dataclass

# Breakpoints: list of (upper_bound, iko_band) tuples.
# Values are in ug/m3. For each pollutant, the first matching band is returned.
# fmt: off
IKO_BREAKPOINTS: dict[str, list[tuple[float, int]]] = {
    "PM10":  [(20, 1), (40, 2), (70, 3), (90, 4), (180, 5), (float("inf"), 6)],
    "PM2.5": [(10, 1), (20, 2), (25, 3), (50, 4), (75, 5),  (float("inf"), 6)],
    "NO2":   [(25, 1), (50, 2), (100, 3), (200, 4), (400, 5), (float("inf"), 6)],
    "O3":    [(33, 1), (65, 2), (120, 3), (180, 4), (240, 5), (float("inf"), 6)],
    "SO2":   [(25, 1), (50, 2), (120, 3), (350, 4), (500, 5), (float("inf"), 6)],
}
# fmt: on

IKO_LABELS: dict[int, tuple[str, str]] = {
    1: ("Velmi dobrá", "Very good"),
    2: ("Dobrá", "Good"),
    3: ("Uspokojivá", "Satisfactory"),
    4: ("Vyhovující", "Acceptable"),
    5: ("Špatná", "Poor"),
    6: ("Velmi špatná", "Very poor"),
}

IKO_COLORS: dict[int, str] = {
    1: "#379711",
    2: "#60c606",
    3: "#f9e814",
    4: "#f27e0f",
    5: "#e8351e",
    6: "#8b1414",
}


@dataclass
class IkoResult:
    """Result of IKO computation for a station."""

    overall_index: int
    category_cz: str
    category_en: str
    dominant_pollutant: str
    per_pollutant: dict[str, int]
    color: str


def calculate_pollutant_index(pollutant: str, value: float) -> int:
    """Return IKO band (1-6) for a single pollutant value.

    Args:
        pollutant: Pollutant code (PM10, PM2.5, NO2, O3, SO2).
        value: Concentration in ug/m3.

    Returns:
        IKO band integer 1-6.

    Raises:
        ValueError: If pollutant is unknown or value is negative.
    """
    if value < 0:
        raise ValueError(f"Negative concentration: {value}")

    breakpoints = IKO_BREAKPOINTS.get(pollutant.upper())
    if breakpoints is None:
        raise ValueError(f"Unknown pollutant: {pollutant}")

    for upper_bound, band in breakpoints:
        if value <= upper_bound:
            return band

    return 6  # unreachable due to inf, but satisfies type checker


def calculate_iko(measurements: dict[str, float]) -> IkoResult:
    """Compute overall IKO from a dict of pollutant -> concentration.

    The overall index is the worst (highest) individual band.

    Args:
        measurements: Mapping of pollutant codes to ug/m3 values.

    Returns:
        IkoResult with overall and per-pollutant indices.

    Raises:
        ValueError: If measurements dict is empty.
    """
    if not measurements:
        raise ValueError("No measurements provided")

    per_pollutant: dict[str, int] = {}
    for pollutant, value in measurements.items():
        key = pollutant.upper()
        if key in IKO_BREAKPOINTS:
            per_pollutant[key] = calculate_pollutant_index(key, value)

    if not per_pollutant:
        raise ValueError("No recognized pollutants in measurements")

    dominant = max(per_pollutant, key=per_pollutant.get)  # type: ignore[arg-type]
    overall = per_pollutant[dominant]
    cz, en = get_iko_label(overall)

    return IkoResult(
        overall_index=overall,
        category_cz=cz,
        category_en=en,
        dominant_pollutant=dominant,
        per_pollutant=per_pollutant,
        color=get_iko_color(overall),
    )


def get_iko_label(index: int) -> tuple[str, str]:
    """Return (Czech, English) label for an IKO band.

    Args:
        index: IKO band 1-6.

    Returns:
        Tuple of (Czech label, English label).
    """
    match index:
        case 1:
            return IKO_LABELS[1]
        case 2:
            return IKO_LABELS[2]
        case 3:
            return IKO_LABELS[3]
        case 4:
            return IKO_LABELS[4]
        case 5:
            return IKO_LABELS[5]
        case 6:
            return IKO_LABELS[6]
        case _:
            raise ValueError(f"Invalid IKO index: {index}")


def get_iko_color(index: int) -> str:
    """Return hex color string for an IKO band.

    Args:
        index: IKO band 1-6.

    Returns:
        Hex color string.
    """
    match index:
        case 1:
            return IKO_COLORS[1]
        case 2:
            return IKO_COLORS[2]
        case 3:
            return IKO_COLORS[3]
        case 4:
            return IKO_COLORS[4]
        case 5:
            return IKO_COLORS[5]
        case 6:
            return IKO_COLORS[6]
        case _:
            raise ValueError(f"Invalid IKO index: {index}")
