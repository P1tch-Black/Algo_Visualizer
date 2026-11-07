"""Dijkstra's algorithm logic only: no UI code in this file.

Written by a classmate as a small package (step.py, graph.py, dijkstra.py,
snippets.py). The parts for Dijkstra's algorithm are combined here into one
file, with the code itself unchanged.

How it fits together:
  * Graph is an undirected weighted graph: nodes {name: (x, y)} and edges
    [(u, v, weight)]. PRESETS has the ready-made graph; random_graph(n)
    makes a connected random one. Positions are in a 640 x 380 area.
  * dijkstra(graph, source, target) runs the whole algorithm and returns a
    list of Step frames (description, pseudocode line, highlighted nodes and
    edges, counters, and the dist / prev / queue tables). The page plays
    these frames one by one.
  * load("dijkstra", language) returns the C / C++ / Java / Python code plus
    which code lines belong to each pseudocode line.
"""

import math
import random
import re
import string
from dataclasses import dataclass, field


# =====================================================================
#  step.py
# =====================================================================
@dataclass
class Step:
  """One frame in an algorithm animation."""

  description: str
  pseudocode_line: int
  highlights: dict = field(default_factory=dict)
  counters: dict = field(default_factory=dict)
  extra: dict = field(default_factory=dict)


# =====================================================================
#  graph.py
# =====================================================================
def edge_key(u, v):
  """Stable id for an undirected edge, e.g. 'A-B'."""
  return "-".join(sorted((u, v)))


def circle_layout(names, w=640, h=380):
  rx, ry = w / 2 - 30, h / 2 - 30
  n = len(names)
  return {nm: (w / 2 + rx * math.cos(2 * math.pi * i / n - math.pi / 2),
               h / 2 + ry * math.sin(2 * math.pi * i / n - math.pi / 2))
          for i, nm in enumerate(names)}


class Graph:
  """Undirected weighted graph. nodes: name -> (x, y); edges: (u, v, w)."""

  def __init__(self, nodes, edges):
    self.nodes = nodes
    self.edges = edges
    self.adj = {n: [] for n in nodes}
    for u, v, w in edges:
      self.adj[u].append((v, w))
      self.adj[v].append((u, w))


PRESETS = {
    "Classic": Graph(
        {"A": (60, 190), "B": (220, 70), "C": (220, 310),
         "D": (420, 70), "E": (420, 310), "F": (580, 190)},
        [("A", "B", 4), ("A", "C", 2), ("B", "C", 1), ("B", "D", 5), ("C", "D", 8),
         ("C", "E", 10), ("D", "E", 2), ("D", "F", 6), ("E", "F", 3)]),
}


