# Adding a method & releasing

PyPI name: `graphrs` · import name: `fast_graph` · version lives only in `Cargo.toml`.

## 1. Add a method (example: `dfs`)

**a. Rust algorithm**: new file `src/algos/dfs.rs`
```rust
pub fn dfs(adj: &[Vec<u32>], start: u32) -> Vec<u32> {
    let mut visited = vec![false; adj.len()];
    let (mut order, mut stack) = (Vec::new(), vec![start]);
    while let Some(u) = stack.pop() {
        if visited[u as usize] { continue; }
        visited[u as usize] = true;
        order.push(u);
        for &v in adj[u as usize].iter().rev() {
            if !visited[v as usize] { stack.push(v); }
        }
    }
    order
}
```
Register it in `src/algos/mod.rs`: `pub mod dfs;`

**b. Expose to Python**: `src/lib.rs`, inside `#[pymethods] impl Graph`:
```rust
fn dfs(&self, py: Python<'_>, start: &Bound<'_, PyAny>) -> PyResult<Vec<u32>> {
    let s = self.node_arg(start)?;          // raises IndexError, never panics
    let adj = &self.adj;
    Ok(py.allow_threads(|| algos::dfs::dfs(adj, s)))
}
```

**c. Type hint**: `python/fast_graph/_core.pyi`:
```python
def dfs(self, start: int) -> List[int]: ...
```

**d. Tests**: `tests/test_graph.py`:
```python
def test_dfs_path():
    assert Graph(3, [(0, 1), (1, 2)]).dfs(0) == [0, 1, 2]

def test_dfs_bad_node():
    with pytest.raises(IndexError):
        Graph(3).dfs(5)
```

**e. Run tests** (Docker, no Rust needed):
```bash
docker build --target builder -t fast-graph:builder .
```
The build fails if any test fails.

**f. Push** and check that CI is green: https://github.com/gauravshinde1729/fast-graph/actions
```bash
git add -A
git commit -m "Add dfs"
git push
```

## 2. Release a new version

1. **Bump the version** in `Cargo.toml`, e.g. `version = "0.2.0"`.
   - new method → `0.2.0`
   - bug fix → `0.2.1`
2. **Update** `CHANGELOG.md` with a line on what's new.
3. **Commit, tag, push**:
   ```bash
   git commit -am "Release 0.2.0"
   git push
   git tag v0.2.0
   git push origin v0.2.0
   ```
4. **Wait about 15 minutes.** GitHub builds wheels for Windows, macOS and Linux, then uploads to PyPI.
   Watch it here: https://github.com/gauravshinde1729/fast-graph/actions
5. **Check it**: https://pypi.org/project/graphrs/
   ```bash
   pip install -U graphrs
   python -c "import fast_graph; print(fast_graph.__version__)"
   ```

## Rules

- The tag must match `Cargo.toml` (`v0.2.0` ↔ `0.2.0`), or the release stops.
- A version number can be published **only once**. To fix a bad release, release `0.2.1`.
- If the release fails **before** uploading, fix it and move the tag:
  ```bash
  git tag -d v0.2.0
  git push origin :refs/tags/v0.2.0
  git tag v0.2.0
  git push origin v0.2.0
  ```
