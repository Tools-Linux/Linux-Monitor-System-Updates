import json
import tempfile
import unittest
from pathlib import Path

import update_manager


class UpdateManagerTests(unittest.TestCase):
    def test_default_configuration_is_daily_and_reboot_if_required(self):
        self.assertEqual(
            update_manager.validate_config(update_manager.DEFAULT_CONFIG),
            {
                "enabled": True,
                "schedule": "daily",
                "time": "03:00",
                "rebootIfRequired": True,
            },
        )

    def test_configuration_rejects_invalid_time_and_schedule(self):
        with self.assertRaises(ValueError):
            update_manager.validate_config(
                {**update_manager.DEFAULT_CONFIG, "time": "25:00"}
            )
        with self.assertRaises(ValueError):
            update_manager.validate_config(
                {**update_manager.DEFAULT_CONFIG, "schedule": "daily; reboot"}
            )

    def test_weekly_timer_uses_monday_and_configured_time(self):
        self.assertEqual(
            update_manager.timer_calendar(
                {**update_manager.DEFAULT_CONFIG, "schedule": "weekly", "time": "04:15"}
            ),
            "Mon *-*-* 04:15:00",
        )

    def test_configuration_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            config = {**update_manager.DEFAULT_CONFIG, "enabled": False}
            update_manager.save_config(config, path)
            self.assertEqual(update_manager.load_config(path), config)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), config)


if __name__ == "__main__":
    unittest.main()
