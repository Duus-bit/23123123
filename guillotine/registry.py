from __future__ import annotations

from guillotine.algorithms.base import Algorithm
from guillotine.algorithms.exact_bnb import ExactBranchAndBound
from guillotine.algorithms.guillotine_recursive import GuillotineRecursive
from guillotine.algorithms.shelf_best_fit import ShelfBestFit
from guillotine.algorithms.shelf_first_fit import ShelfFirstFit
from guillotine.algorithms.shelf_next_fit import ShelfNextFit

ALGORITHMS: dict[str, type[Algorithm]] = {
    ShelfNextFit.name: ShelfNextFit,
    ShelfFirstFit.name: ShelfFirstFit,
    ShelfBestFit.name: ShelfBestFit,
    GuillotineRecursive.name: GuillotineRecursive,
    ExactBranchAndBound.name: ExactBranchAndBound,
}


def list_algorithms() -> list[dict[str, str]]:
    out = []
    for name, cls in ALGORITHMS.items():
        inst = cls()
        out.append({"name": name, "description": inst.description})
    return out


def get_algorithm(name: str, **kwargs) -> Algorithm:
    if name not in ALGORITHMS:
        known = ", ".join(ALGORITHMS)
        raise KeyError(f"Unknown algorithm '{name}'. Known: {known}")
    return ALGORITHMS[name](**kwargs)
