"""AviationE6BKit - a zero-dependency E6B flight-computer calculator.

Educational use only. This module is NOT certified for flight planning
or navigation; always verify against official sources and your aircraft
manual before flying.

All directions are in degrees (0-360, clockwise from north), speeds in
knots, distances in nautical miles and altitudes in feet unless a
function name says otherwise. Wind direction is the direction the wind
blows FROM, as in METARs.
"""

import argparse
import math
import sys

__version__ = "0.1.0"
__all__ = [
    "normalize_heading",
    "wind_correction",
    "heading_to_track",
    "wind_components",
    "pressure_altitude",
    "pressure_altitude_hpa",
    "isa_temperature_c",
    "density_altitude",
    "density_ratio",
    "true_airspeed",
    "tas_rule_of_thumb",
    "mach_number",
    "time_enroute_hours",
    "distance_nm",
    "ground_speed_kt",
    "fuel_required",
    "fuel_burn_rate",
    "endurance_hours",
    "range_nm",
    "format_duration",
    "top_of_descent_distance_nm",
    "standard_rate_bank_angle",
    "convert",
    "main",
]

STANDARD_PRESSURE_INHG = 29.92
STANDARD_PRESSURE_HPA = 1013.25


def _check_non_negative(name, value):
    if value < 0:
        raise ValueError(f"{name} must be non-negative, got {value}")


def _check_positive(name, value):
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")


def normalize_heading(degrees):
    """Normalize any direction to the range [0, 360)."""
    return float(degrees) % 360.0


def wind_correction(course_deg, tas_kt, wind_dir_deg, wind_speed_kt):
    """Solve the wind triangle for a desired true course.

    Returns a dict with ``heading_deg`` (true heading to steer),
    ``wind_correction_angle_deg`` (signed; positive means steer right
    of course) and ``ground_speed_kt``.

    Raises ValueError if the crosswind exceeds the true airspeed, so
    the course cannot be held.
    """
    _check_positive("tas_kt", tas_kt)
    _check_non_negative("wind_speed_kt", wind_speed_kt)
    course = normalize_heading(course_deg)
    wind_dir = normalize_heading(wind_dir_deg)
    rel = math.radians(wind_dir - course)
    ratio = wind_speed_kt / tas_kt * math.sin(rel)
    if abs(ratio) > 1.0:
        raise ValueError("crosswind component exceeds true airspeed; "
                         "course cannot be held")
    wca = math.degrees(math.asin(ratio))
    ground_speed = tas_kt * math.cos(math.radians(wca)) \
        - wind_speed_kt * math.cos(rel)
    if ground_speed <= 0:
        raise ValueError("headwind exceeds true airspeed; "
                         "no forward ground speed")
    return {
        "course_deg": course,
        "heading_deg": normalize_heading(course + wca),
        "wind_correction_angle_deg": wca,
        "ground_speed_kt": ground_speed,
    }


def heading_to_track(heading_deg, tas_kt, wind_dir_deg, wind_speed_kt):
    """Given a flown heading, compute the resulting track and ground speed.

    Inverse of :func:`wind_correction`. Returns a dict with
    ``track_deg``, ``ground_speed_kt`` and ``drift_angle_deg``
    (track minus heading, signed to [-180, 180)).
    """
    _check_positive("tas_kt", tas_kt)
    _check_non_negative("wind_speed_kt", wind_speed_kt)
    heading = normalize_heading(heading_deg)
    wind_dir = normalize_heading(wind_dir_deg)
    # Bearing components: east = sin, north = cos. Wind blows FROM
    # wind_dir, so its vector points toward wind_dir + 180.
    east = tas_kt * math.sin(math.radians(heading)) \
        - wind_speed_kt * math.sin(math.radians(wind_dir))
    north = tas_kt * math.cos(math.radians(heading)) \
        - wind_speed_kt * math.cos(math.radians(wind_dir))
    ground_speed = math.hypot(east, north)
    if ground_speed == 0:
        raise ValueError("aircraft is stationary over the ground")
    track = normalize_heading(math.degrees(math.atan2(east, north)))
    drift = (track - heading + 180.0) % 360.0 - 180.0
    return {
        "heading_deg": heading,
        "track_deg": track,
        "ground_speed_kt": ground_speed,
        "drift_angle_deg": drift,
    }


