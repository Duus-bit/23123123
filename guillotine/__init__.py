"""Guillotine cutting algorithm testbench."""

from .models import Piece, Placement, Solution, Stock
from .registry import ALGORITHMS, get_algorithm, list_algorithms

__all__ = [
    "Piece",
    "Placement",
    "Solution",
    "Stock",
    "ALGORITHMS",
    "get_algorithm",
    "list_algorithms",
]

__version__ = "0.1.0"
