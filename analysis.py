"""Logging of D(t) and H(t), and the experiments that compare the enemy decisions.

Run this file directly to produce every plot and results table.
"""
import csv
import math
import random
import sys
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path
from statistics import mean

import pursuit
import settings
from enemies import Musketeer, Walker
from pathfinding import Grid
from player import Command, Player
from world import World


def base_folder():
    """Where output/ goes: beside the source, or beside the compiled game."""
    if not getattr(sys, "frozen", False):
        return Path(__file__).parent
    if sys.platform == "darwin":
        return Path.home() / "SmarterGameNPCs"  # a Mac app cannot write inside itself
    return Path(sys.executable).parent


OUTPUT_FOLDER = base_folder() / "output"
STEP = 1 / settings.FPS
DURATION = 20
WALK_FRACTION = 0.6      # scripted player speed as a fraction of full speed
FIGHT_BACK_DISTANCE = 75
ENEMY_SPAWN = (1080, 340)

# Each scripted player walks these points in a loop, identically for both NPCs.
SCENARIOS = {
    "Crossing": ((480, 100), (480, 620)),
    "Loop": ((340, 240), (860, 240), (860, 560), (340, 560)),
    "Zigzag": ((340, 240), (480, 440), (620, 240), (720, 560), (480, 580)),
}
NPCS = {"Predictive": settings.PREDICTION_TIME, "Basic": 0.0}
COLORS = {"Predictive": "#1f6fd6", "Basic": "#d6562b"}

# Attack distance experiment: a musket duel at a fixed distance in an arena without inner walls.
OPEN_ARENA = settings.WALLS[:4]
DUEL_DISTANCES = range(60, 501, 40)
DUEL_TRIALS = 20
DUEL_ENEMY = (100, 360)
DUEL_HP = 1_000_000          # high enough that no duel ends early
DODGE_INTERVAL = 0.8         # average seconds between the player's changes of direction
AIM_ERROR = math.radians(5)  # standard deviation of the player's aim

# Healing experiment
HEALING_TRIALS = 40
HEALING_DURATION = 60
RANDOM_HEAL_RATE = 0.2       # average uses per second for the random policy


class Recorder:
    """Per-frame log of every enemy, up to and including the frame it dies."""
    FIELDS = ("time", "enemy", "D", "dD_dt", "H", "clear_attack")

    def __init__(self):
        self.rows = []
        self.rows_of = defaultdict(list)  # the same rows, grouped by enemy name

    def record(self, world):
        for enemy in world.updated_enemies:
            row = (world.time, enemy.name, enemy.distance_to(world.player),
                   enemy.closing_rate, enemy.hp, enemy.clear_attack)
            self.rows.append(row)
            self.rows_of[enemy.name].append(row)

    def recent(self, name, seconds):
        """The rows of one enemy from the last few seconds of its log."""
        rows = self.rows_of[name]
        if not rows:
            return []
        return rows[bisect_left(rows, (rows[-1][0] - seconds,)):]

    def column(self, field):
        index = self.FIELDS.index(field)
        return [row[index] for row in self.rows]

    def save(self, filename):
        OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_FOLDER / filename, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(self.FIELDS)
            writer.writerows(self.rows)


def run_chase(waypoints, enemy, duration=DURATION):
    """Simulate one enemy against the scripted player and return its log and catch time."""
    player = Player(*waypoints[0])
    player.hp = player.max_hp = math.inf  # the round must not end early
    world = World(player, [enemy])
    recorder = Recorder()
    catch_time = None
    goal = 1
    while world.time < duration and enemy.alive:
        if math.dist(player.position, waypoints[goal]) < 5:
            goal = (goal + 1) % len(waypoints)
        gap_x, gap_y = waypoints[goal][0] - player.x, waypoints[goal][1] - player.y
        gap = max(1, math.hypot(gap_x, gap_y))
        distance = enemy.distance_to(player)
        world.update(STEP, Command(
            aim=enemy.position,
            move_x=gap_x / gap * WALK_FRACTION,
            move_y=gap_y / gap * WALK_FRACTION,
            attack=distance < FIGHT_BACK_DISTANCE))
        recorder.record(world)
        in_reach = enemy.distance_to(player) < enemy.attack_distance + enemy.attack_tolerance
        if catch_time is None and in_reach and enemy.sees_player:
            catch_time = world.time
    return recorder, catch_time