def wind_components(runway_heading_deg, wind_dir_deg, wind_speed_kt):
    """Headwind / crosswind components for a runway (or course).

    Returns a dict with ``headwind_kt`` (negative means tailwind) and
    ``crosswind_kt`` (positive means wind from the right).
    """
    _check_non_negative("wind_speed_kt", wind_speed_kt)
    rel = math.radians(normalize_heading(wind_dir_deg)
                       - normalize_heading(runway_heading_deg))
    return {
        "headwind_kt": wind_speed_kt * math.cos(rel),
        "crosswind_kt": wind_speed_kt * math.sin(rel),
    }


def pressure_altitude(field_elevation_ft, altimeter_inhg):
    """Pressure altitude from field elevation and altimeter setting (inHg).

    Uses the standard approximation of 1000 ft per inch of mercury.
    """
    _check_positive("altimeter_inhg", altimeter_inhg)
    return field_elevation_ft + (STANDARD_PRESSURE_INHG - altimeter_inhg) * 1000.0


def pressure_altitude_hpa(field_elevation_ft, qnh_hpa):
    """Pressure altitude from field elevation and QNH in hectopascals.

    Uses the approximation of 27 ft per hectopascal near sea level.
    """
    _check_positive("qnh_hpa", qnh_hpa)
    return field_elevation_ft + (STANDARD_PRESSURE_HPA - qnh_hpa) * 27.0


def isa_temperature_c(pressure_altitude_ft):
    """ISA standard temperature (deg C) at a pressure altitude."""
    return 15.0 - 1.98 * pressure_altitude_ft / 1000.0


def density_altitude(pressure_altitude_ft, oat_c):
    """Density altitude (ft) via the 120 ft per degree C rule."""
    return pressure_altitude_ft + 120.0 * (oat_c - isa_temperature_c(pressure_altitude_ft))


def density_ratio(pressure_altitude_ft, oat_c):
    """Air density relative to sea-level ISA (sigma), troposphere model."""
    height_m = pressure_altitude_ft * 0.3048
    if height_m > 11000:
        raise ValueError("density model is only valid up to 11000 m")
    pressure_ratio = (1.0 - 2.25577e-5 * height_m) ** 5.25588
    temperature_ratio = (oat_c + 273.15) / 288.15
    return pressure_ratio / temperature_ratio


def true_airspeed(cas_kt, pressure_altitude_ft, oat_c):
    """Estimate true airspeed from calibrated airspeed and density.

    TAS = CAS / sqrt(sigma). Compressibility and instrument error are
    ignored, so this is an estimate for study purposes.
    """
    _check_non_negative("cas_kt", cas_kt)
    return cas_kt / math.sqrt(density_ratio(pressure_altitude_ft, oat_c))


def tas_rule_of_thumb(cas_kt, altitude_ft):
    """Rule-of-thumb TAS: add about 2% per 1000 ft of altitude."""
    _check_non_negative("cas_kt", cas_kt)
    return cas_kt * (1.0 + 0.02 * altitude_ft / 1000.0)


def mach_number(tas_kt, oat_c):
    """Mach number from true airspeed and outside air temperature."""
    _check_non_negative("tas_kt", tas_kt)
    speed_of_sound_kt = 38.967 * math.sqrt(oat_c + 273.15)
    return tas_kt / speed_of_sound_kt


def time_enroute_hours(distance, ground_speed):
    """Time enroute in hours for a distance (nm) at a ground speed (kt)."""
    _check_non_negative("distance", distance)
    _check_positive("ground_speed", ground_speed)
    return distance / ground_speed


def distance_nm(ground_speed_kt_value, hours):
    """Distance covered (nm) at a ground speed (kt) for a time (hours)."""
    _check_non_negative("ground_speed_kt", ground_speed_kt_value)
    _check_non_negative("hours", hours)
    return ground_speed_kt_value * hours


def ground_speed_kt(distance, hours):
    """Ground speed (kt) needed to cover a distance (nm) in hours."""
    _check_non_negative("distance", distance)
    _check_positive("hours", hours)
    return distance / hours


def fuel_required(hours, burn_per_hour, reserve_hours=0.0):
    """Fuel needed for a flight plus an optional time reserve.

    Units follow the burn rate (e.g. gallons per hour gives gallons).
    """
    _check_non_negative("hours", hours)
    _check_non_negative("burn_per_hour", burn_per_hour)
    _check_non_negative("reserve_hours", reserve_hours)
    return (hours + reserve_hours) * burn_per_hour


