"""Smooth top-down knight sprites. The pixelation pass in render.py makes them pixel art."""
import math
from dataclasses import dataclass

import pygame

import settings

DETAIL = 2   # sprite pixels per world pixel
CANVAS = 128  # sprite width and height in world pixels
OUTLINE = (24, 22, 32)
STEEL = (200, 208, 220)
STEEL_DARK = (128, 138, 156)
WOOD = (122, 78, 44)
GOLD = (226, 180, 76)
VISOR = (20, 20, 28)
SWING_ARC = math.radians(75)


@dataclass(frozen=True)
class Look:
    tunic: tuple
    plume: tuple
    shield: tuple


LOOKS = {
    "Player": Look((52, 104, 200), (90, 170, 255), (52, 104, 200)),
    "Walker": Look((176, 48, 48), (240, 90, 70), (176, 48, 48)),
    "Shielder": Look((48, 128, 76), (120, 210, 110), (48, 128, 76)),
    "Musket": Look((124, 72, 160), (200, 130, 230), (124, 72, 160)),
}


class Sprite:
    """Draws in world units with (0, 0) at the knight's centre, facing right."""

    def __init__(self):
        self.surface = pygame.Surface((CANVAS * DETAIL, CANVAS * DETAIL), pygame.SRCALPHA)

    def point(self, x, y):
        return (x + CANVAS / 2) * DETAIL, (y + CANVAS / 2) * DETAIL

    def box(self, x, y, width, height, color, radius=3):
        """Rounded, outlined box centred on (x, y)."""
        left, top = self.point(x - width / 2, y - height / 2)
        rect = pygame.Rect(left, top, width * DETAIL, height * DETAIL)
        border = 2 * DETAIL
        pygame.draw.rect(self.surface, OUTLINE, rect.inflate(border * 2, border * 2),
                         border_radius=(radius + 2) * DETAIL)
        pygame.draw.rect(self.surface, color, rect, border_radius=radius * DETAIL)

    def beam(self, start, angle, length, thickness, color):
        """Outlined bar from start, along angle."""
        along = math.cos(angle), math.sin(angle)

        def corners(extra):
            half = thickness / 2 + extra
            for distance, side in ((-extra, -half), (length + extra, -half),
                                   (length + extra, half), (-extra, half)):
                yield self.point(start[0] + along[0] * distance - along[1] * side,
                                 start[1] + along[1] * distance + along[0] * side)

        pygame.draw.polygon(self.surface, OUTLINE, list(corners(2)))
        pygame.draw.polygon(self.surface, color, list(corners(0)))


def draw_sword(sprite, swing):
    """swing runs from 0 to 1 during a slash and is None at rest."""
    angle = 0.0 if swing is None else SWING_ARC * (1 - 2 * swing)
    hand = (12, 16) if swing is None else (math.cos(angle) * 20, math.sin(angle) * 20)
    sprite.beam(hand, angle, 34, 5, STEEL)
    guard = (hand[0] + math.cos(angle) * 4 - math.sin(angle) * -7,
             hand[1] + math.sin(angle) * 4 + math.cos(angle) * -7)
    sprite.beam(guard, angle + math.pi / 2, 14, 4, GOLD)


def draw_musket(sprite):
    sprite.beam((-4, 14), 0, 24, 7, WOOD)
    sprite.beam((18, 14), 0, 28, 4, STEEL_DARK)


def draw_shield(sprite, color, raised):
    x, y, width, height = (25, 0, 7, 38) if raised else (10, -20, 18, 7)
    sprite.box(x, y, width, height, color)
    sprite.box(x, y, 5, 5, GOLD, radius=2)


def draw_body(sprite, look):
    sprite.box(-17, 0, 10, 7, look.plume)
    sprite.box(0, 0, 24, 40, look.tunic, radius=8)
    sprite.box(0, 0, 20, 20, STEEL, radius=6)
    sprite.box(7, 0, 3, 12, VISOR, radius=1)


def knight(name, entity):
    """The finished sprite for an entity, rotated and sized for the small surface."""
    look = LOOKS[name]
    sprite = Sprite()
    if entity.weapon.is_ranged:
        draw_musket(sprite)
        draw_body(sprite, look)
    else:
        swinging = entity.swing_time > 0
        draw_body(sprite, look)
        draw_sword(sprite, 1 - entity.swing_time / settings.SLASH_TIME if swinging else None)
    if entity.weapon.has_shield:
        draw_shield(sprite, look.shield, entity.shield_raised)

    rotated = pygame.transform.rotate(sprite.surface, -math.degrees(entity.angle))
    scale = 1 / (DETAIL * settings.PIXEL_SCALE)
    size = round(rotated.get_width() * scale), round(rotated.get_height() * scale)
    return pygame.transform.smoothscale(rotated, size)
