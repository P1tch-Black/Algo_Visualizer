"""Breadth-first and depth-first search on a graph: logic only, no UI code.

Same shape as dijkstra_logic.py and graphs_logic.py, so the Graphs page
plays them the same way:
  * bfs(graph, source) / dfs(graph, source) run the whole search and return
    a list of Step frames: description, pseudocode line, highlights
    (node or edge key -> role), counters, and extra =
        {"order": nodes in the order they were visited,
         "parent": node -> the node it was reached from (tree edges),
         "queue": BFS's queue, front first,  or  "stack": DFS's calls,
         "level": BFS: node -> edges from the source,
         "current_edge": the edge being looked at}
  * PSEUDOCODE[algo] and load(algo, language) give the code, tagged with
    the pseudocode line each code line belongs to.
Neighbours are taken in alphabetical order (the code's adjacency matrix
order), so the animation and the code agree. Weights are ignored: BFS and
DFS only follow the edges.
"""

import re

from .dijkstra_logic import Step, edge_key

PSEUDOCODE = {
    "bfs": [
        "mark source visited; queue = [source]",
        "while the queue is not empty:",
        "  u = take the front of the queue; visit u",
        "  for each neighbour v of u:",
        "    if v is not visited:",
        "      mark v visited; parent[v] = u; add v to the back",
    ],
    "dfs": [
        "dfs(u):",
        "  mark u visited; visit u",
        "  for each neighbour v of u:",
        "    if v is not visited:",
        "      parent[v] = u; dfs(v)",
        "  return (back to the caller)",
    ],
}


def _frames(graph, source):
  """Shared bookkeeping: the frames list and a snap() that fills a Step."""
  steps = []
  stats = {"visited": 0, "checks": 0}

  def snap(desc, line, order, parent, current=None, edge=None, waiting=(),
           **extra):
    hl = {n: "frontier" for n in waiting}
    hl.update({n: "settled" for n in order})
    for child, par in parent.items():
      hl[edge_key(child, par)] = "tree"
    if current is not None:
      hl[current] = "current"
    if edge is not None:
      hl[edge_key(*edge)] = "relaxing"
    steps.append(Step(desc, line, hl, dict(stats, visited=len(order)),
                      dict(order=list(order), parent=dict(parent),
                           current_edge=edge, **extra)))
  return steps, stats, snap


def bfs(graph, source):
  """Breadth-first search: a queue, so nodes come out level by level."""
  steps, stats, snap = _frames(graph, source)
  if source not in graph.nodes:
    return steps
  visited, queue, order, parent = {source}, [source], [], {}
  level = {source: 0}

  def s(desc, line, current=None, edge=None):
    snap(desc, line, order, parent, current, edge, waiting=queue,
         queue=list(queue), level=dict(level))

  s(f"Start at {source}: mark it visited and put it in the queue.", 0)
  while queue:
    s(f"The queue has {len(queue)} node(s): keep going.", 1)
    u = queue.pop(0)
    order.append(u)
    s(f"Take {u} from the front of the queue and visit it (level "
      f"{level[u]}).", 2, current=u)
    for v, _w in sorted(graph.adj[u]):
      stats["checks"] += 1
      s(f"Neighbour {v} of {u}: visited already? "
        f"{'Yes, skip it' if v in visited else 'No'}.", 4, current=u,
        edge=(u, v))
      if v not in visited:
        visited.add(v)
        parent[v] = u
        level[v] = level[u] + 1
        queue.append(v)
        s(f"Mark {v} visited (level {level[v]}) and add it to the back of "
          "the queue.", 5, current=u, edge=(u, v))
  missed = sorted(set(graph.nodes) - visited)
  s(f"Done: BFS order {', '.join(order)}"
    + (f". {', '.join(missed)} can't be reached from {source}."
       if missed else "."), 1)
  return steps


