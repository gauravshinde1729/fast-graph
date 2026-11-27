# fast_graph Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship `fast_graph`, a Rust-backed (PyO3/maturin) Python graph package with BFS/degree, benchmarked against networkx and rustworkx, built, tested and packaged entirely inside Docker.

**Architecture:** A Rust `Graph` pyclass (adjacency lists) exposed as `fast_graph._core`, re-exported by a thin pure-Python package that adds networkx interop. A single multi-stage Dockerfile (`builder` -> `artifacts` / `runtime`) builds the wheel, runs pytest and the benchmark, exports the wheel, and yields a Rust-free runtime image.

**Tech Stack:** Rust (stable, via rustup), PyO3 0.22 with `abi3-py39`, maturin, Python 3.12, pytest, networkx, rustworkx, Docker.

**Spec:** `docs/superpowers/specs/2026-11-27-fast-graph-design.md`

## Global Constraints

- Host has only Docker; never run `cargo`/`maturin`/`pytest` on the host. All verification is `docker build ...` (Windows host: PowerShell, use `docker build` flags that work in both shells).
- Layout: `Cargo.toml`, `pyproject.toml`, `src/lib.rs`, `src/algos/` (one module per future algorithm), `python/fast_graph/__init__.py` wrapping private `fast_graph._core`, `tests/test_graph.py`, `benchmarks/bench_graph.py`, `Dockerfile`, `.dockerignore`, `README.md`.
- Nodes are integers `0..n_nodes-1`. Errors: `ValueError` for bad arguments, `IndexError` for out-of-range nodes; never a Rust panic, never `OverflowError`.
- Builder stage installs: `build-essential`, `curl`, `ca-certificates`, rustup, `maturin`, `pytest`, `networkx`, `rustworkx`. Wheel: `maturin build --release --out /dist`.
- Base image `python:3.12-slim`. Runtime stage contains no Rust toolchain.
- Benchmark default: 100,000 nodes / 500,000 random edges, median of several repeats; compares build time and BFS time for fast_graph, networkx, rustworkx.
- Not a git repo currently: skip commit steps unless the user runs `git init`; if so commit per task.

## Review Focus

- `Graph(0)` (empty graph): constructs, `bfs`/`degree` raise `IndexError`, `n_edges == 0`.
- Negative or huge ints (`bfs(-1)`, `degree(n_nodes)`, `add_edge(0, -5)`, `Graph(-1)`): `IndexError` / `ValueError`, not `OverflowError`.
- Self-loops and duplicate edges: kept as given; undirected self-loop adds 2 to degree (matches networkx); BFS visits each node once.
- Directed vs undirected: `degree` is out-degree when directed; BFS follows edge direction.
- `from_networkx` with non-integer node labels: relabelled to `0..n-1` in the graph's node iteration order, returned mapping available; node-less graph works.

---

### Task 1: Docker pipeline + minimal buildable package

**Files:**
- Create: `Dockerfile`, `.dockerignore`, `Cargo.toml`, `pyproject.toml`, `src/lib.rs`, `python/fast_graph/__init__.py`, `python/fast_graph/py.typed`, `tests/test_graph.py`

**Interfaces:**
- Produces: Rust module `fast_graph._core` with `#[pyclass] Graph` constructor `Graph(n_nodes: int, directed: bool = False)` and read-only `n_nodes`; Python `fast_graph.Graph`, `fast_graph.__version__`. Dockerfile stage names `builder`, `artifacts`, `runtime` (stages `artifacts`/`runtime` are filled in Task 5; define `builder` now).

- [ ] **Step 1: Write failing test** in `tests/test_graph.py`: `test_construct_reports_n_nodes` (`Graph(5).n_nodes == 5`), `test_import_version` (`fast_graph.__version__` is a non-empty str).
- [ ] **Step 2: Write `Cargo.toml`** (`name = "fast_graph"`, `[lib] name = "_core"`, `crate-type = ["cdylib"]`, `pyo3 = { version = "0.22", features = ["extension-module", "abi3-py39"] }`) **and `pyproject.toml`** (maturin build-backend, `[tool.maturin] python-source = "python"`, `module-name = "fast_graph._core"`, `features = ["pyo3/extension-module"]`, requires-python >=3.9, optional-dependency `networkx`, dynamic version from Cargo).
- [ ] **Step 3: Implement** minimal `Graph` in `src/lib.rs` (`#[pymodule] fn _core`), validating `n_nodes >= 0` and `<= u32::MAX` via an `i64` argument (`ValueError` otherwise); `python/fast_graph/__init__.py` re-exports `Graph` and defines `__version__` from `importlib.metadata`.
- [ ] **Step 4: Write `Dockerfile` `builder` stage** and `.dockerignore` (target, dist, .venv, .git, `__pycache__`, docs). Stage: install apt deps, rustup (`-y --profile minimal`, `PATH` incl. `~/.cargo/bin`), `pip install maturin pytest networkx rustworkx`, `COPY` project, `maturin build --release --out /dist`, `pip install /dist/*.whl`, `pytest -q`. Order COPY of `Cargo.toml`/`pyproject.toml` first is optional; correctness over caching.
- [ ] **Step 5: Run** `docker build --target builder -t fast-graph:builder .` Expected: build succeeds, pytest reports `2 passed`.

