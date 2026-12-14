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


class ShelfFirstFit(Algorithm):
    """
    Classic shelf / level packing — guillotine-compatible.

    Pieces are sorted by decreasing max side. Each piece goes into the first
    shelf that fits; otherwise a new shelf is opened (horizontal guillotine cut).
    Within a shelf, pieces are packed left-to-right (vertical cuts).
    """

    name = "shelf_first_fit"
    description = "Shelf First Fit — first shelf that fits, new shelf if needed"

    def _solve(self, stock: Stock, pieces: list[Piece]) -> Solution:
        kerf = stock.kerf
        ordered = self.sort_pieces(pieces, key="max_side")
        shelves: list[_Shelf] = []
        placements: list[Placement] = []
        cuts: list[Cut] = []
        unplaced: list[str] = []
        used_height = 0.0

        for piece in ordered:
            placed = False
            for w, h in piece.orientations():
                need_w = self.effective_size(w, kerf) if kerf else w
                need_h = self.effective_size(h, kerf) if kerf else h
                # Last piece in a row/shelf doesn't need trailing kerf beyond stock
                # but for simplicity we reserve kerf between pieces only via cursor.
                for shelf in shelves:
                    if h <= shelf.height + 1e-9 and shelf.x_cursor + w <= shelf.width + 1e-9:
                        gap = kerf if shelf.x_cursor > 0 else 0.0
                        if shelf.x_cursor + gap + w > shelf.width + 1e-9:
                            continue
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
                    break

                # Try opening a new shelf with this orientation
                gap_y = kerf if used_height > 0 else 0.0
                if used_height + gap_y + h <= stock.height + 1e-9 and w <= stock.width + 1e-9:
                    y = used_height + gap_y
                    shelf = _Shelf(y=y, height=h, x_cursor=0.0, width=stock.width)
                    shelves.append(shelf)
                    if gap_y > 0 or y > 0:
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
                # Fallback: try other orientation for new shelf if first loop failed oddly
                for w, h in piece.orientations():
                    gap_y = kerf if used_height > 0 else 0.0
                    if used_height + gap_y + h <= stock.height + 1e-9 and w <= stock.width + 1e-9:
                        y = used_height + gap_y
                        shelf = _Shelf(y=y, height=h, x_cursor=0.0, width=stock.width)
                        shelves.append(shelf)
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
            notes=f"{len(shelves)} shelves",
        )
