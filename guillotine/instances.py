from __future__ import annotations

import json
import random
from pathlib import Path

from guillotine.models import Piece, Stock


def demo_instances() -> dict[str, tuple[Stock, list[Piece]]]:
    """Built-in test cases for quick comparison."""
    return {
        "toy": (
            Stock(100, 100),
            [
                Piece("A", 40, 30),
                Piece("B", 40, 30),
                Piece("C", 20, 50),
                Piece("D", 60, 20),
                Piece("E", 25, 25),
            ],
        ),
        "mixed": (
            Stock(200, 100, kerf=2),
            [
                Piece("p1", 50, 40),
                Piece("p2", 30, 70),
                Piece("p3", 80, 20),
                Piece("p4", 45, 45),
                Piece("p5", 25, 60),
                Piece("p6", 55, 30),
                Piece("p7", 20, 20),
                Piece("p8", 35, 25),
            ],
        ),
        "tight": (
            Stock(120, 80),
            [
                Piece("a", 60, 40),
                Piece("b", 60, 40),
                Piece("c", 40, 40),
                Piece("d", 40, 40),
                Piece("e", 20, 80),
            ],
        ),
        "many_small": (
            Stock(150, 150),
            [
                Piece(f"s{i}", w, h)
                for i, (w, h) in enumerate(
                    [
                        (30, 20),
                        (25, 25),
                        (40, 15),
                        (20, 35),
                        (50, 20),
                        (15, 40),
                        (30, 30),
                        (22, 18),
                        (35, 22),
                        (28, 28),
                        (18, 32),
                        (42, 16),
                    ],
                    start=1,
                )
            ],
        ),
    }


def random_instance(
    n: int = 12,
    stock_w: float = 200,
    stock_h: float = 100,
    seed: int = 42,
    kerf: float = 0.0,
) -> tuple[Stock, list[Piece]]:
    rng = random.Random(seed)
    pieces: list[Piece] = []
    for i in range(n):
        w = rng.randint(10, int(stock_w * 0.45))
        h = rng.randint(10, int(stock_h * 0.55))
        pieces.append(Piece(f"r{i+1}", float(w), float(h), can_rotate=True))
    return Stock(stock_w, stock_h, kerf=kerf), pieces


def load_instance(path: str | Path) -> tuple[Stock, list[Piece]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    stock = Stock(
        width=float(data["stock"]["width"]),
        height=float(data["stock"]["height"]),
        kerf=float(data["stock"].get("kerf", 0)),
    )
    pieces = [
        Piece(
            id=str(p["id"]),
            width=float(p["width"]),
            height=float(p["height"]),
            can_rotate=bool(p.get("can_rotate", True)),
        )
        for p in data["pieces"]
    ]
    return stock, pieces


def dump_instance(path: str | Path, stock: Stock, pieces: list[Piece]) -> None:
    payload = {
        "stock": {"width": stock.width, "height": stock.height, "kerf": stock.kerf},
        "pieces": [
            {
                "id": p.id,
                "width": p.width,
                "height": p.height,
                "can_rotate": p.can_rotate,
            }
            for p in pieces
        ],
    }
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")
