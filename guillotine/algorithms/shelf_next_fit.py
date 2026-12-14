from __future__ import annotations

from dataclasses import dataclass

from guillotine.algorithms.base import Algorithm
from guillotine.models import Cut, Piece, Placement, Solution, Stock


@dataclass
class _Shelf:
    y: float
    height: float
    x_cursor: float
    width: float


class ShelfNextFit(Algorithm):
    """
    Next Fit Decreasing Height (NFDH) shelf packing.

    Only the current open shelf is considered. If a piece does not fit,
    the shelf is closed and a new one is opened. Simple and fast baseline.
    """

    name = "shelf_next_fit"
    description = "Next Fit — only current shelf; close and open new if no fit"

    def _solve(self, stock: Stock, pieces: list[Piece]) -> Solution:
        kerf = stock.kerf
        ordered = self.sort_pieces(pieces, key="max_side")
        placements: list[Placement] = []
        cuts: list[Cut] = []
        unplaced: list[str] = []
        used_height = 0.0
        shelf: _Shelf | None = None
        shelf_count = 0

        for piece in ordered:
            placed = False
            for w, h in piece.orientations():
                if shelf is not None:
                    gap = kerf if shelf.x_cursor > 0 else 0.0
                    if h <= shelf.height + 1e-9 and shelf.x_cursor + gap + w <= shelf.width + 1e-9:
                        x = shelf.x_cursor + gap
                        placements.append(self.make_placement(piece, x, shelf.y, w, h))
                        if gap > 0:
                            cuts.append(
                                Cut(
                                    axis="x",
                                    position=x,
                                    x=shelf.x_cursor,
                                    y=shelf.y,
                                    width=gap + w,
                                    height=shelf.height,
                                )
                            )
                        shelf.x_cursor = x + w
                        placed = True
                        break

            if placed:
                continue

            # Close current shelf, open new
            for w, h in piece.orientations():
                gap_y = kerf if used_height > 0 else 0.0
                if used_height + gap_y + h <= stock.height + 1e-9 and w <= stock.width + 1e-9:
                    y = used_height + gap_y
                    shelf = _Shelf(y=y, height=h, x_cursor=0.0, width=stock.width)
                    shelf_count += 1
                    if y > 0:
                        cuts.append(
                            Cut(
                                axis="y",
                                position=y,
                                x=0,
                                y=used_height,
                                width=stock.width,
                                height=stock.height - used_height,
                            )
                        )
                    placements.append(self.make_placement(piece, 0.0, y, w, h))
                    shelf.x_cursor = w
                    used_height = y + h
                    placed = True
                    break

            if not placed:
                unplaced.append(piece.id)

        return Solution(
            algorithm=self.name,
            stock=stock,
            placements=placements,
            unplaced=unplaced,
            cuts=cuts,
            notes=f"{shelf_count} shelves",
        )
