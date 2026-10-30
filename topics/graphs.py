"""Graphs page: one weighted graph, three algorithms (like the Sorting page).

    Dijkstra's   shortest paths from a start node      (dijkstra_logic.py)
    Prim's       minimum spanning tree, grown from     (graphs_logic.py)
                 a start node
    Kruskal's    minimum spanning tree, built from     (graphs_logic.py)
                 the lightest edges

The logic files are the classmates' code (Ralph's). Each algorithm returns a
list of Step frames; this file only draws the frames and connects the
buttons. Every algorithm runs on the same "Classic" graph.

Layout (Floating Dock, see neo_ui.dock_page):
    top bar:   [pill]        [Dijkstra's | Prim's | Kruskal's]        [?]
    stage:     title  legend ...................................  | code
               From / To (Dijkstra's)  or  Start (Prim's)          | code
               [ graph ]                                           | code
               [ distance cards  or  edge list ]                   | step
               counters · complexity                               |
    dock:      [ reset pause ] (PLAY) [ back step | speed ]
"""

import asyncio
import math

import flet as ft

import neo_ui
from neo_ui import STATE_COLORS, build_view, neo_chip_group

try:  # smooth lines; older Flet versions fall back to thin rotated bars
  import flet.canvas as cv
except Exception:  # pragma: no cover
  cv = None

from . import dijkstra_logic as logic
from . import graphs_logic as mst
from .code_panel import CODE_FONT, CodePanel

NAME = "Graphs"
ICON = ft.Icons.ALT_ROUTE_ROUNDED

DIJKSTRA, PRIM, KRUSKAL = "Dijkstra's", "Prim's", "Kruskal's"
CONFIG = dict(
    title="Graphs",
    subtitle="Dijkstra's Shortest Paths, Prim's and Kruskal's Spanning Trees",
    placeholder="The weighted graph will be drawn here.",
    algorithms=[DIJKSTRA, PRIM, KRUSKAL],
)
TITLES = {
    DIJKSTRA: "Dijkstra's: Shortest Paths",
    PRIM: "Prim's: Minimum Spanning Tree",
    KRUSKAL: "Kruskal's: Minimum Spanning Tree",
}
MST_KEY = {PRIM: "prim", KRUSKAL: "kruskal"}

GRAPH = logic.PRESETS["Classic"]   # the only graph (Small / Random removed)
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
COMMENT_MARK = {"Python": "#", "C": "//", "C++": "//", "Java": "//"}
CODE_PANEL_WIDTH = 470

SCALE = 0.8          # the classmate's positions are in a 640 x 380 area
NODE_SIZE = 40
DRAW_WIDTH = int(640 * SCALE)
DRAW_HEIGHT = int(380 * SCALE)

# Nodes and cards are pastel in both themes, so their text stays dark.
NODE_TEXT = "#2B2622"
NODE_EDGE = "#4A443F"
NODE_COLORS = {
    None: STATE_COLORS["default"],
    "source": STATE_COLORS["pivot"],
    "frontier": STATE_COLORS["comparing"],
    "settled": STATE_COLORS["sorted"],
    "path": STATE_COLORS["swapping"],
}
# Edges sit on the page background, so they use stronger colors.
EDGE_STYLE = {
    None: ("#9A9088", 2),
    "relaxing": ("#D9A53A", 5),     # being checked
    "path": ("#C0504D", 5),         # Dijkstra's shortest path
    "tree": ("#3E9466", 5),         # in the spanning tree
    "skipped": ("#80C0504D", 2),    # Kruskal's: would close a cycle (faded)
}
EDGE_ORDER = {None: 0, "skipped": 1, "tree": 2, "path": 2, "relaxing": 3}
WEIGHT_BOX = "#F3EFE8"
TREE_GREEN = "#3E9466"
SKIP_RED = "#C0504D"

