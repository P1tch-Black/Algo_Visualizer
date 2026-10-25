"""Trees page: draws a binary search tree and plays back a traversal.

All the logic is in trees_logic.py (the classmate's code, combined into
one file):
    BST                   the tree, with insert()
    traverse(root, order) a list of Step frames, plus PSEUDOCODE per order
    load(order, language) the C / C++ / Java / Python code, tagged with the
                          pseudocode line each code line belongs to
This file only draws the frames and connects the buttons.

Layout:
    title ............................................... legend
    Pre-order In-order Post-order                  | language chips
    Value  Insert Random Clear                     |
    [ tree drawing ...........................  | live code box ]
    playback bar: Play Pause Step Reset   status   Speed   Nodes
"""

import asyncio
import math
import random

import flet as ft

import neo_ui
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_slider

try:  # smooth lines; older Flet versions fall back to thin rotated bars
  import flet.canvas as cv
except Exception:  # pragma: no cover
  cv = None

from . import trees_logic as logic
from .code_panel import CODE_FONT, CodePanel

NAME = "Trees"
ICON = ft.Icons.ACCOUNT_TREE_ROUNDED

CONFIG = dict(
    title="Tree Traversals",
    subtitle="Pre-order, In-order, Post-order Traversals",
    placeholder="The binary tree will be drawn here.",
    algorithms=["Pre-order", "In-order", "Post-order"],
    actions=[
        ("Insert", ft.Icons.ADD_ROUNDED, "Add the value to the tree  (Enter)"),
        ("Random", ft.Icons.SHUFFLE_ROUNDED, "Make a random tree"),
        ("Clear", getattr(ft.Icons, "CLEAR_ALL_ROUNDED", ft.Icons.REMOVE_ROUNDED),
         "Remove every node"),
    ],
    input_hint="Value, e.g. 42",
)

ORDERS = {"Pre-order": "preorder", "In-order": "inorder",
          "Post-order": "postorder"}
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]

CODE_PANEL_WIDTH = 470
DEFAULT_NODES = 7
MAX_NODES = 25
MAX_VALUE = 999

# Nodes are pastel in both themes, so their text and outline stay dark.
NODE_TEXT = "#2B2622"
NODE_EDGE = "#4A443F"
EDGE_COLOR = "#9A9088"   # mid grey: visible on light and dark backgrounds
ROLE_COLORS = {
    None: STATE_COLORS["default"],
    "current": STATE_COLORS["comparing"],
    "visited": STATE_COLORS["sorted"],
    "new": STATE_COLORS["active"],
}
LEGEND = [
    (STATE_COLORS["default"], "Not visited"),
    (STATE_COLORS["comparing"], "Current"),
    (STATE_COLORS["sorted"], "Visited"),
    (STATE_COLORS["pivot"], "Visit number"),
]

LEVEL_HEIGHT = 66
MIN_DRAW_WIDTH = 480


def _random_tree(count):
  values = random.sample(range(1, 100), max(0, min(MAX_NODES, count)))
  return logic.BST(values)


def _layout(root):
  """Node positions: x from the in-order position (so the tree never
  overlaps itself), y from the depth. Returns (nodes, edges, width, height,
  size) with nodes = [(value, x, y)] and edges = [(x1, y1, x2, y2)]."""
  placed = []

  def walk(node, depth):
    if node is None:
      return
    walk(node.left, depth + 1)
    placed.append((node, depth))
    walk(node.right, depth + 1)

  walk(root, 0)
  n = len(placed)
  if n == 0:
    return [], [], MIN_DRAW_WIDTH, 120, 40
  width = max(MIN_DRAW_WIDTH, n * 34)
  spacing = width / n
  size = max(26, min(44, spacing - 8))
  depth_of = {id(node): depth for node, depth in placed}
  where = {}
  for i, (node, depth) in enumerate(placed):
    where[id(node)] = ((i + 0.5) * spacing, 30 + size / 2 + depth * LEVEL_HEIGHT)
  edges = []
  for node, _ in placed:
    x1, y1 = where[id(node)]
    for child in (node.left, node.right):
      if child is not None:
        x2, y2 = where[id(child)]
        edges.append((x1, y1, x2, y2))
  nodes = [(node.value, *where[id(node)]) for node, _ in placed]
  height = 30 + size + max(depth_of.values()) * LEVEL_HEIGHT + 30
  return nodes, edges, width, height, size


