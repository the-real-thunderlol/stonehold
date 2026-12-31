"""Hitboxes, projectiles, damage and blocking."""
import math
from dataclasses import dataclass, field

import settings
from collision import circle_hits_box, line_is_clear


@dataclass
class Hitbox:
    """A sword slash that stays in front of its owner until the swing ends."""
    owner: object
    damage: int
    time_left: float = settings.SLASH_TIME
    already_hit: list = field(default_factory=list)

    @property
    def center(self):
        reach = (self.owner.width + settings.ATTACK_RANGE) / 2
        return (self.owner.x + math.cos(self.owner.angle) * reach,
                self.owner.y + math.sin(self.owner.angle) * reach)


@dataclass
class Projectile:
    owner: object
    damage: int
    x: float
    y: float
    velocity_x: float
    velocity_y: float


class Combat:
    def __init__(self, walls):
        self.walls = walls
        self.hitboxes = []
        self.projectiles = []

    def slash(self, owner, damage):
        owner.swing_time = settings.SLASH_TIME
        self.hitboxes.append(Hitbox(owner, damage))

    def shoot(self, owner, target, damage):
        angle = math.atan2(target[1] - owner.y, target[0] - owner.x)
        direction_x, direction_y = math.cos(angle), math.sin(angle)
        self.projectiles.append(Projectile(
            owner, damage,
            owner.x + direction_x * owner.width / 2,
            owner.y + direction_y * owner.width / 2,
            direction_x * settings.PROJECTILE_SPEED,
            direction_y * settings.PROJECTILE_SPEED))

    def update(self, dt, player, enemies):
        def targets_of(owner):
            return [e for e in enemies if e.alive] if owner is player else [player]

        for hitbox in self.hitboxes:
            for target in targets_of(hitbox.owner):
                if (target not in hitbox.already_hit
                        and circle_hits_box(*hitbox.center, settings.SLASH_RADIUS, target)
                        and line_is_clear(hitbox.owner.position, target.position, self.walls)):
                    hitbox.already_hit.append(target)
                    if not target.blocks_from(*hitbox.owner.position):
                        target.take_damage(hitbox.damage)
            hitbox.time_left -= dt
        self.hitboxes = [h for h in self.hitboxes if h.time_left > 0 and h.owner.alive]

        self.projectiles = [p for p in self.projectiles
                            if self.advance(p, dt, targets_of(p.owner))]

    def advance(self, projectile, dt, targets):
        """Move one projectile. Returns False once it has hit something."""
        start = projectile.x, projectile.y
        projectile.x += projectile.velocity_x * dt
        projectile.y += projectile.velocity_y * dt
        if not line_is_clear(start, (projectile.x, projectile.y), self.walls):
            return False
        for target in targets:
            if circle_hits_box(projectile.x, projectile.y, settings.PROJECTILE_RADIUS, target):
                if not target.blocks_from(*start):
                    target.take_damage(projectile.damage)
                return False
        return True
