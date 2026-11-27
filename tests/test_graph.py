import pytest

import fast_graph
from fast_graph import Graph


def test_construct_reports_n_nodes():
    assert Graph(5).n_nodes == 5


def test_import_version():
    assert isinstance(fast_graph.__version__, str) and fast_graph.__version__


def test_bfs_undirected_path():
    assert Graph(3, [(0, 1), (1, 2)]).bfs(0) == [0, 1, 2]
    assert Graph(3, [(0, 1), (1, 2)]).bfs(2) == [2, 1, 0]


def test_bfs_directed_respects_direction():
    g = Graph(3, [(0, 1), (2, 1)], directed=True)
    assert g.bfs(1) == [1]
    assert g.bfs(0) == [0, 1]


def test_bfs_levels_order():
    # 0 -> 1,2 ; 1 -> 3 ; 2 -> 4
    g = Graph(5, [(0, 1), (0, 2), (1, 3), (2, 4)], directed=True)
    assert g.bfs(0) == [0, 1, 2, 3, 4]


def test_bfs_isolated_start():
    assert Graph(4, [(0, 1)]).bfs(3) == [3]


def test_bfs_visits_each_node_once_with_cycle():
    g = Graph(3, [(0, 1), (1, 2), (2, 0)])
    order = g.bfs(0)
    assert sorted(order) == [0, 1, 2] and len(order) == 3


def test_degree_undirected():
    g = Graph(3, [(0, 1), (0, 2)])
    assert [g.degree(i) for i in range(3)] == [2, 1, 1]


def test_degree_directed_is_out_degree():
    g = Graph(3, [(0, 1), (0, 2)], directed=True)
    assert [g.degree(i) for i in range(3)] == [2, 0, 0]


def test_self_loop_undirected_degree_is_2():
    g = Graph(2, [(0, 0)])
    assert g.degree(0) == 2
    assert g.n_edges == 1


def test_self_loop_directed_degree_is_1():
    assert Graph(2, [(0, 0)], directed=True).degree(0) == 1


def test_duplicate_edges_counted():
    g = Graph(2, [(0, 1), (0, 1)])
    assert g.degree(0) == 2 and g.n_edges == 2
    assert g.bfs(0) == [0, 1]


def test_n_edges_undirected_counts_once():
    assert Graph(3, [(0, 1), (1, 2)]).n_edges == 2
    assert Graph(3, [(0, 1), (1, 2)], directed=True).n_edges == 2


def test_add_edge():
    g = Graph(3)
    g.add_edge(0, 2)
    assert g.bfs(0) == [0, 2] and g.n_edges == 1


@pytest.mark.parametrize("bad", [-1, 3, 2**40, -(2**40)])
def test_node_index_errors(bad):
    g = Graph(3)
    with pytest.raises(IndexError):
        g.bfs(bad)
    with pytest.raises(IndexError):
        g.degree(bad)
    with pytest.raises(IndexError):
        g.add_edge(0, bad)
    with pytest.raises(IndexError):
        g.add_edge(bad, 0)


def test_value_errors():
    with pytest.raises(ValueError):
        Graph(-1)
    with pytest.raises(ValueError):
        Graph(2**33)


def test_constructor_edges_validated():
    with pytest.raises(IndexError):
        Graph(2, [(0, 5)])


def test_add_edges_atomic():
    g = Graph(3)
    with pytest.raises(IndexError):
        g.add_edges([(0, 1), (1, 9)])
    assert g.n_edges == 0 and g.degree(0) == 0


def test_empty_graph():
    g = Graph(0)
    assert g.n_nodes == 0 and g.n_edges == 0
    with pytest.raises(IndexError):
        g.bfs(0)
    with pytest.raises(IndexError):
        g.degree(0)


# ---- Task 3: interop ----
import networkx as nx


def test_from_edges():
    g = Graph.from_edges(3, [(0, 1), (1, 2)])
    assert isinstance(g, Graph) and g.bfs(0) == [0, 1, 2]
    assert Graph.from_edges(2, [(0, 1)], directed=True).directed is True


def test_from_networkx_int_nodes():
    nxg = nx.path_graph(5)
    g, mapping = Graph.from_networkx(nxg)
    assert mapping == {i: i for i in range(5)}
    assert g.bfs(mapping[0]) == [0, 1, 2, 3, 4]


def test_from_networkx_string_labels():
    nxg = nx.Graph([("a", "b"), ("b", "c")])
    g, mapping = Graph.from_networkx(nxg)
    assert set(mapping) == {"a", "b", "c"} and sorted(mapping.values()) == [0, 1, 2]
    inv = {v: k for k, v in mapping.items()}
    assert [inv[i] for i in g.bfs(mapping["a"])] == ["a", "b", "c"]


def test_from_networkx_directed():
    nxg = nx.DiGraph([(0, 1), (2, 1)])
    g, mapping = Graph.from_networkx(nxg)
    assert g.directed is True and g.bfs(mapping[1]) == [mapping[1]]


def test_from_networkx_empty_graph():
    g, mapping = Graph.from_networkx(nx.Graph())
    assert g.n_nodes == 0 and mapping == {}


def test_from_networkx_isolated_nodes_kept():
    nxg = nx.Graph()
    nxg.add_nodes_from([5, 6, 7])
    g, mapping = Graph.from_networkx(nxg)
    assert g.n_nodes == 3 and g.n_edges == 0


def test_bfs_matches_networkx_random():
    for directed in (False, True):
        nxg = nx.gnp_random_graph(300, 0.01, seed=42, directed=directed)
        g, mapping = Graph.from_networkx(nxg)
        expected = nx.single_source_shortest_path_length(nxg, 0)
        order = g.bfs(mapping[0])
        assert set(order) == set(expected)
        depths = [expected[n] for n in order]
        assert depths == sorted(depths)  # valid BFS level order


# ---- packaged benchmark smoke test ----
def test_bench_runs_small(capsys):
    from fast_graph.bench import main

    main(["--nodes", "300", "--edges", "900", "--repeats", "1"])
    out = capsys.readouterr().out
    assert "correctness: all libraries reached the same" in out
    assert "fast_graph" in out
