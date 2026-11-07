"""Prim's and Kruskal's minimum spanning trees: logic only, no UI code.

Written by Ralph as part of his graph package (mst.py). His code is below,
unchanged, except for the two imports at the top: his package had its own
graph.py and step.py, and the same Step and edge_key already live in
dijkstra_logic.py, so they are imported from there.

How it fits together (same as dijkstra_logic.py):
  * prim(graph, source) / kruskal(graph) run the whole algorithm and return
    a list of Step frames: description, pseudocode line, highlights,
    counters, and extra = {"chosen": tree edges so far, "total": their
    weight, "current_edge": the edge being looked at (Kruskal also gives
    "components": node -> its component's root)}.
  * PRIM_PSEUDOCODE / KRUSKAL_PSEUDOCODE are the pseudocode listings, and
    load(algo, language) returns the C / C++ / Java / Python code with the
    pseudocode line each code line belongs to.
"""
import re

from .dijkstra_logic import Step, edge_key   # (was: .graph / .step)

PRIM_PSEUDOCODE = [
    "choose a start node; mark it visited",
    "while not all nodes are visited:",
    "  find the minimum edge from visited to unvisited",
    "  if no such edge exists, stop (disconnected graph)",
    "  add the edge to the tree and visit its new node",
    "return the minimum spanning tree",
]
KRUSKAL_PSEUDOCODE = [
    "sort all edges by increasing weight",
    "make each node its own component",
    "for each edge (u, v) in sorted edges:",
    "  if u and v are in different components:",
    "    add edge; merge their components",
    "  otherwise skip edge (it would form a cycle)",
    "stop when the tree has V - 1 edges",
]


def prim(graph, source=None):
  """Return animation Steps for Prim's algorithm on an undirected graph."""
  if not graph.nodes:
    return []
  source = source if source in graph.nodes else sorted(graph.nodes)[0]
  visited, chosen, steps = {source}, [], []
  stats = {"checks": 0, "skipped": 0}

  def snap(desc, line, edge=None):
    hl = {n: ("source" if n == source else "settled") for n in visited}
    if edge:
      hl[edge_key(*edge[:2])] = "path"
    steps.append(Step(desc, line, hl, {"visited": len(visited), **stats},
                      {"chosen": list(chosen), "total": sum(e[2] for e in chosen),
                       "current_edge": edge}))

  snap(f"Start Prim at node {source}", 0)
  while len(visited) < len(graph.nodes):
    candidates = sorted((w, u, v) for u in visited for v, w in graph.adj[u] if v not in visited)
    if not candidates:
      snap("No edge reaches the remaining nodes; graph is disconnected", 3)
      break
    w, u, v = candidates[0]
    stats["checks"] += len(candidates)
    snap(f"Choose minimum crossing edge {u}-{v} (weight {w})", 2, (u, v, w))
    chosen.append((u, v, w))
    visited.add(v)
    snap(f"Add {u}-{v}; visit {v}. Current tree weight = {sum(e[2] for e in chosen)}", 4, (u, v, w))
  snap(f"Done: MST weight = {sum(e[2] for e in chosen)} using {len(chosen)} edges", 5)
  return steps


def kruskal(graph):
  """Return animation Steps for Kruskal's algorithm with union-find."""
  parent = {n: n for n in graph.nodes}
  rank = {n: 0 for n in graph.nodes}
  chosen, steps = [], []
  stats = {"checks": 0, "skipped": 0}

  def find(x):
    while parent[x] != x:
      parent[x] = parent[parent[x]]
      x = parent[x]
    return x

  def union(a, b):
    ra, rb = find(a), find(b)
    if ra == rb:
      return False
    if rank[ra] < rank[rb]:
      ra, rb = rb, ra
    parent[rb] = ra
    if rank[ra] == rank[rb]:
      rank[ra] += 1
    return True

  edges = sorted((w, min(u, v), max(u, v)) for u, v, w in graph.edges)

  def snap(desc, line, edge=None):
    hl = {n: "settled" for n in graph.nodes if find(n) == n}
    for u, v, w in chosen:
      hl[edge_key(u, v)] = "path"
    if edge:
      hl[edge_key(edge[0], edge[1])] = "relaxing"
    steps.append(Step(desc, line, hl, {"visited": len({find(n) for n in graph.nodes}), **stats},
                      {"chosen": list(chosen), "total": sum(e[2] for e in chosen),
                       "current_edge": edge, "components": {n: find(n) for n in graph.nodes}}))

  snap("Sort all edges by increasing weight", 0)
  for w, u, v in edges:
    if len(chosen) == max(0, len(graph.nodes) - 1):
      break
    stats["checks"] += 1
    snap(f"Check edge {u}-{v} (weight {w})", 2, (u, v, w))
    if union(u, v):
      chosen.append((u, v, w))
      snap(f"Accept {u}-{v}; components merged", 4, (u, v, w))
    else:
      stats["skipped"] += 1
      snap(f"Skip {u}-{v}: it would create a cycle", 5, (u, v, w))
  snap(f"Done: forest weight = {sum(e[2] for e in chosen)} using {len(chosen)} edges", 6)
  return steps