### Task 2: Graph core (edges, BFS, degree, validation)

**Files:**
- Modify: `src/lib.rs`
- Create: `src/algos/mod.rs`, `src/algos/bfs.rs`
- Test: `tests/test_graph.py`

**Interfaces:**
- Consumes: `Graph(n_nodes, directed=False)` from Task 1.
- Produces (Python): `Graph(n_nodes: int, edges: Iterable[tuple[int,int]] | None = None, directed: bool = False)`; `add_edge(u: int, v: int) -> None`; `add_edges(edges: Sequence[tuple[int,int]]) -> None` (single FFI call, atomic: validates all before inserting); `bfs(start: int) -> list[int]` (visit order, neighbours in insertion order, releases the GIL); `degree(node: int) -> int`; `n_nodes`, `n_edges` properties (`n_edges` counts each undirected edge once).
- Produces (Rust): adjacency `Vec<Vec<u32>>` in the `Graph` struct; `algos::bfs::bfs(adj: &[Vec<u32>], start: u32) -> Vec<u32>` (pure Rust, no PyO3 types, so later algorithms follow the same pattern).

- [ ] **Step 1: Write failing tests**: `test_bfs_undirected_path` (edges 0-1,1-2 -> `bfs(0) == [0,1,2]`), `test_bfs_directed_respects_direction` (`Graph(3, [(0,1),(2,1)], directed=True).bfs(1) == [1]`), `test_bfs_levels_order` (star + chain, assert BFS order by level), `test_degree_undirected`, `test_degree_directed_is_out_degree`, `test_self_loop_undirected_degree_is_2`, `test_duplicate_edges_counted`, `test_n_edges_undirected_counts_once`, `test_index_errors` (`bfs(-1)`, `bfs(n)`, `degree(n)`, `add_edge(0, -5)`, `add_edge(0, n)` -> `IndexError`), `test_value_errors` (`Graph(-1)` -> `ValueError`), `test_add_edges_atomic` (one bad edge in list -> `IndexError` and `n_edges` unchanged), `test_empty_graph` (`Graph(0)` constructs; `bfs(0)` raises `IndexError`), `test_isolated_start` (`bfs` of isolated node returns `[start]`).
- [ ] **Step 2: Run** `docker build --target builder .` Expected: FAIL (tests error on missing methods).
- [ ] **Step 3: Implement** in `src/lib.rs` and `src/algos/bfs.rs` per the Interfaces block. All node args accepted as `i64` and range-checked into `u32` (`IndexError`); use a `Vec<bool>` visited array and a `VecDeque`; GIL released with `py.allow_threads` around the BFS call.
- [ ] **Step 4: Run** `docker build --target builder .` Expected: all tests pass.

### Task 3: Python wrapper and networkx interop

**Files:**
- Modify: `python/fast_graph/__init__.py`
- Create: `python/fast_graph/_core.pyi`
- Test: `tests/test_graph.py`

**Interfaces:**
- Consumes: Task 2 `Graph` API.
- Produces: `fast_graph.Graph.from_edges(n_nodes: int, edges: Iterable[tuple[int,int]], directed: bool = False) -> Graph`; `fast_graph.Graph.from_networkx(g: networkx.Graph | networkx.DiGraph) -> tuple[Graph, dict[Hashable, int]]` (mapping node label -> index, in `g.nodes` order; directedness from `g.is_directed()`; networkx imported lazily, clear `ImportError` message if missing). Implement as a Python subclass `class Graph(_core.Graph)` only if PyO3 class is marked `subclass`; otherwise as module-level functions `from_edges`/`from_networkx` plus the same names exposed on `Graph` via the subclass — choose the subclass and mark the pyclass `#[pyclass(subclass)]`. `_core.pyi` declares the full public API with types.