def _crosses(p1, p2, p3, p4):
  """Do segments p1-p2 and p3-p4 cross (not just touch at an end)?"""
  def side(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
  d1, d2 = side(p3, p4, p1), side(p3, p4, p2)
  d3, d4 = side(p1, p2, p3), side(p1, p2, p4)
  return d1 * d2 < 0 and d3 * d4 < 0


def _near(p, a, b, room):
  """Does point p lie within `room` of the segment a-b (an edge passing
  right by a node it doesn't connect)?"""
  (px, py), (ax, ay), (bx, by) = p, a, b
  dx, dy = bx - ax, by - ay
  t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
  return math.dist(p, (ax + t * dx, ay + t * dy)) < room


def random_graph(n, seed=None, extra=None, w=640, h=380):
  """A connected random graph with n nodes that is easy to read: the nodes
  are spread out (never too close), joined first by the shortest links that
  connect them all, then by a few more short edges that cross no other
  edge. Weights are 1 to 9."""
  rng = random.Random(seed)
  names = list(string.ascii_uppercase[:n])
  margin, gap = 40, max(90, min(150, 900 / max(n, 1)))
  pos = {}
  for name in names:
    best = None
    for _try in range(200):
      p = (rng.uniform(margin, w - margin), rng.uniform(margin, h - margin))
      far = min((math.dist(p, q) for q in pos.values()), default=1e9)
      if best is None or far > best[0]:
        best = (far, p)
      if far >= gap:
        break
    pos[name] = best[1]
  pos = {k: (round(x), round(y)) for k, (x, y) in pos.items()}

  # every pair, shortest first
  pairs = sorted((math.dist(pos[a], pos[b]), a, b)
                 for i, a in enumerate(names) for b in names[i + 1:])
  group = {name: name for name in names}

  def root(x):
    while group[x] != x:
      x = group[x]
    return x

  chosen = []
  for _d, a, b in pairs:            # connect everything (shortest links)
    if root(a) != root(b):
      group[root(a)] = root(b)
      chosen.append((a, b))
  want = len(chosen) + (n // 2 + 1 if extra is None else extra)
  for _d, a, b in pairs:            # then a few more, without crossings
    if len(chosen) >= want:
      break
    if (a, b) in chosen:
      continue
    if any(_crosses(pos[a], pos[b], pos[c], pos[d])
           for c, d in chosen if len({a, b, c, d}) == 4):
      continue
    if any(_near(pos[c], pos[a], pos[b], 34) for c in names
           if c not in (a, b)):
      continue
    chosen.append((a, b))
  edges = [(a, b, rng.randint(1, 9)) for a, b in chosen]
  return Graph(pos, edges)


# =====================================================================
#  dijkstra.py
# =====================================================================
INF = float("inf")

PSEUDOCODE = [
    "dist[source] = 0; others = inf",
    "put all nodes in the queue",
    "while the queue is not empty:",
    "  u = node with smallest dist",
    "  mark u as settled",
    "  for each unsettled neighbor v:",
    "    if dist[u] + w < dist[v]:",
    "      dist[v] = dist[u] + w; prev[v] = u",
]


def fmt(d):
  return "inf" if d == INF else str(d)


def dijkstra(graph, source, target=None):
  """Return a list of Steps. Ties are broken alphabetically."""
  dist = {n: INF for n in graph.nodes}
  dist[source] = 0
  prev = {n: None for n in graph.nodes}
  settled = set()
  steps = []
  stats = {"checks": 0, "updates": 0}

  def snap(desc, line, hl=None, **extra):
    h = {n: "settled" for n in settled}
    h.setdefault(source, "source")
    h.update(hl or {})
    queue = sorted((d, n) for n, d in dist.items() if n not in settled and d < INF)
    steps.append(Step(desc, line, h,
                      {"settled": len(settled), **stats},
                      {"dist": dict(dist), "prev": dict(prev),
                       "queue": [(n, d) for d, n in queue], **extra}))

  snap(f"Start: dist[{source}] = 0, every other node = infinity", 0)
  while True:
    cand = sorted((d, n) for n, d in dist.items() if n not in settled and d < INF)
    if not cand:
      break
    d, u = cand[0]
    snap(f"Pick {u}: smallest distance in the queue ({d})", 3, {u: "frontier"})
    settled.add(u)
    snap(f"Settle {u}: its distance {d} is now final", 4)
    for v, w in sorted(graph.adj[u]):
      if v in settled:
        continue
      stats["checks"] += 1
      key, new = edge_key(u, v), d + w
      snap(f"Check edge {u}-{v}: {d} + {w} = {new} vs dist[{v}] = {fmt(dist[v])}",
           6, {key: "relaxing", v: "frontier"})
      if new < dist[v]:
        dist[v], prev[v] = new, u
        stats["updates"] += 1
        snap(f"Update {v}: dist = {new} (via {u})", 7,
             {key: "relaxing", v: "frontier"})

  path = []
  if target is not None and dist[target] < INF:
    n = target
    while n is not None:
      path.append(n)
      n = prev[n]
    path.reverse()
    hl = {n: "path" for n in path}
    hl.update({edge_key(a, b): "path" for a, b in zip(path, path[1:])})
    snap(f"Done: shortest path to {target} is {' -> '.join(path)} (cost {dist[target]})",
         2, hl, path=path)
  elif target is not None:
    snap(f"Done: {target} cannot be reached from {source}", 2)
  else:
    snap("Done: all reachable distances are final", 2)
  return steps


# =====================================================================
#  snippets.py (Dijkstra only; the tree orders are in trees_logic.py)
# =====================================================================
# Code shown in the code panel, one string per algorithm and language.
# 
# Each line may end with a tag like  @@3  meaning "this line belongs to pseudocode line 3"
# (the index into the algorithm's PSEUDOCODE list). Several code lines can share a tag, and
# lines with no tag (e.g. a closing brace) are shown but never highlighted. Tags are
# removed before display. Keep snippets function-only and start every line at the left edge.
LANGUAGES = ["Python", "C", "C++", "Java"]
_KEY = {"Python": "python", "C": "c", "C++": "cpp", "Java": "java"}
TAG = re.compile(r"\s*@@(\d+)\s*$")

SNIPPETS = {
    # Array version: scans for the smallest distance, so it is O(V^2) and matches the animation.
    "dijkstra": {
        "python": r'''
def dijkstra(w, source):
    n = len(w)
    dist = [INF] * n                                            @@0
    dist[source] = 0                                            @@0
    prev = [-1] * n                                             @@0
    done = [False] * n                                          @@1
    while not all(done):                                        @@2
        u = min((v for v in range(n) if not done[v]), key=dist.__getitem__)   @@3
        if dist[u] == INF:                                      @@2
            break                                               @@2
        done[u] = True                                          @@4
        for v in range(n):                                      @@5
            if w[u][v] and not done[v]:                         @@5
                if dist[u] + w[u][v] < dist[v]:                 @@6
                    dist[v] = dist[u] + w[u][v]                 @@7
                    prev[v] = u                                 @@7
    return dist
''',
        "c": r'''
void dijkstra(int w[V][V], int source, int dist[V]) {
    int prev[V], done[V];                                       @@1
    for (int i = 0; i < V; i++) {                               @@0
        dist[i] = INF; prev[i] = -1; done[i] = 0;               @@0
    }                                                           @@0
    dist[source] = 0;                                           @@0
    for (int count = 0; count < V; count++) {                   @@2
        int u = -1;                                             @@3
        for (int v = 0; v < V; v++)                             @@3
            if (!done[v] && (u == -1 || dist[v] < dist[u])) u = v;   @@3
        if (dist[u] == INF) break;                              @@2
        done[u] = 1;                                            @@4
        for (int v = 0; v < V; v++) {                           @@5
            if (w[u][v] && !done[v]) {                          @@5
                if (dist[u] + w[u][v] < dist[v]) {              @@6
                    dist[v] = dist[u] + w[u][v];                @@7
                    prev[v] = u;                                @@7
                }
            }
        }
    }
}
''',
        "cpp": r'''
vector<int> dijkstra(const vector<vector<int>>& w, int source) {
    int n = w.size();
    vector<int> dist(n, INF), prev(n, -1);                      @@0
    vector<bool> done(n, false);                                @@1
    dist[source] = 0;                                           @@0
    for (int count = 0; count < n; count++) {                   @@2
        int u = -1;                                             @@3
        for (int v = 0; v < n; v++)                             @@3
            if (!done[v] && (u == -1 || dist[v] < dist[u])) u = v;   @@3
        if (dist[u] == INF) break;                              @@2
        done[u] = true;                                         @@4
        for (int v = 0; v < n; v++) {                           @@5
            if (w[u][v] == 0 || done[v]) continue;              @@5
            if (dist[u] + w[u][v] < dist[v]) {                  @@6
                dist[v] = dist[u] + w[u][v];                    @@7
                prev[v] = u;                                    @@7
            }
        }
    }
    return dist;
}
''',
        "java": r'''
static int[] dijkstra(int[][] w, int source) {
    int n = w.length;
    int[] dist = new int[n];
    int[] prev = new int[n];
    boolean[] done = new boolean[n];                            @@1
    Arrays.fill(dist, INF);                                     @@0
    Arrays.fill(prev, -1);                                      @@0
    dist[source] = 0;                                           @@0
    for (int count = 0; count < n; count++) {                   @@2
        int u = -1;                                             @@3
        for (int v = 0; v < n; v++)                             @@3
            if (!done[v] && (u == -1 || dist[v] < dist[u])) u = v;   @@3
        if (dist[u] == INF) break;                              @@2
        done[u] = true;                                         @@4
        for (int v = 0; v < n; v++) {                           @@5
            if (w[u][v] == 0 || done[v]) continue;              @@5
            if (dist[u] + w[u][v] < dist[v]) {                  @@6
                dist[v] = dist[u] + w[u][v];                    @@7
                prev[v] = u;                                    @@7
            }
        }
    }
    return dist;
}
''',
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


# =====================================================================
#  Learning extras (the strip under the drawing)
# =====================================================================
# Each frame's counters (see dijkstra) shown under the graph, in this order.
COUNTER_LABELS = [("settled", "Settled"), ("checks", "Edges checked"),
                  ("updates", "Distance updates")]

COMPLEXITY_NOTE = ("This version (like the code panel) scans every unsettled node "
                   "to find the smallest distance, V times: O(V²), which is fine "
                   "for small or dense graphs. A priority queue (binary heap) finds "
                   "it in O(log V), giving O((V + E) log V). Space is O(V) for "
                   "dist, prev and the settled set. Dijkstra's needs weights that "
                   "are 0 or more.")


# "About Dijkstra's algorithm" (the (i) card).
ABOUT = dict(
    title="Dijkstra's Algorithm",
    summary="Finds the shortest path from a start node to every other node, "
            "in a graph whose edge weights are 0 or more. It settles nodes "
            "one at a time, always the closest one not yet settled.",
    steps=[
        "Set dist[start] = 0 and every other distance to infinity.",
        "Pick the unsettled node u with the smallest distance. Its distance "
        "is now final: u is settled.",
        "Relax each edge u-v: if dist[u] + weight < dist[v], update dist[v] "
        "and remember u as v's previous node.",
        "Repeat until every reachable node is settled.",
        "To read a path, follow the previous nodes back from the target.",
    ],
    example="edges: A-B 4, A-C 2, B-C 1\n"
            "settle A (0):  B = 4, C = 2\n"
            "settle C (2):  B via C = 2 + 1 = 3 < 4, update B\n"
            "settle B (3)\n"
            "shortest A to B: A -> C -> B, cost 3",
    use="GPS and map routing, internet routing (OSPF), and path finding in "
        "games: anywhere edges have a non-negative cost.",
    tips=[
        "Negative weights break it; use Bellman-Ford for those.",
        "Once a node is settled its distance never changes again.",
        "With a priority queue (binary heap) it runs in O((V + E) log V).",
    ],
)


def counts_for(step):
  """{label: number} for the strip; `step` None gives zeros."""
  counters = step.counters if step is not None else {}
  return {label: counters.get(key, 0) for key, label in COUNTER_LABELS}


def complexity_rows():
  return [("This version", "O(V²)"), ("With a heap", "O((V + E) log V)"),
          ("Space", "O(V)")]