def dfs(graph, source):
  """Depth-first search, recursive: go as deep as possible, then back up.
  The call stack shows the calls still running."""
  steps, stats, snap = _frames(graph, source)
  if source not in graph.nodes:
    return steps
  visited, order, parent, stack = set(), [], {}, []

  def s(desc, line, current=None, edge=None):
    snap(desc, line, order, parent, current, edge, waiting=stack,
         stack=list(stack))

  def visit(u):
    stack.append(u)
    s(f"dfs({u})", 0, current=u)
    visited.add(u)
    order.append(u)
    s(f"Mark {u} visited and visit it (number {len(order)}).", 1, current=u)
    for v, _w in sorted(graph.adj[u]):
      stats["checks"] += 1
      s(f"Neighbour {v} of {u}: visited already? "
        f"{'Yes, skip it' if v in visited else 'No: go deeper'}.", 3,
        current=u, edge=(u, v))
      if v not in visited:
        parent[v] = u
        s(f"parent[{v}] = {u}; call dfs({v}).", 4, current=u, edge=(u, v))
        visit(v)
        s(f"Back in dfs({u}) after dfs({v}).", 2, current=u)
    stack.pop()
    s(f"Every neighbour of {u} is done: return"
      + (f" to dfs({stack[-1]})." if stack else "."), 5,
      current=stack[-1] if stack else None)

  visit(source)
  missed = sorted(set(graph.nodes) - visited)
  s(f"Done: DFS order {', '.join(order)}"
    + (f". {', '.join(missed)} can't be reached from {source}."
       if missed else "."), 5)
  return steps


# =====================================================================
#  Code listings (tagged like dijkstra_logic.SNIPPETS)
# =====================================================================
LANGUAGES = ["Python", "C", "C++", "Java"]
_KEY = {"Python": "python", "C": "c", "C++": "cpp", "Java": "java"}
TAG = re.compile(r"\s*@@(\d+)\s*$")

SNIPPETS = {
    "bfs": {
        "python": r'''
def bfs(adj, source):
    visited = {source}                          @@0
    queue = deque([source])                     @@0
    order = []
    while queue:                                @@1
        u = queue.popleft()                     @@2
        order.append(u)                         @@2
        for v in adj[u]:                        @@3
            if v not in visited:                @@4
                visited.add(v)                  @@5
                queue.append(v)                 @@5
    return order
''',
        "c": r'''
void bfs(int w[V][V], int source) {
    int visited[V] = {0}, queue[V];             @@0
    int head = 0, tail = 0;                     @@0
    visited[source] = 1;                        @@0
    queue[tail++] = source;                     @@0
    while (head < tail) {                       @@1
        int u = queue[head++];                  @@2
        visit(u);                               @@2
        for (int v = 0; v < V; v++) {           @@3
            if (w[u][v] && !visited[v]) {       @@4
                visited[v] = 1;                 @@5
                queue[tail++] = v;              @@5
            }
        }
    }
}
''',
        "cpp": r'''
vector<int> bfs(const vector<vector<int>>& w, int source) {
    int n = w.size();
    vector<bool> visited(n, false);             @@0
    queue<int> q;                               @@0
    vector<int> order;
    visited[source] = true;                     @@0
    q.push(source);                             @@0
    while (!q.empty()) {                        @@1
        int u = q.front(); q.pop();             @@2
        order.push_back(u);                     @@2
        for (int v = 0; v < n; v++) {           @@3
            if (w[u][v] && !visited[v]) {       @@4
                visited[v] = true;              @@5
                q.push(v);                      @@5
            }
        }
    }
    return order;
}
''',
        "java": r'''
static List<Integer> bfs(int[][] w, int source) {
    int n = w.length;
    boolean[] visited = new boolean[n];         @@0
    ArrayDeque<Integer> queue = new ArrayDeque<>();   @@0
    List<Integer> order = new ArrayList<>();
    visited[source] = true;                     @@0
    queue.add(source);                          @@0
    while (!queue.isEmpty()) {                  @@1
        int u = queue.poll();                   @@2
        order.add(u);                           @@2
        for (int v = 0; v < n; v++) {           @@3
            if (w[u][v] != 0 && !visited[v]) {  @@4
                visited[v] = true;              @@5
                queue.add(v);                   @@5
            }
        }
    }
    return order;
}
''',
    },
    "dfs": {
        "python": r'''
def dfs(adj, u, visited, order):                @@0
    visited.add(u)                              @@1
    order.append(u)                             @@1
    for v in adj[u]:                            @@2
        if v not in visited:                    @@3
            dfs(adj, v, visited, order)         @@4
    return                                      @@5
''',
        "c": r'''
void dfs(int w[V][V], int u, int visited[V]) {  @@0
    visited[u] = 1;                             @@1
    visit(u);                                   @@1
    for (int v = 0; v < V; v++)                 @@2
        if (w[u][v] && !visited[v])             @@3
            dfs(w, v, visited);                 @@4
}                                               @@5
''',
        "cpp": r'''
void dfs(const vector<vector<int>>& w, int u,   @@0
         vector<bool>& visited, vector<int>& order) {   @@0
    visited[u] = true;                          @@1
    order.push_back(u);                         @@1
    for (int v = 0; v < (int)w.size(); v++)     @@2
        if (w[u][v] && !visited[v])             @@3
            dfs(w, v, visited, order);          @@4
}                                               @@5
''',
        "java": r'''
static void dfs(int[][] w, int u, boolean[] visited,   @@0
                List<Integer> order) {          @@0
    visited[u] = true;                          @@1
    order.add(u);                               @@1
    for (int v = 0; v < w.length; v++)          @@2
        if (w[u][v] != 0 && !visited[v])        @@3
            dfs(w, v, visited, order);          @@4
}                                               @@5
''',
    },
}


