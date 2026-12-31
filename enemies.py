"""Walker, shielder and musket knights."""
import settings
import pursuit
from collision import line_is_clear, push_out_of_bodies, push_out_of_walls
from entity import Entity


class Enemy(Entity):
    """The shared pipeline. Subclasses set the values and choose abilities."""
    name = ""
    weapon = None
    max_hp = 100
    max_mana = 0
    mana_regen = 0
    safety_gain = settings.MELEE_SAFETY_GAIN
    accuracy_loss = settings.MELEE_ACCURACY_LOSS
    attack_tolerance = settings.MELEE_TOLERANCE

    def __init__(self, x, y, prediction_time=settings.PREDICTION_TIME):
        super().__init__(x, y, self.max_hp, self.max_mana, self.mana_regen)
        self.prediction_time = prediction_time
        self.attack_distance = pursuit.best_attack_distance(self.safety_gain, self.accuracy_loss)
        self.predicted = self.target = self.position
        self.route = []
        self.path_node = 0
        self.route_timer = 0.0
        self.attack_timer = self.weapon.cooldown
        self.closing_rate = 0.0
        self.speed = 0.0
        self.speed_distance = 0.0  # the d currently fed to s(d)
        self.sees_player = False
        self.clear_attack = False  # no wall between this enemy's attack and the player
        self.has_healing_item = True
        self.healing_left = 0.0
        self.forecast = pursuit.HealthForecast()
        self.state = "Pursue"

    def update(self, dt, player, bodies, walls, grid, combat):
        self.state = "Pursue"
        self.predicted = pursuit.predict_position(
            player.x, player.y, player.velocity_x, player.velocity_y, self.prediction_time)
        self.follow_route(dt, grid)
        self.sees_player = line_is_clear(self.position, player.position, walls)
        self.use_abilities(player)

        start_x, start_y = self.position
        self.speed_distance = self.pursuit_distance(player)
        self.speed = pursuit.approach_speed(self.speed_distance)
        self.move(*pursuit.velocity_toward(self.position, self.target, self.speed), dt)
        push_out_of_bodies(self, bodies)
        push_out_of_walls(self, walls)
        self.velocity_x = (self.x - start_x) / dt
        self.velocity_y = (self.y - start_y) / dt
        self.closing_rate = pursuit.closing_rate(self, player)

        self.face(player.x, player.y)
        self.attack_timer = max(0.0, self.attack_timer - dt)
        self.clear_attack = self.attack_path_is_clear(player, walls)
        distance_error = abs(self.distance_to(player) - self.attack_distance)
        if distance_error < self.attack_tolerance:
            if self.attack_timer == 0 and self.clear_attack:
                self.attack_timer = self.weapon.cooldown
                self.attack(player, combat)
            elif not self.clear_attack and self.state == "Pursue":
                self.state = "Blocked"
        if self.swing_time > 0:
            self.state = "Attack"

    def follow_route(self, dt, grid):
        self.route_timer -= dt
        if self.route_timer <= 0:
            self.route_timer = settings.ROUTE_REFRESH
            self.route = grid.find_route(self.position, self.predicted)
            self.path_node = 0
        if not self.route:
            self.target = self.predicted
            return
        gap_x = self.route[self.path_node][0] - self.x
        gap_y = self.route[self.path_node][1] - self.y
        near = gap_x ** 2 + gap_y ** 2 < settings.NODE_ARRIVAL_RADIUS ** 2
        if near and self.path_node < len(self.route) - 1:
            self.path_node += 1
        self.target = self.route[self.path_node]

    def pursuit_distance(self, player):
        """The distance d fed to the speed curve s(d)."""
        return self.distance_to(player)

    def use_abilities(self, player):
        pass

    def dash_if_losing_ground(self, player):
        in_range = (settings.DASH_MIN_DISTANCE < self.distance_to(player)
                    < settings.DASH_MAX_DISTANCE)
        if in_range and self.sees_player and self.closing_rate > settings.DASH_CLOSING_RATE:
            self.try_dash(self.target[0] - self.x, self.target[1] - self.y)
        if self.dashing:
            self.state = "Dash"

    def attack_path_is_clear(self, player, walls):
        return line_is_clear(self.position, player.position, walls)

    def attack(self, player, combat):
        combat.slash(self, self.weapon.damage)

    def update_health(self, dt):
        """Integrate recent damage, then decide whether to use the healing item."""
        self.forecast.record(self.frame_damage, dt)
        if not self.alive:
            return
        if self.has_healing_item and self.wants_to_heal(dt):
            self.has_healing_item = False
            self.healing_left = settings.HEAL_AMOUNT
        if self.healing_left > 0:
            step = min(self.healing_left, settings.HEAL_AMOUNT / settings.HEAL_TIME * dt)
            self.healing_left -= step
            self.hp = min(self.max_hp, self.hp + step)
            self.state = "Heal"

    def wants_to_heal(self, dt):
        """True when the projected HP falls below the safe level."""
        return (self.forecast.projected_hp(self.hp)
                < settings.SAFE_HP_FRACTION * self.max_hp)


class Walker(Enemy):
    name = "Walker"
    weapon = settings.WALKER_WEAPON
    max_hp = 100
    max_mana = 60
    mana_regen = 10

    def use_abilities(self, player):
        self.dash_if_losing_ground(player)


class Shielder(Enemy):
    name = "Shielder"
    weapon = settings.SHIELDER_WEAPON
    max_hp = 120
    max_mana = 60
    mana_regen = 10

    def use_abilities(self, player):
        close = self.distance_to(player) < settings.SHIELD_TRIGGER_DISTANCE
        self.hold_shield(close and self.sees_player and self.attack_timer > 0)
        if self.shield_raised:
            self.state = "Shield"
        else:
            self.dash_if_losing_ground(player)


class Musketeer(Enemy):
    name = "Musket"
    weapon = settings.MUSKETEER_WEAPON
    max_hp = 70
    safety_gain = settings.MUSKET_SAFETY_GAIN
    accuracy_loss = settings.MUSKET_ACCURACY_LOSS
    # d* = a / 2b, so a tolerance of d* means "fire while the score S(d) is positive".
    attack_tolerance = pursuit.best_attack_distance(safety_gain, accuracy_loss)

    def pursuit_distance(self, player):
        """With a clear shot, s(d) brings the knight to rest at d* instead of at the player."""
        distance = self.distance_to(player)
        if not self.clear_attack:
            return distance
        self.state = "Aim"
        return max(0.0, distance - self.attack_distance)

    def aim_point(self, player):
        """The tangent line prediction for the moment the bullet arrives."""
        travel_time = self.distance_to(player) / settings.PROJECTILE_SPEED
        return pursuit.predict_position(
            player.x, player.y, player.velocity_x, player.velocity_y, travel_time)

    def attack_path_is_clear(self, player, walls):
        """The bullet, with its full width, must reach the player and the aim point."""
        return all(line_is_clear(self.position, end, walls, settings.PROJECTILE_RADIUS)
                   for end in (player.position, self.aim_point(player)))

    def attack(self, player, combat):
        combat.shoot(self, self.aim_point(player), self.weapon.damage)
