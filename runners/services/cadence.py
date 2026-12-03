from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from music.choices import SyncRatio
from music.services.tempo import get_tempo_targets


INCHES_PER_MILE = Decimal("63360")
SECONDS_PER_MINUTE = Decimal("60")
LEG_LENGTH_TO_STEP_RATIO = Decimal("0.43")

# Empirical stride length data by pace and height
# Data from running biomechanics studies across different paces and heights
# Paces: 600s/mi (10:00), 540s/mi (9:00), 480s/mi (8:00), 420s/mi (7:00)
# Heights in inches: 64" (5'4"), 67" (5'7"), 70" (5'10"), 73" (6'1")
# Stride values in inches (full gait cycle, both feet)
STRIDE_LENGTH_BY_PACE_AND_HEIGHT = {
    600: {64: Decimal("74.4"), 67: Decimal("74.4"), 70: Decimal("75.6"), 73: Decimal("76.8")},    # 10:00/mi (~168 SPM)
    540: {64: Decimal("80.4"), 67: Decimal("81.6"), 70: Decimal("81.6"), 73: Decimal("82.8")},   # 9:00/mi (~172 SPM)
    480: {64: Decimal("87.6"), 67: Decimal("88.8"), 70: Decimal("90.0"), 73: Decimal("91.2")},   # 8:00/mi (~176 SPM)
    420: {64: Decimal("97.2"), 67: Decimal("98.4"), 70: Decimal("99.6"), 73: Decimal("100.8")},  # 7:00/mi (~182 SPM)
}


@dataclass(frozen=True)
class CadenceResult:
    target_pace_seconds: int
    cadence_spm: Decimal
    step_length_inches: Decimal
    source: str


def calculate_cadence(
    pace_seconds: int,
    step_length_inches: Decimal,
) -> Decimal:
    """
    Calculate running cadence (steps per minute).

    pace_seconds:
        Running pace in seconds per mile.

    step_length_inches:
        Distance covered per individual step.
    """

    if pace_seconds <= 0:
        raise ValueError("Pace must be greater than zero.")

    if step_length_inches <= 0:
        raise ValueError("Step length must be greater than zero.")

    distance_per_minute = (
        INCHES_PER_MILE
        * SECONDS_PER_MINUTE
        / Decimal(pace_seconds)
    )

    cadence = distance_per_minute / step_length_inches

    return cadence.quantize(
        Decimal("0.1"),
        rounding=ROUND_HALF_UP,
    )


