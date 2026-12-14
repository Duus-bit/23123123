from __future__ import annotations

from guillotine.algorithms.base import Algorithm, FreeRect
from guillotine.models import Cut, Piece, Placement, Solution, Stock


class GuillotineRecursive(Algorithm):
    """
    Recursive guillotine free-rectangle packing.

    Place the largest remaining piece into the free rectangle that wastes the
    least area. Split the leftover into two free rects with a guillotine cut:
    prefer the split that yields the larger usable free area (horizontal vs vertical).
    """

    name = "guillotine_recursive"
    description = "Recursive free-rect split — true guillotine bipartition packing"

    def _solve(self, stock: Stock, pieces: list[Piece]) -> Solution:
        kerf = stock.kerf
        remaining = self.sort_pieces(pieces, key="area")
        free: list[FreeRect] = [FreeRect(0.0, 0.0, stock.width, stock.height)]
        placements: list[Placement] = []
        cuts: list[Cut] = []
        unplaced: list[str] = []

        while remaining:
            best: tuple[float, int, int, float, float, bool] | None = None
            # score, piece_idx, free_idx, w, h, split_vertical_first
            for pi, piece in enumerate(remaining):
                for w, h in piece.orientations():
                    for fi, rect in enumerate(free):
                        if not rect.fits(w, h):
                            continue
                        # Prefer tight fits; secondary: leftover area
                        waste = rect.area - w * h
                        tightness = abs(rect.width - w) + abs(rect.height - h)
                        score = waste + tightness * 0.001
                        if best is None or score < best[0]:
                            # Prefer vertical first split if leftover width is larger usable
                            split_v = (rect.width - w) >= (rect.height - h)
                            best = (score, pi, fi, w, h, split_v)

            if best is None:
                unplaced.extend(p.id for p in remaining)
                break

            _, pi, fi, w, h, split_vertical = best
            piece = remaining.pop(pi)
            rect = free.pop(fi)
            placements.append(self.make_placement(piece, rect.x, rect.y, w, h))

            # Guillotine split of leftover around the placed piece
            new_rects, new_cuts = self._split(rect, w, h, kerf, split_vertical)
            free.extend(new_rects)
            cuts.extend(new_cuts)
            # Keep larger free areas first for next placements
            free.sort(key=lambda r: r.area, reverse=True)

        return Solution(
            algorithm=self.name,
            stock=stock,
            placements=placements,
            unplaced=unplaced,
            cuts=cuts,
            notes=f"{len(free)} leftover free rects",
        )

    def _split(
        self,
        rect: FreeRect,
        w: float,
        h: float,
        kerf: float,
        split_vertical_first: bool,
    ) -> tuple[list[FreeRect], list[Cut]]:
        """
        Guillotine split strategies (two common variants):

        Vertical-first: cut to the right of the piece across full free height,
        then cut above the piece in the left column.

        Horizontal-first: cut above the piece across full free width,
        then cut to the right in the bottom row.
        """
        cuts: list[Cut] = []
        rects: list[FreeRect] = []
        k = kerf

        if split_vertical_first:
            # Right strip (full height)
            right_x = rect.x + w + k
            right_w = rect.x + rect.width - right_x
            if right_w > 1e-9:
                rects.append(FreeRect(right_x, rect.y, right_w, rect.height))
                cuts.append(
                    Cut(
                        axis="x",
                        position=rect.x + w,
                        x=rect.x,
                        y=rect.y,
                        width=rect.width,
                        height=rect.height,
                    )
                )
            # Top strip over the piece (left column only)
            top_y = rect.y + h + k
            top_h = rect.y + rect.height - top_y
            if top_h > 1e-9:
                rects.append(FreeRect(rect.x, top_y, w, top_h))
                cuts.append(
                    Cut(
                        axis="y",
                        position=rect.y + h,
                        x=rect.x,
                        y=rect.y,
                        width=w,
                        height=rect.height,
                    )
                )
        else:
            # Top strip (full width)
            top_y = rect.y + h + k
            top_h = rect.y + rect.height - top_y
            if top_h > 1e-9:
                rects.append(FreeRect(rect.x, top_y, rect.width, top_h))
                cuts.append(
                    Cut(
                        axis="y",
                        position=rect.y + h,
                        x=rect.x,
                        y=rect.y,
                        width=rect.width,
                        height=rect.height,
                    )
                )
            # Right strip beside the piece (bottom row only)
            right_x = rect.x + w + k
            right_w = rect.x + rect.width - right_x
            if right_w > 1e-9:
                rects.append(FreeRect(right_x, rect.y, right_w, h))
                cuts.append(
                    Cut(
                        axis="x",
                        position=rect.x + w,
                        x=rect.x,
                        y=rect.y,
                        width=rect.width,
                        height=h,
                    )
                )

        return rects, cuts