LEGENDS = {
    DIJKSTRA: [
        (STATE_COLORS["pivot"], "Source"),
        (STATE_COLORS["comparing"], "Checking"),
        (STATE_COLORS["sorted"], "Settled (final)"),
        (STATE_COLORS["swapping"], "Shortest path"),
    ],
    PRIM: [
        (STATE_COLORS["pivot"], "Start"),
        (STATE_COLORS["sorted"], "In the tree"),
        (STATE_COLORS["comparing"], "Joining next"),
        (TREE_GREEN, "Tree edge"),
    ],
    KRUSKAL: [
        (STATE_COLORS["sorted"], "Connected"),
        (STATE_COLORS["comparing"], "Checking"),
        (TREE_GREEN, "Tree edge"),
        (SKIP_RED, "Skipped (cycle)"),
    ],
}


def _fmt(d):
  return "∞" if d == logic.INF else str(d)


def _sorted_edges(graph):
  """Kruskal's order: by weight, then by name (the same order as graphs_logic)."""
  return sorted((w, min(u, v), max(u, v)) for u, v, w in graph.edges)


def build(page):
  st = dict(
      algo=DIJKSTRA, graph=GRAPH, source="A", target="F", lang="Python",
      steps=None, index=-1, running=False, token=0,
      mapping={}, line=None,
  )
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    algo = st["algo"]
    if st["lang"] == "Pseudocode":
      lines = (logic.PSEUDOCODE if algo == DIJKSTRA
               else mst.PSEUDOCODE[MST_KEY[algo]])
      st["mapping"] = {i: [i] for i in range(len(lines))}
    elif algo == DIJKSTRA:
      lines, st["mapping"] = logic.load("dijkstra", st["lang"])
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
  graph_holder = ft.Row([], alignment=ft.MainAxisAlignment.CENTER,
                        scroll=ft.ScrollMode.AUTO)
  # Under the graph: Dijkstra's distance cards, or the MST edge list.
  table_title = ft.Text("", size=12, weight=ft.FontWeight.BOLD,
                        color=neo_ui.PRESSED_TEXT,
                        style=ft.TextStyle(letter_spacing=1.2))
  table_note = ft.Text("", size=12, color=neo_ui.TEXT_MUTED)
  table_row = ft.Row([], wrap=True, spacing=6, run_spacing=6,
                     alignment=ft.MainAxisAlignment.CENTER)
  info_text = ft.Text("", size=12, font_family=CODE_FONT,
                      color=neo_ui.TEXT_MUTED)
  drawing = ft.Column(
      [graph_holder,
       ft.Row([table_title, table_note], spacing=8, tight=True,
              alignment=ft.MainAxisAlignment.CENTER),
       table_row, info_text],
      spacing=10, expand=True, scroll=ft.ScrollMode.AUTO,
      horizontal_alignment=ft.CrossAxisAlignment.CENTER,
  )

  def frame():
    steps = st["steps"]
    if steps and st["index"] >= 0:
      return steps[st["index"]]
    return None

  def edge_bar(x1, y1, x2, y2, role):
    color, thickness = EDGE_STYLE.get(role, EDGE_STYLE[None])
    length = math.hypot(x2 - x1, y2 - y1)
    angle = math.atan2(y2 - y1, x2 - x1)
    return ft.Container(
        left=x1, top=y1 - thickness / 2, width=length, height=thickness,
        bgcolor=color, border_radius=thickness / 2,
        rotate=ft.Rotate(angle, alignment=ft.Alignment(-1, 0)),
    )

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
    return ft.Container(
        left=x - 11, top=y - 10, width=22, height=20, border_radius=6,
        bgcolor=WEIGHT_BOX, alignment=ft.Alignment(0, 0),
        border=ft.Border.all(1.5 if strong else 1,
                             EDGE_STYLE.get(role, EDGE_STYLE[None])[0]),
        opacity=0.6 if role == "skipped" else 1,
        content=ft.Text(str(weight), size=11, weight=ft.FontWeight.BOLD,
                        color=NODE_TEXT),
    )

  # -------------------------------------------- what each frame highlights
  def kruskal_edges(f):
    """{edge key: "tree" | "relaxing" | "skipped"} for a Kruskal frame.
    The first `checks` edges in sorted order have been looked at: the kept
    ones are in "chosen", the current one is being checked or was just
    decided, the rest were skipped."""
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
    if algo == DIJKSTRA:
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
    # Kruskal's: a node is "connected" once a tree edge touches it.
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
    """The small label under a node: Dijkstra's distance, Kruskal's set."""
    if f is None:
      return None
    if st["algo"] == DIJKSTRA:
      return _fmt(f.extra["dist"].get(name, logic.INF))
    if st["algo"] == KRUSKAL:
      root = f.extra.get("components", {}).get(name)
      return f"set {root}" if root else None
    return None

  def paint_graph(f):
    graph = st["graph"]
    node_roles, edge_roles = roles_for(f)
    pos = {name: (x * SCALE, y * SCALE) for name, (x, y) in graph.nodes.items()}
    lines, labels = [], []
    # Plain edges first, highlighted ones last so they are drawn on top.
    ordered = sorted(graph.edges, key=lambda e: EDGE_ORDER.get(
        edge_roles.get(logic.edge_key(e[0], e[1])), 0))
    for u, v, w in ordered:
      role = edge_roles.get(logic.edge_key(u, v))
      (x1, y1), (x2, y2) = pos[u], pos[v]
      lines.append(edge_line(x1, y1, x2, y2, role))
      labels.append(weight_label((x1 + x2) / 2, (y1 + y2) / 2, w, role))
    if cv is not None:
      shapes = [cv.Canvas(shapes=lines, left=0, top=0, width=DRAW_WIDTH,
                          height=DRAW_HEIGHT + 12)]
    else:
      shapes = lines
    shapes.extend(labels)  # weights on top of every edge
    half = NODE_SIZE / 2
    ends = ((st["source"], st["target"]) if st["algo"] == DIJKSTRA
            else (st["source"],) if st["algo"] == PRIM else ())
    for name, (x, y) in pos.items():
      role = node_roles.get(name)
      shapes.append(ft.Container(
          left=x - half, top=y - half, width=NODE_SIZE, height=NODE_SIZE,
          border_radius=half, bgcolor=NODE_COLORS.get(role, NODE_COLORS[None]),
          border=ft.Border.all(3 if name in ends else 1.5, NODE_EDGE),
          alignment=ft.Alignment(0, 0),
          content=ft.Text(name, size=15, weight=ft.FontWeight.BOLD,
                          color=NODE_TEXT),
      ))
      text = under_node(name, f)
      if text:
        shapes.append(ft.Container(
            left=x - 24, top=y + half + 1, width=48, height=16,
            alignment=ft.Alignment(0, 0),
            content=ft.Text(text, size=11, weight=ft.FontWeight.BOLD,
                            color=neo_ui.PRESSED_TEXT, no_wrap=True),
        ))
    graph_holder.controls = [ft.Stack(shapes, width=DRAW_WIDTH,
                                      height=DRAW_HEIGHT + 12)]
    return node_roles

  def card(lines, color, faded=False, outline=False, empty=False):
    """A small pastel card for the table under the graph (empty: a free
    slot, drawn as an outline on the page color)."""
    texts = [ft.Text(t, size=s, weight=ft.FontWeight.BOLD if b else None,
                     color=NODE_TEXT, no_wrap=True) for t, s, b in lines]
    return ft.Container(
        width=56, padding=ft.Padding.symmetric(horizontal=4, vertical=6),
        border_radius=8, bgcolor=color, opacity=0.55 if faded else 1,
        border=(ft.Border.all(1.5, neo_ui.INSET_BORDER) if empty
                else ft.Border.all(2, NODE_EDGE) if outline else None),
        content=ft.Column(texts, spacing=0, tight=True,
                          horizontal_alignment=ft.CrossAxisAlignment.CENTER),
    )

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
    """The edges: Prim's tree edges in the order they joined, or all of
    Kruskal's edges from lightest to heaviest with what happened to each."""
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
                         if f is None else
                         f"Tree weight so far: {total}")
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
                           (mark, 10, False)],
                          color, faded=role == "skipped",
                          outline=role == "relaxing"))
      if f is None:
        info_text.value = ("Every edge, sorted by weight. Press Play to "
                           "check them one by one.")
      else:
        sets = len(set(f.extra.get("components", {}).values()))
        info_text.value = (f"Tree weight so far: {total}  ·  "
                           f"{sets} separate piece{'s' if sets != 1 else ''}")
    table_row.controls = cards

  def paint():
    f = frame()
    node_roles = paint_graph(f)
    if st["algo"] == DIJKSTRA:
      paint_dijkstra_table(f, node_roles)
    else:
      paint_mst_table(f)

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
    speed = handles["speed_slider"].value or 5
    return 3.0 / speed

  def make_steps():
    if st["algo"] == DIJKSTRA:
      return logic.dijkstra(st["graph"], st["source"], st["target"])
    if st["algo"] == PRIM:
      return mst.prim(st["graph"], st["source"])
    return mst.kruskal(st["graph"])

  def ensure_steps():
    """Start a fresh run if none is ready (or the last one finished)."""
    steps = st["steps"]
    if steps is None or st["index"] >= len(steps) - 1:
      clear_run()
      st["steps"] = make_steps()

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      if st["algo"] == DIJKSTRA:
        handles["set_counts"](logic.counts_for(frame()))
      else:
        handles["set_counts"](mst.counts_for(MST_KEY[st["algo"]], frame()))

  def show_complexity():
    if "set_complexity" in handles:
      if st["algo"] == DIJKSTRA:
        handles["set_complexity"](logic.complexity_rows(),
                                  note=logic.COMPLEXITY_NOTE)
      else:
        key = MST_KEY[st["algo"]]
        handles["set_complexity"](mst.complexity_rows(key),
                                  note=mst.complexity_note(key))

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
    paint()
    show_counts()
    return True

  def on_back(e):
    """Go back one frame. Every frame of the run is worked out before it
    plays, so going back just shows the one before."""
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
    if st["algo"] == DIJKSTRA:
      to = f" to {st['target']}" if st["target"] else ""
      say(f"Ready. Press Play to find the shortest path from "
          f"{st['source']}{to}.")
    elif st["algo"] == PRIM:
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
    """From + To for Dijkstra's, Start for Prim's, a note for Kruskal's."""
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

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_algorithm)
  handles.update(built)
  viz = handles["viz_area"]

  legend_row = ft.Row([], spacing=18, wrap=True)

  def set_legend():
    legend_row.controls = [
        ft.Row(
            [
                ft.Container(width=12, height=12, border_radius=6,
                             bgcolor=color),
                ft.Text(text, size=12, color=neo_ui.TEXT_MUTED),
            ],
            spacing=6,
            tight=True,
        )
        for color, text in LEGENDS[st["algo"]]
    ]

  ends_row = ft.Row(
      [from_label, from_cell, to_gap, to_label, to_cell, kruskal_note],
      wrap=True, spacing=10, run_spacing=10,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )
  lang_row, _get_language = neo_chip_group(
      LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  viz.alignment = None
  viz.content = drawing
  set_legend()
  # Floating Dock layout (see neo_ui.dock_page). No inputs: the graph is
  # fixed, so the dock only has the playback controls.
  view = neo_ui.dock_page(
      handles, title=TITLES[st["algo"]], legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[],
      subheader=ends_row,
  )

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