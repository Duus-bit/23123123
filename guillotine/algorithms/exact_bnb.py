from __future__ import annotations

from guillotine.algorithms.base import Algorithm, FreeRect
from guillotine.algorithms.guillotine_recursive import GuillotineRecursive
from guillotine.models import Cut, Piece, Placement, Solution, Stock


class ExactBranchAndBound(Algorithm):
    """
    Exact guillotine branch-and-bound for small instances.

    Explores every piece order / orientation / free-rect / split choice.
    Prunes when remaining free area cannot fit remaining piece area, or when
    a greedy incumbent already places more pieces / better utilization.

    Soft limit via max_nodes — falls back to greedy incumbent if exhausted.
    """

    name = "exact_bnb"
    description = "Exact branch-and-bound (small instances; node-limited)"

    def __init__(self, max_nodes: int = 50_000) -> None:
        self.max_nodes = max_nodes

    def _solve(self, stock: Stock, pieces: list[Piece]) -> Solution:
        # Warm-start incumbent from recursive greedy
        greedy = GuillotineRecursive().solve(stock, pieces)
        best_placements = list(greedy.placements)
        best_unplaced = list(greedy.unplaced)
        best_cuts = list(greedy.cuts)
        best_score = (len(best_placements), greedy.used_area)

        nodes = 0
        exhausted = False

        def remaining_area(ps: list[Piece]) -> float:
            return sum(p.area for p in ps)

        def search(
            remaining: list[Piece],
            free: list[FreeRect],
            placements: list[Placement],
            cuts: list[Cut],
        ) -> None:
            nonlocal nodes, best_placements, best_unplaced, best_cuts, best_score, exhausted
            nodes += 1
            if nodes > self.max_nodes:
                exhausted = True
                return

            score = (len(placements), sum(p.area for p in placements))
            if score > best_score:
                best_score = score
                best_placements = list(placements)
                best_unplaced = [p.id for p in remaining]
                best_cuts = list(cuts)

            if not remaining:
                return

            free_area = sum(r.area for r in free)
            if free_area + 1e-9 < remaining_area(remaining):
                # Still may place a subset — only prune if we cannot beat incumbent placed count
                max_possible = len(placements) + len(remaining)
                if max_possible < best_score[0]:
                    return
            if len(placements) + len(remaining) < best_score[0]:
                return

            # Branch on each remaining piece into each free rect
            # To keep branching manageable, try pieces in decreasing area order
            ordered_idx = sorted(range(len(remaining)), key=lambda i: remaining[i].area, reverse=True)
            for pi in ordered_idx:
                if exhausted:
                    return
                piece = remaining[pi]
                for w, h in piece.orientations():
                    for fi, rect in enumerate(free):
                        if not rect.fits(w, h):
                            continue
                        for split_v in (True, False):
                            if exhausted:
                                return
                            new_free = list(free)
                            new_free.pop(fi)
                            added, new_cuts = GuillotineRecursive()._split(
                                rect, w, h, stock.kerf, split_v
                            )
                            new_free.extend(added)
                            new_free.sort(key=lambda r: r.area, reverse=True)
                            new_remaining = remaining[:pi] + remaining[pi + 1 :]
                            new_placements = placements + [
                                self.make_placement(piece, rect.x, rect.y, w, h)
                            ]
                            search(
                                new_remaining,
                                new_free,
                                new_placements,
                                cuts + new_cuts,
                            )

            # Option: leave all remaining unplaced (already recorded via score updates)
            return

        search(
            list(pieces),
            [FreeRect(0.0, 0.0, stock.width, stock.height)],
            [],
            [],
        )

        notes = f"nodes={nodes}"
        if exhausted:
            notes += f" (hit max_nodes={self.max_nodes}; incumbent kept)"
        if len(best_placements) == greedy.placed_count and abs(
            sum(p.area for p in best_placements) - greedy.used_area
        ) < 1e-9:
            notes += "; same as greedy"

        return Solution(
            algorithm=self.name,
            stock=stock,
            placements=best_placements,
            unplaced=best_unplaced,
            cuts=best_cuts,
            notes=notes,
        )
