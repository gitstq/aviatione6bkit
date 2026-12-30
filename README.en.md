# AviationE6BKit

A zero-dependency Python E6B flight-computer calculator: the classic
E6B whiz wheel (wind triangle, altitude, true airspeed, fuel and unit
conversions) as a scriptable library plus a command-line tool.

> ⚠️ **Educational use only — not for flight.** This tool is not
> certified for flight planning or navigation, and some formulas are
> approximations (e.g. 1000 ft per inHg for pressure altitude,
> 120 ft per °C for density altitude). Always verify against official
> sources, NOTAMs and your aircraft manual before flying.

[简体中文](README.md) · [繁體中文](README.zh-TW.md)

## Features

- **Wind triangle**: wind correction angle, heading to steer and ground
  speed from true course, TAS and wind; or track and drift angle from
  a flown heading
- **Runway wind components**: headwind/tailwind and crosswind
  (positive crosswind means wind from the right)
- **Altitude**: pressure altitude (inHg or hPa/QNH input), ISA
  temperature, density altitude
- **True airspeed estimate**: TAS from calibrated airspeed and air
  density ratio, plus the 2%-per-1000-ft rule of thumb and Mach number
- **Time / fuel / range**: time enroute, distance and ground speed;
  fuel required with reserve, endurance, range and burn rate
- **Descent and turns**: top-of-descent distance, bank angle for a
  standard-rate turn
- **Unit conversions**: kt/mph/kmh/m·s⁻¹, nm/km/mi/m, ft/m/in, gal/L,
  lb/kg, inHg/hPa, °C/°F
- **CLI**: `wind`, `track`, `crosswind`, `density`, `tas`, `fuel` and
  `convert` subcommands

Conventions: directions in degrees (0–360, clockwise from north),
speeds in knots, distances in nautical miles, altitudes in feet.
Wind direction is where the wind blows **from**, as in METARs.

## Installation

Zero dependencies; Python 3.8+ only. Clone and run, or copy
`aviation_e6b_kit.py` into your project:

```bash
git clone <repo-url>
cd aviatione6bkit
python3 -m aviation_e6b_kit --help
```

## Usage

As a library:

```python
import aviation_e6b_kit as e6b

result = e6b.wind_correction(course_deg=90, tas_kt=100,
                             wind_dir_deg=360, wind_speed_kt=20)
print(result["heading_deg"])        # 78.46...
print(result["ground_speed_kt"])    # 97.98...
```

From the command line:

```bash
python3 -m aviation_e6b_kit wind --course 90 --tas 100 --wind-dir 360 --wind-speed 20
python3 -m aviation_e6b_kit density --elevation 5000 --altimeter 29.92 --oat 30
python3 -m aviation_e6b_kit fuel --distance 240 --ground-speed 120 --burn 10
python3 -m aviation_e6b_kit convert 100 kt kmh
```

## Examples

Course 090°, TAS 100 kt, wind from the north at 20 kt (pushing the
aircraft south, so steer north of east):

```
$ python3 -m aviation_e6b_kit wind --course 90 --tas 100 --wind-dir 360 --wind-speed 20
heading_deg=78.5
wind_correction_angle_deg=-11.5
ground_speed_kt=98.0
```

Density altitude at a 5000 ft field, altimeter 29.92 inHg, OAT 30 °C:

```
$ python3 -m aviation_e6b_kit density --elevation 5000 --oat 30
pressure_altitude_ft=5000
isa_temperature_c=5.1
density_altitude_ft=7988
```

A 240 nm leg at 120 kt ground speed, burning 10 gal/h with a 0.75 h
reserve:

```
$ python3 -m aviation_e6b_kit fuel --distance 240 --ground-speed 120 --burn 10
time_enroute=2:00
fuel_required=27.5
```

## API

| Function | Description |
|---|---|
| `normalize_heading(deg)` | Normalize a direction to [0, 360) |
| `wind_correction(course, tas, wind_dir, wind_speed)` | WCA, heading, ground speed (dict) |
| `heading_to_track(heading, tas, wind_dir, wind_speed)` | Track, ground speed, drift (dict) |
| `wind_components(runway, wind_dir, wind_speed)` | Headwind/crosswind (dict) |
| `pressure_altitude(elev_ft, inhg)` / `pressure_altitude_hpa(elev_ft, qnh)` | Pressure altitude |
| `isa_temperature_c(pa_ft)` | ISA standard temperature |
| `density_altitude(pa_ft, oat_c)` | Density altitude |
| `density_ratio(pa_ft, oat_c)` | Air density ratio σ |
| `true_airspeed(cas_kt, pa_ft, oat_c)` | True airspeed estimate |
| `tas_rule_of_thumb(cas_kt, alt_ft)` | Rule-of-thumb TAS |
| `mach_number(tas_kt, oat_c)` | Mach number |
| `time_enroute_hours(nm, kt)` / `distance_nm(kt, h)` / `ground_speed_kt(nm, h)` | Time / distance / ground speed |
| `fuel_required(h, burn, reserve_h=0)` | Fuel required incl. reserve |
| `fuel_burn_rate(fuel, h)` | Average burn rate |
| `endurance_hours(fuel, burn, reserve_h=0)` | Usable endurance after reserve |
| `range_nm(kt, fuel, burn, reserve_h=0)` | Range |
| `format_duration(h)` | Format hours as `H:MM` |
| `top_of_descent_distance_nm(ft, fpm, kt)` | Top-of-descent distance |
| `standard_rate_bank_angle(tas_kt, rate=3)` | Standard-rate bank angle |
| `convert(value, from_unit, to_unit)` | Unit conversion |
| `main(argv=None)` | CLI entry point, returns exit code |

Invalid input (negative speeds, crosswind stronger than TAS so the
course cannot be held, fuel short of the reserve, mismatched unit
categories, …) raises `ValueError`; the CLI prints `error: ...` and
exits with code 2.

## Testing

```bash
python3 -m unittest -v
```

50 unittest cases covering the wind triangle in both directions and
round-trip consistency, runway wind components, pressure/density
altitude, true airspeed, fuel and range, unit conversions, and CLI
output and error codes.

## License

MIT — see [LICENSE](LICENSE).
