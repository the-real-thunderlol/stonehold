"""The calculus behind enemy decisions."""
import math
from collections import deque

import settings


def predict_position(x, y, velocity_x, velocity_y, time_ahead):
    """Tangent line approximation: x(t + T) = x(t) + x'(t) * T."""
    return x + velocity_x * time_ahead, y + velocity_y * time_ahead


def approach_speed(distance):
    """s(d) = s_max * d / (d + k). Continuous, 0 at d = 0, tends to s_max."""
    return settings.ENEMY_MAX_SPEED * distance / (distance + settings.HALF_SPEED_DISTANCE)


def velocity_toward(start, target, speed):
    u_horizontal_gap = target[0] - start[0]
    v_vertical_gap = target[1] - start[1]
    node_distance = math.sqrt(u_horizontal_gap ** 2 + v_vertical_gap ** 2)
    scale = speed / max(1, node_distance)
    return u_horizontal_gap * scale, v_vertical_gap * scale


def closing_rate(chaser, target):
    """dD/dt = (u * du/dt + v * dv/dt) / D. Negative means closing in."""
    u, v = target.x - chaser.x, target.y - chaser.y
    du_dt = target.velocity_x - chaser.velocity_x
    dv_dt = target.velocity_y - chaser.velocity_y
    return (u * du_dt + v * dv_dt) / max(1, math.hypot(u, v))


def attack_score(distance, a, b):
    """S(d) = a*d - b*d^2: safety gained minus accuracy lost."""
    return a * distance - b * distance ** 2


def best_attack_distance(a, b):
    """Maximum of S(d) = a*d - b*d^2.

    S'(d) = a - 2bd = 0 gives d* = a / 2b, and S''(d) = -2b < 0 confirms a maximum.
    """
    return a / (2 * b)


class HealthForecast:
    """Tracks the damage rate r(t) and projects H(t) = H0 - integral of r."""

    def __init__(self):
        self.total_damage = 0.0
        self.samples = deque()  # (dt, damage per second)
        self.window_time = 0.0
        self.window_damage = 0.0

    def record(self, damage, dt):
        rate = damage / dt
        self.samples.append((dt, rate))
        self.total_damage += rate * dt  # Riemann sum of r(t) dt
        self.window_damage += rate * dt
        self.window_time += dt
        while self.window_time > settings.DAMAGE_WINDOW:
            old_dt, old_rate = self.samples.popleft()
            self.window_damage -= old_rate * old_dt
            self.window_time -= old_dt

    @property
    def damage_rate(self):
        """Average of r(t) over the recent window."""
        return max(0.0, self.window_damage) / settings.DAMAGE_WINDOW

    def projected_hp(self, hp):
        return hp - self.damage_rate * settings.HEAL_HORIZON
