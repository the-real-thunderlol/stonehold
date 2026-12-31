"""Overlap tests and push-out. Entities are boxes centred on (x, y)."""
import math

import pygame


def overlaps_wall(entity, wall):
    return (abs(entity.x - wall.centerx) < (entity.width + wall.width) / 2
            and abs(entity.y - wall.centery) < (entity.height + wall.height) / 2)


def push_out_of_walls(entity, walls):
    """Move the entity along the axis of least overlap until it is free."""
    for _ in range(3):
        hits = [wall for wall in walls if overlaps_wall(entity, wall)]
        if not hits:
            return
        for wall in hits:
            gap_x, gap_y = entity.x - wall.centerx, entity.y - wall.centery
            overlap_x = (entity.width + wall.width) / 2 - abs(gap_x)
            overlap_y = (entity.height + wall.height) / 2 - abs(gap_y)
            if min(overlap_x, overlap_y) <= 0:
                continue
            if overlap_x < overlap_y:
                entity.x += math.copysign(overlap_x, gap_x)
            else:
                entity.y += math.copysign(overlap_y, gap_y)


def push_out_of_bodies(entity, bodies):
    """Keep the entity at least one body width away from each other body."""
    for body in bodies:
        gap_x, gap_y = entity.x - body.x, entity.y - body.y
        gap = math.hypot(gap_x, gap_y)
        overlap = (entity.width + body.width) / 2 - gap
        if overlap > 0 and gap > 0:
            entity.x += gap_x / gap * overlap
            entity.y += gap_y / gap * overlap


def circle_hits_box(x, y, radius, entity):
    nearest_x = pygame.math.clamp(x, entity.x - entity.width / 2, entity.x + entity.width / 2)
    nearest_y = pygame.math.clamp(y, entity.y - entity.height / 2, entity.y + entity.height / 2)
    return math.hypot(x - nearest_x, y - nearest_y) < radius


def line_is_clear(start, end, walls, radius=0):
    """True when something of the given radius can travel from start to end."""
    return not any(wall.inflate(radius * 2, radius * 2).clipline(start, end) for wall in walls)
