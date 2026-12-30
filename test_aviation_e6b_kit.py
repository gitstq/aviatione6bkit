import io
import math
import unittest
from contextlib import redirect_stderr, redirect_stdout

import aviation_e6b_kit as e6b


class TestWindTriangle(unittest.TestCase):
    def test_normalize_heading(self):
        self.assertEqual(e6b.normalize_heading(370), 10)
        self.assertEqual(e6b.normalize_heading(-10), 350)
        self.assertEqual(e6b.normalize_heading(360), 0)

    def test_no_wind(self):
        r = e6b.wind_correction(90, 120, 0, 0)
        self.assertAlmostEqual(r["heading_deg"], 90)
        self.assertAlmostEqual(r["ground_speed_kt"], 120)

    def test_pure_headwind(self):
        r = e6b.wind_correction(90, 120, 90, 20)
        self.assertAlmostEqual(r["heading_deg"], 90)
        self.assertAlmostEqual(r["ground_speed_kt"], 100)

    def test_pure_tailwind(self):
        r = e6b.wind_correction(90, 120, 270, 20)
        self.assertAlmostEqual(r["ground_speed_kt"], 140)

    def test_crosswind_from_north(self):
        # Course east, wind from north pushes south: steer north of east.
        r = e6b.wind_correction(90, 100, 360, 20)
        self.assertAlmostEqual(r["wind_correction_angle_deg"], -11.54, places=2)
        self.assertAlmostEqual(r["heading_deg"], 78.46, places=2)
        self.assertAlmostEqual(r["ground_speed_kt"], math.sqrt(100**2 - 20**2),
                               places=6)

    def test_crosswind_from_south(self):
        r = e6b.wind_correction(90, 100, 180, 20)
        self.assertAlmostEqual(r["wind_correction_angle_deg"], 11.54, places=2)

    def test_course_wraps_past_north(self):
        r = e6b.wind_correction(350, 100, 80, 20)
        self.assertTrue(0 <= r["heading_deg"] < 360)

    def test_crosswind_exceeds_tas(self):
        with self.assertRaises(ValueError):
            e6b.wind_correction(90, 50, 360, 60)

    def test_headwind_exceeds_tas(self):
        with self.assertRaises(ValueError):
            e6b.wind_correction(90, 50, 90, 60)

    def test_negative_speed_rejected(self):
        with self.assertRaises(ValueError):
            e6b.wind_correction(90, -100, 0, 10)

    def test_heading_to_track_no_wind(self):
        r = e6b.heading_to_track(45, 110, 0, 0)
        self.assertAlmostEqual(r["track_deg"], 45)
        self.assertAlmostEqual(r["ground_speed_kt"], 110)
        self.assertAlmostEqual(r["drift_angle_deg"], 0)

    def test_heading_to_track_round_trip(self):
        solved = e6b.wind_correction(123, 130, 200, 25)
        back = e6b.heading_to_track(solved["heading_deg"], 130, 200, 25)
        self.assertAlmostEqual(back["track_deg"], 123, places=6)
        self.assertAlmostEqual(back["ground_speed_kt"],
                               solved["ground_speed_kt"], places=6)

    def test_drift_sign(self):
        # Heading east, wind from north: drift south, track > heading.
        r = e6b.heading_to_track(90, 100, 360, 20)
        self.assertGreater(r["drift_angle_deg"], 0)
        self.assertAlmostEqual(r["ground_speed_kt"],
                               math.hypot(100, 20), places=6)

    def test_wind_components_headwind(self):
        r = e6b.wind_components(90, 90, 15)
        self.assertAlmostEqual(r["headwind_kt"], 15)
        self.assertAlmostEqual(r["crosswind_kt"], 0)

    def test_wind_components_crosswind_right(self):
        r = e6b.wind_components(90, 180, 15)
        self.assertAlmostEqual(r["headwind_kt"], 0, places=9)
        self.assertAlmostEqual(r["crosswind_kt"], 15)

    def test_wind_components_tailwind_negative(self):
        r = e6b.wind_components(90, 270, 15)
        self.assertAlmostEqual(r["headwind_kt"], -15)


class TestAltitudeAndAirspeed(unittest.TestCase):
    def test_pressure_altitude_standard(self):
        self.assertAlmostEqual(e6b.pressure_altitude(5000, 29.92), 5000)

    def test_pressure_altitude_low_setting(self):
        self.assertAlmostEqual(e6b.pressure_altitude(1000, 28.92), 2000)

    def test_pressure_altitude_hpa(self):
        self.assertAlmostEqual(e6b.pressure_altitude_hpa(1000, 1013.25), 1000)
        self.assertAlmostEqual(e6b.pressure_altitude_hpa(0, 1003.25), 270)

    def test_isa_temperature(self):
        self.assertAlmostEqual(e6b.isa_temperature_c(0), 15)
        self.assertAlmostEqual(e6b.isa_temperature_c(10000), -4.8)

    def test_density_altitude_isa_day(self):
        self.assertAlmostEqual(e6b.density_altitude(5000, e6b.isa_temperature_c(5000)),
                               5000)

    def test_density_altitude_hot_day(self):
        # PA 5000 ft, ISA 5.1 C, OAT 30 C -> about 7988 ft.
        self.assertAlmostEqual(e6b.density_altitude(5000, 30), 7988, places=6)

    def test_density_ratio_sea_level_isa(self):
        self.assertAlmostEqual(e6b.density_ratio(0, 15), 1.0, places=9)

    def test_density_ratio_decreases_with_altitude(self):
        self.assertLess(e6b.density_ratio(10000, -5),
                        e6b.density_ratio(0, 15))

    def test_true_airspeed_sea_level_isa(self):
        self.assertAlmostEqual(e6b.true_airspeed(100, 0, 15), 100, places=6)

    def test_true_airspeed_higher_than_cas_at_altitude(self):
        tas = e6b.true_airspeed(100, 10000, -5)
        self.assertGreater(tas, 110)
        self.assertLess(tas, 125)

    def test_tas_rule_of_thumb(self):
        self.assertAlmostEqual(e6b.tas_rule_of_thumb(100, 5000), 110)

    def test_mach_number(self):
        self.assertAlmostEqual(e6b.mach_number(661.7, 15), 1.0, places=2)
        self.assertAlmostEqual(e6b.mach_number(0, 15), 0)


