# Changelog

All notable changes are listed here. Versions follow [Semantic Versioning](https://semver.org/).

## [0.1.0] - unreleased
### Added
- `Graph` with integer-indexed nodes, directed/undirected, `add_edge`, `add_edges`, `bfs`, `degree`, `n_nodes`, `n_edges`.
- `Graph.from_edges`, `Graph.from_networkx`.
- Packaged benchmark: `python -m fast_graph.bench` (install with `fast-graph[bench]`).
