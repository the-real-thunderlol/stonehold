"""Side panel: the selected enemy's specs, live time graphs and decision curves."""
from itertools import groupby

import pygame

import pursuit
import settings
from analysis import Recorder
from ui import ACCENT, HP_COLOR, MUTED, READY_COLOR, ROUTE_COLOR, TEXT

BACKGROUND = (18, 20, 28)
PLOT = (30, 33, 43)
DANGER_ZONE = (214, 40, 40, 80)     # health below the safe level
ATTACK_ZONE = (240, 190, 84, 60)    # distances the enemy attacks from
BLOCKED_ZONE = (214, 40, 40, 80)    # the same distances while a wall is in the way
CLOSING_ZONE = (112, 206, 128, 36)  # distance to the player is shrinking

WIDTH = settings.SIDEBAR_WIDTH
MARGIN = 14
ROW_HEIGHT = 18
TINY, SMALL, TITLE = 11, 14, 19  # text sizes
CURVE_MAX_DISTANCE = 600
CLOSING_RATE_LIMIT = 300  # dashes go beyond this and are clipped


class Graph:
    """Maps data coordinates onto a plot rectangle."""

    def __init__(self, painter, rect, x_range, y_range):
        self.painter, self.rect = painter, rect
        self.x_range, self.y_range = x_range, y_range
        painter.box(rect, PLOT)

    def point(self, x, y):
        across = (x - self.x_range[0]) / (self.x_range[1] - self.x_range[0])
        up = (y - self.y_range[0]) / (self.y_range[1] - self.y_range[0])
        across, up = min(max(across, 0), 1), min(max(up, 0), 1)
        return (self.rect.left + across * (self.rect.width - 1),
                self.rect.bottom - 1 - up * (self.rect.height - 1))

    def zone(self, x_range, y_range, color):
        """Translucent area covering the given data ranges."""
        left, bottom = self.point(x_range[0], y_range[0])
        right, top = self.point(x_range[1], y_range[1])
        self.painter.box((left, top, right - left, bottom - top), color)

    def line(self, points, color):
        if len(points) > 1:
            self.painter.lines([self.point(*p) for p in points], color, 2)

    def horizontal(self, y, color=MUTED):
        self.painter.line(self.point(self.x_range[0], y), self.point(self.x_range[1], y), color)

    def vertical(self, x, color=MUTED):
        self.painter.line(self.point(x, self.y_range[0]), self.point(x, self.y_range[1]), color)

    def dot(self, x, y):
        self.painter.dot(self.point(x, y), 4, TEXT)


