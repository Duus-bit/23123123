from __future__ import annotations

import argparse
import json
import sys

from guillotine.benchmark import results_table, run_benchmark
from guillotine.instances import demo_instances, dump_instance, load_instance, random_instance
from guillotine.registry import list_algorithms
from guillotine.svg_render import solution_to_svg


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m guillotine",
        description="Testbench for Guillotine cutting algorithms",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    s_list = sub.add_parser("list", help="List available algorithms")
    s_list.set_defaults(func=cmd_list)

    s_bench = sub.add_parser("bench", help="Run all algorithms on an instance")
    s_bench.add_argument("--instance", default="toy", help="demo name, 'random', or JSON path")
    s_bench.add_argument("--seed", type=int, default=42)
    s_bench.add_argument("--n", type=int, default=12, help="pieces for random")
    s_bench.add_argument("--stock-w", type=float, default=200)
    s_bench.add_argument("--stock-h", type=float, default=100)
    s_bench.add_argument("--kerf", type=float, default=0.0)
    s_bench.add_argument("--algo", action="append", dest="algos", help="Limit to algorithm(s)")
    s_bench.add_argument("--json", action="store_true", help="Emit JSON summaries")
    s_bench.add_argument("--svg-dir", default=None, help="Write one SVG per algorithm")
    s_bench.add_argument("--exact-nodes", type=int, default=50_000)
    s_bench.set_defaults(func=cmd_bench)

    s_export = sub.add_parser("export-demo", help="Write a demo instance to JSON")
    s_export.add_argument("--instance", default="mixed")
    s_export.add_argument("-o", "--output", required=True)
    s_export.set_defaults(func=cmd_export)

    return p


def cmd_list(_: argparse.Namespace) -> int:
    for a in list_algorithms():
        print(f"{a['name']:<22} {a['description']}")
    return 0


def _load(args: argparse.Namespace):
    demos = demo_instances()
    if args.instance in demos:
        return demos[args.instance]
    if args.instance == "random":
        return random_instance(
            n=args.n,
            stock_w=args.stock_w,
            stock_h=args.stock_h,
            seed=args.seed,
            kerf=args.kerf,
        )
    return load_instance(args.instance)


def cmd_bench(args: argparse.Namespace) -> int:
    stock, pieces = _load(args)
    results = run_benchmark(
        stock,
        pieces,
        algorithm_names=args.algos,
        exact_max_nodes=args.exact_nodes,
    )
    if args.json:
        print(json.dumps([r.summary() for r in results], indent=2))
    else:
        print(f"Stock {stock.width}×{stock.height}  kerf={stock.kerf}  pieces={len(pieces)}")
        print(results_table(results))
        for r in results:
            if r.notes:
                print(f"  · {r.algorithm}: {r.notes}")

    if args.svg_dir:
        from pathlib import Path

        out = Path(args.svg_dir)
        out.mkdir(parents=True, exist_ok=True)
        for r in results:
            (out / f"{r.algorithm}.svg").write_text(solution_to_svg(r), encoding="utf-8")
        print(f"Wrote SVGs to {out}", file=sys.stderr)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    demos = demo_instances()
    if args.instance not in demos:
        print(f"Unknown demo '{args.instance}'. Choose: {', '.join(demos)}", file=sys.stderr)
        return 1
    stock, pieces = demos[args.instance]
    dump_instance(args.output, stock, pieces)
    print(f"Wrote {args.output}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
