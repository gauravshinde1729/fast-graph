# Adding methods and releasing

## One-time setup

1. **GitHub repo**: `https://github.com/gauravshinde1729/fast-graph` (the URLs in `pyproject.toml` point here). Push this project to `main`.
2. **GitHub environments**: repo → Settings → Environments → create `pypi` and `testpypi`. Optionally add yourself as a required reviewer on `pypi`, so every release waits for your click.
3. **PyPI Trusted Publisher** (no API token needed): pypi.org → Your account → Publishing → *Add a new pending publisher*:
   - PyPI project name: `fast-graph`
   - Owner: `gauravshinde1729`
   - Repository: `fast-graph`
   - Workflow name: `release.yml`
   - Environment: `pypi`
4. **TestPyPI** (optional dry run): same on test.pypi.org, with Environment `testpypi`. TestPyPI is a separate account.

## Adding a method (example: `dfs`)

1. **Algorithm in pure Rust**: create `src/algos/dfs.rs` with
   `pub fn dfs(adj: &[Vec<u32>], start: u32) -> Vec<u32>`, and add `pub mod dfs;` to `src/algos/mod.rs`.
2. **Expose it** in `src/lib.rs` inside `#[pymethods] impl Graph`, following `bfs`:
   ```rust
   fn dfs(&self, py: Python<'_>, start: &Bound<'_, PyAny>) -> PyResult<Vec<u32>> {
       let s = self.node_arg(start)?;            // IndexError on bad node, never a panic
       let adj = &self.adj;
       Ok(py.allow_threads(|| algos::dfs::dfs(adj, s)))
   }
   ```
3. **Type stub**: add `def dfs(self, start: int) -> List[int]: ...` to `python/fast_graph/_core.pyi`.
4. **Tests** in `tests/test_graph.py`: normal cases, directed vs undirected, `IndexError` for `-1` / `n_nodes`, and a comparison against networkx.
5. **Optional**: add it to `python/fast_graph/bench.py`.
6. Run the tests (`pytest -q` locally, or the Docker commands in the README), open a PR or push to `main`. CI runs on Linux, Windows and macOS.

## Releasing a new version

PyPI never allows re-uploading a version number, so every release needs a new version.

1. Bump `version` in **`Cargo.toml`**. This is the only place; `pyproject.toml` reads it.
   - New method → minor (`0.1.0` → `0.2.0`)
   - Bug fix → patch (`0.2.0` → `0.2.1`)
   - Breaking API change → major (or minor while still `0.x`)
2. Move the `CHANGELOG.md` entries under the new version with today's date.
3. Commit and push to `main`, then wait for CI to pass.
4. **Optional dry run**: GitHub → Actions → *Release* → *Run workflow*. It publishes to TestPyPI; check with
   `pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple fast-graph==X.Y.Z`
5. **Release**: tag and push:
   ```bash
   git tag v0.2.0
   git push origin v0.2.0
   ```
   The *Release* workflow checks that the tag matches `Cargo.toml`. It then builds and tests wheels for every platform plus the sdist, and publishes to PyPI. Approve the `pypi` environment if you set a reviewer.
6. Verify: `pip install -U fast-graph` then `python -c "import fast_graph; print(fast_graph.__version__)"`.

If a release job fails before publishing, fix it, delete the tag (`git tag -d v0.2.0 && git push origin :refs/tags/v0.2.0`) and tag again. If it already published, bump to the next patch version instead.
