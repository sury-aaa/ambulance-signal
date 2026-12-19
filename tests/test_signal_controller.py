import unittest

from signal_controller import SignalController, GREEN, YELLOW, RED


class TestSignalController(unittest.TestCase):

    def setUp(self):
        self.lanes = ["Lane 1", "Lane 2", "Lane 3"]
        self.controller = SignalController(self.lanes)

    # Original unit tests

    def test_initial_state(self):
        signals = self.controller.update(now=0)

        self.assertEqual(signals["Lane 1"], GREEN)
        self.assertEqual(signals["Lane 2"], RED)
        self.assertEqual(signals["Lane 3"], RED)

    def test_normal_green_duration(self):
        self.controller.update(now=0)
        signals = self.controller.update(now=9)

        self.assertEqual(signals["Lane 1"], GREEN)

    def test_normal_yellow_transition(self):
        self.controller.update(now=0)
        signals = self.controller.update(now=10)

        self.assertEqual(signals["Lane 1"], YELLOW)

    def test_normal_lane_rotation(self):
        self.controller.update(now=0)
        self.controller.update(now=10)
        signals = self.controller.update(now=13)

        self.assertEqual(signals["Lane 1"], RED)
        self.assertEqual(signals["Lane 2"], GREEN)

    def test_ambulance_on_current_green(self):
        self.controller.update(now=0)

        signals = self.controller.update(
            priority_lane="Lane 1",
            now=1
        )

        self.assertEqual(signals["Lane 1"], GREEN)
        self.assertEqual(
            self.controller.state,
            "PRIORITY_GREEN"
        )

    def test_ambulance_priority_transition(self):
        self.controller.update(now=0)

        signals = self.controller.update(
            priority_lane="Lane 3",
            now=1
        )

        self.assertEqual(signals["Lane 1"], YELLOW)
        self.assertEqual(
            self.controller.state,
            "CLEARING_YELLOW"
        )

    def test_minimum_clearing_yellow(self):
        self.controller.update(now=0)
        self.controller.update("Lane 3", now=1)

        signals = self.controller.update("Lane 3", now=3)

        self.assertEqual(signals["Lane 1"], YELLOW)
        self.assertEqual(signals["Lane 3"], RED)

    def test_all_red_safety_interval(self):
        self.controller.update(now=0)
        self.controller.update("Lane 3", now=1)

        signals = self.controller.update("Lane 3", now=4)

        self.assertTrue(
            all(colour == RED for colour in signals.values())
        )

    def test_priority_green_after_clearance(self):
        self.controller.update(now=0)
        self.controller.update("Lane 3", now=1)
        self.controller.update("Lane 3", now=4)

        signals = self.controller.update("Lane 3", now=5)

        self.assertEqual(signals["Lane 3"], GREEN)
        self.assertEqual(signals["Lane 1"], RED)
        self.assertEqual(signals["Lane 2"], RED)

    def test_priority_hold_after_ambulance_leaves(self):
        self.controller.update(now=0)
        self.controller.update("Lane 1", now=1)

        signals = self.controller.update(now=4)

        self.assertEqual(signals["Lane 1"], GREEN)

    def test_priority_release(self):
        self.controller.update(now=0)
        self.controller.update("Lane 1", now=1)

        signals = self.controller.update(now=5)

        self.assertEqual(signals["Lane 1"], YELLOW)

    def test_invalid_lane(self):
        self.controller.update(now=0)

        signals = self.controller.update(
            priority_lane="Unknown Lane",
            now=1
        )

        self.assertEqual(signals["Lane 1"], GREEN)

    def test_no_simultaneous_green_signals(self):
        for t in range(60):
            priority = "Lane 3" if 12 <= t < 20 else None

            signals = self.controller.update(
                priority_lane=priority,
                now=t
            )

            green_count = sum(
                colour == GREEN
                for colour in signals.values()
            )

            self.assertLessEqual(green_count, 1)

    # New regression tests

    def test_empty_lanes_rejected(self):
        with self.assertRaises(ValueError):
            SignalController([])

    def test_duplicate_lanes_rejected(self):
        with self.assertRaises(ValueError):
            SignalController(["Lane 1", "Lane 1"])

    def test_priority_releases_for_another_lane(self):
        self.controller.update(now=0)
        self.controller.update("Lane 1", now=1)

        signals = self.controller.update("Lane 2", now=5)

        self.assertEqual(signals["Lane 1"], YELLOW)

    def test_returning_ambulance_does_not_skip_yellow(self):
        self.controller.update(now=0)
        self.controller.update("Lane 1", now=1)
        self.controller.update(now=5)

        signals = self.controller.update("Lane 1", now=6)

        self.assertEqual(signals["Lane 1"], YELLOW)


if __name__ == "__main__":
    unittest.main()