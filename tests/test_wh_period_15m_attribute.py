import ast
from datetime import date, datetime, timedelta, timezone
import importlib.util
import json
import math
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SENSOR = ROOT / "custom_components/open_meteo_solar_forecast/sensor.py"
CONST = ROOT / "custom_components/open_meteo_solar_forecast/const.py"
MANIFEST = ROOT / "custom_components/open_meteo_solar_forecast/manifest.json"
ATTRIBUTES = ROOT / "custom_components/open_meteo_solar_forecast/attributes.py"

SPEC = importlib.util.spec_from_file_location("forecast_attributes", ATTRIBUTES)
assert SPEC is not None and SPEC.loader is not None
ATTRIBUTES_MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ATTRIBUTES_MODULE)
serialize_periods_for_date = ATTRIBUTES_MODULE.serialize_periods_for_date


class QuarterHourAttributeTests(unittest.TestCase):
    def test_attribute_serializes_iso_timestamps_and_unchanged_values(self):
        source = SENSOR.read_text(encoding="utf-8")

        self.assertIn("ATTR_WH_PERIOD_15M", source)
        self.assertIn("serialize_periods_for_date", source)
        self.assertIn('self.coordinator.data, "wh_period_15m", {}', source)

    def test_exact_period_values_offsets_zeroes_and_conservation(self):
        target = date(2026, 8, 14)
        offset = timezone(timedelta(hours=2))
        hour = datetime(2026, 8, 14, 12, tzinfo=offset)
        periods = {
            hour + timedelta(minutes=minute): value
            for minute, value in zip(
                (0, 15, 30, 45), (0.0, 25.5, 50.25, 75.75), strict=True
            )
        }

        serialized = serialize_periods_for_date(periods, target)

        self.assertEqual(list(serialized), [timestamp.isoformat() for timestamp in periods])
        self.assertEqual(list(serialized.values()), list(periods.values()))
        self.assertEqual(serialized[hour.isoformat()], 0.0)
        self.assertTrue(all(key.endswith("+02:00") for key in serialized))
        self.assertTrue(
            math.isclose(sum(serialized.values()), 151.5, rel_tol=1e-12)
        )

    def test_existing_attributes_remain_serialized(self):
        source = SENSOR.read_text(encoding="utf-8")

        self.assertIn("ATTR_WATTS", source)
        self.assertIn("watt_datetime.isoformat(): watt_value", source)
        self.assertIn("ATTR_WH_PERIOD", source)
        self.assertIn("wh_datetime.isoformat(): wh_value", source)

    def test_no_sensor_entity_was_added(self):
        tree = ast.parse(SENSOR.read_text(encoding="utf-8"))
        sensor_tuple = next(
            node.value
            for node in tree.body
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "SENSORS"
        )

        self.assertEqual(len(sensor_tuple.elts), 19)

    def test_constant_and_pinned_library_version(self):
        self.assertIn(
            'ATTR_WH_PERIOD_15M = "wh_period_15m"',
            CONST.read_text(encoding="utf-8"),
        )
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

        self.assertEqual(
            manifest["requirements"],
            [
                "open_meteo_solar_forecast@git+https://github.com/Patrick60/"
                "open-meteo-solar-forecast.git@"
                "0ba9d501f83d556d729f8c0bcb0d0d64d0aa7cca"
            ],
        )
        self.assertEqual(manifest["version"], "0.1.30-dev.1")


if __name__ == "__main__":
    unittest.main()
