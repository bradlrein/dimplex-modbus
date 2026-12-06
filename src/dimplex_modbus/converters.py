
def decode_energy(low: int, mid: int, high: int) -> int:
    """Combine three Dimplex energy registers."""

    return high * 100_000_000 + mid * 10_000 + low


def decode_firmware(version: int, number: int, index: int) -> str:
    """Convert firmware registers to a version string."""

    if not 1 <= version <= 26:
        return f"Unknown ({version}, {number}, {index})"

    letter = chr(64 + version)

    return f"{letter}{number}.{index}"

def decode_parallel_shift(raw: int) -> int:
    """Decode Dimplex heating curve offset."""

    if not 0 <= raw <= 38:
        raise ValueError(f"Invalid shift value: {raw}")

    return raw - 19


def encode_parallel_shift(shift: int) -> int:
    """Encode Dimplex heating curve offset."""

    if not -19 <= shift <= 19:
        raise ValueError(f"Invalid shift: {shift}")

    return shift + 19



def decode_optional_parallel_shift(raw: int | None) -> int | None:
    """Return no value for an unset or invalid offset register."""
    if type(raw) is not int or not 0 <= raw <= 38:
        return None
    return decode_parallel_shift(raw)


def hot_water_bounds(minimum: int | None, maximum: int | None) -> tuple[int, int] | None:
    """Return a safe writable interval, or None for invalid device limits."""
    if type(minimum) is not int or type(maximum) is not int:
        return None
    maximum = min(maximum, 85)
    if not 0 <= minimum < maximum:
        return None
    return minimum, maximum
