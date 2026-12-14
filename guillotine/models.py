from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class Piece:
    """A rectangular demand piece."""

    id: str
    width: float
    height: float
    can_rotate: bool = True

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError(f"Piece {self.id} must have positive dimensions")

    @property
    def area(self) -> float:
        return self.width * self.height

    def orientations(self) -> list[tuple[float, float]]:
        opts = [(self.width, self.height)]
        if self.can_rotate and self.width != self.height:
            opts.append((self.height, self.width))
        return opts


@dataclass(frozen=True)
class Stock:
    """A rectangular stock sheet to cut from."""

    width: float
    height: float
    kerf: float = 0.0

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Stock must have positive dimensions")
        if self.kerf < 0:
            raise ValueError("Kerf cannot be negative")

    @property
    def area(self) -> float:
        return self.width * self.height


CutAxis = Literal["x", "y"]


@dataclass
class Placement:
    """Where a piece sits on the stock (axis-aligned)."""

    piece_id: str
    x: float
    y: float
    width: float
    height: float
    rotated: bool = False

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def x2(self) -> float:
        return self.x + self.width

    @property
    def y2(self) -> float:
        return self.y + self.height


@dataclass
class Cut:
    """A guillotine cut across a free rectangle."""

    axis: CutAxis
    position: float
    x: float
    y: float
    width: float
    height: float


@dataclass
class Solution:
    """Result of packing pieces onto one stock sheet."""

    algorithm: str
    stock: Stock
    placements: list[Placement] = field(default_factory=list)
    unplaced: list[str] = field(default_factory=list)
    cuts: list[Cut] = field(default_factory=list)
    runtime_ms: float = 0.0
    notes: str = ""

    @property
    def used_area(self) -> float:
        return sum(p.area for p in self.placements)

    @property
    def waste_area(self) -> float:
        return max(0.0, self.stock.area - self.used_area)

    @property
    def utilization(self) -> float:
        if self.stock.area <= 0:
            return 0.0
        return self.used_area / self.stock.area

    @property
    def placed_count(self) -> int:
        return len(self.placements)

    def summary(self) -> dict:
        return {
            "algorithm": self.algorithm,
            "placed": self.placed_count,
            "unplaced": len(self.unplaced),
            "utilization": round(self.utilization * 100, 2),
            "waste_area": round(self.waste_area, 2),
            "used_area": round(self.used_area, 2),
            "stock_area": round(self.stock.area, 2),
            "cuts": len(self.cuts),
            "runtime_ms": round(self.runtime_ms, 3),
            "notes": self.notes,
        }
