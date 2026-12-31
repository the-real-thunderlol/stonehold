"""World drawing and the pixelation pass."""
import pygame

import settings
from sprites import knight

FLOOR = (74, 78, 88)
FLOOR_ALTERNATE = (69, 73, 83)
FLOOR_LINE = (60, 63, 73)
WALL_TOP = (142, 134, 124)
WALL_SIDE = (92, 84, 80)
WALL_OUTLINE = (34, 30, 36)
SHADOW = (50, 52, 62)
BULLET = (255, 220, 120)
TILE = 60


def to_small(value):
    return round(value / settings.PIXEL_SCALE)


class Renderer:
    def __init__(self, walls):
        self.small = pygame.Surface((to_small(settings.WORLD_WIDTH),
                                     to_small(settings.WORLD_HEIGHT)))
        self.arena = self.small.copy()
        self.draw_arena(walls)

    def draw_arena(self, walls):
        tile = to_small(TILE)
        for column in range(settings.WORLD_WIDTH // TILE):
            for row in range(settings.WORLD_HEIGHT // TILE):
                rect = pygame.Rect(column * tile, row * tile, tile, tile)
                color = FLOOR if (column + row) % 2 else FLOOR_ALTERNATE
                pygame.draw.rect(self.arena, color, rect)
                pygame.draw.rect(self.arena, FLOOR_LINE, rect, 1)
        for wall in walls:
            left, top = to_small(wall.left), to_small(wall.top)
            rect = pygame.Rect(left, top, to_small(wall.right) - left, to_small(wall.bottom) - top)
            pygame.draw.rect(self.arena, WALL_SIDE, rect)
            pygame.draw.rect(self.arena, WALL_TOP, (rect.x, rect.y, rect.width, rect.height - 3))
            pygame.draw.rect(self.arena, WALL_OUTLINE, rect, 1)

    def draw(self, arena_view, world):
        self.small.blit(self.arena, (0, 0))
        for enemy in world.living_enemies:
            self.draw_knight(enemy.name, enemy)
        self.draw_knight("Player", world.player)
        for bullet in world.combat.projectiles:
            pygame.draw.circle(self.small, BULLET, (to_small(bullet.x), to_small(bullet.y)), 2)
        pygame.transform.scale(self.small, arena_view.get_size(), arena_view)

    def draw_knight(self, name, entity):
        center = to_small(entity.x), to_small(entity.y)
        shadow = pygame.Rect(0, 0, to_small(entity.width * 1.3), to_small(entity.height * 1.3))
        shadow.center = center[0] + 1, center[1] + 2
        pygame.draw.ellipse(self.small, SHADOW, shadow)
        sprite = knight(name, entity)
        self.small.blit(sprite, sprite.get_rect(center=center))