- [ ] **Step 1: Write failing tests**: `test_from_edges`, `test_from_networkx_int_nodes` (BFS from mapped start equals networkx BFS node set and valid level order), `test_from_networkx_string_labels` (mapping returned, bfs correct after mapping back), `test_from_networkx_directed`, `test_from_networkx_empty_graph`, `test_bfs_matches_networkx_random` (seeded `gnp_random_graph`, compare visited sets and per-node BFS depth via `nx.single_source_shortest_path_length`).
- [ ] **Step 2: Run** `docker build --target builder .` Expected: FAIL.
- [ ] **Step 3: Implement** wrapper and stub; add `#[pyclass(subclass)]` in Rust if needed.
- [ ] **Step 4: Run** `docker build --target builder .` Expected: all tests pass.

### Task 4: Benchmark script

**Files:**
- Create: `benchmarks/bench_graph.py`

**Interfaces:**
- Consumes: `fast_graph.Graph.from_edges`, `Graph.bfs`; `networkx.Graph`/`add_edges_from`/`bfs_edges`; `rustworkx.PyGraph`/`add_nodes_from`/`add_edges_from_no_data`/`bfs_search` (or `rustworkx.bfs_successors`, whichever the installed version provides).
- Produces: CLI `python benchmarks/bench_graph.py [--nodes N] [--edges M] [--repeats R] [--seed S]` printing a table (library, build median s, BFS median s, speedup vs networkx). Runs from the builder stage in Docker with default sizes.

- [ ] **Step 1: Implement** with a seeded edge list generated once and shared by all libraries (no self-loops filter needed). Time build = construct graph from the shared edge list; BFS = full traversal from node 0 consuming the iterator. Median over R repeats using `time.perf_counter`. Before timing, assert fast_graph's BFS visited set equals networkx's (fail loudly otherwise). Print header stating the node/edge counts and that build includes bulk edge insertion.
- [ ] **Step 2: Add** `RUN python benchmarks/bench_graph.py` to the Dockerfile `builder` stage after pytest.
- [ ] **Step 3: Run** `docker build --target builder --progress=plain --no-cache-filter builder -t fast-graph:builder .` Expected: table printed in build log, fast_graph timings listed alongside networkx and rustworkx, build succeeds.

### Task 5: Artifacts/runtime stages and README

**Files:**
- Modify: `Dockerfile`
- Create: `README.md`

**Interfaces:**
- Consumes: `/dist/*.whl` from `builder`.
- Produces: stage `artifacts` (`FROM scratch`, `COPY --from=builder /dist/ /`); stage `runtime` (`FROM python:3.12-slim`, copy wheel, `pip install --no-cache-dir`, non-root user, `CMD ["python", "-c", ...]` printing version and a small BFS demo).

- [ ] **Step 1: Add** `artifacts` and `runtime` stages.
- [ ] **Step 2: Verify** `docker build --target artifacts --output type=local,dest=./dist .` produces `dist/fast_graph-*.whl`.
- [ ] **Step 3: Verify** `docker build -t fast-graph:latest .` then `docker run --rm fast-graph:latest` prints the demo; `docker run --rm fast-graph:latest sh -c "command -v cargo || echo no-rust"` prints `no-rust`.
- [ ] **Step 4: Verify** the extracted wheel installs and works in a clean container: `docker run --rm -v "${PWD}/dist:/w" python:3.12-slim sh -c "pip install /w/*.whl && python -c 'import fast_graph; print(fast_graph.Graph(3,[(0,1)]).bfs(0))'"`.
- [ ] **Step 5: Write `README.md`**: prerequisites (Docker only), project layout, build + test + benchmark (`--progress=plain`, how to re-run benchmark with different sizes via `docker run --rm fast-graph:builder python benchmarks/bench_graph.py --nodes ...`), extract wheel, run image, install wheel in a local venv and use as a package (short usage example including `from_networkx`), benchmark-vs-networkx notes (what is timed, caveat about Docker Desktop noise), push to a registry (`docker tag`, `docker login`, `docker push`), host on a Linux server (`docker save | ssh ... docker load` and `docker run`), PowerShell vs bash notes, troubleshooting (BuildKit off, slow first build, rustup network failures). Every command in the README must be one verified in Steps 2-4 or marked "untested here" (registry/ssh).
- [ ] **Step 6: Run** the full pipeline once from scratch (`docker build --no-cache -t fast-graph:latest .`) and confirm green.

---

**Self-review:** Spec coverage — API, errors, algos layout, interop/stubs, benchmark incl. correctness check, three Docker stages, README all mapped to tasks. Names consistent across tasks (`Graph`, `add_edges`, `from_edges`, `from_networkx`). Review Focus items are pinned by tests in Tasks 2-3.
