from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass

from guillotine.models import Piece, Placement, Solution, Stock


@dataclass
class FreeRect:
    """An unused rectangular region that can still be guillotine-cut."""

    x: float
    y: float
    width: float
    height: float

    @property
    def area(self) -> float:
        return self.width * self.height

    def fits(self, w: float, h: float) -> bool:
        return w <= self.width + 1e-9 and h <= self.height + 1e-9


class Algorithm(ABC):
    """Base class for guillotine packing heuristics / exact solvers."""

    name: str = "base"
    description: str = ""

    def solve(self, stock: Stock, pieces: list[Piece]) -> Solution:
        started = time.perf_counter()
        solution = self._solve(stock, list(pieces))
        solution.runtime_ms = (time.perf_counter() - started) * 1000.0
        solution.algorithm = self.name
        return solution

    @abstractmethod
    def _solve(self, stock: Stock, pieces: list[Piece]) -> Solution:
        raise NotImplementedError

    @staticmethod
    def sort_pieces(pieces: list[Piece], key: str = "area") -> list[Piece]:
        if key == "height":
            return sorted(pieces, key=lambda p: max(p.width, p.height), reverse=True)
        if key == "width":
            return sorted(pieces, key=lambda p: min(p.width, p.height), reverse=True)
        if key == "max_side":
            return sorted(pieces, key=lambda p: max(p.width, p.height), reverse=True)
        return sorted(pieces, key=lambda p: p.area, reverse=True)

    @staticmethod
    def effective_size(size: float, kerf: float) -> float:
        """Inflate piece edge by kerf so adjacent pieces leave saw kerf."""
        return size + kerf

    @staticmethod
    def make_placement(
        piece: Piece,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> Placement:
        rotated = abs(width - piece.width) > 1e-9 or abs(height - piece.height) > 1e-9
        # Rotation check: placed dims match swapped original dims
        if piece.can_rotate and (
            abs(width - piece.height) < 1e-9 and abs(height - piece.width) < 1e-9
        ):
            rotated = True
        elif abs(width - piece.width) < 1e-9 and abs(height - piece.height) < 1e-9:
            rotated = False
        return Placement(
            piece_id=piece.id,
            x=x,
            y=y,
            width=width,
            height=height,
            rotated=rotated,
        )
