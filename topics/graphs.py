"""Graphs page: one weighted, undirected graph and five algorithms.

    BFS          breadth-first search: a queue, level by level  (graph_search_logic.py)
    DFS          depth-first search: recursion, deep first      (graph_search_logic.py)
    Dijkstra's   shortest paths from a start node               (dijkstra_logic.py)
    Prim's       minimum spanning tree grown from a start node  (graphs_logic.py)
    Kruskal's    minimum spanning tree from the lightest edges  (graphs_logic.py)

Each algorithm returns a list of Step frames; this file draws them and
connects the buttons. The graph can be the Classic one, a random one (the
Random button / the Nodes slider), and edited: "A-D 7" adds (or re-weighs)
an edge, Remove takes one away.

Under the graph, "Show" picks what the table says: the algorithm's own
table (queue, distances, edges...), the adjacency list or the adjacency
matrix (the two ways a graph is stored).

Layout (Floating Dock, see neo_ui.dock_page):
    stage:  title  legend ................................  | code
            From / To (Dijkstra's)  or  Start  ·  Show: ...  | code
            [ graph ]                                        | code
            [ table ]                                        | step
            counters · complexity                            |
    dock:   Edge  Add  Remove  Random  Classic | reset (PLAY) step | speed nodes
"""

import asyncio
import math
import random
import re

import flet as ft

import neo_ui
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_slider

try:  # smooth lines; older Flet versions fall back to thin rotated bars
  import flet.canvas as cv
except Exception:  # pragma: no cover
  cv = None

from . import dijkstra_logic as logic
from . import graph_search_logic as search
from . import graphs_logic as mst
from . import motion
from .code_panel import CODE_FONT, CodePanel

NAME = "Graphs"
ICON = ft.Icons.ALT_ROUTE_ROUNDED

BFS, DFS = "BFS", "DFS"
DIJKSTRA, PRIM, KRUSKAL = "Dijkstra's", "Prim's", "Kruskal's"
CONFIG = dict(
    title="Graphs",
    subtitle="BFS, DFS, Dijkstra's Shortest Paths, Prim's and Kruskal's "
             "Spanning Trees",
    placeholder="The weighted graph will be drawn here.",
    algorithms=[BFS, DFS, DIJKSTRA, PRIM, KRUSKAL],
    actions=[
        ("Add edge", ft.Icons.ADD_ROUNDED,
         "Add the edge you typed, e.g. A-D 7 (or change its weight)  "
         "(Enter)"),
        ("Remove edge", ft.Icons.REMOVE_ROUNDED,
         "Remove the edge you typed, e.g. A-D"),
        ("Random", ft.Icons.SHUFFLE_ROUNDED, "Make a random graph"),
        ("Classic", getattr(ft.Icons, "RESTORE_ROUNDED",
                            ft.Icons.REFRESH_ROUNDED),
         "Back to the classic graph"),
    ],
    input_hint="Edge, e.g. A-D 7",
)
TITLES = {
    BFS: "BFS: Breadth-First Search",
    DFS: "DFS: Depth-First Search",
    DIJKSTRA: "Dijkstra's: Shortest Paths",
    PRIM: "Prim's: Minimum Spanning Tree",
    KRUSKAL: "Kruskal's: Minimum Spanning Tree",
}
MST_KEY = {PRIM: "prim", KRUSKAL: "kruskal"}
SEARCH_KEY = {BFS: "bfs", DFS: "dfs"}
VIEWS = ["Algorithm", "Adjacency list", "Adjacency matrix"]

CLASSIC = logic.PRESETS["Classic"]
DEFAULT_NODES, MIN_NODES, MAX_NODES = 6, 3, 10
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
COMMENT_MARK = {"Python": "#", "C": "//", "C++": "//", "Java": "//"}
CODE_PANEL_WIDTH = 470
STEP_SECONDS = 0.6   # one step at 1x speed (see neo_ui.SPEEDS)
WINDOW_MIN = (1150, 680)

AREA = (640, 380)    # the graphs' positions are in this area
MIN_SCALE, MAX_SCALE = 0.5, 1.35
NODE_SIZE = 40

# Nodes and cards are pastel in both themes, so their text stays dark.
NODE_TEXT = neo_ui.INK_ON_PASTEL
NODE_EDGE = neo_ui.PASTEL_EDGE
NODE_COLORS = {
    None: STATE_COLORS["default"],
    "source": STATE_COLORS["pivot"],
    "frontier": STATE_COLORS["comparing"],
    "current": STATE_COLORS["active"],
    "settled": STATE_COLORS["sorted"],
    "path": STATE_COLORS["swapping"],
}
# Edges sit on the page background, so they use stronger colors.
EDGE_STYLE = {
    None: (neo_ui.LINE_GREY, 2),
    "relaxing": ("#D9A53A", 5),     # being checked
    "path": ("#C0504D", 5),         # Dijkstra's shortest path
    "tree": ("#3E9466", 5),         # in the spanning / search tree
    "skipped": ("#80C0504D", 2),    # Kruskal's: would close a cycle (faded)
}
EDGE_ORDER = {None: 0, "skipped": 1, "tree": 2, "path": 2, "relaxing": 3}
WEIGHT_BOX = "#F3EFE8"
TREE_GREEN = "#3E9466"
SKIP_RED = "#C0504D"

