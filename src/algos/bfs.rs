use std::collections::VecDeque;

/// Breadth-first visit order from `start`. `start` must be a valid index.
pub fn bfs(adj: &[Vec<u32>], start: u32) -> Vec<u32> {
    let mut visited = vec![false; adj.len()];
    let mut order = Vec::new();
    let mut queue = VecDeque::new();
    visited[start as usize] = true;
    queue.push_back(start);
    while let Some(u) = queue.pop_front() {
        order.push(u);
        for &v in &adj[u as usize] {
            if !visited[v as usize] {
                visited[v as usize] = true;
                queue.push_back(v);
            }
        }
    }
    order
}
