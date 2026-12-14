from __future__ import annotations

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
