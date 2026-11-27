mod algos;

use pyo3::exceptions::{PyIndexError, PyOverflowError, PyValueError};
use pyo3::prelude::*;

const MAX_NODES: i64 = u32::MAX as i64;

/// Convert a Python int into i64; ints too large for i64 become `on_overflow`.
fn to_i64(obj: &Bound<'_, PyAny>, on_overflow: fn(&str) -> PyErr, msg: &str) -> PyResult<i64> {
    obj.extract::<i64>().map_err(|e| {
        if e.is_instance_of::<PyOverflowError>(obj.py()) {
            on_overflow(msg)
        } else {
            e
        }
    })
}

fn index_err(msg: &str) -> PyErr {
    PyIndexError::new_err(msg.to_string())
}

fn value_err(msg: &str) -> PyErr {
    PyValueError::new_err(msg.to_string())
}

fn check_n_nodes(n: i64) -> PyResult<usize> {
    if !(0..=MAX_NODES).contains(&n) {
        return Err(PyValueError::new_err("n_nodes must be in 0..=4294967295"));
    }
    Ok(n as usize)
}

#[pyclass(subclass, module = "fast_graph._core")]
pub struct Graph {
    adj: Vec<Vec<u32>>,
    directed: bool,
    n_edges: usize,
}

impl Graph {
    fn check_node(&self, n: i64) -> PyResult<u32> {
        if n < 0 || n as usize >= self.adj.len() {
            return Err(PyIndexError::new_err(format!(
                "node {} out of range for graph with {} nodes",
                n,
                self.adj.len()
            )));
        }
        Ok(n as u32)
    }

    fn node_arg(&self, obj: &Bound<'_, PyAny>) -> PyResult<u32> {
        let n = to_i64(obj, index_err, "node index out of range")?;
        self.check_node(n)
    }

    fn insert(&mut self, u: u32, v: u32) {
        self.adj[u as usize].push(v);
        if !self.directed {
            self.adj[v as usize].push(u);
        }
        self.n_edges += 1;
    }

    fn insert_all(&mut self, edges: &Bound<'_, PyAny>) -> PyResult<()> {
        // Validate everything first so the call is atomic.
        let mut parsed: Vec<(u32, u32)> = Vec::new();
        for item in edges.iter()? {
            let item = item?;
            let (a, b) = item.extract::<(Bound<'_, PyAny>, Bound<'_, PyAny>)>().map_err(|_| {
                PyValueError::new_err("edges must be an iterable of (u, v) pairs")
            })?;
            parsed.push((self.node_arg(&a)?, self.node_arg(&b)?));
        }
        for (u, v) in parsed {
            self.insert(u, v);
        }
        Ok(())
    }
}

#[pymethods]
impl Graph {
    #[new]
    #[pyo3(signature = (n_nodes, edges=None, directed=false))]
    fn new(
        n_nodes: &Bound<'_, PyAny>,
        edges: Option<&Bound<'_, PyAny>>,
        directed: bool,
    ) -> PyResult<Self> {
        let n = to_i64(n_nodes, value_err, "n_nodes must be in 0..=4294967295")?;
        let n = check_n_nodes(n)?;
        let mut g = Graph { adj: vec![Vec::new(); n], directed, n_edges: 0 };
        if let Some(e) = edges {
            g.insert_all(e)?;
        }
        Ok(g)
    }

    #[getter]
    fn n_nodes(&self) -> usize {
        self.adj.len()
    }

    #[getter]
    fn n_edges(&self) -> usize {
        self.n_edges
    }

    #[getter]
    fn directed(&self) -> bool {
        self.directed
    }

    fn add_edge(&mut self, u: &Bound<'_, PyAny>, v: &Bound<'_, PyAny>) -> PyResult<()> {
        let (u, v) = (self.node_arg(u)?, self.node_arg(v)?);
        self.insert(u, v);
        Ok(())
    }

    fn add_edges(&mut self, edges: &Bound<'_, PyAny>) -> PyResult<()> {
        self.insert_all(edges)
    }

    fn bfs(&self, py: Python<'_>, start: &Bound<'_, PyAny>) -> PyResult<Vec<u32>> {
        let s = self.node_arg(start)?;
        let adj = &self.adj;
        Ok(py.allow_threads(|| algos::bfs::bfs(adj, s)))
    }

    fn degree(&self, node: &Bound<'_, PyAny>) -> PyResult<usize> {
        let n = self.node_arg(node)?;
        Ok(self.adj[n as usize].len())
    }

    fn __repr__(&self) -> String {
        format!(
            "Graph(n_nodes={}, n_edges={}, directed={})",
            self.adj.len(),
            self.n_edges,
            if self.directed { "True" } else { "False" }
        )
    }
}

#[pymodule]
fn _core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<Graph>()?;
    Ok(())
}