def fuel_burn_rate(fuel_used, hours):
    """Average fuel burn per hour."""
    _check_non_negative("fuel_used", fuel_used)
    _check_positive("hours", hours)
    return fuel_used / hours


def endurance_hours(fuel_available, burn_per_hour, reserve_hours=0.0):
    """Usable endurance in hours after keeping a time reserve aside."""
    _check_non_negative("fuel_available", fuel_available)
    _check_positive("burn_per_hour", burn_per_hour)
    _check_non_negative("reserve_hours", reserve_hours)
    usable = fuel_available / burn_per_hour - reserve_hours
    if usable < 0:
        raise ValueError("fuel does not cover the reserve")
    return usable


def range_nm(ground_speed, fuel_available, burn_per_hour, reserve_hours=0.0):
    """Still-air-style range (nm) at a ground speed with a reserve."""
    _check_non_negative("ground_speed", ground_speed)
    return ground_speed * endurance_hours(fuel_available, burn_per_hour,
                                          reserve_hours)


def format_duration(hours):
    """Format a duration in hours as ``H:MM`` (rounded to minutes)."""
    _check_non_negative("hours", hours)
    total_minutes = int(round(hours * 60))
    return f"{total_minutes // 60}:{total_minutes % 60:02d}"


def top_of_descent_distance_nm(altitude_to_lose_ft, descent_rate_fpm,
                               ground_speed):
    """Distance (nm) before destination to start a descent."""
    _check_non_negative("altitude_to_lose_ft", altitude_to_lose_ft)
    _check_positive("descent_rate_fpm", descent_rate_fpm)
    _check_non_negative("ground_speed", ground_speed)
    minutes = altitude_to_lose_ft / descent_rate_fpm
    return ground_speed * minutes / 60.0


def standard_rate_bank_angle(tas_kt, turn_rate_deg_per_sec=3.0):
    """Bank angle (deg) for a coordinated turn at the given rate."""
    _check_positive("tas_kt", tas_kt)
    _check_positive("turn_rate_deg_per_sec", turn_rate_deg_per_sec)
    speed_ms = tas_kt * 0.514444
    omega = math.radians(turn_rate_deg_per_sec)
    return math.degrees(math.atan(speed_ms * omega / 9.80665))


# Unit conversion tables: factors to the category base unit.
_UNIT_FACTORS = {
    # speed, base knot
    "kt": ("speed", 1.0),
    "mph": ("speed", 0.868976),
    "kmh": ("speed", 0.539957),
    "ms": ("speed", 1.943844),
    # distance, base nautical mile
    "nm": ("distance", 1.0),
    "km": ("distance", 0.539957),
    "mi": ("distance", 0.868976),
    "m": ("distance", 0.000539957),
    # altitude / length, base foot
    "ft": ("length", 1.0),
    "in": ("length", 1.0 / 12.0),
    # volume, base US gallon
    "gal": ("volume", 1.0),
    "l": ("volume", 0.264172),
    # mass, base pound
    "lb": ("mass", 1.0),
    "kg": ("mass", 2.204623),
    # pressure, base inch of mercury
    "inhg": ("pressure", 1.0),
    "hpa": ("pressure", 0.02953),
}

# Metres are also a length; handle the ft<->m pair specially because
# "m" above is registered under distance (nm based).
_LENGTH_METRES_PER_FOOT = 0.3048