def run_duel(distance, seed):
    """Musket duel at a fixed distance. Returns the damage dealt and taken by the enemy.

    The player circles the enemy, changes direction at random and shoots back with
    imperfect aim. S(d) is not used, so the result is an independent check of d*.
    """
    rng = random.Random(seed)
    enemy = Musketeer(*DUEL_ENEMY)
    enemy.attack_distance = distance
    enemy.has_healing_item = False
    player = Player(enemy.x + distance, enemy.y)
    player.select_weapon(settings.PLAYER_WEAPONS.index(settings.MUSKET))
    for entity in (player, enemy):
        entity.hp = entity.max_hp = DUEL_HP
    world = World(player, [enemy], OPEN_ARENA)
    widest_angle = min(1.4, math.asin(min(1, 300 / distance)))
    direction = rng.choice((-1, 1))
    while world.time < DURATION:
        angle = math.atan2(player.y - enemy.y, player.x - enemy.x)
        if rng.random() < STEP / DODGE_INTERVAL:
            direction = -direction
        if abs(angle) > widest_angle:
            direction = -math.copysign(1, angle)
        angle += direction * settings.PLAYER_SPEED * STEP / distance
        gap_x = enemy.x + math.cos(angle) * distance - player.x
        gap_y = enemy.y + math.sin(angle) * distance - player.y
        gap = math.hypot(gap_x, gap_y)
        aim = (math.atan2(enemy.y - player.y, enemy.x - player.x)
               + rng.gauss(0, AIM_ERROR))
        world.update(STEP, Command(
            aim=(player.x + math.cos(aim) * distance, player.y + math.sin(aim) * distance),
            move_x=gap_x / gap,
            move_y=gap_y / gap,
            attack=True))
    return DUEL_HP - player.hp, enemy.forecast.total_damage


class RandomHealingWalker(Walker):
    """Uses its item at a random moment, like the usual game AI."""

    def __init__(self, x, y, seed):
        super().__init__(x, y)
        self.rng = random.Random(seed)

    def wants_to_heal(self, dt):
        return self.rng.random() < RANDOM_HEAL_RATE * dt


class NoHealingWalker(Walker):
    def wants_to_heal(self, dt):
        return False


def compare_healing():
    """Survival time of each healing policy over the same set of random player paths."""
    free_cells = sorted(World.new_round().grid.free)
    survival = {"Smart": [], "Random": [], "None": []}
    for seed in range(HEALING_TRIALS):
        rng = random.Random(seed)
        points = [Grid.cell_center(cell) for cell in rng.sample(free_cells, 6)]
        spawn, waypoints = points[0], points[1:]
        for policy, enemy in (("Smart", Walker(*spawn)),
                              ("Random", RandomHealingWalker(*spawn, seed)),
                              ("None", NoHealingWalker(*spawn))):
            recorder, _ = run_chase(waypoints, enemy, HEALING_DURATION)
            survival[policy].append(recorder.column("time")[-1])
    return survival


def plot_attack_distance(results, best_distance):
    pyplot = load_pyplot()
    figure, axis = pyplot.subplots(figsize=(9, 5), layout="constrained")
    series = (("Damage dealt", "#2a9d5c", [dealt for dealt, _ in results.values()]),
              ("Damage taken", COLORS["Basic"], [taken for _, taken in results.values()]),
              ("Dealt - taken", COLORS["Predictive"],
               [dealt - taken for dealt, taken in results.values()]))
    for label, color, values in series:
        axis.plot(list(results), values, color=color, marker="o", label=label)
    axis.axvline(best_distance, color="#555555", linestyle="--",
                 label=f"d* = a / 2b = {best_distance:.0f}")
    axis.set_xlabel("Attack distance d")
    axis.set_ylabel(f"Average damage in {DURATION} s")
    axis.grid(alpha=0.3)
    axis.legend()
    figure.savefig(OUTPUT_FOLDER / "attack_distance.png", dpi=150)
    pyplot.close(figure)


