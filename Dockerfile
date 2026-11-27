# syntax=docker/dockerfile:1
FROM python:3.12-slim AS builder
ENV DEBIAN_FRONTEND=noninteractive \
    PATH=/root/.cargo/bin:$PATH \
    PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal
RUN pip install maturin pytest networkx rustworkx
WORKDIR /app
COPY Cargo.toml pyproject.toml README.md LICENSE ./
COPY src ./src
COPY python ./python
RUN --mount=type=cache,target=/root/.cargo/registry \
    --mount=type=cache,target=/app/target \
    maturin build --release --out /dist
RUN pip install /dist/*.whl
COPY tests ./tests
COPY benchmarks ./benchmarks
RUN pytest -q
RUN python benchmarks/bench_graph.py

# ---- Stage: export only the wheel (docker build --target artifacts --output ./dist .)
FROM scratch AS artifacts
COPY --from=builder /dist/ /

# ---- Stage: slim runtime, wheel only, no Rust toolchain
FROM python:3.12-slim AS runtime
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONUNBUFFERED=1
RUN --mount=type=bind,from=builder,source=/dist,target=/dist \
    pip install --no-cache-dir /dist/*.whl
RUN useradd --create-home app
USER app
WORKDIR /home/app
CMD ["python", "-c", "import fast_graph as fg; g = fg.Graph(5, [(0,1),(0,2),(1,3),(2,4)]); print('fast_graph', fg.__version__, g); print('bfs(0) =', g.bfs(0)); print('degree(0) =', g.degree(0))"]
