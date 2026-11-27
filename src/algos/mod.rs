//! Pure-Rust graph algorithms. Each algorithm lives in its own module and
//! operates on a plain adjacency list (`&[Vec<u32>]`), with no PyO3 types.
//! Add `dfs`, `shortest_path`, `components`, `topo` here later.
pub mod bfs;
