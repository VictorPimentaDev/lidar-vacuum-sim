"""Simulação independente: mundo geométrico, A*, movimento e LiDAR planar."""

import argparse
from dataclasses import dataclass
import heapq
import json
import math


@dataclass(frozen=True)
class World:
    width: float = 8.0
    depth: float = 6.0
    obstacles: tuple = ((2.2, 2.0, 3.4, 3.4),
                        (5.2, 3.7, 6.7, 4.6),
                        (0.7, 4.5, 1.9, 5.25))

    def free(self, x, y, radius=0.22):
        if not (radius < x < self.width - radius
                and radius < y < self.depth - radius):
            return False
        for left, bottom, right, top in self.obstacles:
            dx = x - max(left, min(x, right))
            dy = y - max(bottom, min(y, top))
            if dx * dx + dy * dy <= radius * radius:
                return False
        return True

    def cast(self, x, y, angle, max_range=7.0):
        """Distância até a primeira superfície, incluindo as paredes da sala."""
        dx, dy = math.cos(angle), math.sin(angle)
        distance = max_range
        for p, d, size in ((x, dx, self.width), (y, dy, self.depth)):
            if abs(d) > 1e-12:
                distance = min(distance, ((size if d > 0 else 0) - p) / d)
        for left, bottom, right, top in self.obstacles:
            near, far = 0.0, max_range
            for p, d, lo, hi in ((x, dx, left, right), (y, dy, bottom, top)):
                if abs(d) < 1e-12:
                    if not lo <= p <= hi:
                        far = -1
                        break
                else:
                    a, b = (lo - p) / d, (hi - p) / d
                    near, far = max(near, min(a, b)), min(far, max(a, b))
            if 0 <= near <= far:
                distance = min(distance, near)
        return distance


CELL = 0.2
RADIUS = 0.22
RAYS = 120
RANGE = 7.0
STEP = 0.025


def center(cell):
    return ((cell[0] + 0.5) * CELL, (cell[1] + 0.5) * CELL)


def free_cells(world):
    # Margem extra cobre o desvio do controlador ao entrar nas curvas.
    return {(x, y) for x in range(int(world.width / CELL))
            for y in range(int(world.depth / CELL))
            if world.free(*center((x, y)), RADIUS + 0.09)}


def astar(start, goal, cells):
    if start not in cells or goal not in cells:
        raise ValueError("Início e destino precisam estar em células livres.")
    pending = [(0, 0, start)]
    cost, parent = {start: 0}, {}
    while pending:
        _, g, current = heapq.heappop(pending)
        if g != cost[current]:
            continue
        if current == goal:
            path = [current]
            while current in parent:
                current = parent[current]
                path.append(current)
            return path[::-1]
        x, y = current
        for nxt in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if nxt in cells and g + 1 < cost.get(nxt, math.inf):
                cost[nxt], parent[nxt] = g + 1, current
                h = abs(nxt[0] - goal[0]) + abs(nxt[1] - goal[1])
                heapq.heappush(pending, (g + 1 + h, g + 1, nxt))
    raise ValueError("Não há caminho livre até o destino.")


def sweep_route(world):
    """Faixas alternadas; A* conecta alvos contornando os obstáculos conhecidos."""
    cells = free_cells(world)
    start = min(cells, key=lambda c: (c[1], c[0]))
    path = [start]
    for row_number, y in enumerate(range(2, int(world.depth / CELL) - 2, 3)):
        row = sorted((c for c in cells if c[1] == y), reverse=bool(row_number % 2))
        for target in row:
            path.extend(astar(path[-1], target, cells)[1:])
    # Só remove pontos colineares, preservando as esquinas calculadas.
    turns = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            turns.append(b)
    turns.append(path[-1])
    return [center(c) for c in turns]


class Simulation:
    def __init__(self, world=None):
        self.world = world or World()
        self.route = sweep_route(self.world)
        self.x, self.y = self.route[0]
        self.path = [(self.x, self.y)]  # cada posição efetivamente percorrida
        self.heading = 0.0
        self.target = 1
        self.time = self.distance = self.speed = 0.0
        self.collision_stops = 0
        self.cleaned = set()
        self.floor = {(x, y) for x in range(int(self.world.width / CELL))
                      for y in range(int(self.world.depth / CELL))
                      if self.world.free(*center((x, y)), 0.01)}
        self._clean()

    @property
    def done(self):
        return self.target >= len(self.route)

    def _clean(self):
        for x in range(int(self.x / CELL) - 2, int(self.x / CELL) + 3):
            for y in range(int(self.y / CELL) - 2, int(self.y / CELL) + 3):
                if (x, y) in self.floor and math.dist((self.x, self.y), center((x, y))) <= 0.32:
                    self.cleaned.add((x, y))

    def step(self, dt=STEP):
        if not math.isfinite(dt) or not 0 < dt <= STEP + 1e-9:
            raise ValueError(f"dt deve estar entre 0 e {STEP} s.")
        self.time += dt
        self.speed = 0.0
        if self.done:
            return
        tx, ty = self.route[self.target]
        distance = math.hypot(tx - self.x, ty - self.y)
        if distance < 0.045:
            self.target += 1
            return
        error = math.atan2(ty - self.y, tx - self.x) - self.heading
        error = math.atan2(math.sin(error), math.cos(error))
        angular_speed = max(-2.5, min(2.5, 4 * error))
        self.heading += angular_speed * dt
        speed = min(0.75, 2 * distance) if abs(error) < 0.12 else 0.0
        # LiDAR frontal limita a marcha; o planejador usa a geometria conhecida.
        clearance = min(self.world.cast(self.x, self.y, self.heading + a)
                        for a in (-0.18, 0.0, 0.18))
        speed = min(speed, max(0.0, (clearance - RADIUS - 0.06) / dt))
        nx = self.x + math.cos(self.heading) * speed * dt
        ny = self.y + math.sin(self.heading) * speed * dt
        if not self.world.free(nx, ny, RADIUS):
            self.collision_stops += 1
            return
        self.distance += math.hypot(nx - self.x, ny - self.y)
        self.x, self.y, self.speed = nx, ny, speed
        self.path.append((nx, ny))
        self._clean()

    def advance(self, seconds):
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError("Duração precisa ser finita e não negativa.")
        remaining = seconds
        while remaining > 1e-9:
            dt = min(STEP, remaining)
            self.step(dt)
            remaining -= dt

    def scan(self):
        result = []
        for i in range(RAYS):
            angle = self.heading + i * math.tau / RAYS
            distance = self.world.cast(self.x, self.y, angle, RANGE)
            result.append((self.x + math.cos(angle) * distance,
                           self.y + math.sin(angle) * distance,
                           distance < RANGE - 1e-9, distance))
        return result

    def summary(self):
        return {"simulated_seconds": round(self.time, 3),
                "distance_m": round(self.distance, 3),
                "cleaned_cells": len(self.cleaned), "floor_cells": len(self.floor),
                "coverage_percent": round(100 * len(self.cleaned) / len(self.floor), 2),
                "route_complete": self.done, "collision_stops": self.collision_stops,
                "pose": [round(v, 5) for v in (self.x, self.y, self.heading)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=180)
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or not 0 < args.seconds <= 3600:
        parser.error("--seconds deve ser finito, maior que zero e até 3600")
    sim = Simulation()
    sim.advance(args.seconds)
    print(json.dumps(sim.summary(), indent=2))


if __name__ == "__main__":
    main()