LEGENDS = {
    BFS: [(STATE_COLORS["comparing"], "In the queue"),
          (STATE_COLORS["active"], "Current"),
          (STATE_COLORS["sorted"], "Visited"),
          (TREE_GREEN, "Tree edge (how it was reached)")],
    DFS: [(STATE_COLORS["comparing"], "On the call stack"),
          (STATE_COLORS["active"], "Current"),
          (STATE_COLORS["sorted"], "Visited"),
          (TREE_GREEN, "Tree edge (how it was reached)")],
    DIJKSTRA: [(STATE_COLORS["pivot"], "Source"),
               (STATE_COLORS["comparing"], "Checking"),
               (STATE_COLORS["sorted"], "Settled (final)"),
               (STATE_COLORS["swapping"], "Shortest path")],
    PRIM: [(STATE_COLORS["pivot"], "Start"),
           (STATE_COLORS["sorted"], "In the tree"),
           (STATE_COLORS["comparing"], "Joining next"),
           (TREE_GREEN, "Tree edge")],
    KRUSKAL: [(STATE_COLORS["sorted"], "Connected"),
              (STATE_COLORS["comparing"], "Checking"),
              (TREE_GREEN, "Tree edge"),
              (SKIP_RED, "Skipped (cycle)")],
}

EDGE_TEXT = re.compile(r"^\s*([A-Za-z])\s*[-,\s]?\s*([A-Za-z])\s*(-?\d+)?\s*$")


def _fmt(d):
  return "∞" if d == logic.INF else str(d)


def _sorted_edges(graph):
  """Kruskal's order: by weight, then by name (the same order as graphs_logic)."""
  return sorted((w, min(u, v), max(u, v)) for u, v, w in graph.edges)


def _copy(graph):
  return logic.Graph(dict(graph.nodes), list(graph.edges))


