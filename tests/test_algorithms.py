from __future__ import annotations

import unittest

from guillotine.benchmark import run_benchmark
from guillotine.instances import demo_instances, random_instance
from guillotine.models import Piece, Stock
from guillotine.registry import ALGORITHMS, get_algorithm
from guillotine.svg_render import solution_to_svg


class TestGuillotineBench(unittest.TestCase):
    def test_all_algorithms_registered(self) -> None:
        self.assertIn("shelf_first_fit", ALGORITHMS)
        self.assertIn("guillotine_recursive", ALGORITHMS)
        self.assertIn("exact_bnb", ALGORITHMS)

    def test_toy_places_something(self) -> None:
        stock, pieces = demo_instances()["toy"]
        for name in ALGORITHMS:
            with self.subTest(algo=name):
                kwargs = {"max_nodes": 5000} if name == "exact_bnb" else {}
                sol = get_algorithm(name, **kwargs).solve(stock, pieces)
                self.assertGreater(sol.placed_count, 0)
                self.assertLessEqual(sol.used_area, stock.area + 1e-6)
                self.assertTrue(sol.utilization >= 0)

    def test_placements_inside_stock(self) -> None:
        stock, pieces = demo_instances()["mixed"]
        sol = get_algorithm("guillotine_recursive").solve(stock, pieces)
        for p in sol.placements:
            self.assertGreaterEqual(p.x, -1e-9)
            self.assertGreaterEqual(p.y, -1e-9)
            self.assertLessEqual(p.x2, stock.width + 1e-6)
            self.assertLessEqual(p.y2, stock.height + 1e-6)

    def test_no_overlap(self) -> None:
        stock, pieces = demo_instances()["tight"]
        sol = get_algorithm("shelf_best_fit").solve(stock, pieces)
        pls = sol.placements
        for i, a in enumerate(pls):
            for b in pls[i + 1 :]:
                overlap_x = min(a.x2, b.x2) - max(a.x, b.x)
                overlap_y = min(a.y2, b.y2) - max(a.y, b.y)
                self.assertFalse(overlap_x > 1e-6 and overlap_y > 1e-6)

    def test_benchmark_ranks(self) -> None:
        stock, pieces = random_instance(n=8, seed=7)
        results = run_benchmark(
            stock,
            pieces,
            algorithm_names=["shelf_next_fit", "shelf_first_fit", "guillotine_recursive"],
        )
        self.assertEqual(len(results), 3)
        # Sorted by placed desc then util desc
        for a, b in zip(results, results[1:]):
            self.assertGreaterEqual(a.placed_count, b.placed_count)

    def test_svg_contains_root(self) -> None:
        stock, pieces = demo_instances()["toy"]
        sol = get_algorithm("shelf_first_fit").solve(stock, pieces)
        svg = solution_to_svg(sol)
        self.assertIn("<svg", svg)
        self.assertIn("</svg>", svg)

    def test_piece_validation(self) -> None:
        with self.assertRaises(ValueError):
            Piece("bad", 0, 10)


if __name__ == "__main__":
    unittest.main()
