from __future__ import annotations
import ctypes
import os
import platform
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def _library_path() -> Path:
    system = platform.system()
    name = "edmonds_karp.dll" if system == "Windows" else ("libedmonds_karp.dylib" if system == "Darwin" else "libedmonds_karp.so")
    return ROOT / "cpp" / name

def _python_max_flow(n, edges, source, sink):
    graph = [[] for _ in range(n)]
    refs = []
    for u, v, cap in edges:
        a = [v, len(graph[v]), float(cap)]
        b = [u, len(graph[u]), 0.0]
        graph[u].append(a); graph[v].append(b)
        refs.append((u, len(graph[u]) - 1, float(cap)))
    total = 0.0
    eps = 1e-9
    while True:
        parent = [None] * n
        parent[source] = (-1, -1)
        q = deque([source])
        while q and parent[sink] is None:
            u = q.popleft()
            for i, e in enumerate(graph[u]):
                if e[2] > eps and parent[e[0]] is None:
                    parent[e[0]] = (u, i); q.append(e[0])
        if parent[sink] is None:
            break
        add = float("inf"); v = sink
        while v != source:
            u, i = parent[v]; add = min(add, graph[u][i][2]); v = u
        v = sink
        while v != source:
            u, i = parent[v]; e = graph[u][i]
            e[2] -= add; graph[v][e[1]][2] += add; v = u
        total += add
    flows = [cap - graph[u][i][2] for u, i, cap in refs]
    return total, flows

class EdmondsKarp:
    def __init__(self):
        self.lib = None
        path = _library_path()
        if path.exists():
            try:
                lib = ctypes.CDLL(str(path))
                fn = lib.max_flow
                fn.argtypes = [ctypes.c_int, ctypes.c_int,
                    ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
                    ctypes.POINTER(ctypes.c_double), ctypes.c_int, ctypes.c_int,
                    ctypes.POINTER(ctypes.c_double)]
                fn.restype = ctypes.c_double
                self.lib = lib
            except OSError:
                self.lib = None

    @property
    def engine(self):
        return "C++" if self.lib else "Python fallback"

    def solve(self, n, edges, source, sink):
        if not self.lib:
            return _python_max_flow(n, edges, source, sink)
        m = len(edges)
        U = (ctypes.c_int * m)(*(e[0] for e in edges))
        V = (ctypes.c_int * m)(*(e[1] for e in edges))
        C = (ctypes.c_double * m)(*(float(e[2]) for e in edges))
        F = (ctypes.c_double * m)()
        total = self.lib.max_flow(n, m, U, V, C, source, sink, F)
        return float(total), list(F)