class TestTimeFuelRange(unittest.TestCase):
    def test_time_enroute(self):
        self.assertAlmostEqual(e6b.time_enroute_hours(240, 120), 2.0)

    def test_distance_and_ground_speed(self):
        self.assertAlmostEqual(e6b.distance_nm(120, 1.5), 180)
        self.assertAlmostEqual(e6b.ground_speed_kt(180, 1.5), 120)

    def test_zero_ground_speed_rejected(self):
        with self.assertRaises(ValueError):
            e6b.time_enroute_hours(100, 0)

    def test_fuel_required_with_reserve(self):
        self.assertAlmostEqual(e6b.fuel_required(2.0, 10, 0.75), 27.5)
        self.assertAlmostEqual(e6b.fuel_required(2.0, 10), 20)

    def test_fuel_burn_rate(self):
        self.assertAlmostEqual(e6b.fuel_burn_rate(30, 3), 10)

    def test_endurance_with_reserve(self):
        self.assertAlmostEqual(e6b.endurance_hours(40, 10, 0.75), 3.25)

    def test_endurance_insufficient_for_reserve(self):
        with self.assertRaises(ValueError):
            e6b.endurance_hours(5, 10, 0.75)

    def test_range(self):
        self.assertAlmostEqual(e6b.range_nm(120, 40, 10, 0.75), 390)

    def test_format_duration(self):
        self.assertEqual(e6b.format_duration(1.5), "1:30")
        self.assertEqual(e6b.format_duration(0.25), "0:15")
        self.assertEqual(e6b.format_duration(2.999), "3:00")

    def test_top_of_descent(self):
        # Lose 6000 ft at 500 fpm = 12 min; at 120 kt that is 24 nm.
        self.assertAlmostEqual(e6b.top_of_descent_distance_nm(6000, 500, 120), 24)

    def test_standard_rate_bank_angle(self):
        angle = e6b.standard_rate_bank_angle(100)
        self.assertGreater(angle, 14)
        self.assertLess(angle, 16)
        self.assertGreater(e6b.standard_rate_bank_angle(200), angle)


class TestConvert(unittest.TestCase):
    def test_speed_conversions(self):
        self.assertAlmostEqual(e6b.convert(100, "kt", "kmh"), 185.2, places=1)
        self.assertAlmostEqual(e6b.convert(100, "mph", "kt"), 86.8976, places=4)

    def test_distance_conversions(self):
        self.assertAlmostEqual(e6b.convert(1, "nm", "km"), 1.852, places=3)
        self.assertAlmostEqual(e6b.convert(1852, "m", "nm"), 1.0, places=3)

    def test_feet_metres(self):
        self.assertAlmostEqual(e6b.convert(1000, "ft", "m"), 304.8)
        self.assertAlmostEqual(e6b.convert(304.8, "m", "ft"), 1000)

    def test_volume_and_mass(self):
        self.assertAlmostEqual(e6b.convert(10, "gal", "l"), 37.854, places=2)
        self.assertAlmostEqual(e6b.convert(100, "lb", "kg"), 45.359, places=2)

    def test_pressure_and_temperature(self):
        self.assertAlmostEqual(e6b.convert(29.92, "inhg", "hpa"), 1013.25,
                               delta=0.5)
        self.assertAlmostEqual(e6b.convert(15, "c", "f"), 59)
        self.assertAlmostEqual(e6b.convert(59, "f", "c"), 15)

    def test_convert_round_trip(self):
        value = e6b.convert(e6b.convert(123, "kt", "mph"), "mph", "kt")
        self.assertAlmostEqual(value, 123, places=6)

    def test_convert_invalid(self):
        with self.assertRaises(ValueError):
            e6b.convert(1, "kt", "gal")
        with self.assertRaises(ValueError):
            e6b.convert(1, "kt", "furlong")


class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = e6b.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_wind(self):
        code, out, _ = self.run_cli(
            ["wind", "--course", "90", "--tas", "100",
             "--wind-dir", "360", "--wind-speed", "20"])
        self.assertEqual(code, 0)
        self.assertIn("heading_deg=78.5", out)
        self.assertIn("ground_speed_kt=98.0", out)

    def test_cli_density_and_fuel(self):
        code, out, _ = self.run_cli(
            ["density", "--elevation", "5000", "--oat", "30"])
        self.assertEqual(code, 0)
        self.assertIn("density_altitude_ft=7988", out)
        code, out, _ = self.run_cli(
            ["fuel", "--distance", "240", "--ground-speed", "120",
             "--burn", "10"])
        self.assertEqual(code, 0)
        self.assertIn("time_enroute=2:00", out)
        self.assertIn("fuel_required=27.5", out)

    def test_cli_convert(self):
        code, out, _ = self.run_cli(["convert", "1", "nm", "km"])
        self.assertEqual(code, 0)
        self.assertIn("1.8520", out)

    def test_cli_error_returns_2(self):
        code, _, err = self.run_cli(
            ["wind", "--course", "90", "--tas", "50",
             "--wind-dir", "360", "--wind-speed", "60"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
