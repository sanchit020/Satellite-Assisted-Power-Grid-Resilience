#include <algorithm>
#include <queue>
#include <vector>

#if defined(_WIN32) || defined(__WIN32__)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

struct Edge { int to, rev, original; double cap; };

extern "C" EXPORT double max_flow(int n, int m, const int* U, const int* V,
                                  const double* C, int source, int sink,
                                  double* edge_flow) {
    std::vector<std::vector<Edge>> g(n);
    std::vector<std::pair<int,int>> refs(m);
    for (int k = 0; k < m; ++k) {
        int u = U[k], v = V[k];
        Edge a{v, (int)g[v].size(), k, C[k]};
        Edge b{u, (int)g[u].size(), -1, 0.0};
        refs[k] = {u, (int)g[u].size()};
        g[u].push_back(a); g[v].push_back(b);
    }
    const double eps = 1e-9;
    double total = 0.0;
    while (true) {
        std::vector<int> pu(n, -1), pe(n, -1);
        std::queue<int> q; q.push(source); pu[source] = source;
        while (!q.empty() && pu[sink] == -1) {
            int u = q.front(); q.pop();
            for (int i = 0; i < (int)g[u].size(); ++i) {
                const Edge& e = g[u][i];
                if (e.cap > eps && pu[e.to] == -1) {
                    pu[e.to] = u; pe[e.to] = i; q.push(e.to);
                }
            }
        }
        if (pu[sink] == -1) break;
        double add = 1e100;
        for (int v = sink; v != source; v = pu[v])
            add = std::min(add, g[pu[v]][pe[v]].cap);
        for (int v = sink; v != source; v = pu[v]) {
            Edge& e = g[pu[v]][pe[v]];
            e.cap -= add; g[v][e.rev].cap += add;
        }
        total += add;
    }
    for (int k = 0; k < m; ++k) {
        int u = refs[k].first;
        int i = refs[k].second;
        edge_flow[k] = C[k] - g[u][i].cap;
    }
    return total;
}
