"""fast_graph: integer-indexed graphs with a Rust core."""
from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version as _version
from typing import Any, Dict, Hashable, Iterable, Tuple

from fast_graph import _core

try:
    __version__ = _version("fast_graph")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0"


class Graph(_core.Graph):
    """Integer-indexed graph (nodes ``0..n_nodes-1``), directed or undirected."""

    __slots__ = ()

    @classmethod
    def from_edges(
        cls, n_nodes: int, edges: Iterable[Tuple[int, int]], directed: bool = False
    ) -> "Graph":
        return cls(n_nodes, edges, directed)

    @classmethod
    def from_networkx(cls, g: Any) -> Tuple["Graph", Dict[Hashable, int]]:
        """Build from a networkx graph.

        Returns ``(graph, mapping)`` where ``mapping`` maps each networkx node
        label to its index, assigned in ``g.nodes`` iteration order.
        """
        mapping = {node: i for i, node in enumerate(g.nodes)}
        edges = [(mapping[u], mapping[v]) for u, v in g.edges()]
        return cls(len(mapping), edges, g.is_directed()), mapping


__all__ = ["Graph", "__version__"]