def convert(value, from_unit, to_unit):
    """Convert between aviation units of the same category.

    Supported: kt/mph/kmh/ms, nm/km/mi/m, ft/m/in, gal/l, lb/kg,
    inhg/hpa, and temperature c/f.
    """
    src = from_unit.strip().lower()
    dst = to_unit.strip().lower()
    if src in ("c", "f") or dst in ("c", "f"):
        if src == "c" and dst == "f":
            return value * 9.0 / 5.0 + 32.0
        if src == "f" and dst == "c":
            return (value - 32.0) * 5.0 / 9.0
        if src == dst:
            return float(value)
        raise ValueError(f"cannot convert {from_unit} to {to_unit}")
    if {src, dst} == {"ft", "m"}:
        if src == "ft":
            return value * _LENGTH_METRES_PER_FOOT
        return value / _LENGTH_METRES_PER_FOOT
    if src not in _UNIT_FACTORS or dst not in _UNIT_FACTORS:
        raise ValueError(f"unknown unit: {from_unit} or {to_unit}")
    src_cat, src_factor = _UNIT_FACTORS[src]
    dst_cat, dst_factor = _UNIT_FACTORS[dst]
    if src_cat != dst_cat:
        raise ValueError(f"cannot convert {from_unit} to {to_unit}: "
                         "different categories")
    return value * src_factor / dst_factor


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="aviation-e6b-kit",
        description="E6B flight-computer calculator "
                    "(educational only, not for navigation).")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("wind", help="wind correction angle and ground speed")
    p.add_argument("--course", type=float, required=True)
    p.add_argument("--tas", type=float, required=True)
    p.add_argument("--wind-dir", type=float, required=True)
    p.add_argument("--wind-speed", type=float, required=True)

    p = sub.add_parser("track", help="track and ground speed from heading")
    p.add_argument("--heading", type=float, required=True)
    p.add_argument("--tas", type=float, required=True)
    p.add_argument("--wind-dir", type=float, required=True)
    p.add_argument("--wind-speed", type=float, required=True)

    p = sub.add_parser("crosswind", help="runway wind components")
    p.add_argument("--runway", type=float, required=True)
    p.add_argument("--wind-dir", type=float, required=True)
    p.add_argument("--wind-speed", type=float, required=True)

    p = sub.add_parser("density", help="pressure and density altitude")
    p.add_argument("--elevation", type=float, required=True)
    p.add_argument("--altimeter", type=float, default=STANDARD_PRESSURE_INHG)
    p.add_argument("--oat", type=float, required=True)

    p = sub.add_parser("tas", help="true airspeed estimate")
    p.add_argument("--cas", type=float, required=True)
    p.add_argument("--pressure-altitude", type=float, required=True)
    p.add_argument("--oat", type=float, required=True)

    p = sub.add_parser("fuel", help="fuel required and endurance")
    p.add_argument("--distance", type=float, required=True)
    p.add_argument("--ground-speed", type=float, required=True)
    p.add_argument("--burn", type=float, required=True,
                   help="fuel burn per hour")
    p.add_argument("--reserve-hours", type=float, default=0.75)

    p = sub.add_parser("convert", help="unit conversion")
    p.add_argument("value", type=float)
    p.add_argument("from_unit")
    p.add_argument("to_unit")
    return parser


def main(argv=None):
    """CLI entry point. Returns a process exit code."""
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "wind":
            r = wind_correction(args.course, args.tas,
                                args.wind_dir, args.wind_speed)
            print(f"heading_deg={r['heading_deg']:.1f}")
            print(f"wind_correction_angle_deg={r['wind_correction_angle_deg']:.1f}")
            print(f"ground_speed_kt={r['ground_speed_kt']:.1f}")
        elif args.command == "track":
            r = heading_to_track(args.heading, args.tas,
                                 args.wind_dir, args.wind_speed)
            print(f"track_deg={r['track_deg']:.1f}")
            print(f"ground_speed_kt={r['ground_speed_kt']:.1f}")
            print(f"drift_angle_deg={r['drift_angle_deg']:.1f}")
        elif args.command == "crosswind":
            r = wind_components(args.runway, args.wind_dir, args.wind_speed)
            print(f"headwind_kt={r['headwind_kt']:.1f}")
            print(f"crosswind_kt={r['crosswind_kt']:.1f}")
        elif args.command == "density":
            pa = pressure_altitude(args.elevation, args.altimeter)
            print(f"pressure_altitude_ft={pa:.0f}")
            print(f"isa_temperature_c={isa_temperature_c(pa):.1f}")
            print(f"density_altitude_ft={density_altitude(pa, args.oat):.0f}")
        elif args.command == "tas":
            print(f"true_airspeed_kt="
                  f"{true_airspeed(args.cas, args.pressure_altitude, args.oat):.1f}")
        elif args.command == "fuel":
            hours = time_enroute_hours(args.distance, args.ground_speed)
            fuel = fuel_required(hours, args.burn, args.reserve_hours)
            print(f"time_enroute={format_duration(hours)}")
            print(f"fuel_required={fuel:.1f}")
        elif args.command == "convert":
            print(f"{convert(args.value, args.from_unit, args.to_unit):.4f}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
