"""Dijkstra's page: draws a weighted graph and plays back the algorithm.

All the logic is in dijkstra_logic.py (the classmate's code, combined into
one file):
    PRESETS / random_graph(n)        the graphs to choose from
    dijkstra(graph, source, target)  a list of Step frames
    PSEUDOCODE, load(...)            the code panel text and line tags
This file only draws the frames and connects the buttons.

Layout:
    title ............................................... legend
    Classic Small Random   New random              | language chips
    From: A B C ...    To: A B C ...               |
    [ graph + distance table .................  | live code box ]
    playback bar: Play Pause Step Reset   status   Speed   Nodes
"""

import asyncio
import math

import flet as ft

import neo_ui
from neo_ui import (
    STATE_COLORS,
    build_view,
    neo_button,
    neo_chip_group,
    neo_slider,
)

try:  # smooth lines; older Flet versions fall back to thin rotated bars
  import flet.canvas as cv
except Exception:  # pragma: no cover
  cv = None

from . import dijkstra_logic as logic
from .code_panel import CODE_FONT, CodePanel

NAME = "Dijkstra's"
ICON = ft.Icons.ALT_ROUTE_ROUNDED

CONFIG = dict(
    title="Dijkstra's Algorithm",
    subtitle="Shortest Path Graph Calculator",
    placeholder="The weighted graph will be drawn here.",
    algorithms=["Classic", "Small", "Random"],
)

LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
CODE_PANEL_WIDTH = 470
DEFAULT_NODES = 7
MIN_NODES, MAX_NODES = 4, 10

SCALE = 0.8          # the classmate's positions are in a 640 x 380 area
NODE_SIZE = 40
DRAW_WIDTH = int(640 * SCALE)
DRAW_HEIGHT = int(380 * SCALE)

# Nodes and table cards are pastel in both themes, so their text stays dark.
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
    "relaxing": ("#D9A53A", 5),
    "path": ("#C0504D", 5),
}
WEIGHT_BOX = "#F3EFE8"
LEGEND = [
    (STATE_COLORS["pivot"], "Source"),
    (STATE_COLORS["comparing"], "Checking"),
    (STATE_COLORS["sorted"], "Settled (final)"),
    (STATE_COLORS["swapping"], "Shortest path"),
]


def _fmt(d):
  return "∞" if d == logic.INF else str(d)