def load(algo, lang):
  """Return (display_lines, mapping). mapping: pseudocode line -> [0-based
  code line numbers]."""
  lines, mapping = [], {}
  text = SNIPPETS[algo][_KEY[lang]].strip("\n")
  for n, raw in enumerate(text.splitlines()):
    m = TAG.search(raw)
    if m:
      mapping.setdefault(int(m.group(1)), []).append(n)
    lines.append(TAG.sub("", raw))
  return lines, mapping


# =====================================================================
#  Learning extras
# =====================================================================
def counts_for(step):
  counters = step.counters if step is not None else {}
  return {"Visited": counters.get("visited", 0),
          "Edges checked": counters.get("checks", 0)}


COMPLEXITY = {
    "bfs": ([("Adjacency list", "O(V + E)"), ("Matrix (this code)", "O(V²)"),
             ("Space", "O(V)")],
            "BFS takes each node out of the queue once and looks at each of "
            "its edges: O(V + E) with an adjacency list. The code here scans "
            "a row of the adjacency matrix for each node: O(V²). The queue "
            "and visited set take O(V)."),
    "dfs": ([("Adjacency list", "O(V + E)"), ("Matrix (this code)", "O(V²)"),
             ("Space", "O(V)")],
            "DFS calls dfs() once per node and looks at each edge: O(V + E) "
            "with an adjacency list, O(V²) with the matrix used here. The "
            "call stack can grow to V calls: O(V)."),
}

ABOUT = {
    "bfs": dict(
        title="Breadth-First Search (BFS)",
        summary="Explores a graph level by level: first the start node, then "
                "all its neighbours, then their neighbours, and so on. A "
                "queue keeps the nodes waiting their turn.",
        steps=[
            "Mark the start node visited and put it in the queue.",
            "Take the node at the front of the queue and visit it.",
            "Put each neighbour that is not visited yet at the back of the "
            "queue, and mark it visited (so it joins only once).",
            "Repeat until the queue is empty.",
        ],
        example="edges: A-B, A-C, B-D, C-D, D-E\n"
                "BFS from A: A, B, C, D, E\n"
                "levels:     A 0, B 1, C 1, D 2, E 3",
        use="Shortest paths when every edge counts the same (fewest hops), "
            "friend-of-a-friend suggestions, web crawlers, finding everything "
            "reachable, and checking whether a graph is connected.",
        tips=[
            "The level of a node is its distance in edges from the start: "
            "BFS finds shortest paths in unweighted graphs.",
            "Mark a node visited when it joins the queue, not when it leaves, "
            "or it can join twice.",
            "Weights are ignored: for weighted shortest paths use Dijkstra's.",
        ],
    ),
    "dfs": dict(
        title="Depth-First Search (DFS)",
        summary="Explores a graph by going as deep as possible along one "
                "path, then backing up to try the next branch. Recursion "
                "(the call stack) remembers where to come back to.",
        steps=[
            "dfs(u): mark u visited and visit it.",
            "For each neighbour v of u that is not visited yet: call dfs(v).",
            "When every neighbour is done, return to the caller (backtrack).",
        ],
        example="edges: A-B, A-C, B-D, C-D, D-E\n"
                "DFS from A: A, B, D, C, E\n"
                "(A -> B -> D -> C, back to D -> E)",
        use="Finding paths and cycles, topological sorting, connected "
            "components, solving mazes and puzzles (backtracking).",
        tips=[
            "The tree edges (parent links) form a DFS tree.",
            "An iterative DFS uses an explicit stack instead of recursion.",
            "Same cost as BFS: O(V + E) with an adjacency list.",
        ],
    ),
}