def build(page):
  st = dict(
      tree=_random_tree(DEFAULT_NODES), order="Pre-order", lang="Python",
      steps=None, index=-1, running=False, token=0,
      highlights={}, visit_numbers={}, new_value=None,
      mapping={}, line=None, count=DEFAULT_NODES,
  )
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    algo = ORDERS[st["order"]]
    if st["lang"] == "Pseudocode":
      lines = logic.PSEUDOCODE[algo]
      st["mapping"] = {i: [i] for i in range(len(lines))}
    else:
      lines, st["mapping"] = logic.load(algo, st["lang"])
    code.set_code("\n".join(lines))
    show_line(st["line"])

  def show_line(pseudo_line):
    """Highlight the code line(s) tagged with this pseudocode line."""
    st["line"] = pseudo_line
    numbers = st["mapping"].get(pseudo_line, []) if pseudo_line is not None else []
    if numbers:
      code.highlight_lines([n + 1 for n in numbers])  # mapping is 0-based
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  output_text = ft.Text("", size=13, font_family=CODE_FONT,
                        color=neo_ui.TEXT_PRIMARY, selectable=True)
  canvas_holder = ft.Row([], alignment=ft.MainAxisAlignment.CENTER,
                         scroll=ft.ScrollMode.AUTO)
  drawing = ft.Column(
      [ft.Container(content=ft.Column([canvas_holder],
                                      scroll=ft.ScrollMode.AUTO),
                    expand=True),
       output_text],
      spacing=10, expand=True,
  )

  def edge_line(x1, y1, x2, y2):
    """A thin bar from (x1, y1) to (x2, y2), rotated around its left end."""
    length = math.hypot(x2 - x1, y2 - y1)
    angle = math.atan2(y2 - y1, x2 - x1)
    return ft.Container(
        left=x1, top=y1 - 1, width=length, height=2, bgcolor=EDGE_COLOR,
        rotate=ft.Rotate(angle, alignment=ft.Alignment(-1, 0)),
    )

  def edge_layer(edges, width, height):
    """Every edge of the tree, drawn as smooth lines on one canvas."""
    if cv is None:
      return [edge_line(*e) for e in edges]
    paint = ft.Paint(color=EDGE_COLOR, stroke_width=2,
                     style=ft.PaintingStyle.STROKE,
                     stroke_cap=ft.StrokeCap.ROUND)
    lines = [cv.Line(x1=x1, y1=y1, x2=x2, y2=y2, paint=paint)
             for x1, y1, x2, y2 in edges]
    return [cv.Canvas(shapes=lines, left=0, top=0, width=width, height=height)]

  def node_circle(value, x, y, size):
    role = st["highlights"].get(value)
    if role is None and value == st["new_value"]:
      role = "new"
    circle = ft.Container(
        left=x - size / 2, top=y - size / 2, width=size, height=size,
        border_radius=size / 2,
        bgcolor=ROLE_COLORS.get(role, ROLE_COLORS[None]),
        border=ft.Border.all(2 if role == "current" else 1.5, NODE_EDGE),
        alignment=ft.Alignment(0, 0),
        content=ft.Text(str(value), size=13 if size >= 34 else 11,
                        weight=ft.FontWeight.BOLD, color=NODE_TEXT,
                        no_wrap=True),
    )
    parts = [circle]
    number = st["visit_numbers"].get(value)
    if number is not None:  # small badge: when this node was visited
      parts.append(ft.Container(
          left=x + size / 2 - 10, top=y - size / 2 - 8, width=18, height=18,
          border_radius=9, bgcolor=STATE_COLORS["pivot"],
          alignment=ft.Alignment(0, 0),
          content=ft.Text(str(number), size=10, weight=ft.FontWeight.BOLD,
                          color=NODE_TEXT),
      ))
    return parts

  def paint():
    nodes, edges, width, height, size = _layout(st["tree"].root)
    if not nodes:
      canvas_holder.controls = [ft.Container(
          content=ft.Text("The tree is empty. Insert a value or press Random.",
                          size=15, italic=True, color=neo_ui.TEXT_MUTED),
          padding=40,
      )]
    else:
      shapes = edge_layer(edges, width, height)
      for value, x, y in nodes:
        shapes.extend(node_circle(value, x, y, size))
      canvas_holder.controls = [ft.Stack(shapes, width=width, height=height)]
    label = st["order"]
    steps = st["steps"]
    if steps and st["index"] >= 0:
      output = steps[st["index"]].extra.get("output", [])
      output_text.value = f"{label} output: " + (", ".join(map(str, output)) or "-")
    else:
      output_text.value = f"{label} output: (press Play to start)"

  # --------------------------------------------------------------- playback
  def stop():
    st["running"] = False
    st["token"] += 1

  def clear_run():
    """Forget the traversal: no highlights, no visit numbers."""
    stop()
    st["steps"] = None
    st["index"] = -1
    st["highlights"] = {}
    st["visit_numbers"] = {}
    show_line(None)
    show_counts()

  def delay_seconds():
    speed = handles["speed_slider"].value or 5
    return 2.5 / speed

  def ensure_steps():
    """Start a fresh traversal if none is ready (or the last one finished)."""
    steps = st["steps"]
    if steps is None or st["index"] >= len(steps) - 1:
      clear_run()
      st["new_value"] = None
      st["steps"] = logic.traverse(st["tree"].root, ORDERS[st["order"]])

  # ------------------------------------------------------ learning extras
  def show_counts(frame=None):
    if "set_counts" in handles:
      handles["set_counts"](logic.counts_for(frame))

  def show_complexity():
    if "set_complexity" in handles:
      handles["set_complexity"](logic.complexity_rows(),
                                note=logic.complexity_note(ORDERS[st["order"]]))

  def show_frame():
    """Draw the frame at st["index"] (or the untouched tree before it)."""
    steps = st["steps"]
    if not steps or st["index"] < 0:
      st["highlights"] = {}
      st["visit_numbers"] = {}
      show_line(None)
      paint()
      show_counts()
      return
    frame = steps[st["index"]]
    st["highlights"] = dict(frame.highlights)
    st["visit_numbers"] = dict(frame.extra.get("order", {}))
    show_line(frame.pseudocode_line)
    say(frame.description)
    paint()
    show_counts(frame)

  def advance():
    """Show the next frame. False when the traversal is finished."""
    steps = st["steps"]
    if not steps or st["index"] >= len(steps) - 1:
      st["running"] = False
      return False
    st["index"] += 1
    show_frame()
    return True

  def on_back(e):
    """Go back one frame. Every frame of the traversal is worked out before
    it plays, so going back just shows the one before."""
    stop()
    if not st["steps"] or st["index"] < 0:
      say("Already at the start. Press Play or Step to begin.")
    else:
      st["index"] -= 1
      show_frame()
      if st["index"] < 0:
        say(f"Back at the start of the {st['order'].lower()} traversal.")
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

  def on_reset(e):
    clear_run()
    say(f"Ready. Press Play to run the {st['order'].lower()} traversal.")
    paint()
    page.update()

  # ------------------------------------------------------------ tree changes
  def bad_input(message):
    say(message, "error")
    neo_ui.flag_field(handles["value_field"])
    neo_ui.focus_field(handles["value_field"])
    page.update()

  def on_insert(e):
    field = handles["value_field"]
    text = (field.value or "").strip()
    try:
      value = int(text)
    except ValueError:
      bad_input("Type a whole number to insert, e.g. 42.")
      return
    if not -MAX_VALUE <= value <= MAX_VALUE:
      bad_input(f"Use a number from -{MAX_VALUE} to {MAX_VALUE}.")
      return
    tree = st["tree"]
    if tree.root is not None and len(_layout(tree.root)[0]) >= MAX_NODES:
      say(f"The tree is full ({MAX_NODES} nodes). Press Clear or Random.",
          "error")
      page.update()
      return
    clear_run()
    if tree.insert(value):
      st["new_value"] = value
      say(f"Inserted {value}: smaller values go left, bigger values go right.")
    else:
      st["new_value"] = None
      say(f"{value} is already in the tree (a BST keeps each value once).",
          "error")
    field.value = ""
    paint()
    page.update()

  def new_tree(count):
    clear_run()
    st["new_value"] = None
    st["tree"] = _random_tree(count)
    say(f"Made a random binary search tree with {count} node(s). "
        f"Press Play to traverse it.")
    paint()

  def on_random(e):
    new_tree(st["count"])
    page.update()

  def on_nodes(e):
    st["count"] = int(e.control.value)
    if st["running"]:
      return  # make the new tree once the traversal has stopped
    new_tree(st["count"])
    page.update()

  def on_clear(e):
    clear_run()
    st["new_value"] = None
    st["tree"] = logic.BST()
    say("Cleared. Insert values to build a new tree.")
    paint()
    page.update()

  def on_order(name):
    clear_run()
    st["order"] = name
    handles["set_title"](f"{name} Traversal")
    render_code()
    show_complexity()
    say(f"Ready. Press Play to run the {name.lower()} traversal.")
    paint()
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_order)
  handles.update(built)
  viz = handles["viz_area"]
  title_block, divider, order_row, actions_row = view.controls[:4]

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
  lang_row, _get_language = neo_chip_group(
      LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  viz.alignment = None
  viz.content = drawing
  handles["value_field"].width = 150
  nodes_box, nodes_slider = neo_slider(1, 15, DEFAULT_NODES, width=neo_ui.DOCK_SLIDER_WIDTH,
                                       on_change=on_nodes)
  nodes_slider.divisions = 14
  handles["nodes_slider"] = nodes_slider
  buttons = handles["buttons"]
  # Floating Dock layout (see neo_ui.dock_page).
  view = neo_ui.dock_page(
      handles, title=f"{st['order']} Traversal", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Insert"], buttons["Random"],
               buttons["Clear"]],
      sliders=[("Nodes", nodes_box)],
      compact=[buttons["Random"], buttons["Clear"]],
  )

  buttons["Insert"].on_click = on_insert
  handles["value_field"].on_submit = on_insert  # Enter = Insert
  handles["is_running"] = lambda: st["running"]
  buttons["Random"].on_click = on_random
  buttons["Clear"].on_click = on_clear
  playback = handles["playback"]
  playback["play"].on_click = on_play
  playback["pause"].on_click = on_pause
  playback["step"].on_click = on_step
  playback["reset"].on_click = on_reset
  neo_ui.enable_step_back(handles, on_back)   # the ◀ button and the ← key

  render_code()
  paint()
  show_counts()
  show_complexity()
  say("Press Play to run the pre-order traversal. Pick another order above.")
  return view, handles