def derive_step_length(
    observed_pace_seconds: int,
    measured_cadence_spm: Decimal,
) -> Decimal:
    """
    Derive effective step length from an observed
    running pace and measured cadence.
    """

    if observed_pace_seconds <= 0:
        raise ValueError("Pace must be greater than zero.")

    if measured_cadence_spm <= 0:
        raise ValueError("Cadence must be greater than zero.")

    distance_per_minute = (
        INCHES_PER_MILE
        * SECONDS_PER_MINUTE
        / Decimal(observed_pace_seconds)
    )

    return (
        distance_per_minute / measured_cadence_spm
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
def estimate_stride_from_pace_and_height(
    pace_seconds_per_mile: Decimal,
    height_inches: Decimal,
) -> Decimal:
    """
    Estimate running stride length based on pace and height using empirical data.

    Stride varies significantly by pace - faster paces use longer strides,
    slower paces use shorter strides. This function interpolates from the
    empirical stride table across both height and pace dimensions.

    Args:
        pace_seconds_per_mile: Running pace in seconds per mile
        height_inches: Runner's height in inches

    Returns:
        Estimated stride length in inches (full gait cycle, both feet)
    """

    if pace_seconds_per_mile <= 0:
        raise ValueError("Pace must be greater than zero.")
    if height_inches <= 0:
        raise ValueError("Height must be greater than zero.")

    # Get pace range from table
    paces = sorted(STRIDE_LENGTH_BY_PACE_AND_HEIGHT.keys())

    # Clamp or interpolate pace
    if pace_seconds_per_mile >= paces[-1]:
        pace_key = paces[-1]  # Slowest pace
    elif pace_seconds_per_mile <= paces[0]:
        pace_key = paces[0]  # Fastest pace
    else:
        # Find surrounding paces for interpolation
        p1 = None
        p2 = None
        for p in paces:
            if p <= pace_seconds_per_mile:
                p1 = p
            if p > pace_seconds_per_mile and p2 is None:
                p2 = p
                break

        if p1 is None or p2 is None:
            pace_key = paces[0]
        else:
            # Interpolate between two pace points
            heights_p1 = sorted(STRIDE_LENGTH_BY_PACE_AND_HEIGHT[p1].keys())
            heights_p2 = sorted(STRIDE_LENGTH_BY_PACE_AND_HEIGHT[p2].keys())

            # Interpolate stride for each pace
            h_int = int(height_inches)

            stride_p1 = _interpolate_stride_for_pace(STRIDE_LENGTH_BY_PACE_AND_HEIGHT[p1], h_int)
            stride_p2 = _interpolate_stride_for_pace(STRIDE_LENGTH_BY_PACE_AND_HEIGHT[p2], h_int)

            # Interpolate between paces
            pace_fraction = (pace_seconds_per_mile - Decimal(p1)) / Decimal(p2 - p1)
            stride = stride_p1 + (stride_p2 - stride_p1) * pace_fraction

            return stride.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    # Use single pace point, interpolate height
    return _interpolate_stride_for_pace(STRIDE_LENGTH_BY_PACE_AND_HEIGHT[pace_key], int(height_inches))


def _interpolate_stride_for_pace(
    height_stride_dict: dict,
    height_inches: int,
) -> Decimal:
    """
    Interpolate stride for a specific pace across different heights.

    Args:
        height_stride_dict: Dict mapping height (inches) to stride (inches)
        height_inches: Target height in inches

    Returns:
        Interpolated stride length
    """

    heights = sorted(height_stride_dict.keys())

    # Exact match
    if height_inches in height_stride_dict:
        return height_stride_dict[height_inches]

    # Out of range
    if height_inches < heights[0]:
        return height_stride_dict[heights[0]]
    if height_inches > heights[-1]:
        return height_stride_dict[heights[-1]]

    # Interpolate between surrounding heights
    h1 = None
    h2 = None
    for h in heights:
        if h < height_inches:
            h1 = h
        elif h > height_inches and h2 is None:
            h2 = h
            break

    if h1 is None or h2 is None:
        return height_stride_dict[heights[0]]

    stride1 = height_stride_dict[h1]
    stride2 = height_stride_dict[h2]

    fraction = Decimal(height_inches - h1) / Decimal(h2 - h1)
    return stride1 + (stride2 - stride1) * fraction





def estimate_step_length_from_leg_length(
    leg_length_inches: Decimal,
) -> Decimal:
    """
    Estimate step length from leg length using
    biomechanical ratio (~0.43 of leg length).

    This is a fallback estimate; height-based estimation or
    measured values are more accurate.
    """

    if leg_length_inches <= 0:
        raise ValueError("Leg length must be greater than zero.")

    estimated_step_length = (
        leg_length_inches * LEG_LENGTH_TO_STEP_RATIO
    )

    return estimated_step_length.quantize(
        Decimal("0.1"),
        rounding=ROUND_HALF_UP,
    )


def calculate_target_cadence(
    target_pace_seconds: int,
    step_length_inches: Decimal,
    source: str = "calibrated",
) -> CadenceResult:

    cadence = calculate_cadence(
        pace_seconds=target_pace_seconds,
        step_length_inches=step_length_inches,
    )

    return CadenceResult(
        target_pace_seconds=target_pace_seconds,
        cadence_spm=cadence,
        step_length_inches=step_length_inches,
        source=source,
    )


def resolve_runner_cadence(
    target_pace_seconds: int,
    measured_cadence_spm: Optional[Decimal] = None,
    measured_step_length_inches: Optional[Decimal] = None,
    height_inches: Optional[Decimal] = None,
    leg_length_inches: Optional[Decimal] = None,
) -> CadenceResult:
    """
    Resolve a runner's target cadence using priority chain:

    1. If measured stride length provided, calculate cadence from it.
    2. Else if height provided, estimate stride from empirical data, then calculate.
    3. Else if leg length provided, estimate step length, then calculate.
    4. Else raise error (insufficient data).

    Note: Cadence is pace-dependent, so measured values must include the pace
    at which they were recorded. If a measured stride length is provided but
    the target pace differs, we use the measured stride with the target pace
    (which assumes stride length is relatively constant across moderate paces).

    Returns CadenceResult with source indicating which path was taken.

    Note: target_pace_seconds is in seconds/km and must be converted to
    seconds/mile for the calculate_cadence function.
    """

    if target_pace_seconds <= 0:
        raise ValueError("Target pace must be greater than zero.")

    # Convert pace from seconds/km to seconds/mile
    # 1 mile = 1.60934 km
    KM_PER_MILE = Decimal("1.60934")
    pace_seconds_per_mile = Decimal(target_pace_seconds) * KM_PER_MILE

    # Priority 1: Use measured stride length if available
    if measured_step_length_inches is not None:
        if measured_step_length_inches <= 0:
            raise ValueError("Step length must be greater than zero.")

        cadence = calculate_cadence(
            int(pace_seconds_per_mile),
            measured_step_length_inches,
        )

        return CadenceResult(
            target_pace_seconds=target_pace_seconds,
            cadence_spm=cadence,
            step_length_inches=measured_step_length_inches,
            source="measured_step_length",
        )

    # Priority 2: Estimate from height using pace-dependent stride table
    if height_inches is not None:
        if height_inches <= 0:
            raise ValueError("Height must be greater than zero.")

        estimated_stride = estimate_stride_from_pace_and_height(pace_seconds_per_mile, height_inches)
        # Convert stride (full gait cycle) to step (single foot)
        estimated_step_length = estimated_stride / Decimal("2")

        cadence = calculate_cadence(
            int(pace_seconds_per_mile),
            estimated_step_length,
        )

        return CadenceResult(
            target_pace_seconds=target_pace_seconds,
            cadence_spm=cadence,
            step_length_inches=estimated_step_length,
            source="estimated_from_pace_and_height",
        )

    # Priority 3: Estimate from leg length
    if leg_length_inches is not None:
        if leg_length_inches <= 0:
            raise ValueError("Leg length must be greater than zero.")

        estimated_step_length = estimate_step_length_from_leg_length(
            leg_length_inches
        )

        cadence = calculate_cadence(
            int(pace_seconds_per_mile),
            estimated_step_length,
        )

        return CadenceResult(
            target_pace_seconds=target_pace_seconds,
            cadence_spm=cadence,
            step_length_inches=estimated_step_length,
            source="estimated_from_leg_length",
        )

    raise ValueError(
        "Insufficient data to calculate cadence. "
        "Provide measured_step_length_inches, height_inches, or leg_length_inches."
    )


@dataclass(frozen=True)
class CadenceToTempoResult:
    cadence_spm: Decimal
    tempo_targets: dict[SyncRatio, Decimal]


def get_tempo_targets_for_cadence(
    cadence_spm: Decimal,
) -> CadenceToTempoResult:
    """
    Given a running cadence, generate all available
    musical tempo targets using different synchronization ratios.

    Returns a result containing the cadence and a dict mapping
    each SyncRatio to its corresponding target BPM.
    """

    if cadence_spm <= 0:
        raise ValueError("Cadence must be greater than zero.")

    targets = get_tempo_targets(cadence_spm)

    return CadenceToTempoResult(
        cadence_spm=cadence_spm,
        tempo_targets=targets,
    )
