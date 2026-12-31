"""Attributes and abilities shared by the player and every enemy."""
import math

import settings


class Entity:
    def __init__(self, x, y, max_hp, max_mana, mana_regen):
        self.x, self.y = x, y
        self.width = self.height = settings.ENTITY_SIZE
        self.angle = 0.0
        self.hp = self.max_hp = max_hp
        self.mana = self.max_mana = max_mana
        self.mana_regen = mana_regen
        self.velocity_x = self.velocity_y = 0.0
        self.shield_raised = False
        self.dash_time = 0.0
        self.dash_direction = (0.0, 0.0)
        self.swing_time = 0.0
        self.frame_damage = 0.0

    @property
    def position(self):
        return self.x, self.y

    @property
    def alive(self):
        return self.hp > 0

    @property
    def dashing(self):
        return self.dash_time > 0

    @property
    def can_dash(self):
        return not self.dashing and self.mana >= settings.DASH_COST

    def distance_to(self, other):
        return math.dist(self.position, other.position)

    def face(self, x, y):
        self.angle = math.atan2(y - self.y, x - self.x)

    def try_dash(self, direction_x, direction_y):
        length = math.hypot(direction_x, direction_y)
        if self.can_dash and length > 0:
            self.mana -= settings.DASH_COST
            self.dash_time = settings.DASH_TIME
            self.dash_direction = (direction_x / length, direction_y / length)

    def move(self, velocity_x, velocity_y, dt):
        """Advance the position. An active dash overrides the given velocity."""
        if self.dashing:
            velocity_x = self.dash_direction[0] * settings.DASH_SPEED
            velocity_y = self.dash_direction[1] * settings.DASH_SPEED
            self.dash_time -= dt
        self.x += velocity_x * dt
        self.y += velocity_y * dt

    def hold_shield(self, wanted):
        needed = 0 if self.shield_raised else settings.SHIELD_RAISE_MANA
        self.shield_raised = wanted and self.swing_time <= 0 and self.mana > needed

    def blocks_from(self, x, y):
        """True when a raised shield faces an attack coming from (x, y)."""
        if not self.shield_raised:
            return False
        difference = math.atan2(y - self.y, x - self.x) - self.angle
        difference = math.atan2(math.sin(difference), math.cos(difference))
        return abs(difference) <= settings.SHIELD_HALF_ANGLE

    def take_damage(self, amount):
        amount = min(amount, self.hp)
        self.hp -= amount
        self.frame_damage += amount

    def update_resources(self, dt):
        self.swing_time = max(0.0, self.swing_time - dt)
        if self.shield_raised:
            self.mana = max(0.0, self.mana - settings.SHIELD_DRAIN * dt)
            self.shield_raised = self.mana > 0
        else:
            self.mana = min(self.max_mana, self.mana + self.mana_regen * dt)