# =====================================================================
#  Added for the Flet page: code listings and learning extras
# =====================================================================
# Code shown in the code panel, tagged like dijkstra_logic.SNIPPETS: a line
# ending in  @@3  belongs to pseudocode line 3 (0-based index into the
# PSEUDOCODE list above). Untagged lines are shown but never highlighted.
LANGUAGES = ["Python", "C", "C++", "Java"]
_KEY = {"Python": "python", "C": "c", "C++": "cpp", "Java": "java"}
TAG = re.compile(r"\s*@@(\d+)\s*$")

PSEUDOCODE = {"prim": PRIM_PSEUDOCODE, "kruskal": KRUSKAL_PSEUDOCODE}

SNIPPETS = {
    # Like the animation: each round scans the edges leaving the tree and
    # takes the cheapest one.
    "prim": {
        "python": r"""
def prim(adj, source):
    visited = {source}                                          @@0
    tree = []                                                   @@0
    while len(visited) < len(adj):                              @@1
        best = None                                             @@2
        for u in visited:                                       @@2
            for v, w in adj[u]:                                 @@2
                if v not in visited and (best is None or w < best[0]):   @@2
                    best = (w, u, v)                            @@2
        if best is None:                                        @@3
            break                                               @@3
        w, u, v = best                                          @@4
        tree.append((u, v, w))                                  @@4
        visited.add(v)                                          @@4
    return tree                                                 @@5
""",
        "c": r"""
int prim(int w[V][V], int source, int parent[V]) {
    int inTree[V] = {0}, total = 0;                             @@0
    inTree[source] = 1;                                         @@0
    for (int added = 1; added < V; added++) {                   @@1
        int bu = -1, bv = -1;                                   @@2
        for (int u = 0; u < V; u++) {                           @@2
            if (!inTree[u]) continue;                           @@2
            for (int v = 0; v < V; v++)                         @@2
                if (w[u][v] && !inTree[v] &&                    @@2
                    (bu == -1 || w[u][v] < w[bu][bv])) {        @@2
                    bu = u; bv = v;                             @@2
                }
        }
        if (bu == -1) break;                                    @@3
        parent[bv] = bu;                                        @@4
        inTree[bv] = 1;                                         @@4
        total += w[bu][bv];                                     @@4
    }
    return total;                                               @@5
}
""",
        "cpp": r"""
int prim(const vector<vector<int>>& w, int source, vector<int>& parent) {
    int n = w.size(), total = 0;
    vector<bool> inTree(n, false);                              @@0
    inTree[source] = true;                                      @@0
    parent.assign(n, -1);                                       @@0
    for (int added = 1; added < n; added++) {                   @@1
        int bu = -1, bv = -1;                                   @@2
        for (int u = 0; u < n; u++) {                           @@2
            if (!inTree[u]) continue;                           @@2
            for (int v = 0; v < n; v++)                         @@2
                if (w[u][v] && !inTree[v] &&                    @@2
                    (bu == -1 || w[u][v] < w[bu][bv])) {        @@2
                    bu = u; bv = v;                             @@2
                }
        }
        if (bu == -1) break;                                    @@3
        parent[bv] = bu;                                        @@4
        inTree[bv] = true;                                      @@4
        total += w[bu][bv];                                     @@4
    }
    return total;                                               @@5
}
""",
        "java": r"""
static int prim(int[][] w, int source, int[] parent) {
    int n = w.length, total = 0;
    boolean[] inTree = new boolean[n];                          @@0
    inTree[source] = true;                                      @@0
    Arrays.fill(parent, -1);                                    @@0
    for (int added = 1; added < n; added++) {                   @@1
        int bu = -1, bv = -1;                                   @@2
        for (int u = 0; u < n; u++) {                           @@2
            if (!inTree[u]) continue;                           @@2
            for (int v = 0; v < n; v++)                         @@2
                if (w[u][v] != 0 && !inTree[v] &&               @@2
                    (bu == -1 || w[u][v] < w[bu][bv])) {        @@2
                    bu = u; bv = v;                             @@2
                }
        }
        if (bu == -1) break;                                    @@3
        parent[bv] = bu;                                        @@4
        inTree[bv] = true;                                      @@4
        total += w[bu][bv];                                     @@4
    }
    return total;                                               @@5
}
""",
    },
    # Sort the edges, then union-find decides whether each one joins two
    # different components (keep it) or would close a cycle (skip it).
    "kruskal": {
        "python": r"""
def find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

def kruskal(nodes, edges):
    edges = sorted(edges, key=lambda e: e[2])                   @@0
    parent = {n: n for n in nodes}                              @@1
    tree = []                                                   @@1
    for u, v, w in edges:                                       @@2
        if len(tree) == len(nodes) - 1:                         @@6
            break                                               @@6
        ru, rv = find(parent, u), find(parent, v)               @@3
        if ru != rv:                                            @@3
            tree.append((u, v, w))                              @@4
            parent[rv] = ru                                     @@4
        else:                                                   @@5
            continue   # it would form a cycle                  @@5
    return tree                                                 @@6
""",
        "c": r"""
typedef struct { int u, v, w; } Edge;

int find(int parent[], int x) {
    while (parent[x] != x) {
        parent[x] = parent[parent[x]];
        x = parent[x];
    }
    return x;
}

int byWeight(const void *a, const void *b) {
    return ((const Edge *)a)->w - ((const Edge *)b)->w;
}

int kruskal(Edge edges[], int E, int parent[V]) {
    qsort(edges, E, sizeof(Edge), byWeight);                    @@0
    for (int i = 0; i < V; i++) parent[i] = i;                  @@1
    int taken = 0, total = 0;                                   @@1
    for (int i = 0; i < E; i++) {                               @@2
        if (taken == V - 1) break;                              @@6
        int ru = find(parent, edges[i].u);                      @@3
        int rv = find(parent, edges[i].v);                      @@3
        if (ru != rv) {                                         @@3
            parent[rv] = ru;                                    @@4
            total += edges[i].w;                                @@4
            taken++;                                            @@4
        } else {                                                @@5
            continue;   // it would form a cycle                @@5
        }
    }
    return total;                                               @@6
}
""",
        "cpp": r"""
struct Edge { int u, v, w; };

int find(vector<int>& parent, int x) {
    while (parent[x] != x) {
        parent[x] = parent[parent[x]];
        x = parent[x];
    }
    return x;
}

vector<Edge> kruskal(int n, vector<Edge> edges) {
    sort(edges.begin(), edges.end(),                            @@0
         [](const Edge& a, const Edge& b) { return a.w < b.w; });   @@0
    vector<int> parent(n);                                      @@1
    iota(parent.begin(), parent.end(), 0);                      @@1
    vector<Edge> tree;                                          @@1
    for (const Edge& e : edges) {                               @@2
        if ((int)tree.size() == n - 1) break;                   @@6
        int ru = find(parent, e.u), rv = find(parent, e.v);     @@3
        if (ru != rv) {                                         @@3
            tree.push_back(e);                                  @@4
            parent[rv] = ru;                                    @@4
        } else {                                                @@5
            continue;   // it would form a cycle                @@5
        }
    }
    return tree;                                                @@6
}
""",
        "java": r"""
static int find(int[] parent, int x) {
    while (parent[x] != x) {
        parent[x] = parent[parent[x]];
        x = parent[x];
    }
    return x;
}

static List<int[]> kruskal(int n, int[][] edges) {   // {u, v, w}
    Arrays.sort(edges, (a, b) -> a[2] - b[2]);                  @@0
    int[] parent = new int[n];                                  @@1
    for (int i = 0; i < n; i++) parent[i] = i;                  @@1
    List<int[]> tree = new ArrayList<>();                       @@1
    for (int[] e : edges) {                                     @@2
        if (tree.size() == n - 1) break;                        @@6
        int ru = find(parent, e[0]), rv = find(parent, e[1]);   @@3
        if (ru != rv) {                                         @@3
            tree.add(e);                                        @@4
            parent[rv] = ru;                                    @@4
        } else {                                                @@5
            continue;   // it would form a cycle                @@5
        }
    }
    return tree;                                                @@6
}
""",
    },
}