class Sidebar:
    def __init__(self, painter):
        self.painter = painter

    def text(self, message, position, color=TEXT, size=SMALL, anchor="topleft"):
        self.painter.text(message, position, color, size, bold=size == TITLE, anchor=anchor)

    def draw(self, enemy, recorder):
        self.painter.box((0, 0, WIDTH, settings.WORLD_HEIGHT), BACKGROUND)
        if enemy is None:
            self.text("Right click an enemy", (WIDTH / 2, 330), ACCENT, TITLE, "center")
            self.text("to see its specs and live graphs", (WIDTH / 2, 358), MUTED,
                      anchor="center")
            return
        rows = recorder.recent(enemy.name, settings.GRAPH_SECONDS)
        if rows:
            self.draw_specs(enemy, rows[-1])
            self.draw_time_graphs(enemy, rows)
            self.draw_curves(enemy, rows[-1])

    def draw_specs(self, enemy, latest):
        _, _, distance, closing_rate, hp, _ = latest
        specs = (
            ("HP", f"{hp:.0f} / {enemy.max_hp}"),
            ("Mana", f"{enemy.mana:.0f} / {enemy.max_mana}"),
            ("Speed s(d)", f"{enemy.speed:.0f} of {settings.ENEMY_MAX_SPEED}"),
            ("k (half speed distance)", f"{settings.HALF_SPEED_DISTANCE}"),
            ("Prediction time", f"{enemy.prediction_time:.1f} s"),
            ("Best attack distance d*", f"{enemy.attack_distance:.0f}"),
            ("Distance D", f"{distance:.0f}"),
            ("dD/dt", f"{closing_rate:+.0f} per s"),
            ("Damage rate r", f"{enemy.forecast.damage_rate:.1f} per s"),
            ("Total damage (integral)", f"{enemy.forecast.total_damage:.0f}"),
            ("Healing item", "Ready" if enemy.has_healing_item else "Used"),
            ("State", enemy.state if enemy.alive else "Defeated"),
        )
        self.text(enemy.name, (MARGIN, 12), ACCENT, TITLE)
        for row, (label, value) in enumerate(specs):
            top = 40 + row * ROW_HEIGHT
            self.text(label, (MARGIN, top), MUTED)
            self.text(value, (WIDTH - MARGIN, top), anchor="topright")

    def plot(self, left, top, width, height, title, note, x_range, y_range):
        """A titled plot area. note is shown at the right of the title."""
        self.text(title, (left, top))
        self.text(note, (left + width, top), MUTED, anchor="topright")
        graph = Graph(self.painter, pygame.Rect(left, top + 18, width, height), x_range, y_range)
        lowest, highest = y_range
        self.text(f"{highest:.0f}", graph.rect.move(3, 2).topleft, MUTED, TINY)
        self.text(f"{lowest:.0f}", graph.rect.move(3, -1).bottomleft, MUTED, TINY, "bottomleft")
        return graph

    def draw_time_graphs(self, enemy, rows):
        end = max(rows[-1][0], settings.GRAPH_SECONDS)
        span = end - settings.GRAPH_SECONDS, end
        width = WIDTH - 2 * MARGIN
        safe_hp = settings.SAFE_HP_FRACTION * enemy.max_hp

        def series(field):
            index = Recorder.FIELDS.index(field)
            return [(row[0], row[index]) for row in rows]

        distances = series("D")
        highest = max(200, max(distance for _, distance in distances))
        graph = self.plot(MARGIN, 266, width, 76, "Distance D(t)", "line: d*",
                          span, (0, highest))
        periods = [(clear, next(group)[0]) for clear, group
                   in groupby(series("clear_attack"), key=lambda point: point[1])]
        ends = [start for _, start in periods[1:]] + [end]
        for (clear, start), stop in zip(periods, ends):
            graph.zone((start, stop), self.attack_range(enemy),
                       ATTACK_ZONE if clear else BLOCKED_ZONE)
        graph.horizontal(enemy.attack_distance, ACCENT)
        graph.line(distances, ROUTE_COLOR)

        graph = self.plot(MARGIN, 368, width, 66, "dD/dt", "below line: closing in",
                          span, (-CLOSING_RATE_LIMIT, CLOSING_RATE_LIMIT))
        graph.zone(span, (-CLOSING_RATE_LIMIT, 0), CLOSING_ZONE)
        graph.horizontal(0)
        graph.line(series("dD_dt"), READY_COLOR)

        graph = self.plot(MARGIN, 460, width, 66, "Health H(t)", "line: safe level",
                          span, (0, enemy.max_hp))
        graph.zone(span, (0, safe_hp), DANGER_ZONE)
        graph.horizontal(safe_hp, ACCENT)
        graph.line(series("H"), HP_COLOR)
        self.text(f"Time graphs: last {settings.GRAPH_SECONDS} s", (WIDTH / 2, 550),
                  MUTED, anchor="midtop")

    def draw_curves(self, enemy, latest):
        """s(d) and S(d) with a dot at the enemy's current distance."""
        _, _, distance, _, _, clear_attack = latest
        width = (WIDTH - 3 * MARGIN) // 2
        graph = self.plot(MARGIN, 578, width, 96, "Speed s(d)", "",
                          (0, CURVE_MAX_DISTANCE), (0, settings.ENEMY_MAX_SPEED))
        graph.line([(d, pursuit.approach_speed(d)) for d in range(0, CURVE_MAX_DISTANCE + 1, 10)],
                   ROUTE_COLOR)
        graph.dot(enemy.speed_distance, enemy.speed)

        def score(d):
            return pursuit.attack_score(d, enemy.safety_gain, enemy.accuracy_loss)

        best = enemy.attack_distance
        zero_score = 2 * best  # S(d) = 0 again at a / b
        graph = self.plot(2 * MARGIN + width, 578, width, 96, "Attack S(d)", "line: d*",
                          (0, zero_score), (0, score(best) * 1.1))
        graph.zone(self.attack_range(enemy), graph.y_range,
                   ATTACK_ZONE if clear_attack else BLOCKED_ZONE)
        graph.vertical(best, ACCENT)
        graph.line([(zero_score * step / 40, score(zero_score * step / 40))
                    for step in range(41)], READY_COLOR)
        self.text("score", graph.rect.move(20, 2).topleft, MUTED, TINY)
        self.text("distance", (graph.rect.left + graph.rect.width * 0.73, graph.rect.bottom - 1),
                  MUTED, TINY, "midbottom")
        graph.dot(distance, score(distance))
        self.text("Dot: where the enemy is now", (WIDTH / 2, 698), MUTED, anchor="midtop")

    @staticmethod
    def attack_range(enemy):
        """The distances at which the enemy is allowed to attack."""
        return (enemy.attack_distance - enemy.attack_tolerance,
                enemy.attack_distance + enemy.attack_tolerance)
