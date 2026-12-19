import time

GREEN, YELLOW, RED = "GREEN", "YELLOW", "RED"


class SignalController:
    """Traffic signal state machine with ambulance priority."""

    def __init__(
        self,
        lanes,
        green_time=10,
        yellow_time=3,
        all_red_time=1,
        priority_hold=4,
        clock=time.monotonic
    ):
        self.lanes = list(lanes)

        if not self.lanes:
            raise ValueError("At least one lane is required")

        if len(set(self.lanes)) != len(self.lanes):
            raise ValueError("Lane names must be unique")

        self.green_time = green_time
        self.yellow_time = yellow_time
        self.all_red_time = all_red_time
        self.priority_hold = priority_hold
        self.clock = clock

        self.state = "NORMAL_GREEN"
        self.current = 0
        self.target = None
        self.state_start = None
        self.last_seen = None

    def _go(self, state, now):
        self.state = state
        self.state_start = now

    def update(self, priority_lane=None, now=None):
        """Update traffic signals based on time and ambulance detection."""

        now = self.clock() if now is None else now

        if self.state_start is None:
            self.state_start = now

        elapsed = now - self.state_start

        want = (
            self.lanes.index(priority_lane)
            if priority_lane in self.lanes
            else None
        )

        if self.state == "NORMAL_GREEN":

            if want is not None:

                if want == self.current:
                    self.last_seen = now
                    self._go("PRIORITY_GREEN", now)

                else:
                    self.target = want
                    self._go("CLEARING_YELLOW", now)

            elif elapsed >= self.green_time:
                self._go("NORMAL_YELLOW", now)

        elif self.state == "NORMAL_YELLOW":

            if elapsed >= self.yellow_time:

                if want is not None:
                    self.target = want
                    self._go("ALL_RED", now)

                else:
                    self.current = (
                        self.current + 1
                    ) % len(self.lanes)

                    self._go("NORMAL_GREEN", now)

        elif self.state == "CLEARING_YELLOW":

            if elapsed >= self.yellow_time:
                self._go("ALL_RED", now)

        elif self.state == "ALL_RED":

            if elapsed >= self.all_red_time:
                self.current = self.target
                self.last_seen = now
                self._go("PRIORITY_GREEN", now)

        elif self.state == "PRIORITY_GREEN":

            if want == self.current:
                self.last_seen = now

            elif now - self.last_seen >= self.priority_hold:
                self._go("PRIORITY_YELLOW", now)

        elif self.state == "PRIORITY_YELLOW":

            if elapsed >= self.yellow_time:

                if want is not None:
                    self.target = want
                    self._go("ALL_RED", now)

                else:
                    self.current = (
                        self.current + 1
                    ) % len(self.lanes)

                    self._go("NORMAL_GREEN", now)

        return self.signals()

    def signals(self):
        """Return the current signal colour for every lane."""

        colours = {
            lane: RED for lane in self.lanes
        }

        lane = self.lanes[self.current]

        if self.state in (
            "NORMAL_GREEN",
            "PRIORITY_GREEN"
        ):
            colours[lane] = GREEN

        elif self.state in (
            "NORMAL_YELLOW",
            "CLEARING_YELLOW",
            "PRIORITY_YELLOW"
        ):
            colours[lane] = YELLOW

        return colours


if __name__ == "__main__":

    ctl = SignalController(
        ["Lane 1", "Lane 2", "Lane 3"]
    )

    previous = None

    for t in range(45):

        amb = "Lane 3" if 12 <= t < 20 else None

        sig = ctl.update(
            priority_lane=amb,
            now=t
        )

        if sig != previous:

            row = "  ".join(
                f"{k}:{v:6s}"
                for k, v in sig.items()
            )

            print(
                f"t={t:2d}s  {ctl.state:16s} {row}"
                + (" <- ambulance in Lane 3" if amb else "")
            )

            previous = sig