def has(algo, lang):
  return _KEY.get(lang) in SNIPPETS.get(algo, {})


def load(algo, lang):
  """Return (display_lines, mapping). mapping: pseudocode line -> [0-based code line numbers]."""
  lines, mapping = [], {}
  text = SNIPPETS[algo][_KEY[lang]].strip("\n")
  for n, raw in enumerate(text.splitlines()):
    m = TAG.search(raw)
    if m:
      mapping.setdefault(int(m.group(1)), []).append(n)
    lines.append(TAG.sub("", raw))
  return lines, mapping


# ---------------------------------------------------------------------
#  Learning extras (the strip under the drawing)
# ---------------------------------------------------------------------
def counts_for(algo, step):
  """{label: number} for the strip; `step` None gives zeros."""
  counters = step.counters if step is not None else {}
  extra = step.extra if step is not None else {}
  chosen = extra.get("chosen", [])
  total = extra.get("total", 0)
  if algo == "prim":
    return {"In tree": counters.get("visited", 0),
            "Edges compared": counters.get("checks", 0),
            "Tree weight": total}
  return {"Edges checked": counters.get("checks", 0),
          "Kept": len(chosen),
          "Skipped (cycle)": counters.get("skipped", 0),
          "Tree weight": total}


COMPLEXITY = {
    "prim": (
        [("This version", "O(V·E)"), ("With a heap", "O(E log V)"),
         ("Space", "O(V)")],
        "Prim's grows one tree from the start node. Each round, this version "
        "(like the code panel) looks at every edge leaving the tree and takes "
        "the cheapest: up to E edges, V − 1 times. Keeping those edges in a "
        "priority queue (binary heap) gives O(E log V). Whatever the start "
        "node, the total weight comes out the same.",
    ),
    "kruskal": (
        [("Sort edges", "O(E log E)"), ("Union-find", "≈ O(1) each"),
         ("Total", "O(E log E)"), ("Space", "O(V + E)")],
        "Kruskal's sorts every edge once (O(E log E)), then walks them from "
        "lightest to heaviest. Union-find tells in almost constant time "
        "whether an edge joins two different pieces (keep it) or two nodes "
        "that are already connected (skip it: it would close a cycle).",
    ),
}


