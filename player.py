"""Player input, weapons and velocity tracking."""
import math
from dataclasses import dataclass

import settings
from collision import push_out_of_walls
from entity import Entity


@dataclass
class Command:
    """One frame of player intent, from the keyboard or from a script."""
    aim: tuple
    move_x: float = 0.0
    move_y: float = 0.0
    attack: bool = False
    block: bool = False
    dash: bool = False


class Player(Entity):
    def __init__(self, x, y):
        super().__init__(x, y, settings.PLAYER_HP, settings.PLAYER_MANA,
                         settings.PLAYER_MANA_REGEN)
        self.previous_x, self.previous_y = x, y
        self.weapon_index = 0
        self.cooldowns = [0.0] * len(settings.PLAYER_WEAPONS)

    @property
    def weapon(self):
        return settings.PLAYER_WEAPONS[self.weapon_index]

    def select_weapon(self, index):
        self.weapon_index = index % len(settings.PLAYER_WEAPONS)

    def update(self, dt, command, walls, combat):
        self.face(*command.aim)
        if command.dash:
            self.try_dash(command.move_x, command.move_y)
        length = max(1.0, math.hypot(command.move_x, command.move_y))
        self.move(command.move_x / length * settings.PLAYER_SPEED,
                  command.move_y / length * settings.PLAYER_SPEED, dt)
        push_out_of_walls(self, walls)
        self.track_velocity(dt)

        self.cooldowns = [max(0.0, cooldown - dt) for cooldown in self.cooldowns]
        self.hold_shield(command.block and self.weapon.has_shield)
        if command.attack and not self.shield_raised and self.cooldowns[self.weapon_index] == 0:
            self.cooldowns[self.weapon_index] = self.weapon.cooldown
            if self.weapon.is_ranged:
                combat.shoot(self, command.aim, self.weapon.damage)
            else:
                combat.slash(self, self.weapon.damage)

    def track_velocity(self, dt):
        """Derivative of position: change in position over change in time."""
        self.velocity_x = (self.x - self.previous_x) / dt
        self.velocity_y = (self.y - self.previous_y) / dt
        self.previous_x, self.previous_y = self.x, self.y
