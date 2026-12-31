"""Draws UI shapes and text at the window's real resolution.

Callers use layout units (the arena is 1200 x 720). Everything is scaled before it is
drawn, never after, so text and lines stay sharp at any window size.
"""
import pygame

FONTS = "consolas,menlo"  # Windows, then Mac


class Painter:
    def __init__(self, surface, scale):
        self.surface = surface
        self.scale = scale
        self.fonts = {}

    def length(self, value):
        return max(1, round(value * self.scale))

    def point(self, position):
        return round(position[0] * self.scale), round(position[1] * self.scale)

    def rect(self, box):
        left, top = self.point(box[:2])
        right, bottom = self.point((box[0] + box[2], box[1] + box[3]))
        return pygame.Rect(left, top, right - left, bottom - top)

    def text(self, message, position, color, size, bold=False, anchor="topleft"):
        if (size, bold) not in self.fonts:
            self.fonts[size, bold] = pygame.font.SysFont(FONTS, self.length(size), bold=bold)
        image = self.fonts[size, bold].render(message, True, color)
        self.surface.blit(image, image.get_rect(**{anchor: self.point(position)}))

    def box(self, box, color, radius=0):
        """Filled box. A color with a fourth value is drawn translucent."""
        rect = self.rect(box)
        corner = round(radius * self.scale)
        if len(color) == 3:
            pygame.draw.rect(self.surface, color, rect, border_radius=corner)
            return
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(layer, color, layer.get_rect(), border_radius=corner)
        self.surface.blit(layer, rect)

    def outline(self, box, color, width, radius):
        pygame.draw.rect(self.surface, color, self.rect(box), self.length(width),
                         border_radius=self.length(radius))

    def line(self, start, end, color, width=1):
        pygame.draw.line(self.surface, color, self.point(start), self.point(end),
                         self.length(width))

    def lines(self, points, color, width):
        pygame.draw.lines(self.surface, color, False, [self.point(p) for p in points],
                          self.length(width))

    def dot(self, center, radius, color):
        pygame.draw.circle(self.surface, color, self.point(center), self.length(radius))

    def ring(self, center, radius, color, width):
        pygame.draw.circle(self.surface, color, self.point(center), self.length(radius),
                           self.length(width))
