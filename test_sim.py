import math
import unittest

from sim import RADIUS, RANGE, RAYS, Simulation, World, astar, center, free_cells


class SimulationTests(unittest.TestCase):
    def test_lidar_first_hit_and_parallel_miss(self):
        world = World(obstacles=((2, 1, 3, 2), (4, 1, 5, 2)))
        self.assertAlmostEqual(world.cast(1, 1.5, 0), 1)
        self.assertAlmostEqual(world.cast(1, 0.5, 0), 7)
        self.assertAlmostEqual(world.cast(1, 1.5, math.pi / 2), 4.5)
        self.assertAlmostEqual(world.cast(1, 1.5, math.pi), 1)
        self.assertAlmostEqual(world.cast(1, 1.5, 0, max_range=0.3), 0.3)

    def test_robot_footprint(self):
        world = World(obstacles=((2, 2, 3, 3),))
        self.assertFalse(world.free(0.1, 1))
        self.assertFalse(world.free(1.9, 2.5))
        self.assertFalse(world.free(2.5, 2.5))
        self.assertTrue(world.free(1.7, 2.5))

    def test_astar_routes_around_wall_and_rejects_unreachable(self):
        cells = {(x, y) for x in range(5) for y in range(5)} - {(2, y) for y in range(4)}
        path = astar((0, 0), (4, 0), cells)
        self.assertEqual(len(path) - 1, 12)
        self.assertIn((2, 4), path)
        self.assertTrue(all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
                            for a, b in zip(path, path[1:])))
        with self.assertRaises(ValueError):
            astar((0, 0), (4, 0), cells - {(2, 4)})
        with self.assertRaises(ValueError):
            astar((2, 0), (4, 0), cells)

    def test_grid_has_inflation_margin(self):
        world = World()
        self.assertTrue(all(world.free(*center(c), RADIUS + 0.08) for c in free_cells(world)))

    def test_full_mission_is_collision_free_and_cleans_floor(self):
        sim = Simulation()
        previous = set()
        for _ in range(10000):
            sim.step()
            self.assertTrue(sim.world.free(sim.x, sim.y, RADIUS))
            self.assertTrue(previous <= sim.cleaned)
            previous = sim.cleaned.copy()
            if sim.done:
                break
        self.assertTrue(sim.done, sim.summary())
        self.assertEqual(sim.collision_stops, 0)
        self.assertGreater(sim.summary()["coverage_percent"], 65)
        self.assertGreater(sim.distance, 35)

    def test_path_records_every_move(self):
        sim = Simulation()
        while not sim.done:
            sim.step()
        self.assertEqual(sim.path[0], sim.route[0])
        self.assertEqual(sim.path[-1], (sim.x, sim.y))
        self.assertAlmostEqual(sum(math.dist(a, b) for a, b in zip(sim.path, sim.path[1:])),
                               sim.distance, places=6)
        self.assertTrue(all(sim.world.free(x, y, RADIUS) for x, y in sim.path))

    def test_scan_endpoints_and_range(self):
        sim = Simulation()
        sim.advance(12)
        scan = sim.scan()
        self.assertEqual(len(scan), RAYS)
        for x, y, hit, distance in scan:
            self.assertTrue(0 < distance <= RANGE)
            self.assertAlmostEqual(math.hypot(x - sim.x, y - sim.y), distance)
            if hit:
                self.assertFalse(sim.world.free(x, y, 0.000001))

    def test_repeatability_and_duration_validation(self):
        a, b = Simulation(), Simulation()
        a.advance(2)
        b.advance(2)
        self.assertEqual(a.summary(), b.summary())
        for invalid in (-1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                a.advance(invalid)
        with self.assertRaises(ValueError):
            a.step(1)


if __name__ == "__main__":
    unittest.main()
