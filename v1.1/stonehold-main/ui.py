"""HUD, route overlay and screens, drawn over the arena after the pixelation pass."""
import math

import settings

TEXT = (236, 238, 244)
MUTED = (160, 166, 180)
PANEL = (18, 20, 28, 215)
SHADE = (10, 12, 18, 190)
TRACK = (44, 48, 60)
HP_COLOR = (214, 68, 68)
MANA_COLOR = (72, 132, 232)
READY_COLOR = (112, 206, 128)
ACCENT = (240, 190, 84)
PREDICTION_COLOR = (255, 214, 90)
ROUTE_COLOR = (110, 220, 235)

SMALL, NORMAL, TITLE = 15, 19, 50  # text sizes

CONTROLS = (
    ("W A S D", "Move"),
    ("Mouse", "Aim"),
    ("Left mouse", "Attack"),
    ("E", "Block (sword and shield)"),
    ("Q", "Dash"),
    ("1 2 3 / Scroll", "Change weapon"),
    ("Right mouse / Ctrl", "Slow motion while held"),
    ("Right click enemy", "Show its specs and graphs"),
    ("Space", "Pause"),
)


def enemy_under(point, enemies):
    """The enemy nearest to the point, if the point is within one body width of it."""
    nearest = min(enemies, key=lambda enemy: math.dist(point, enemy.position), default=None)
    if nearest and math.dist(point, nearest.position) < nearest.width:
        return nearest
    return None


class UI:
    def __init__(self, painter):
        self.painter = painter

    def bar(self, left, top, width, height, fraction, color):
        self.painter.box((left, top, width, height), TRACK, radius=3)
        if fraction > 0:
            self.painter.box((left, top, width * fraction, height), color, radius=3)

    def draw_hud(self, world):
        player = world.player
        self.painter.box((28, 28, 270, 96), PANEL, radius=8)
        rows = (("HP", player.hp, player.max_hp, HP_COLOR),
                ("MP", player.mana, player.max_mana, MANA_COLOR))
        for row, (label, value, maximum, color) in enumerate(rows):
            top = 38 + row * 26
            self.painter.text(label, (40, top), TEXT, SMALL)
            self.bar(66, top, 150, 16, value / maximum, color)
            self.painter.text(f"{value:.0f}/{maximum}", (224, top), TEXT, SMALL)
        self.painter.text("DASH READY" if player.can_dash else "DASH NOT READY", (40, 94),
                          READY_COLOR if player.can_dash else MUTED, SMALL)
        self.draw_weapon_slots(player)
        for enemy in world.living_enemies:
            self.bar(enemy.x - 24, enemy.y - 42, 48, 6, enemy.hp / enemy.max_hp, HP_COLOR)

    def draw_weapon_slots(self, player):
        width, height, gap = 170, 46, 10
        count = len(settings.PLAYER_WEAPONS)
        first = (settings.WORLD_WIDTH - count * width - (count - 1) * gap) / 2
        top = settings.WORLD_HEIGHT - 76
        for index, weapon in enumerate(settings.PLAYER_WEAPONS):
            left = first + index * (width + gap)
            active = index == player.weapon_index
            self.painter.box((left, top, width, height), PANEL, radius=8)
            if active:
                self.painter.outline((left, top, width, height), ACCENT, 2, radius=8)
            self.painter.text(f"{index + 1} {weapon.name}", (left + 12, top + 8),
                              TEXT if active else MUTED, SMALL)
            ready = 1 - player.cooldowns[index] / weapon.cooldown
            self.bar(left + 12, top + 31, width - 24, 5, ready,
                     READY_COLOR if ready == 1 else ACCENT)

    def draw_overlay(self, enemy):
        """Route nodes, line to the current target and the predicted player position."""
        for node in enemy.route[enemy.path_node:]:
            self.painter.dot(node, 3, ROUTE_COLOR)
        self.painter.line(enemy.position, enemy.target, ROUTE_COLOR, 2)
        x, y = enemy.predicted
        self.painter.ring((x, y), 12, PREDICTION_COLOR, 2)
        self.painter.line((x - 17, y), (x + 17, y), PREDICTION_COLOR, 2)
        self.painter.line((x, y - 17), (x, y + 17), PREDICTION_COLOR, 2)

    def draw_screen(self, title, prompt, show_controls=False):
        self.painter.box((0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT), SHADE)
        middle = settings.WORLD_WIDTH / 2
        self.painter.text(title, (middle, 190), ACCENT, TITLE, bold=True, anchor="center")
        if show_controls:
            for row, (key, action) in enumerate(CONTROLS):
                top = 250 + row * 30
                self.painter.text(key, (middle - 20, top), TEXT, NORMAL, anchor="topright")
                self.painter.text(action, (middle + 20, top), MUTED, NORMAL)
        self.painter.text(prompt, (middle, 560), READY_COLOR, NORMAL, anchor="center")
