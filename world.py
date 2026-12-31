"""One round of the simulation, independent of the window and the keyboard."""
import pygame

import settings
from combat import Combat
from enemies import Musketeer, Shielder, Walker
from pathfinding import Grid
from player import Player


class World:
    def __init__(self, player, enemies, walls=settings.WALLS):
        self.walls = [pygame.Rect(wall) for wall in walls]
        self.grid = Grid(self.walls)
        self.combat = Combat(self.walls)
        self.player = player
        self.enemies = enemies
        self.updated_enemies = []  # alive at the start of the latest frame
        self.time = 0.0

    @classmethod
    def new_round(cls):
        return cls(Player(*settings.PLAYER_SPAWN),
                   [Walker(1080, 120), Shielder(1080, 640), Musketeer(660, 80)])

    @property
    def living_enemies(self):
        return [enemy for enemy in self.enemies if enemy.alive]

    @property
    def finished(self):
        return not self.player.alive or not self.living_enemies

    def update(self, dt, command):
        self.time += dt
        self.player.update(dt, command, self.walls, self.combat)
        living = self.updated_enemies = self.living_enemies
        for enemy in living:
            bodies = [self.player] + [other for other in living if other is not enemy]
            enemy.update(dt, self.player, bodies, self.walls, self.grid, self.combat)
        self.combat.update(dt, self.player, self.enemies)
        for enemy in living:
            enemy.update_health(dt)
        for entity in (self.player, *living):
            entity.update_resources(dt)
            entity.frame_damage = 0.0
