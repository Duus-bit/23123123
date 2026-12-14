# Guillotine Bench

Lille testbench til **Guillotine cutting** (guillotine-skæring): sammenlign flere algoritmer på samme stock + emneliste, se udnyttelse, spild, tid og layout.

## Hurtig start

```bash
# CLI — kør alle algoritmer på demo-instansen "toy"
python3 -m guillotine bench --instance toy

# Random instans
python3 -m guillotine bench --instance random --n 15 --seed 7

# 100 fake random ordrer — find algoritmen med mindst spild
python3 -m guillotine montecarlo --orders 100 --n 12 --seed 7

# Egen JSON-instans + SVG-layouts
python3 -m guillotine bench --instance examples/mixed.json --svg-dir /tmp/guillotine-svg

# Web-UI
python3 web/server.py 8765
# åbn http://127.0.0.1:8765  → knap "100 random ordrer"
```

## Algoritmer

| Navn | Idé |
|------|-----|
| `shelf_next_fit` | Næste hylde kun — hurtig baseline |
| `shelf_first_fit` | Første hylde der passer |
| `shelf_best_fit` | Hylde med mindst rest-bredde |
| `guillotine_recursive` | Fri-rektangel + ægte guillotine-bipartition |
| `exact_bnb` | Branch-and-bound (små instanser; node-begrænset) |

Shelf-metoder laver vandrette “hylder” (guillotine-kompatible). `guillotine_recursive` og `exact_bnb` splitter frit rektangel med snit hele vejen igennem.

## JSON-format

```json
{
  "stock": { "width": 200, "height": 100, "kerf": 2 },
  "pieces": [
    { "id": "p1", "width": 50, "height": 40, "can_rotate": true }
  ]
}
```

## Tilføj din egen algoritme

1. Lav en klasse i `guillotine/algorithms/` der arver `Algorithm`
2. Implementer `_solve(self, stock, pieces) -> Solution`
3. Registrer den i `guillotine/registry.py`

```python
from guillotine.algorithms.base import Algorithm
from guillotine.models import Solution

class MinAlgo(Algorithm):
    name = "min_algo"
    description = "Kort beskrivelse"

    def _solve(self, stock, pieces):
        return Solution(algorithm=self.name, stock=stock, placements=[], unplaced=[p.id for p in pieces])
```

## Tests

```bash
python -m unittest discover -s tests -v
```
