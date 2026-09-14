import time
from typing import Optional, Tuple


class PID:
    """Small reusable PID controller.

    Call update(error) once per control-loop iteration.  The controller measures
    dt with time.monotonic() unless dt is supplied explicitly.
    """

    def __init__(
        self,
        kp: float,
        ki: float,
        kd: float,
        output_limits: Tuple[Optional[float], Optional[float]] = (None, None),
        integral_limits: Tuple[Optional[float], Optional[float]] = (None, None),
        derivative_alpha: float = 1.0,
    ) -> None:
        self.kp = float(kp)
        self.ki = float(ki)
        self.kd = float(kd)

        self.output_min, self.output_max = output_limits
        self.integral_min, self.integral_max = integral_limits

        # 1.0 = no filtering.  Smaller values smooth the derivative more.
        self.derivative_alpha = max(0.0, min(1.0, float(derivative_alpha)))

        self.integral = 0.0
        self.previous_error: Optional[float] = None
        self.previous_time: Optional[float] = None
        self.filtered_derivative = 0.0

    @staticmethod
    def _clamp(value: float, lower: Optional[float], upper: Optional[float]) -> float:
        if lower is not None:
            value = max(lower, value)
        if upper is not None:
            value = min(upper, value)
        return value

    def reset(self) -> None:
        self.integral = 0.0
        self.previous_error = None
        self.previous_time = None
        self.filtered_derivative = 0.0

    def reset_integral(self) -> None:
        self.integral = 0.0

    def update(self, error: float, dt: Optional[float] = None) -> float:
        error = float(error)
        now = time.monotonic()

        if dt is None:
            if self.previous_time is None:
                dt = 0.0
            else:
                dt = now - self.previous_time

        # Ignore a bogus/tiny dt rather than producing a derivative spike.
        if dt is None or dt <= 1e-6:
            dt = 0.0

        proportional = error

        if dt > 0.0:
            self.integral += error * dt
            self.integral = self._clamp(
                self.integral,
                self.integral_min,
                self.integral_max,
            )

        if self.previous_error is None or dt == 0.0:
            raw_derivative = 0.0
        else:
            raw_derivative = (error - self.previous_error) / dt

        alpha = self.derivative_alpha
        self.filtered_derivative = (
            alpha * raw_derivative
            + (1.0 - alpha) * self.filtered_derivative
        )

        output = (
            self.kp * proportional
            + self.ki * self.integral
            + self.kd * self.filtered_derivative
        )

        output = self._clamp(output, self.output_min, self.output_max)

        self.previous_error = error
        self.previous_time = now

        return output