def plot_healing(survival):
    pyplot = load_pyplot()
    figure, axis = pyplot.subplots(figsize=(7, 5), layout="constrained")
    averages = [mean(times) for times in survival.values()]
    bars = axis.bar(list(survival), averages, color=COLORS["Predictive"], width=0.55)
    axis.bar_label(bars, fmt="%.1f s")
    axis.set_xlabel("Healing item use")
    axis.set_ylabel("Average survival time (s)")
    figure.savefig(OUTPUT_FOLDER / "healing.png", dpi=150)
    pyplot.close(figure)


def load_pyplot():
    """Imported on demand so that starting the game does not wait for matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot
    return pyplot


def plot(results, field, label, filename):
    pyplot = load_pyplot()
    figure, axes = pyplot.subplots(len(results), 1, figsize=(9, 9), sharex=True,
                                   layout="constrained")
    for axis, (scenario, runs) in zip(axes, results.items()):
        for npc, (recorder, _) in runs.items():
            axis.plot(recorder.column("time"), recorder.column(field),
                      color=COLORS[npc], label=npc)
        axis.set_title(scenario)
        axis.set_ylabel(label)
        axis.set_ylim(bottom=0)
        axis.grid(alpha=0.3)
    axes[0].legend()
    axes[-1].set_xlabel("Time t (s)")
    figure.savefig(OUTPUT_FOLDER / filename, dpi=150)
    pyplot.close(figure)


def report_prediction():
    results = {
        scenario: {npc: run_chase(waypoints, Walker(*ENEMY_SPAWN, time))
                   for npc, time in NPCS.items()}
        for scenario, waypoints in SCENARIOS.items()
    }
    print(f"{'Scenario':<10}{'NPC':<12}{'Catch time':>11}{'Mean D':>9}")
    for scenario, runs in results.items():
        for npc, (recorder, catch_time) in runs.items():
            recorder.save(f"{scenario}_{npc}.csv".lower())
            caught = "never" if catch_time is None else f"{catch_time:.2f} s"
            print(f"{scenario:<10}{npc:<12}{caught:>11}{mean(recorder.column('D')):>9.1f}")
    plot(results, "D", "Distance D(t)", "distance.png")
    plot(results, "H", "Health H(t)", "health.png")


def report_attack_distance():
    print(f"\n{'Distance':<10}{'Dealt':>8}{'Taken':>8}{'Score':>8}")
    results = {}
    for distance in DUEL_DISTANCES:
        duels = [run_duel(distance, seed) for seed in range(DUEL_TRIALS)]
        dealt, taken = (mean(values) for values in zip(*duels))
        results[distance] = dealt, taken
        print(f"{distance:<10}{dealt:>8.0f}{taken:>8.0f}{dealt - taken:>8.0f}")
    best_distance = pursuit.best_attack_distance(Musketeer.safety_gain, Musketeer.accuracy_loss)
    best_tested = max(results, key=lambda distance: results[distance][0] - results[distance][1])
    print(f"Best tested score at {best_tested}, d* from the derivative {best_distance:.0f}")
    plot_attack_distance(results, best_distance)


def report_healing():
    survival = compare_healing()
    print(f"\n{'Healing':<10}{'Average survival':>17}")
    for policy, times in survival.items():
        print(f"{policy:<10}{mean(times):>15.2f} s")
    plot_healing(survival)


def main():
    report_prediction()
    report_attack_distance()
    report_healing()


if __name__ == "__main__":
    main()