def build(page):
  st = dict(
      algo=BFS, graph=_copy(CLASSIC), source="A", target="F", lang="Python",
      view="Algorithm", steps=None, index=-1, running=False, token=0,
      mapping={}, line=None, moving=False,
  )
  handles = {}

  # ------------------------------------------------------------ status text
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def pseudocode():
    algo = st["algo"]
    if algo == DIJKSTRA:
      return logic.PSEUDOCODE
    if algo in SEARCH_KEY:
      return search.PSEUDOCODE[SEARCH_KEY[algo]]
    return mst.PSEUDOCODE[MST_KEY[algo]]

  def render_code():
    algo = st["algo"]
    if st["lang"] == "Pseudocode":
      lines = pseudocode()
      st["mapping"] = {i: [i] for i in range(len(lines))}
    elif algo == DIJKSTRA:
      lines, st["mapping"] = logic.load("dijkstra", st["lang"])
    elif algo in SEARCH_KEY:
      lines, st["mapping"] = search.load(SEARCH_KEY[algo], st["lang"])
    else:
      lines, st["mapping"] = mst.load(MST_KEY[algo], st["lang"])
    code.set_code("\n".join(lines), COMMENT_MARK.get(st["lang"]))
    show_line(st["line"])

  def show_line(pseudo_line):
    """Highlight the code line(s) tagged with this pseudocode line."""
    st["line"] = pseudo_line
    numbers = (st["mapping"].get(pseudo_line, [])
               if pseudo_line is not None else [])
    if numbers:
      code.highlight_lines([n + 1 for n in numbers])  # mapping is 0-based
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  graph_holder = ft.Container()   # exactly the graph's size (see paint_graph)
  table_title = ft.Text("", size=12, weight=ft.FontWeight.BOLD,
                        color=neo_ui.PRESSED_TEXT,
                        style=ft.TextStyle(letter_spacing=1.2))
  table_note = ft.Text("", size=12, color=neo_ui.TEXT_MUTED)
  table_row = ft.Row([], wrap=True, spacing=6, run_spacing=6,
                     alignment=ft.MainAxisAlignment.CENTER)
  info_text = ft.Text("", size=12, font_family=CODE_FONT,
                      color=neo_ui.TEXT_MUTED, text_align=ft.TextAlign.CENTER)
  # The table: its title, the Show switch (what it shows), and the table.
  view_cell = ft.Container()
  table_head = ft.Row([table_title, table_note, view_cell], spacing=8,
                      wrap=True, run_spacing=6,
                      alignment=ft.MainAxisAlignment.CENTER,
                      vertical_alignment=ft.CrossAxisAlignment.CENTER)
  table_block = ft.Column([table_head, table_row, info_text], spacing=10,
                          tight=True,
                          horizontal_alignment=ft.CrossAxisAlignment.CENTER)
  # The graph above the table, or (adjacency list / matrix, with room)
  # beside it: see place().
  drawing = ft.Column([], spacing=12, expand=True, scroll=ft.ScrollMode.AUTO,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                      alignment=ft.MainAxisAlignment.CENTER)

  def frame():
    steps = st["steps"]
    if steps and st["index"] >= 0:
      return steps[st["index"]]
    return None

  def room():
    """(width, height) of the stage's drawing area (about)."""
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, WINDOW_MIN[0])
    win_h = max(getattr(page, "height", None)
                or getattr(page.window, "height", None) or 0, WINDOW_MIN[1])
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    return max(300, win_w - 100 - code_w - 60), max(220, win_h - 470)

  def table_size():
    """About how big the table is: (width, height)."""
    n = len(st["graph"].nodes)
    if st["view"] == "Adjacency matrix":
      return max(340, (n + 1) * 32 + 20), (n + 1) * 26 + 150
    if st["view"] == "Adjacency list":
      return 340, n * 30 + 150
    return 0, 130

  def beside():
    """The adjacency list / matrix go beside the graph when that fits."""
    room_w, _ = room()
    return st["view"] != "Algorithm" and room_w - table_size()[0] >= 420

  def scale():
    """The graph grows (or shrinks) to fit what is left of the stage."""
    room_w, room_h = room()
    table_w, table_h = table_size()
    if beside():
      room_w -= table_w + 30
    else:
      room_h -= table_h
    return max(MIN_SCALE, min(MAX_SCALE, room_w / (AREA[0] + 20),
                              max(room_h, 160) / (AREA[1] + 20)))

  def place():
    """Put the graph and the table in the drawing."""
    if beside():
      drawing.controls = [ft.Row(
          [graph_holder, table_block], spacing=24,
          alignment=ft.MainAxisAlignment.CENTER,
          vertical_alignment=ft.CrossAxisAlignment.CENTER)]
      for part in (table_head, table_row, info_text):
        part.width = table_size()[0]
    else:
      drawing.controls = [graph_holder, table_block]
      for part in (table_head, table_row, info_text):
        part.width = None

  def edge_bar(x1, y1, x2, y2, role):
    color, thickness = EDGE_STYLE.get(role, EDGE_STYLE[None])
    return ft.Container(
        left=x1, top=y1 - thickness / 2, width=math.hypot(x2 - x1, y2 - y1),
        height=thickness, bgcolor=color, border_radius=thickness / 2,
        rotate=ft.Rotate(math.atan2(y2 - y1, x2 - x1),
                         alignment=ft.Alignment(-1, 0)))

  def edge_line(x1, y1, x2, y2, role):
    """One edge as a smooth canvas line (or a bar on older Flet)."""
    if cv is None:
      return edge_bar(x1, y1, x2, y2, role)
    color, thickness = EDGE_STYLE.get(role, EDGE_STYLE[None])
    return cv.Line(x1=x1, y1=y1, x2=x2, y2=y2, paint=ft.Paint(
        color=color, stroke_width=thickness, style=ft.PaintingStyle.STROKE,
        stroke_cap=ft.StrokeCap.ROUND))

  def weight_label(x, y, weight, role):
    strong = role not in (None, "skipped")
    faded = role == "skipped" or st["algo"] in SEARCH_KEY
    return ft.Container(
        left=x - 11, top=y - 10, width=22, height=20, border_radius=6,
        bgcolor=WEIGHT_BOX, alignment=ft.Alignment(0, 0),
        border=ft.Border.all(1.5 if strong else 1,
                             EDGE_STYLE.get(role, EDGE_STYLE[None])[0]),
        opacity=0.55 if faded else 1,
        content=ft.Text(str(weight), size=11, weight=ft.FontWeight.BOLD,
                        color=NODE_TEXT))

  # -------------------------------------------- what each frame highlights
  def kruskal_edges(f):
    """{edge key: "tree" | "relaxing" | "skipped"} for a Kruskal frame."""
    if f is None:
      return {}
    chosen = {logic.edge_key(u, v) for u, v, _ in f.extra.get("chosen", [])}
    current = f.extra.get("current_edge")
    current_key = logic.edge_key(*current[:2]) if current else None
    checks = f.counters.get("checks", 0)
    roles = {}
    for _w, u, v in _sorted_edges(st["graph"])[:checks]:
      key = logic.edge_key(u, v)
      roles[key] = "tree" if key in chosen else "skipped"
    if current_key and current_key not in chosen:
      if f.description.startswith("Check"):
        roles[current_key] = "relaxing"
    return roles

  def roles_for(f):
    """(node roles, edge roles) for the frame `f` (None = before the run)."""
    algo = st["algo"]
    if algo in (DIJKSTRA, BFS, DFS):
      if f is None:
        return {st["source"]: "source"}, {}
      nodes = {k: v for k, v in f.highlights.items() if "-" not in k}
      edges = {k: v for k, v in f.highlights.items() if "-" in k}
      return nodes, edges
    if algo == PRIM:
      if f is None:
        return {st["source"]: "source"}, {}
      nodes = {k: v for k, v in f.highlights.items() if "-" not in k}
      edges = {logic.edge_key(u, v): "tree"
               for u, v, _ in f.extra.get("chosen", [])}
      current = f.extra.get("current_edge")
      if current and f.description.startswith("Choose"):
        u, v, _ = current
        edges[logic.edge_key(u, v)] = "relaxing"
        nodes[v] = "frontier"
      return nodes, edges
    edges = kruskal_edges(f)
    nodes = {}
    if f is not None:
      for u, v, _ in f.extra.get("chosen", []):
        nodes[u] = nodes[v] = "settled"
      current = f.extra.get("current_edge")
      if current and f.description.startswith("Check"):
        nodes[current[0]] = nodes[current[1]] = "frontier"
    return nodes, edges

  def under_node(name, f):
    """The small label under a node."""
    if f is None:
      return None
    algo = st["algo"]
    if algo == DIJKSTRA:
      return _fmt(f.extra["dist"].get(name, logic.INF))
    if algo == BFS:
      level = f.extra.get("level", {}).get(name)
      return None if level is None else f"level {level}"
    if algo == DFS:
      order = f.extra.get("order", [])
      return f"#{order.index(name) + 1}" if name in order else None
    if algo == KRUSKAL:
      root = f.extra.get("components", {}).get(name)
      return f"set {root}" if root else None
    return None

  def paint_graph(f):
    graph = st["graph"]
    s = scale()
    width, height = AREA[0] * s, AREA[1] * s + 12
    node_roles, edge_roles = roles_for(f)
    pos = {name: (x * s, y * s) for name, (x, y) in graph.nodes.items()}
    lines, labels = [], []
    ordered = sorted(graph.edges, key=lambda e: EDGE_ORDER.get(
        edge_roles.get(logic.edge_key(e[0], e[1])), 0))
    for u, v, w in ordered:
      role = edge_roles.get(logic.edge_key(u, v))
      (x1, y1), (x2, y2) = pos[u], pos[v]
      lines.append(edge_line(x1, y1, x2, y2, role))
      labels.append(weight_label((x1 + x2) / 2, (y1 + y2) / 2, w, role))
    shapes = ([cv.Canvas(shapes=lines, left=0, top=0, width=width,
                         height=height)] if cv is not None else lines)
    shapes.extend(labels)  # weights on top of every edge
    node = NODE_SIZE * max(0.75, min(1, s))
    half = node / 2
    ends = ((st["source"], st["target"]) if st["algo"] == DIJKSTRA
            else (st["source"],) if st["algo"] != KRUSKAL else ())
    circles = {}
    for name, (x, y) in pos.items():
      role = node_roles.get(name)
      circle = ft.Container(
          left=x - half, top=y - half, width=node, height=node,
          border_radius=half, bgcolor=NODE_COLORS.get(role, NODE_COLORS[None]),
          border=ft.Border.all(3 if name in ends else 1.5, NODE_EDGE),
          alignment=ft.Alignment(0, 0),
          content=ft.Text(name, size=15 if node >= 36 else 13,
                          weight=ft.FontWeight.BOLD, color=NODE_TEXT))
      circles[name] = circle
      shapes.append(circle)
      text = under_node(name, f)
      if text:
        # on a small pill of the page color, so an edge under it can't
        # cover it
        shapes.append(ft.Container(
            left=x - 26, top=y + half + 2, width=52, height=17,
            alignment=ft.Alignment(0, 0), border_radius=8,
            bgcolor=neo_ui.BASE, border=ft.Border.all(1, neo_ui.INSET_BORDER),
            content=ft.Text(text, size=11, weight=ft.FontWeight.BOLD,
                            color=neo_ui.PRESSED_TEXT, no_wrap=True)))
    if not graph.nodes:
      shapes.append(ft.Text("No graph.", italic=True))
    graph_holder.content = ft.Stack(shapes, width=width, height=height)
    graph_holder.width, graph_holder.height = width, height
    return node_roles, circles

  def card(lines, color, faded=False, outline=False, empty=False, width=56):
    """A small pastel card for the table under the graph."""
    texts = [ft.Text(t, size=s, weight=ft.FontWeight.BOLD if b else None,
                     color=NODE_TEXT, no_wrap=True) for t, s, b in lines]
    return ft.Container(
        width=width, padding=ft.Padding.symmetric(horizontal=4, vertical=6),
        border_radius=8, bgcolor=color, opacity=0.55 if faded else 1,
        border=(ft.Border.all(1.5, neo_ui.INSET_BORDER) if empty
                else ft.Border.all(2, NODE_EDGE) if outline else None),
        content=ft.Column(texts, spacing=0, tight=True,
                          horizontal_alignment=ft.CrossAxisAlignment.CENTER))

  # ---------------------------------------------------------------- tables
  def paint_search_table(f):
    """BFS: the queue; DFS: the call stack. Then the visit order."""
    bfs = st["algo"] == BFS
    order = f.extra.get("order", []) if f else []
    waiting = (f.extra.get("queue" if bfs else "stack", []) if f
               else [st["source"]])
    table_title.value = "QUEUE  (front → back)" if bfs else \
        "CALL STACK  (first call → latest)"
    table_note.value = f"·  visited {len(order)} of {len(st['graph'].nodes)}"
    cards = [card([(n, 14, True)], STATE_COLORS["comparing"], width=40)
             for n in waiting] or [card([("empty", 11, False)], neo_ui.BASE,
                                        empty=True, width=60)]
    cards.append(ft.Container(width=18))
    cards.append(ft.Text("VISIT ORDER", size=11, weight=ft.FontWeight.BOLD,
                         color=neo_ui.PRESSED_TEXT))
    cards += [card([(n, 14, True), (f"{i + 1}", 10, False)],
                   STATE_COLORS["sorted"], width=40)
              for i, n in enumerate(order)]
    table_row.controls = cards
    info_text.value = (
        f"From {st['source']}. BFS visits the nodes level by level."
        if bfs and f is None else
        f"From {st['source']}. DFS goes as deep as it can, then backs up."
        if f is None else
        "Weights are ignored: BFS and DFS only follow the edges.")

  def paint_dijkstra_table(f, node_roles):
    graph = st["graph"]
    dist = f.extra["dist"] if f else {}
    prev = f.extra["prev"] if f else {}
    table_title.value = "DISTANCES FROM " + st["source"]
    table_note.value = ""
    cards = []
    for name in sorted(graph.nodes):
      d = dist.get(name) if f else None
      via = prev.get(name) if f else None
      cards.append(card(
          [(name, 13, True), ("-" if d is None else _fmt(d), 13, False),
           (f"via {via}" if via else " ", 10, False)],
          NODE_COLORS.get(node_roles.get(name), NODE_COLORS[None])))
    table_row.controls = cards
    if f:
      queue = ", ".join(f"{n}({d})" for n, d in f.extra.get("queue", []))
      info_text.value = f"queue: [{queue}]"
    else:
      to = st["target"] or "every node"
      info_text.value = f"From {st['source']} to {to}. Press Play to start."

  def paint_mst_table(f):
    graph = st["graph"]
    need = len(graph.nodes) - 1
    chosen = f.extra.get("chosen", []) if f else []
    total = f.extra.get("total", 0) if f else 0
    cards = []
    if st["algo"] == PRIM:
      table_title.value = "TREE EDGES"
      table_note.value = f"·  {len(chosen)} of {need}  ·  weight {total}"
      for u, v, w in chosen:
        cards.append(card([(f"{u}-{v}", 13, True), (str(w), 12, False)],
                          STATE_COLORS["sorted"]))
      for _ in range(need - len(chosen)):
        cards.append(card([(" ", 13, True), (" ", 12, False)],
                          neo_ui.BASE, empty=True))
      info_text.value = (f"Growing the tree from {st['source']}. "
                         "Each round adds the cheapest edge leaving the tree."
                         if f is None else f"Tree weight so far: {total}")
    else:
      table_title.value = "EDGES, LIGHTEST FIRST"
      table_note.value = f"·  kept {len(chosen)} of {need}  ·  weight {total}"
      roles = kruskal_edges(f)
      for w, u, v in _sorted_edges(graph):
        role = roles.get(logic.edge_key(u, v))
        mark = {"tree": "kept", "skipped": "cycle", "relaxing": "check"}.get(
            role, " ")
        color = {"tree": STATE_COLORS["sorted"],
                 "skipped": STATE_COLORS["swapping"],
                 "relaxing": STATE_COLORS["comparing"]}.get(
                     role, STATE_COLORS["default"])
        cards.append(card([(f"{u}-{v}", 13, True), (str(w), 12, False),
                           (mark, 10, False)], color,
                          faded=role == "skipped", outline=role == "relaxing"))
      if f is None:
        info_text.value = ("Every edge, sorted by weight. Press Play to "
                           "check them one by one.")
      else:
        sets = len(set(f.extra.get("components", {}).values()))
        info_text.value = (f"Tree weight so far: {total}  ·  "
                           f"{sets} separate piece{'s' if sets != 1 else ''}")
    table_row.controls = cards

  def focus_node(f):
    """The node the frame is about (for the representation views)."""
    if f is None:
      return None
    for name, role in f.highlights.items():
      if "-" not in name and role in ("current", "frontier"):
        return name
    return None

  def paint_adjacency_list(f):
    graph = st["graph"]
    focus = focus_node(f)
    table_title.value = "ADJACENCY LIST"
    table_note.value = (f"·  {len(graph.nodes)} nodes, {len(graph.edges)} "
                        "edges  ·  each node lists its neighbours (weight)")
    rows = []
    for name in sorted(graph.nodes):
      neighbours = ", ".join(f"{v}({w})" for v, w in sorted(graph.adj[name]))
      rows.append(ft.Container(
          content=ft.Text(f"{name}: {neighbours or '—'}", size=13,
                          font_family=CODE_FONT, color=NODE_TEXT,
                          weight=ft.FontWeight.BOLD if name == focus
                          else None),
          padding=ft.Padding.symmetric(horizontal=10, vertical=4),
          border_radius=8,
          bgcolor=(STATE_COLORS["active"] if name == focus
                   else STATE_COLORS["default"])))
    table_row.controls = [ft.Column(rows, spacing=4, tight=True)]
    info_text.value = ("Space O(V + E). Finding a node's neighbours takes "
                       "as long as it has neighbours.")

  def paint_matrix(f):
    graph = st["graph"]
    names = sorted(graph.nodes)
    focus = focus_node(f)
    weight = {}
    for u, v, w in graph.edges:
      weight[(u, v)] = weight[(v, u)] = w
    table_title.value = "ADJACENCY MATRIX"
    table_note.value = "·  row u, column v: weight of u-v (0 = none)"
    cell = 30

    def box(text, color=None, bold=False):
      return ft.Container(
          width=cell, height=24, alignment=ft.Alignment(0, 0),
          bgcolor=color, border_radius=4,
          content=ft.Text(text, size=12, font_family=CODE_FONT,
                          weight=ft.FontWeight.BOLD if bold else None,
                          color=NODE_TEXT if color else neo_ui.TEXT_PRIMARY))
    rows = [ft.Row([box("")] + [box(n, bold=True) for n in names],
                   spacing=2, tight=True)]
    for u in names:
      row_color = STATE_COLORS["active"] if u == focus else None
      cells = [box(u, bold=True)]
      for v in names:
        w = weight.get((u, v), 0)
        color = row_color or (STATE_COLORS["default"] if w else "#14808080")
        cells.append(box(str(w), color=color, bold=bool(w)))
      rows.append(ft.Row(cells, spacing=2, tight=True))
    table_row.controls = [ft.Column(rows, spacing=2, tight=True)]
    info_text.value = ("Space O(V²). Checking one edge u-v is O(1), but "
                       "listing a node's neighbours scans a whole row: "
                       "O(V). The C / C++ / Java code here uses this matrix.")

  def paint():
    f = frame()
    place()
    node_roles, circles = paint_graph(f)
    if st["view"] == "Adjacency list":
      paint_adjacency_list(f)
    elif st["view"] == "Adjacency matrix":
      paint_matrix(f)
    elif st["algo"] in SEARCH_KEY:
      paint_search_table(f)
    elif st["algo"] == DIJKSTRA:
      paint_dijkstra_table(f, node_roles)
    else:
      paint_mst_table(f)
    if st["moving"]:
      animate(f, circles)

  def animate(f, circles):
    """A node pulses when it is visited, settled or joins the tree."""
    if f is None or neo_ui.step_delay(handles, STEP_SECONDS) < 0.15:
      return
    steps = st["steps"]
    before = steps[st["index"] - 1] if st["index"] > 0 else None
    old = {k for k, v in (before.highlights if before else {}).items()
           if v == "settled"}
    new = [k for k, v in f.highlights.items()
           if v in ("settled", "current") and k not in old and "-" not in k]
    for name in new[:1]:
      if name in circles:
        motion.pulse(page, circles[name])

  earlier_resize = getattr(page, "on_resize", None)

  def on_resize(e):
    if earlier_resize:
      earlier_resize(e)
    paint()
    neo_ui._safe_update(drawing)

  try:
    page.on_resize = on_resize
  except Exception:
    pass

  # --------------------------------------------------------------- playback
  def stop():
    st["running"] = False
    st["token"] += 1

  def clear_run():
    stop()
    st["steps"] = None
    st["index"] = -1
    show_line(None)
    show_counts()

  def delay_seconds():
    return neo_ui.step_delay(handles, STEP_SECONDS)

  def make_steps():
    graph = st["graph"]
    if st["algo"] == BFS:
      return search.bfs(graph, st["source"])
    if st["algo"] == DFS:
      return search.dfs(graph, st["source"])
    if st["algo"] == DIJKSTRA:
      return logic.dijkstra(graph, st["source"], st["target"])
    if st["algo"] == PRIM:
      return mst.prim(graph, st["source"])
    return mst.kruskal(graph)

  def ensure_steps():
    steps = st["steps"]
    if steps is None or st["index"] >= len(steps) - 1:
      clear_run()
      st["steps"] = make_steps()

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      algo = st["algo"]
      if algo == DIJKSTRA:
        handles["set_counts"](logic.counts_for(frame()))
      elif algo in SEARCH_KEY:
        handles["set_counts"](search.counts_for(frame()))
      else:
        handles["set_counts"](mst.counts_for(MST_KEY[algo], frame()))

  def show_complexity():
    if "set_complexity" in handles:
      algo = st["algo"]
      if algo == DIJKSTRA:
        handles["set_complexity"](logic.complexity_rows(),
                                  note=logic.COMPLEXITY_NOTE,
                                  about=logic.ABOUT)
      elif algo in SEARCH_KEY:
        key = SEARCH_KEY[algo]
        rows, note = search.COMPLEXITY[key]
        handles["set_complexity"](rows, note=note, about=search.ABOUT[key])
      else:
        key = MST_KEY[algo]
        handles["set_complexity"](mst.complexity_rows(key),
                                  note=mst.complexity_note(key),
                                  about=mst.ABOUT[key])

  def advance():
    steps = st["steps"]
    if not steps or st["index"] >= len(steps) - 1:
      st["running"] = False
      return False
    st["index"] += 1
    f = steps[st["index"]]
    show_line(f.pseudocode_line)
    say(f.description, "success" if f.description.startswith("Done")
        else "info")
    st["moving"] = True
    try:
      paint()
    finally:
      st["moving"] = False
    show_counts()
    return True

  def on_back(e):
    """Go back one frame (every frame is worked out before it plays)."""
    stop()
    if not st["steps"] or st["index"] < 0:
      say("Already at the start. Press Play or Step to begin.")
    else:
      st["index"] -= 1
      f = frame()
      show_line(f.pseudocode_line if f else None)
      if f:
        say(f.description)
      else:
        ready_message()
      paint()
      show_counts()
    page.update()

  async def on_play(e):
    if st["running"]:
      return
    ensure_steps()
    st["running"] = True
    st["token"] += 1
    token = st["token"]
    while st["running"] and st["token"] == token:
      if not advance():
        break
      page.update()
      await asyncio.sleep(delay_seconds())
    st["running"] = False
    page.update()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused. Press Play to continue or Step to go one step.")
      page.update()

  def on_step(e):
    stop()
    ensure_steps()
    advance()
    page.update()

  def ready_message():
    algo = st["algo"]
    if algo == BFS:
      say(f"Ready. Press Play to explore the graph level by level from "
          f"{st['source']}.")
    elif algo == DFS:
      say(f"Ready. Press Play to explore the graph deep first from "
          f"{st['source']}.")
    elif algo == DIJKSTRA:
      to = f" to {st['target']}" if st["target"] else ""
      say(f"Ready. Press Play to find the shortest path from "
          f"{st['source']}{to}.")
    elif algo == PRIM:
      say(f"Ready. Press Play to grow a minimum spanning tree from "
          f"{st['source']}.")
    else:
      say("Ready. Press Play: Kruskal's checks the edges from lightest to "
          "heaviest.")

  def on_reset(e):
    clear_run()
    ready_message()
    paint()
    page.update()

  # ---------------------------------------------------- start / end nodes
  from_label = ft.Text("From", size=13, weight=ft.FontWeight.W_600,
                       color=neo_ui.TEXT_MUTED)
  to_label = ft.Text("To", size=13, weight=ft.FontWeight.W_600,
                     color=neo_ui.TEXT_MUTED)
  from_cell = ft.Container()
  to_cell = ft.Container()
  to_gap = ft.Container(width=10)
  kruskal_note = ft.Text(
      "Kruskal's has no start node: it looks at every edge, lightest first.",
      size=13, italic=True, color=neo_ui.TEXT_MUTED)

  def build_endpoint_chips():
    names = sorted(st["graph"].nodes)
    from_row, _ = neo_chip_group(names, selected=st["source"],
                                 on_change=on_source)
    to_row, _ = neo_chip_group(names + ["All"], selected=st["target"] or "All",
                               on_change=on_target)
    from_cell.content = neo_ui.segmented(from_row, small=True)
    to_cell.content = neo_ui.segmented(to_row, small=True)

  def show_endpoints():
    algo = st["algo"]
    from_label.value = "From" if algo == DIJKSTRA else "Start"
    for c in (from_label, from_cell):
      c.visible = algo != KRUSKAL
    for c in (to_gap, to_label, to_cell):
      c.visible = algo == DIJKSTRA
    kruskal_note.visible = algo == KRUSKAL

  def on_source(name):
    clear_run()
    st["source"] = name
    ready_message()
    paint()
    page.update()

  def on_target(name):
    clear_run()
    st["target"] = None if name == "All" else name
    ready_message()
    paint()
    page.update()

  def on_algorithm(name):
    clear_run()
    st["algo"] = name
    if "set_title" in handles:
      handles["set_title"](TITLES[name])
    set_legend()
    show_endpoints()
    render_code()
    show_counts()
    show_complexity()
    paint()
    ready_message()
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  def on_view(name):
    st["view"] = name
    paint()
    page.update()

  # ----------------------------------------------------- the graph itself
  def use_graph(graph, message):
    """Show a new graph: the run starts over, the start / end nodes are
    kept when they still exist."""
    clear_run()
    st["graph"] = graph
    names = sorted(graph.nodes)
    if st["source"] not in graph.nodes:
      st["source"] = names[0]
    if st["target"] is not None and st["target"] not in graph.nodes:
      st["target"] = names[-1]
    build_endpoint_chips()
    say(message)
    paint()

  def new_random(count):
    graph = logic.random_graph(count, seed=random.randrange(10 ** 9))
    use_graph(graph, f"A random connected graph: {count} nodes, "
                     f"{len(graph.edges)} edges. Type an edge like A-D 7 to "
                     "add it, or A-D and press Remove edge.")

  def on_random(e):
    stop()
    new_random(int(nodes_slider.value or DEFAULT_NODES))
    page.update()

  def on_nodes(e):
    # Applies at once, even mid-run (use_graph stops it).
    new_random(int(e.control.value))
    page.update()

  def on_classic(e):
    stop()
    use_graph(_copy(CLASSIC), "Back to the classic graph.")
    page.update()

  def read_edge(need_weight):
    """(u, v, weight) from the Edge box, or None (after saying why)."""
    field = handles["value_field"]
    m = EDGE_TEXT.match(field.value or "")
    if not m:
      bad("Type an edge like A-D 7 (two node letters and a weight).")
      return None
    u, v = m.group(1).upper(), m.group(2).upper()
    names = st["graph"].nodes
    for n in (u, v):
      if n not in names:
        bad(f"There is no node {n}. The nodes are "
            f"{', '.join(sorted(names))}.")
        return None
    if u == v:
      bad("An edge joins two different nodes.")
      return None
    weight = m.group(3)
    if weight is None and need_weight:
      bad("Add a weight from 1 to 99, e.g. A-D 7.")
      return None
    if weight is not None and not 1 <= int(weight) <= 99:
      bad("Use a weight from 1 to 99 (Dijkstra's needs weights of 0 or "
          "more).")
      return None
    field.value = ""
    return u, v, int(weight) if weight else None

  def bad(message):
    say(message, "error")
    neo_ui.flag_field(handles["value_field"])
    neo_ui.focus_field(handles["value_field"])
    page.update()

  def on_add_edge(e):
    edge = read_edge(need_weight=True)
    if edge is None:
      return
    u, v, w = edge
    graph = st["graph"]
    key = logic.edge_key(u, v)
    old = next((e for e in graph.edges if logic.edge_key(e[0], e[1]) == key),
               None)
    edges = [e for e in graph.edges if logic.edge_key(e[0], e[1]) != key]
    edges.append((u, v, w))
    use_graph(logic.Graph(dict(graph.nodes), edges),
              f"Changed {u}-{v} from {old[2]} to {w}." if old
              else f"Added the edge {u}-{v} with weight {w}.")
    page.update()

  def on_remove_edge(e):
    edge = read_edge(need_weight=False)
    if edge is None:
      return
    u, v, _w = edge
    graph = st["graph"]
    key = logic.edge_key(u, v)
    edges = [e for e in graph.edges if logic.edge_key(e[0], e[1]) != key]
    if len(edges) == len(graph.edges):
      bad(f"There is no edge {u}-{v}.")
      return
    use_graph(logic.Graph(dict(graph.nodes), edges),
              f"Removed {u}-{v}. (If the graph comes apart, the algorithms "
              "show what they can still reach.)")
    page.update()

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_algorithm)
  handles.update(built)
  viz = handles["viz_area"]

  legend_row = ft.Row([], spacing=18, wrap=True)

  def set_legend():
    legend_row.controls = [
        ft.Row([ft.Container(width=12, height=12, border_radius=6,
                             bgcolor=color),
                ft.Text(text, size=12, color=neo_ui.TEXT_MUTED)],
               spacing=6, tight=True)
        for color, text in LEGENDS[st["algo"]]]

  view_row, _get_view = neo_chip_group(VIEWS, selected=st["view"],
                                       on_change=on_view)
  handles["view_row"] = view_row
  ends_row = ft.Row(
      [from_label, from_cell, to_gap, to_label, to_cell, kruskal_note],
      wrap=True, spacing=10, run_spacing=10,
      vertical_alignment=ft.CrossAxisAlignment.CENTER)
  view_cell.content = neo_ui.segmented(view_row, small=True)
  lang_row, _get_language = neo_chip_group(
      LANGUAGE_NAMES, selected=st["lang"], on_change=on_language)
  handles["lang_row"] = lang_row   # main.py remembers the language
  viz.alignment = None
  viz.content = drawing
  set_legend()
  handles["value_field"].width = 130
  nodes_box, nodes_slider = neo_slider(MIN_NODES, MAX_NODES, DEFAULT_NODES,
                                       width=neo_ui.DOCK_SLIDER_WIDTH,
                                       on_change=on_nodes)
  nodes_slider.divisions = MAX_NODES - MIN_NODES
  handles["nodes_slider"] = nodes_slider
  buttons = handles["buttons"]
  view = neo_ui.dock_page(
      handles, title=TITLES[st["algo"]], legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Add edge"],
               buttons["Remove edge"], buttons["Random"], buttons["Classic"]],
      sliders=[("Nodes", nodes_box)],
      compact=[buttons["Remove edge"], buttons["Random"], buttons["Classic"]],
      subheader=ends_row,
  )

  buttons["Add edge"].on_click = on_add_edge
  handles["value_field"].on_submit = on_add_edge   # Enter = Add edge
  buttons["Remove edge"].on_click = on_remove_edge
  buttons["Random"].on_click = on_random
  buttons["Classic"].on_click = on_classic
  playback = handles["playback"]
  playback["play"].on_click = on_play
  handles["is_running"] = lambda: st["running"]
  playback["pause"].on_click = on_pause
  playback["step"].on_click = on_step
  playback["reset"].on_click = on_reset
  neo_ui.enable_step_back(handles, on_back)   # the ◀ button and the ← key

  build_endpoint_chips()
  show_endpoints()
  render_code()
  paint()
  show_counts()
  show_complexity()
  ready_message()
  return view, handles
