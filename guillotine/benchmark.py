from __future__ import annotations

from dataclasses import dataclass, field

from guillotine.instances import random_instance
from guillotine.models import Piece, Solution, Stock
from guillotine.registry import ALGORITHMS, get_algorithm


def run_benchmark(
    stock: Stock,
    pieces: list[Piece],
    algorithm_names: list[str] | None = None,
    exact_max_nodes: int = 50_000,
) -> list[Solution]:
    names = algorithm_names or list(ALGORITHMS.keys())
    results: list[Solution] = []
    for name in names:
        kwargs = {}
        if name == "exact_bnb":
            kwargs["max_nodes"] = exact_max_nodes
        algo = get_algorithm(name, **kwargs)
        results.append(algo.solve(stock, pieces))
    results.sort(key=lambda s: (-s.placed_count, -s.utilization, s.runtime_ms))
    return results


@dataclass
class AlgoAggregate:
    algorithm: str
    orders: int = 0
    total_waste: float = 0.0
    total_used: float = 0.0
    total_runtime_ms: float = 0.0
    wins_least_waste: int = 0
    total_placed: int = 0
    total_unplaced: int = 0

    @property
    def avg_waste(self) -> float:
        return self.total_waste / self.orders if self.orders else 0.0

    @property
    def avg_utilization(self) -> float:
        stock_area_proxy = self.total_used + self.total_waste
        if stock_area_proxy <= 0:
            return 0.0
        return self.total_used / stock_area_proxy

    def summary(self) -> dict:
        return {
            "algorithm": self.algorithm,
            "orders": self.orders,
            "avg_waste": round(self.avg_waste, 2),
            "total_waste": round(self.total_waste, 2),
            "avg_utilization": round(self.avg_utilization * 100, 2),
            "wins_least_waste": self.wins_least_waste,
            "avg_runtime_ms": round(self.total_runtime_ms / self.orders, 3) if self.orders else 0.0,
            "total_placed": self.total_placed,
            "total_unplaced": self.total_unplaced,
        }


@dataclass
class MonteCarloResult:
    seed: int
    orders: int
    pieces_per_order: int
    stock: Stock
    ranking: list[AlgoAggregate] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    sample_svgs: dict[str, str] = field(default_factory=dict)
    sample_solutions: dict[str, Solution] = field(default_factory=dict)


def run_monte_carlo(
    stock_w: float,
    stock_h: float,
    *,
    orders: int = 100,
    pieces_per_order: int = 12,
    seed: int = 42,
    kerf: float = 0.0,
    algorithm_names: list[str] | None = None,
    exact_max_nodes: int = 2_000,
    skip_exact: bool = True,
) -> MonteCarloResult:
    """
    Run many random fake orders and rank algorithms by least average waste.

    Each press/call with a new seed yields a fresh batch of orders.
    exact_bnb is skipped by default (too slow across 100 orders).
    """
    names = list(algorithm_names or ALGORITHMS.keys())
    skipped: list[str] = []
    if skip_exact and "exact_bnb" in names:
        names = [n for n in names if n != "exact_bnb"]
        skipped.append("exact_bnb")
    if not names:
        raise ValueError("No algorithms left to run (exact_bnb was skipped)")

    aggregates = {name: AlgoAggregate(algorithm=name) for name in names}
    sample_solutions: dict[str, Solution] = {}
    stock_ref = Stock(stock_w, stock_h, kerf=kerf)

    for i in range(orders):
        order_seed = seed + i * 9973
        stock, pieces = random_instance(
            n=pieces_per_order,
            stock_w=stock_w,
            stock_h=stock_h,
            seed=order_seed,
            kerf=kerf,
        )
        results = run_benchmark(
            stock,
            pieces,
            algorithm_names=names,
            exact_max_nodes=exact_max_nodes,
        )
        # Least waste among solutions that placed the most pieces
        max_placed = max(r.placed_count for r in results)
        contenders = [r for r in results if r.placed_count == max_placed]
        best_waste = min(r.waste_area for r in contenders)
        winners = {r.algorithm for r in contenders if abs(r.waste_area - best_waste) < 1e-6}

        for r in results:
            agg = aggregates[r.algorithm]
            agg.orders += 1
            agg.total_waste += r.waste_area
            agg.total_used += r.used_area
            agg.total_runtime_ms += r.runtime_ms
            agg.total_placed += r.placed_count
            agg.total_unplaced += len(r.unplaced)
            if r.algorithm in winners:
                agg.wins_least_waste += 1
            if i == 0:
                sample_solutions[r.algorithm] = r

    ranking = sorted(
        aggregates.values(),
        key=lambda a: (a.avg_waste, -a.wins_least_waste, a.total_runtime_ms),
    )
    return MonteCarloResult(
        seed=seed,
        orders=orders,
        pieces_per_order=pieces_per_order,
        stock=stock_ref,
        ranking=ranking,
        skipped=skipped,
        sample_svgs={},
        sample_solutions=sample_solutions,
    )


def results_table(results: list[Solution]) -> str:
    header = (
        f"{'algorithm':<22} {'placed':>6} {'unpl':>5} {'util%':>7} "
        f"{'waste':>8} {'cuts':>5} {'ms':>8}"
    )
    lines = [header, "-" * len(header)]
    for s in results:
        lines.append(
            f"{s.algorithm:<22} {s.placed_count:>6} {len(s.unplaced):>5} "
            f"{s.utilization * 100:>7.2f} {s.waste_area:>8.1f} "
            f"{len(s.cuts):>5} {s.runtime_ms:>8.2f}"
        )
    return "\n".join(lines)


def monte_carlo_table(ranking: list[AlgoAggregate]) -> str:
    header = (
        f"{'algorithm':<22} {'avg_waste':>10} {'wins':>6} {'util%':>7} {'avg_ms':>8}"
    )
    lines = [header, "-" * len(header)]
    for a in ranking:
        lines.append(
            f"{a.algorithm:<22} {a.avg_waste:>10.1f} {a.wins_least_waste:>6} "
            f"{a.avg_utilization * 100:>7.2f} {a.total_runtime_ms / max(a.orders, 1):>8.2f}"
        )
    return "\n".join(lines)
