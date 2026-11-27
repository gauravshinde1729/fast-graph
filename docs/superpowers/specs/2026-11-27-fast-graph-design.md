# fast_graph design

## Intent
A reusable Python package (`fast_graph`) with a Rust core (PyO3 + maturin) that the user can install as a wheel and benchmark against `networkx` (and `rustworkx`). Delivered through a multi-stage Docker build so no Rust is needed on the host.

## Goals
- Integer-indexed `Graph` (nodes `0..n_nodes-1`), directed and undirected, with `bfs(start)` and `degree(node)`.
- Installable library: clean public API, type stubs (`py.typed`, `_core.pyi`), version string, interop helpers with networkx (`Graph.from_networkx`, `Graph.from_edges`).
- Benchmark vs networkx and rustworkx: build time and BFS time; also verifies BFS correctness against networkx (same visited set and valid BFS levels) before timing.
- Errors: `ValueError` (bad args, e.g. negative n_nodes) and `IndexError` (node out of range); no panics across FFI.
- Layout ready for dfs, shortest paths, components, cycle/topo checks (`src/algos/` modules).
- Docker: `builder` (build wheel, pytest, benchmark), `artifacts` (scratch, wheel only; extract with `--output`), `runtime` (slim, wheel only, no Rust).
- README: run locally with Docker only; build, test, benchmark, extract wheel, run, install in venv, push to registry / Linux server, Windows quoting, troubleshooting.

## Non-goals
PyPI publishing, weighted edges, algorithms beyond bfs/degree (for now).

## Anti-goals
Benchmark that is unfair to networkx (e.g. timing graph construction in one library but not the other without saying so), or a build that needs host Rust.

## Approaches
1. One Dockerfile with named stages (chosen).
2. Docker Compose wrapper: extra file, no benefit.
3. Local venv + host Rust: violates the no-host-Rust requirement.

## Decisions
- API: `Graph(n_nodes, edges=None, directed=False)`, `add_edge(u, v)`, `bfs(start) -> list[int]` (visit order), `degree(node)` (out-degree if directed), `n_nodes`, `n_edges`, `from_edges`, `from_networkx`.
- Rust: adjacency lists (`Vec<Vec<u32>>`), BFS releases the GIL; bulk edge construction in one FFI call for fast build.
- Benchmark: 100k nodes / 500k random edges (configurable via CLI/env), median of several repeats, table output. Build time reported both for bulk edge-list construction in each library.
- Base image `python:3.12-slim`.

## Left to the builder
Exact Rust internals, test cases beyond the obvious, benchmark formatting.