def build(page):
  st = dict(
      kind="Classic", graph=logic.PRESETS["Classic"], count=DEFAULT_NODES,
      source="A", target="F", lang="Python",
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
    if st["lang"] == "Pseudocode":
      lines = logic.PSEUDOCODE
      st["mapping"] = {i: [i] for i in range(len(lines))}
    else:
      lines, st["mapping"] = logic.load("dijkstra", st["lang"])
    code.set_code("\n".join(lines))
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
  table_row = ft.Row([], wrap=True, spacing=6, run_spacing=6,
                     alignment=ft.MainAxisAlignment.CENTER)
  info_text = ft.Text("", size=12, font_family=CODE_FONT,
                      color=neo_ui.TEXT_MUTED)
  drawing = ft.Column(
      [graph_holder, table_row, info_text],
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
    strong = role is not None
    return ft.Container(
        left=x - 11, top=y - 10, width=22, height=20, border_radius=6,
        bgcolor=WEIGHT_BOX, alignment=ft.Alignment(0, 0),
        border=ft.Border.all(1.5 if strong else 1,
                             EDGE_STYLE.get(role, EDGE_STYLE[None])[0]),
        content=ft.Text(str(weight), size=11, weight=ft.FontWeight.BOLD,
                        color=NODE_TEXT),
    )

  def paint():
    graph = st["graph"]
    f = frame()
    highlights = f.highlights if f else {st["source"]: "source"}
    dist = f.extra["dist"] if f else {}
    prev = f.extra["prev"] if f else {}
    pos = {name: (x * SCALE, y * SCALE) for name, (x, y) in graph.nodes.items()}

    lines = []
    labels = []
    # Plain edges first, highlighted ones last so they are drawn on top.
    ordered = sorted(graph.edges, key=lambda e: highlights.get(
        logic.edge_key(e[0], e[1])) is not None)
    for u, v, w in ordered:
      role = highlights.get(logic.edge_key(u, v))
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
    for name, (x, y) in pos.items():
      role = highlights.get(name)
      is_end = name in (st["source"], st["target"])
      shapes.append(ft.Container(
          left=x - half, top=y - half, width=NODE_SIZE, height=NODE_SIZE,
          border_radius=half, bgcolor=NODE_COLORS.get(role, NODE_COLORS[None]),
          border=ft.Border.all(3 if is_end else 1.5, NODE_EDGE),
          alignment=ft.Alignment(0, 0),
          content=ft.Text(name, size=15, weight=ft.FontWeight.BOLD,
                          color=NODE_TEXT),
      ))
      if f:  # current distance under the node
        shapes.append(ft.Container(
            left=x - 20, top=y + half + 1, width=40, height=16,
            alignment=ft.Alignment(0, 0),
            content=ft.Text(_fmt(dist.get(name, logic.INF)), size=11,
                            weight=ft.FontWeight.BOLD,
                            color=neo_ui.PRESSED_TEXT),
        ))
    graph_holder.controls = [ft.Stack(shapes, width=DRAW_WIDTH,
                                      height=DRAW_HEIGHT + 12)]

    # Distance table: one card per node (dist and the node it came from).
    cards = []
    for name in sorted(graph.nodes):
      role = highlights.get(name)
      d = dist.get(name) if f else None
      via = prev.get(name) if f else None
      cards.append(ft.Container(
          width=56, padding=ft.Padding.symmetric(horizontal=4, vertical=6),
          border_radius=8, bgcolor=NODE_COLORS.get(role, NODE_COLORS[None]),
          content=ft.Column(
              [
                  ft.Text(name, size=13, weight=ft.FontWeight.BOLD,
                          color=NODE_TEXT),
                  ft.Text("-" if d is None else _fmt(d), size=13,
                          color=NODE_TEXT),
                  ft.Text(f"via {via}" if via else " ", size=10,
                          color=NODE_TEXT),
              ],
              spacing=0, tight=True,
              horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          ),
      ))
    table_row.controls = cards

    if f:
      queue = ", ".join(f"{n}({d})" for n, d in f.extra.get("queue", []))
      c = f.counters
      info_text.value = (f"queue: [{queue}]    settled {c.get('settled', 0)}"
                         f"   checks {c.get('checks', 0)}"
                         f"   updates {c.get('updates', 0)}")
    else:
      to = st["target"] or "every node"
      info_text.value = f"From {st['source']} to {to}. Press Play to start."

  # --------------------------------------------------------------- playback
  def stop():
    st["running"] = False
    st["token"] += 1

  def clear_run():
    stop()
    st["steps"] = None
    st["index"] = -1
    show_line(None)

  def delay_seconds():
    speed = handles["speed_slider"].value or 5
    return 3.0 / speed

  def ensure_steps():
    """Start a fresh run if none is ready (or the last one finished)."""
    steps = st["steps"]
    if steps is None or st["index"] >= len(steps) - 1:
      clear_run()
      st["steps"] = logic.dijkstra(st["graph"], st["source"], st["target"])

  def advance():
    steps = st["steps"]
    if not steps or st["index"] >= len(steps) - 1:
      st["running"] = False
      return False
    st["index"] += 1
    f = steps[st["index"]]
    show_line(f.pseudocode_line)
    say(f.description)
    paint()
    return True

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
    to = f" to {st['target']}" if st["target"] else ""
    say(f"Ready. Press Play to find the shortest path from {st['source']}{to}.")

  def on_reset(e):
    clear_run()
    ready_message()
    paint()
    page.update()

  # ------------------------------------------------------- graph / endpoints
  from_cell = ft.Container()
  to_cell = ft.Container()

  def build_endpoint_chips():
    names = sorted(st["graph"].nodes)
    if st["source"] not in names:
      st["source"] = names[0]
    if st["target"] not in names:
      st["target"] = names[-1]
    from_row, _ = neo_chip_group(names, selected=st["source"],
                                 on_change=on_source)
    to_row, _ = neo_chip_group(names + ["All"], selected=st["target"] or "All",
                               on_change=on_target)
    from_cell.content = from_row
    to_cell.content = to_row

  def set_graph(kind):
    clear_run()
    st["kind"] = kind
    if kind == "Random":
      st["graph"] = logic.random_graph(st["count"])
    else:
      st["graph"] = logic.PRESETS[kind]
    build_endpoint_chips()
    paint()

  def on_graph(kind):
    set_graph(kind)
    ready_message()
    page.update()

  def on_new_random(e):
    if st["kind"] != "Random":
      graph_chips_select("Random")  # selecting the chip makes a new graph
    else:
      set_graph("Random")
    say(f"Made a new random graph with {st['count']} nodes. Press Play.")
    page.update()

  def on_nodes(e):
    st["count"] = int(e.control.value)
    if st["running"]:
      return
    if st["kind"] == "Random":
      set_graph("Random")
      say(f"Made a new random graph with {st['count']} nodes. Press Play.")
      page.update()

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

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_graph)
  handles.update(built)
  viz = handles["viz_area"]
  title_block, divider, graph_row = view.controls[:3]

  def graph_chips_select(kind):
    """Show `kind` as the selected graph chip (used by "New random")."""
    for chip in graph_row.controls:
      if (getattr(neo_ui.inner_content(chip), "value", None) == kind
          and chip.on_click):
        chip.on_click(None)
        return

  legend_row = ft.Row(
      [
          ft.Row(
              [
                  ft.Container(width=12, height=12, border_radius=6,
                               bgcolor=color),
                  ft.Text(text, size=12, color=neo_ui.TEXT_MUTED),
              ],
              spacing=6,
              tight=True,
          )
          for color, text in LEGEND
      ],
      spacing=18,
      wrap=True,
  )
  title_row = ft.Row(
      [title_block, legend_row],
      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )

  new_random = neo_button("New random", ft.Icons.SHUFFLE_ROUNDED,
                          on_click=on_new_random,
                          tooltip="Make a new random graph")
  handles["new_random"] = new_random
  first_row = ft.Row(
      graph_row.controls + [ft.Container(width=8), new_random],
      wrap=True, spacing=12, run_spacing=12,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )
  second_row = ft.Row(
      [ft.Text("From", size=13, color=neo_ui.TEXT_MUTED), from_cell,
       ft.Container(width=10),
       ft.Text("To", size=13, color=neo_ui.TEXT_MUTED), to_cell],
      wrap=True, spacing=10, run_spacing=10,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )

  lang_row, _get_language = neo_chip_group(
      LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  lang_cell = ft.Container(content=lang_row)
  code.follow(lang_cell)
  top_row = ft.Row(
      [ft.Column([first_row, second_row], spacing=12, expand=True),
       lang_cell],
      spacing=16,
      vertical_alignment=ft.CrossAxisAlignment.START,
  )

  viz.alignment = None
  viz.content = drawing
  middle_row = ft.Row(
      [viz, code.splitter, code.box],
      expand=True,
      spacing=0,
      vertical_alignment=ft.CrossAxisAlignment.STRETCH,
  )
  view.controls[:4] = [title_row, divider, top_row, middle_row]

  # Playback bar: status text in the middle, then Speed and Nodes.
  playback_row = view.controls[-1].content
  for i, control in enumerate(playback_row.controls):
    if (getattr(control, "expand", None) is True
        and getattr(control, "content", None) is None):
      playback_row.controls[i] = ft.Container(
          content=status, expand=True,
          padding=ft.Padding.symmetric(horizontal=12),
      )
      break
  handles["speed_slider"].width = 120
  nodes_box, nodes_slider = neo_slider(MIN_NODES, MAX_NODES, DEFAULT_NODES,
                                       width=120, on_change=on_nodes)
  nodes_slider.divisions = MAX_NODES - MIN_NODES
  handles["nodes_slider"] = nodes_slider
  playback_row.controls.extend(
      [ft.Text("Nodes", size=13, color=neo_ui.TEXT_MUTED), nodes_box]
  )

  playback = handles["playback"]
  playback["play"].on_click = on_play
  handles["is_running"] = lambda: st["running"]
  playback["pause"].on_click = on_pause
  playback["step"].on_click = on_step
  playback["reset"].on_click = on_reset

  build_endpoint_chips()
  render_code()
  paint()
  ready_message()
  return view, handles