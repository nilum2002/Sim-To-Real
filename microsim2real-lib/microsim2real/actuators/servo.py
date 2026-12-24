from machine import Pin, PWM


class Servo:
    """
    PWM micropython implementation for MG90S Micor Servo motor.
    """
    def __init__(self, pin, freq=50, min_us=600, max_us=2400, min_angle=0, max_angle=180):
        self.freq = freq
        self.min_us = min_us
        self.max_us = max_us

        self.min_angle = min_angle
        self.max_angle = max_angle

        self.current_angle = None
        self._last_pulse_ns = None

        if freq <= 0:
            raise ValueError("Invalid PWM frequency")

        if max_angle <= min_angle:
            raise ValueError("Invalid angle range")

        if not 0 < min_us < max_us < 1000000 / freq:
            raise ValueError("Invalid pulse width range")

        # Precalculate the conversion factor
        self._conversion_factor = (
            (max_us - min_us) * 1000
            / (max_angle - min_angle)
        )

        self._min_ns = min_us * 1000

        # Initialize PWM before using duty_ns()
        self._motor = PWM(
            Pin(pin),
            freq=freq,
            duty_u16=0
        )

    def move(self, angle):

        angle = max(
            self.min_angle,
            min(self.max_angle, angle)
        )

        pulse_ns = int(
            self._min_ns
            + (angle - self.min_angle)
            * self._conversion_factor
        )

        if pulse_ns != self._last_pulse_ns:
            self._motor.duty_ns(pulse_ns)
            self._last_pulse_ns = pulse_ns

        self.current_angle = angle

    def write(self, angle):
        self.move(angle)

    def read(self):
        """Return the commanded angle."""
        return self.current_angle

    def disable(self):
        self._motor.duty_ns(0)
        self._last_pulse_ns = None
        self.current_angle = None

    def deinit(self):
        self._motor.deinit()