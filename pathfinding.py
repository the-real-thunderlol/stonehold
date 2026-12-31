"""Route grid and A* search."""
import heapq
import math

from settings import ENTITY_SIZE, GRID_CELL, WORLD_HEIGHT, WORLD_WIDTH

DIAGONAL = math.sqrt(2)
STRAIGHT_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAGONAL_STEPS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


class Grid:
    def __init__(self, walls):
        self.columns = WORLD_WIDTH // GRID_CELL
        self.rows = WORLD_HEIGHT // GRID_CELL
        padded = [wall.inflate(ENTITY_SIZE, ENTITY_SIZE) for wall in walls]
        self.free = {
            (column, row)
            for column in range(self.columns)
            for row in range(self.rows)
            if not any(wall.collidepoint(self.cell_center((column, row))) for wall in padded)
        }

    @staticmethod
    def cell_center(cell):
        return (cell[0] + 0.5) * GRID_CELL, (cell[1] + 0.5) * GRID_CELL

    def nearest_free_cell(self, x, y):
        column = min(max(int(x // GRID_CELL), 0), self.columns - 1)
        row = min(max(int(y // GRID_CELL), 0), self.rows - 1)
        if (column, row) in self.free:
            return column, row
        return min(self.free, key=lambda cell: math.dist(self.cell_center(cell), (x, y)))

    def neighbours(self, cell):
        column, row = cell
        for dx, dy in STRAIGHT_STEPS:
            if (column + dx, row + dy) in self.free:
                yield (column + dx, row + dy), 1
        for dx, dy in DIAGONAL_STEPS:
            corners = {(column + dx, row + dy), (column + dx, row), (column, row + dy)}
            if corners <= self.free:  # never cut across a wall corner
                yield (column + dx, row + dy), DIAGONAL

    def find_route(self, start, goal):
        """Cell centres from start to goal, or an empty list if unreachable."""
        start_cell = self.nearest_free_cell(*start)
        goal_cell = self.nearest_free_cell(*goal)
        cost = {start_cell: 0}
        came_from = {}
        closed = set()
        frontier = [(self.estimate(start_cell, goal_cell), start_cell)]
        while frontier:
            _, cell = heapq.heappop(frontier)
            if cell == goal_cell:
                route = [cell]
                while cell in came_from:
                    cell = came_from[cell]
                    route.append(cell)
                return [self.cell_center(cell) for cell in reversed(route)]
            if cell in closed:
                continue
            closed.add(cell)
            for neighbour, step in self.neighbours(cell):
                new_cost = cost[cell] + step
                if new_cost < cost.get(neighbour, math.inf):
                    cost[neighbour] = new_cost
                    came_from[neighbour] = cell
                    heapq.heappush(
                        frontier, (new_cost + self.estimate(neighbour, goal_cell), neighbour))
        return []

    @staticmethod
    def estimate(cell, goal):
        dx, dy = abs(cell[0] - goal[0]), abs(cell[1] - goal[1])
        return max(dx, dy) + (DIAGONAL - 1) * min(dx, dy)
