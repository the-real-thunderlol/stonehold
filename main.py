"""Game loop."""
import ctypes
import sys

import pygame

import settings
from analysis import Recorder
from painter import Painter
from player import Command
from render import Renderer
from sidebar import Sidebar
from ui import UI, enemy_under
from world import World

WEAPON_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3)
DASH_KEY = pygame.K_q
BLOCK_KEY = pygame.K_e
PAUSE_KEY = pygame.K_SPACE
RIGHT_BUTTON = 3
LAYOUT_WIDTH = settings.WORLD_WIDTH + settings.SIDEBAR_WIDTH
LAYOUT_HEIGHT = settings.WORLD_HEIGHT
TITLE_BAR_ROOM = 80


def use_real_pixels():
    """Stop Windows from stretching the window, which would blur the UI."""
    if sys.platform == "win32":
        ctypes.windll.user32.SetProcessDPIAware()


def window_scale():
    """Window pixels per layout unit, chosen so that the window fills the desktop."""
    desktop_width, desktop_height = pygame.display.get_desktop_sizes()[0]
    return min(desktop_width / LAYOUT_WIDTH, (desktop_height - TITLE_BAR_ROOM) / LAYOUT_HEIGHT)


class Game:
    def __init__(self):
        use_real_pixels()
        pygame.init()
        self.scale = window_scale()
        width, height = round(LAYOUT_WIDTH * self.scale), round(LAYOUT_HEIGHT * self.scale)
        self.window = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Smarter Game NPCs")
        arena_width = round(settings.WORLD_WIDTH * self.scale)
        self.arena_view = self.window.subsurface((0, 0, arena_width, height))
        side_view = self.window.subsurface((arena_width, 0, width - arena_width, height))
        self.ui = UI(Painter(self.arena_view, self.scale))
        self.sidebar = Sidebar(Painter(side_view, self.scale))
        self.start_round()
        self.renderer = Renderer(self.world.walls)
        self.screen = "start"

    def start_round(self):
        self.world = World.new_round()
        self.recorder = Recorder()
        self.selected = None
        self.paused = False
        self.screen = "playing"

    def window_to_world(self, position):
        return position[0] / self.scale, position[1] / self.scale

    def handle_events(self):
        """Returns (keep running, dash pressed)."""
        dash = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False, dash
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and self.screen != "playing":
                    self.start_round()
                elif event.key == PAUSE_KEY and self.screen == "playing":
                    self.paused = not self.paused
                elif event.key == DASH_KEY:
                    dash = True
                elif event.key in WEAPON_KEYS:
                    self.world.player.select_weapon(WEAPON_KEYS.index(event.key))
            elif event.type == pygame.MOUSEWHEEL:
                self.world.player.select_weapon(self.world.player.weapon_index - event.y)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == RIGHT_BUTTON:
                clicked = enemy_under(self.window_to_world(event.pos), self.world.living_enemies)
                self.selected = clicked or self.selected
        return True, dash

    def update(self, dt, dash):
        keys = pygame.key.get_pressed()
        left_button, _, right_button = pygame.mouse.get_pressed()
        if right_button or keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]:
            dt *= settings.SLOW_MOTION
        self.world.update(dt, Command(
            aim=self.window_to_world(pygame.mouse.get_pos()),
            move_x=keys[pygame.K_d] - keys[pygame.K_a],
            move_y=keys[pygame.K_s] - keys[pygame.K_w],
            attack=left_button,
            block=keys[BLOCK_KEY],
            dash=dash,
        ))
        self.recorder.record(self.world)
        if self.world.finished:
            self.recorder.save("last_round.csv")
            self.screen = "over"

    def draw(self):
        self.renderer.draw(self.arena_view, self.world)
        self.sidebar.draw(self.selected, self.recorder)
        if self.screen == "start":
            self.ui.draw_screen("SMARTER GAME NPCS", "Press Enter to start", show_controls=True)
        else:
            self.ui.draw_hud(self.world)
            if self.selected and self.selected.alive:
                self.ui.draw_overlay(self.selected)
            if self.screen == "over":
                title = "VICTORY" if self.world.player.alive else "GAME OVER"
                self.ui.draw_screen(title, "Press Enter to restart")
        pygame.display.flip()

    def run(self):
        clock = pygame.time.Clock()
        while True:
            dt = min(max(clock.tick(settings.FPS) / 1000, settings.MIN_DT), settings.MAX_DT)
            running, dash = self.handle_events()
            if not running:
                pygame.quit()
                return
            if self.screen == "playing" and not self.paused:
                self.update(dt, dash)
            self.draw()


if __name__ == "__main__":
    Game().run()
