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

    def leftover(self, piece_w: float, kerf: float) -> float:
        gap = kerf if self.x_cursor > 0 else 0.0
        return self.width - (self.x_cursor + gap + piece_w)


class ShelfBestFit(Algorithm):
    """
    Shelf Best Fit — among shelves that fit, choose the one with least leftover width.
    Still guillotine-compatible (horizontal shelves + vertical in-shelf cuts).
    """

    name = "shelf_best_fit"
    description = "Shelf Best Fit — minimize leftover width in chosen shelf"

    def _solve(self, stock: Stock, pieces: list[Piece]) -> Solution:
        kerf = stock.kerf
        ordered = self.sort_pieces(pieces, key="max_side")
        shelves: list[_Shelf] = []
        placements: list[Placement] = []
        cuts: list[Cut] = []
        unplaced: list[str] = []
        used_height = 0.0

        for piece in ordered:
            best: tuple[float, _Shelf, float, float] | None = None
            # score, shelf, w, h
            for w, h in piece.orientations():
                for shelf in shelves:
                    if h > shelf.height + 1e-9:
                        continue
                    leftover = shelf.leftover(w, kerf)
                    if leftover < -1e-9:
                        continue
                    score = leftover + (shelf.height - h) * 0.01
                    if best is None or score < best[0]:
                        best = (score, shelf, w, h)

            if best is not None:
                _, shelf, w, h = best
                gap = kerf if shelf.x_cursor > 0 else 0.0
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
                continue

            # Open new shelf with best orientation (prefer shorter leftover height waste)
            opened = False
            candidates: list[tuple[float, float, float]] = []
            for w, h in piece.orientations():
                gap_y = kerf if used_height > 0 else 0.0
                if used_height + gap_y + h <= stock.height + 1e-9 and w <= stock.width + 1e-9:
                    candidates.append((stock.width - w, w, h))
            if candidates:
                candidates.sort(key=lambda t: (t[0], t[2]))
                _, w, h = candidates[0]
                gap_y = kerf if used_height > 0 else 0.0
                y = used_height + gap_y
                shelf = _Shelf(y=y, height=h, x_cursor=0.0, width=stock.width)
                shelves.append(shelf)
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
                opened = True

            if not opened:
                unplaced.append(piece.id)

        return Solution(
            algorithm=self.name,
            stock=stock,
            placements=placements,
            unplaced=unplaced,
            cuts=cuts,
            notes=f"{len(shelves)} shelves",
        )
