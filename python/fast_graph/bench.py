"""Benchmark fast_graph vs networkx vs rustworkx: graph build time and BFS time.

Run with:  python -m fast_graph.bench [--nodes N] [--edges M] [--repeats R] [--seed S]

All libraries receive the same seeded, de-duplicated, self-loop-free edge list.
  build = construct an undirected graph with N nodes from the shared edge list
  bfs   = full breadth-first traversal from node 0 (traversal fully consumed)
"""
from __future__ import annotations

import argparse
import random
import statistics
import time
from typing import Callable, List, Optional, Tuple

try:
    import networkx as nx
    import rustworkx as rx
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "The benchmark needs networkx and rustworkx: pip install \"fast-graph[bench]\""
    ) from exc

from fast_graph import Graph


def make_edges(n: int, m: int, seed: int) -> List[Tuple[int, int]]:
    max_edges = n * (n - 1) // 2
    if m > max_edges:
        raise SystemExit(f"--edges {m} exceeds the {max_edges} possible for {n} nodes")
    rng = random.Random(seed)
    seen = set()
    while len(seen) < m:
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v:
            seen.add((u, v) if u < v else (v, u))
    edges = list(seen)
    rng.shuffle(edges)
    return edges


def median_time(fn: Callable[[], object], repeats: int) -> Tuple[float, object]:
    times, result = [], None
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times), result


# --- builders -------------------------------------------------------------
def build_fg(n, edges):
    return Graph.from_edges(n, edges)


def build_nx(n, edges):
    g = nx.Graph()
    g.add_nodes_from(range(n))
    g.add_edges_from(edges)
    return g


def build_rx(n, edges):
    g = rx.PyGraph()
    g.add_nodes_from(list(range(n)))
    g.add_edges_from_no_data(edges)
    return g


# --- traversals: each returns the set of reached nodes ---------------------
def bfs_fg(g):
    return g.bfs(0)


def bfs_nx(g):
    out = [0]
    out.extend(v for _, v in nx.bfs_edges(g, 0))
    return out


class _Collect(rx.visit.BFSVisitor):
    def __init__(self):
        self.out = [0]

    def tree_edge(self, edge):
        self.out.append(edge[1])


def bfs_rx(g):
    visitor = _Collect()
    rx.bfs_search(g, [0], visitor)
    return visitor.out


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--nodes", type=int, default=100_000)
    ap.add_argument("--edges", type=int, default=500_000)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    edges = make_edges(args.nodes, args.edges, args.seed)
    print(f"graph: {args.nodes:,} nodes, {len(edges):,} undirected edges, "
          f"seed={args.seed}, median of {args.repeats} runs")

    libs = [
        ("networkx", build_nx, bfs_nx),
        ("rustworkx", build_rx, bfs_rx),
        ("fast_graph", build_fg, bfs_fg),
    ]
    results = {}
    reached = {}
    for name, build, bfs in libs:
        build_t, g = median_time(lambda: build(args.nodes, edges), args.repeats)
        bfs_t, order = median_time(lambda: bfs(g), args.repeats)
        results[name] = (build_t, bfs_t)
        reached[name] = (set(order), len(order))

    # Correctness gate: every library must reach the same nodes, each exactly once.
    ref_set, ref_len = reached["networkx"]
    for name, (s, ln) in reached.items():
        if s != ref_set or ln != len(s):
            raise SystemExit(f"CORRECTNESS FAILURE: {name} BFS differs from networkx")
    print(f"correctness: all libraries reached the same {ref_len:,} nodes\n")

    nx_b, nx_t = results["networkx"]
    print(f"{'library':<12}{'build (s)':>12}{'build x':>10}{'bfs (s)':>12}{'bfs x':>10}")
    for name, (b, t) in results.items():
        print(f"{name:<12}{b:>12.4f}{nx_b / b:>9.1f}x{t:>12.4f}{nx_t / t:>9.1f}x")
    print("\n'x' columns = speedup relative to networkx (higher is faster).")


if __name__ == "__main__":
    main()
