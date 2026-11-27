"""보너스 실험 코드 검사 (src/bonus). 실행: python -m unittest -v"""
import unittest

from src.algorithms import astar, dijkstra
from src.bonus.heuristics import make_heuristics
from src.bonus.search import astar_with
from src.bonus.terrain import TERRAIN_COST, make_varied_grid
from src.grid import INF, make_grid


class SameAsMainExperiment(unittest.TestCase):
    """본 실험 지도에서 보너스 A*가 본 실험의 다익스트라 · A*와 같은 값을 내는지."""

    def test_h0_is_dijkstra_and_manhattan_is_astar(self):
        for cond in ("walls", "walls_mud"):
            for seed in range(3):
                g = make_grid(30, cond, seed)
                hs = make_heuristics(g)
                d, a = dijkstra(g), astar(g)
                r0 = astar_with(g, hs["h0"][0])
                r1 = astar_with(g, hs["manhattan_min"][0])
                self.assertEqual((r0.cost, r0.expanded), (d.cost, d.expanded))
                self.assertEqual((r1.cost, r1.expanded, r1.updates), (a.cost, a.expanded, a.updates))


class VariedTerrain(unittest.TestCase):
    def test_same_seed_same_map_and_roads(self):
        a, b = make_varied_grid(30, 5), make_varied_grid(30, 5)
        self.assertEqual(a.cost, b.cost)
        self.assertIn(TERRAIN_COST["road"], a.cost)
        self.assertIn(INF, a.cost)

    def test_admissible_heuristics_find_cheapest_path(self):
        for seed in range(5):
            g = make_varied_grid(30, seed)
            hs = make_heuristics(g)
            opt = astar_with(g, hs["h0"][0]).cost
            self.assertEqual(opt, dijkstra(g).cost)
            for name, (h, ok) in hs.items():
                r = astar_with(g, h)
                if ok:
                    self.assertEqual(r.cost, opt, name)
                else:
                    self.assertGreaterEqual(r.cost, opt, name)


if __name__ == "__main__":
    unittest.main()
