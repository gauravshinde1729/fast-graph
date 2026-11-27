# graphrs

Fast integer-indexed graphs for Python with a Rust core (PyO3 + maturin). Nodes are `0..n_nodes-1`; graphs can be directed or undirected.

```bash
pip install graphrs
```

The package installs as `graphrs` and is imported as `fast_graph`.

Pre-built wheels: Windows x64, Linux x86_64/aarch64, macOS Intel/Apple Silicon, CPython 3.10+. No Rust needed to install.

## Usage

```python
from fast_graph import Graph

g = Graph(5, [(0, 1), (0, 2), (1, 3), (2, 4)])   # undirected
g.add_edge(3, 4)
g.add_edges([(0, 3), (1, 4)])                     # bulk insert, one call (atomic)
g.bfs(0)          # [0, 1, 2, 3, 4]  visit order
g.degree(0)       # out-degree when directed
g.n_nodes, g.n_edges, g.directed

d = Graph(3, [(0, 1), (2, 1)], directed=True)

# From networkx: labels become 0..n-1, mapping is returned
import networkx as nx
g, mapping = Graph.from_networkx(nx.karate_club_graph())
g.bfs(mapping[0])
```

Errors: `ValueError` for bad arguments (e.g. `Graph(-1)`), `IndexError` for nodes outside `0..n_nodes-1`. Self-loops and parallel edges are kept; an undirected self-loop adds 2 to degree (same as networkx).

## Benchmark against networkx on your machine

```bash
pip install "graphrs[bench]"        # also installs networkx and rustworkx
python -m fast_graph.bench             # 100k nodes, 500k edges, median of 5 runs
python -m fast_graph.bench --nodes 200000 --edges 1000000 --repeats 3
```

Every library gets the same seeded, de-duplicated edge list. **build** = construct an undirected graph from it; **bfs** = full traversal from node 0. The script first checks that all libraries reach the same nodes, then prints a table with speedups relative to networkx. Sample (Docker, Linux x86_64, 100k nodes / 500k edges):

| library    | build (s) | bfs (s) |
|------------|-----------|---------|
| networkx   | 3.92      | 1.68    |
| rustworkx  | 0.14      | 0.69    |
| fast_graph | 0.17      | 0.019   |

To compare on your own graph:

```python
import time, networkx as nx
from fast_graph import Graph

G = nx.gnm_random_graph(200_000, 1_000_000, seed=1)
g, m = Graph.from_networkx(G)

t = time.perf_counter(); list(nx.bfs_edges(G, 0)); print("networkx  ", time.perf_counter() - t)
t = time.perf_counter(); g.bfs(m[0]);              print("fast_graph", time.perf_counter() - t)
```

## Development

You need either Rust + Python locally, or only Docker.

**With Docker only** (builds the wheel, runs tests and the benchmark):

```bash
docker build --target builder -t fast-graph:builder .
docker run --rm fast-graph:builder pytest -q
docker run --rm fast-graph:builder python -m fast_graph.bench
```

**With Rust installed** ([rustup.rs](https://rustup.rs)):

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"                           # builds the Rust extension in place
pytest -q
```

After changing Rust code, re-run `pip install -e ".[dev]"` (or `maturin develop --release`).

Adding methods and publishing new versions: see [RELEASING.md](RELEASING.md).

## Layout

```
src/lib.rs                     PyO3 Graph class + argument validation
src/algos/                     pure-Rust algorithms (bfs.rs; add new ones here)
python/fast_graph/__init__.py  public package (wraps private fast_graph._core)
python/fast_graph/_core.pyi    type stubs
python/fast_graph/bench.py     benchmark (python -m fast_graph.bench)
tests/test_graph.py            pytest suite
.github/workflows/ci.yml       tests on Linux/Windows/macOS for every push/PR
.github/workflows/release.yml  builds all wheels and publishes on version tags
Dockerfile                     local build/test without Rust; slim runtime image
```

## Docker image (optional)

```bash
docker build -t fast-graph:latest .                                   # runtime image (~190 MB, no Rust)
docker run --rm fast-graph:latest                                     # demo
docker build --target artifacts --output type=local,dest=./dist .     # extract the Linux wheel
```

## License

MIT