# "About this algorithm" (the (i) card). Both examples use the same graph,
# so the two ways of building a minimum spanning tree compare easily.
_MST_EDGES = "edges: A-B 4, A-C 2, B-C 1, C-D 5\n"

ABOUT = {
    "prim": dict(
        title="Prim's Algorithm",
        summary="Builds a minimum spanning tree (MST): the cheapest set of "
                "edges that connects every node, with no cycles. It grows a "
                "single tree outward from a start node.",
        steps=[
            "Start the tree with any one node.",
            "Look at every edge from a node in the tree to a node outside "
            "it.",
            "Add the cheapest of those edges, and its new node, to the tree.",
            "Repeat until all V nodes are in the tree (V - 1 edges).",
        ],
        example=_MST_EDGES +
                "start at A: cheapest crossing edge A-C (2)\n"
                "then B-C (1), then C-D (5)\n"
                "MST: A-C, B-C, C-D   total weight 8",
        use="Connecting everything as cheaply as possible: cables, pipes, "
            "power lines and roads. It suits dense graphs with many edges.",
        tips=[
            "Any start node gives the same total weight.",
            "An MST is not a shortest-path tree: it minimizes the total "
            "weight, not each route (that is Dijkstra's job).",
            "With a priority queue it runs in O(E log V).",
        ],
    ),
    "kruskal": dict(
        title="Kruskal's Algorithm",
        summary="Also builds a minimum spanning tree, but by looking at the "
                "whole graph: it takes the edges from lightest to heaviest "
                "and keeps each one that doesn't close a cycle.",
        steps=[
            "Sort all the edges by weight.",
            "Every node starts as its own separate piece (component).",
            "For each edge u-v: if u and v are in different pieces, keep the "
            "edge and merge the pieces; if not, skip it (it would make a "
            "cycle).",
            "Stop once the tree has V - 1 edges.",
        ],
        example=_MST_EDGES +
                "sorted: B-C 1, A-C 2, A-B 4, C-D 5\n"
                "B-C keep, A-C keep, A-B skip (A and B already joined),\n"
                "C-D keep  ->  total weight 8",
        use="The same jobs as Prim's (cheapest network). It suits sparse "
            "graphs, and graphs given as a plain list of edges.",
        tips=[
            "Union-find answers \"are these in the same piece?\" almost "
            "instantly.",
            "On a disconnected graph it builds a minimum spanning forest, "
            "one tree per piece.",
            "With equal weights there can be several MSTs, all with the "
            "same total.",
        ],
    ),
}


def complexity_rows(algo):
  return COMPLEXITY[algo][0]


def complexity_note(algo):
  return COMPLEXITY[algo][1]