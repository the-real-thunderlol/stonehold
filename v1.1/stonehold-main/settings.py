"""All constants. Distances are world pixels, times are seconds."""
from dataclasses import dataclass

# Display
WORLD_WIDTH, WORLD_HEIGHT = 1200, 720
SIDEBAR_WIDTH = 360         # enemy specs and live graphs, right of the arena
PIXEL_SCALE = 2  # world pixels per pixel of the small off-screen surface
FPS = 60
MIN_DT, MAX_DT = 0.001, 1 / 30
SLOW_MOTION = 0.3           # game speed while slow motion is held
GRAPH_SECONDS = 10          # time span shown by the live graphs

# Arena walls: (left, top, width, height)
WALLS = (
    (0, 0, WORLD_WIDTH, 20),
    (0, WORLD_HEIGHT - 20, WORLD_WIDTH, 20),
    (0, 0, 20, WORLD_HEIGHT),
    (WORLD_WIDTH - 20, 0, 20, WORLD_HEIGHT),
    (240, 140, 40, 200),
    (240, 480, 200, 40),
    (540, 300, 120, 120),
    (760, 140, 200, 40),
    (920, 380, 40, 200),
)

# Shared entity values
ENTITY_SIZE = 36
DASH_SPEED = 600
DASH_TIME = 0.15
DASH_COST = 30
SHIELD_DRAIN = 25           # mana per second while raised
SHIELD_RAISE_MANA = 15      # mana needed to raise a lowered shield
SHIELD_HALF_ANGLE = 1.05    # radians either side of facing that count as frontal

# Player
PLAYER_SPAWN = (120, 600)
PLAYER_SPEED = 190
PLAYER_HP = 200
PLAYER_MANA = 100
PLAYER_MANA_REGEN = 12

# Enemy movement
ENEMY_MAX_SPEED = 200       # s_max
HALF_SPEED_DISTANCE = 140   # k
PREDICTION_TIME = 0.5
GRID_CELL = 20
ROUTE_REFRESH = 0.3
NODE_ARRIVAL_RADIUS = 30

# Enemy dash: used when dD/dt shows the enemy is not closing in fast enough
DASH_MIN_DISTANCE, DASH_MAX_DISTANCE = 110, 320
DASH_CLOSING_RATE = -40

SHIELD_TRIGGER_DISTANCE = 160

# Attack score S(d) = a*d - b*d^2, best distance d* = a / 2b.
# The melee a is calibrated so that d* equals attack_range + width / 2.
ATTACK_RANGE = 30
MELEE_ACCURACY_LOSS = 0.01                                                    # b
MELEE_SAFETY_GAIN = 2 * MELEE_ACCURACY_LOSS * (ATTACK_RANGE + ENTITY_SIZE / 2)  # a
MELEE_TOLERANCE = 35
MUSKET_ACCURACY_LOSS = 0.001                                                  # b
MUSKET_SAFETY_GAIN = 0.52                                                     # a

SLASH_RADIUS = 30
SLASH_TIME = 0.25
PROJECTILE_SPEED = 520
PROJECTILE_RADIUS = 5

# Healing item: used when H - (average damage rate * horizon) drops below the safe level
HEAL_AMOUNT = 40
HEAL_TIME = 2.0             # the item restores its HP gradually over this time
DAMAGE_WINDOW = 2.0
HEAL_HORIZON = 3.0
SAFE_HP_FRACTION = 0.5      # the danger level


@dataclass(frozen=True)
class Weapon:
    name: str
    damage: int
    cooldown: float
    has_shield: bool = False
    is_ranged: bool = False


SWORD_AND_SHIELD = Weapon("Sword + Shield", 20, 0.55, has_shield=True)
SWORD = Weapon("Sword", 30, 0.38)
MUSKET = Weapon("Musket", 45, 1.6, is_ranged=True)
PLAYER_WEAPONS = (SWORD_AND_SHIELD, SWORD, MUSKET)

WALKER_WEAPON = Weapon("Sword", 10, 1.0)
SHIELDER_WEAPON = Weapon("Sword + Shield", 9, 1.0, has_shield=True)
MUSKETEER_WEAPON = Weapon("Musket", 18, 2.0, is_ranged=True)
