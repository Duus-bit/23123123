#!/usr/bin/env python3
"""Minimal stdlib HTTP server for the Guillotine testbench UI."""

from __future__ import annotations

import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO))

from guillotine.benchmark import run_benchmark  # noqa: E402
from guillotine.instances import demo_instances, random_instance  # noqa: E402
from guillotine.models import Piece, Stock  # noqa: E402
from guillotine.registry import list_algorithms  # noqa: E402
from guillotine.svg_render import solution_to_svg  # noqa: E402


def parse_body(handler: SimpleHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", "0"))
    raw = handler.rfile.read(length) if length else b"{}"
    return json.loads(raw.decode("utf-8") or "{}")


def send_json(handler: SimpleHTTPRequestHandler, payload: dict, status: int = 200) -> None:
    data = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(data)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/algorithms":
            send_json(self, {"algorithms": list_algorithms()})
            return
        if path == "/api/demos":
            demos = demo_instances()
            payload = {}
            for name, (stock, pieces) in demos.items():
                payload[name] = {
                    "stock": {
                        "width": stock.width,
                        "height": stock.height,
                        "kerf": stock.kerf,
                    },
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
            send_json(self, {"demos": payload})
            return
        if path == "/" or path == "":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path != "/api/run":
            send_json(self, {"error": "not found"}, 404)
            return
        try:
            body = parse_body(self)
            stock_raw = body.get("stock") or {}
            stock = Stock(
                width=float(stock_raw["width"]),
                height=float(stock_raw["height"]),
                kerf=float(stock_raw.get("kerf", 0) or 0),
            )
            if body.get("mode") == "random":
                stock, pieces = random_instance(
                    n=int(body.get("n", 12)),
                    stock_w=stock.width,
                    stock_h=stock.height,
                    seed=int(body.get("seed", 42)),
                    kerf=stock.kerf,
                )
            else:
                pieces = [
                    Piece(
                        id=str(p["id"]),
                        width=float(p["width"]),
                        height=float(p["height"]),
                        can_rotate=bool(p.get("can_rotate", True)),
                    )
                    for p in body.get("pieces", [])
                ]
            algos = body.get("algorithms")
            exact_nodes = int(body.get("exact_max_nodes", 25_000))
            results = run_benchmark(
                stock,
                pieces,
                algorithm_names=algos,
                exact_max_nodes=exact_nodes,
            )
            send_json(
                self,
                {
                    "stock": {
                        "width": stock.width,
                        "height": stock.height,
                        "kerf": stock.kerf,
                    },
                    "piece_count": len(pieces),
                    "results": [
                        {
                            **r.summary(),
                            "unplaced_ids": r.unplaced,
                            "placements": [
                                {
                                    "piece_id": pl.piece_id,
                                    "x": pl.x,
                                    "y": pl.y,
                                    "width": pl.width,
                                    "height": pl.height,
                                    "rotated": pl.rotated,
                                }
                                for pl in r.placements
                            ],
                            "svg": solution_to_svg(r, max_width=480),
                        }
                        for r in results
                    ],
                },
            )
        except Exception as exc:  # noqa: BLE001
            send_json(self, {"error": str(exc)}, 400)


def main() -> None:
    host = "127.0.0.1"
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Guillotine bench at http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
