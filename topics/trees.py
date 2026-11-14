"""Trees page: a Binary Tree or a Binary Search Tree, its operations and
its traversals.

All the logic is in trees_logic.py; this file draws the tree and connects
the buttons.

Layout:
    title ................................................... legend
    Traversal: [Pre-order In-order Post-order Level-order]
    size = 7  height = 2  leaves = 4  root = 50  (min / max)  value = 42
    [ the tree, with pointer names and badges ...  | live code box ]
    [ QUEUE / CALL STACK / OUTPUT strips          |               ]
    dock: Value Insert Delete Search (Min Max Height) Random Clear |
          reset (PLAY) step | speed nodes

Play with no operation picked runs the chosen traversal.
"""

import asyncio
import math

import flet as ft

import neo_ui
import palette
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_slider

try:  # smooth lines; older Flet versions fall back to thin rotated bars
  import flet.canvas as cv
except Exception:  # pragma: no cover
  cv = None

from . import motion
from . import trees_logic as logic
from .code_panel import CODE_FONT, CodePanel

NAME = "Trees"
ICON = ft.Icons.ACCOUNT_TREE_ROUNDED


def _icon(name, fallback):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


CONFIG = dict(
    title="Trees",
    subtitle="Binary Tree and Binary Search Tree: insert, delete, search, "
             "traversals",
    placeholder="The tree will be drawn here.",
    algorithms=logic.KINDS,          # Binary Tree | Binary Search Tree
    actions=[
        ("Insert", ft.Icons.ADD_ROUNDED, "Insert the value  (Enter)"),
        ("Delete", ft.Icons.REMOVE_ROUNDED, "Delete the value"),
        ("Search", ft.Icons.SEARCH_ROUNDED, "Find the value"),
        ("Min", _icon("SOUTH_WEST_ROUNDED", "ARROW_DOWNWARD_ROUNDED"),
         "The smallest value (keep going left)"),
        ("Max", _icon("SOUTH_EAST_ROUNDED", "ARROW_DOWNWARD_ROUNDED"),
         "The largest value (keep going right)"),
        ("Height", _icon("HEIGHT_ROUNDED", "STRAIGHTEN_ROUNDED"),
         "Work out the tree's height"),
        ("Random", ft.Icons.SHUFFLE_ROUNDED, "Make a random tree"),
        ("Clear", _icon("CLEAR_ALL_ROUNDED", "REMOVE_ROUNDED"),
         "Remove every node"),
    ],
    input_hint="Value, e.g. 42",
)

CODE_PANEL_WIDTH = 470
STEP_SECONDS = 0.5   # one step at 1x speed (see neo_ui.SPEEDS)
WINDOW_MIN = (1150, 680)
DEFAULT_NODES = 7
READY = ("Press Play to run the {order} traversal, or type a value and "
         "pick an operation.")

# Nodes are pastel in both themes, so their text and outline stay dark.
NODE_TEXT = neo_ui.INK_ON_PASTEL
NODE_EDGE = neo_ui.PASTEL_EDGE
EDGE_COLOR = neo_ui.LINE_GREY
POINTER_COLOR = palette.POINTER["light"]   # theme.py swaps it for dark
ROLE_COLORS = {
    None: STATE_COLORS["default"],
    "current": STATE_COLORS["comparing"],
    "path": STATE_COLORS["active"],
    "visited": STATE_COLORS["sorted"],
    "found": STATE_COLORS["sorted"],
    "new": STATE_COLORS["sorted"],
    "remove": STATE_COLORS["swapping"],
    "succ": STATE_COLORS["pivot"],
}
LEGEND = [
    (STATE_COLORS["default"], "Node"),
    (STATE_COLORS["comparing"], "Current"),
    (STATE_COLORS["active"], "On the path / in the queue"),
    (STATE_COLORS["sorted"], "Visited / found / new"),
    (STATE_COLORS["pivot"], "Successor / deepest"),
    (STATE_COLORS["swapping"], "Removed"),
]

LEVEL_HEIGHT = 74       # the gap between levels, at most...
MIN_LEVEL_HEIGHT = 46   # ...and at least (a tall tree squeezes to fit)
MIN_DRAW_WIDTH = 420
OUT_TILE = 34


def _layout(root, room=None, room_height=None):
  """Node positions: x from the in-order position (so the tree never
  overlaps itself), y from the depth. The levels move closer together for
  a tall tree, so it fits room_height. Returns (nodes, edges, width,
  height, size) with nodes = [(node, x, y)], edges = [(x1, y1, x2, y2)]."""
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
  spacing = max(34, min(78, (room or n * 50) / n))
  width = max(MIN_DRAW_WIDTH, n * spacing)
  spacing = width / n
  size = max(28, min(46, spacing - 10))
  top = 30 + size / 2
  deepest = max(d for _, d in placed)
  level = LEVEL_HEIGHT
  if room_height and deepest:
    level = max(MIN_LEVEL_HEIGHT,
                min(LEVEL_HEIGHT, (room_height - top - size / 2 - 30)
                    / deepest))
  where = {node.id: ((i + 0.5) * spacing, top + depth * level)
           for i, (node, depth) in enumerate(placed)}
  edges = []
  for node, _ in placed:
    x1, y1 = where[node.id]
    for child in (node.left, node.right):
      if child is not None:
        edges.append((x1, y1, *where[child.id]))
  nodes = [(node, *where[node.id]) for node, _ in placed]
  height = top + size / 2 + deepest * level + 30
  return nodes, edges, width, height, size


def build(page):
  st = dict(
      kind=logic.KINDS[0], order="Pre-order", lang="Python",
      tree=logic.random_tree(logic.KINDS[0], DEFAULT_NODES),
      gen=None, running=False, token=0, state={}, op=None,
      listing="preorder", lines={}, step=None,
      # Step back: the tree as the history started, every operation since
      # as [op, args, steps shown], and the total steps shown.
      base=None, ops=[], taken=0, counts=logic.empty_counts(),
      moving=False,
  )
  st["base"] = st["tree"].copy()
  handles = {}

  def tree_kind():
    return "bst" if st["kind"] == "Binary Search Tree" else "bt"

  def ready():
    return READY.format(order=st["order"].lower())

  # ------------------------------------------------------------ status text
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    text, st["lines"] = logic.code_for(st["listing"], st["lang"])
    code.set_code(text, logic.COMMENT_MARK[st["lang"]])
    show_code(st["step"])

  def show_listing(op):
    """Show the code of `op` (an operation or a traversal)."""
    listing = logic.listing_for(tree_kind(), op)
    if listing != st["listing"]:
      st["listing"] = listing
      st["step"] = None
      render_code()

  def show_code(step):
    st["step"] = step
    line = st["lines"].get(step) if step else None
    if line:
      code.highlight(line)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  def room():
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, WINDOW_MIN[0])
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    return max(360, win_w - 100 - code_w - 60)

  def room_height():
    """The height left for the tree: the window minus the bars, the
    traversal picker, the properties, the strips, the counters and the
    dock."""
    win_h = max(getattr(page, "height", None)
                or getattr(page.window, "height", None) or 0, WINDOW_MIN[1])
    strips_shown = sum(key in st["state"] for key in ("queue", "stack",
                                                      "output"))
    return max(180, win_h - 470 - 46 * strips_shown)

  props_row = ft.Row([], spacing=8, wrap=True,
                     alignment=ft.MainAxisAlignment.CENTER)
  canvas_holder = ft.Row([], alignment=ft.MainAxisAlignment.CENTER,
                         scroll=ft.ScrollMode.AUTO)
  strips = ft.Column([], spacing=8, tight=True,
                     horizontal_alignment=ft.CrossAxisAlignment.CENTER)
  strip_box = ft.Container(content=strips, alignment=ft.Alignment(0, 0))

  def chip(name, value, strong=False):
    return ft.Container(
        content=ft.Text(f"{name} = {value}", size=13, font_family=CODE_FONT,
                        weight=ft.FontWeight.BOLD if strong else None,
                        color=POINTER_COLOR if strong
                        else neo_ui.TEXT_PRIMARY),
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border_radius=10, bgcolor="#1A808080")

  def paint_props():
    tree = st["tree"]
    values = tree.values()
    items = [chip("size", len(values)), chip("height", tree.height()),
             chip("leaves", tree.leaves()),
             chip("root", tree.root.value if tree.root else "None")]
    if tree.kind == "bst" and values:
      items += [chip("min", min(values)), chip("max", max(values))]
    for name, value in (st["state"].get("vars") or {}).items():
      items.append(chip(name, value, strong=True))
    props_row.controls = items

  def edge_layer(edges, width, height):
    if cv is None:
      out = []
      for x1, y1, x2, y2 in edges:
        out.append(ft.Container(
            left=x1, top=y1 - 1, width=math.hypot(x2 - x1, y2 - y1),
            height=2, bgcolor=EDGE_COLOR,
            rotate=ft.Rotate(math.atan2(y2 - y1, x2 - x1),
                             alignment=ft.Alignment(-1, 0))))
      return out
    paint_ = ft.Paint(color=EDGE_COLOR, stroke_width=2,
                      style=ft.PaintingStyle.STROKE,
                      stroke_cap=ft.StrokeCap.ROUND)
    return [cv.Canvas(shapes=[cv.Line(*e, paint=paint_) for e in edges],
                      left=0, top=0, width=width, height=height)]

  def label(text, x, y, width=90):
    return ft.Container(
        left=x - width / 2, top=y, width=width, height=18,
        alignment=ft.Alignment(0, 0),
        content=ft.Text(text, size=12, weight=ft.FontWeight.BOLD,
                        color=POINTER_COLOR, font_family=CODE_FONT,
                        no_wrap=True))

  def paint_tree():
    state = st["state"]
    nodes, edges, width, height, size = _layout(st["tree"].root, room(),
                                                room_height())
    if not nodes:
      canvas_holder.controls = [ft.Container(
          content=ft.Text("The tree is empty. Insert a value or press "
                          "Random.", size=15, italic=True,
                          color=neo_ui.TEXT_MUTED), padding=40)]
      return {}
    marks = state.get("marks") or {}
    labels = state.get("labels") or {}
    badges = state.get("badges") or {}
    shapes = edge_layer(edges, width, height)
    circles = {}
    root_id = st["tree"].root.id
    for node, x, y in nodes:
      role = marks.get(node.id)
      circle = ft.Container(
          left=x - size / 2, top=y - size / 2, width=size, height=size,
          border_radius=size / 2,
          bgcolor=ROLE_COLORS.get(role, ROLE_COLORS[None]),
          border=ft.Border.all(2.6 if role in ("current", "found") else 1.5,
                               NODE_EDGE),
          alignment=ft.Alignment(0, 0),
          content=ft.Text(str(node.value), size=14 if size >= 36 else 12,
                          weight=ft.FontWeight.BOLD, color=NODE_TEXT,
                          no_wrap=True))
      circles[node.id] = circle
      shapes.append(circle)
      if node.id == root_id:
        shapes.append(label("root", x, y - size / 2 - 19))
      if node.id in badges:
        shapes.append(ft.Container(
            left=x + size / 2 - 12, top=y - size / 2 - 8, width=24,
            height=18, border_radius=9, bgcolor=STATE_COLORS["pivot"],
            alignment=ft.Alignment(0, 0),
            content=ft.Text(badges[node.id], size=10,
                            weight=ft.FontWeight.BOLD, color=NODE_TEXT)))
      if labels.get(node.id):
        shapes.append(label(", ".join(labels[node.id]), x,
                            y + size / 2 + 2))
    canvas_holder.controls = [ft.Stack(shapes, width=width, height=height)]
    return circles

  def tile(value, role=None, empty=False):
    box = ft.Container(width=OUT_TILE, height=OUT_TILE, border_radius=9,
                       alignment=ft.Alignment(0, 0))
    if empty:
      box.border = ft.Border.all(1.5, neo_ui.INSET_BORDER)
      box.bgcolor = neo_ui.BASE
    else:
      box.bgcolor = ROLE_COLORS[role]
      box.border = ft.Border.all(1.5, NODE_EDGE)
      box.content = ft.Text(str(value), size=12, weight=ft.FontWeight.BOLD,
                            color=NODE_TEXT, no_wrap=True)
    return box

  def strip(title, note, tiles):
    return ft.Row(
        [ft.Container(width=120, content=ft.Column(
            [ft.Text(title, size=11, weight=ft.FontWeight.BOLD,
                     color=neo_ui.PRESSED_TEXT),
             ft.Text(note, size=10, color=neo_ui.TEXT_MUTED)],
            spacing=0, tight=True)),
         ft.Row(tiles or [ft.Text("(empty)", size=12, italic=True,
                                  color=neo_ui.TEXT_MUTED)],
                spacing=4, wrap=True, expand=True)],
        spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER)

  def paint_strips():
    state, tree = st["state"], st["tree"]
    value_of = {n.id: n.value for n in tree.level_order()}
    rows = []
    if "queue" in state:
      rows.append(strip("QUEUE", "front → rear",
                        [tile(value_of.get(i, "?"), "path")
                         for i in state["queue"]]))
    if "stack" in state:
      rows.append(strip("CALL STACK", "first call → latest",
                        [tile(value_of.get(i, "?"), "path")
                         for i in state["stack"]]))
    if "output" in state:
      out = state["output"]
      total = max(len(value_of), len(out))
      rows.append(strip("OUTPUT", f"{len(out)} of {total} visited",
                        [tile(v, "visited") for v in out]
                        + [tile(None, empty=True)
                           for _ in range(total - len(out))]))
    strips.controls = rows
    strip_box.visible = bool(rows)

  def paint():
    paint_props()
    circles = paint_tree()
    paint_strips()
    if st["moving"]:
      animate(circles)

  def animate(circles):
    state = st["state"]
    ms = int(min(380, neo_ui.step_delay(handles, STEP_SECONDS) * 900))
    if ms < 60:
      return
    new = state.get("new")
    if new in circles:
      motion.enter(page, circles[new], 0, -0.7, ms=ms)
      return
    found = [i for i, role in (state.get("marks") or {}).items()
             if role == "found"]
    if found and found[0] in circles:
      motion.pulse(page, circles[found[0]])

  drawing = ft.Column(
      [props_row,
       ft.Container(content=ft.Column([canvas_holder],
                                      scroll=ft.ScrollMode.AUTO,
                                      alignment=ft.MainAxisAlignment.CENTER),
                    expand=True, alignment=ft.Alignment(0, 0)),
       strip_box],
      spacing=10, expand=True,
      horizontal_alignment=ft.CrossAxisAlignment.CENTER)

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

  # -------------------------------------------------------------- operations
  def stop():
    st["running"] = False
    st["token"] += 1

  def show_counts():
    if "set_counts" in handles:
      handles["set_counts"](st["counts"])

  def show_complexity(op=None):
    if "set_complexity" in handles:
      kind = tree_kind()
      if op is None:
        op = logic.traversal_op(st["order"])
      handles["set_complexity"](
          logic.complexity_rows(kind), note=logic.complexity_note(kind, op),
          active=logic.active_row(op), about=logic.ABOUT[kind])

  def make_steps(op, args, tree):
    """One operation's states, then its final message, as ("step", state)
    ... ("end", message, kind). The final message counts as a step too."""
    raw = logic.operation(tree, op, *args)
    last = "info"
    try:
      while True:
        state = next(raw)
        last = state.get("kind", "info")
        yield "step", state
    except StopIteration as done:
      yield "end", done.value, last

  def show_item(item, animate_it=True):
    if item[0] == "end":
      _end, message, kind = item
      st.update(gen=None, running=False)
      say(message, "error" if kind == "error" else "info")
      show_code(None)
      # keep the last picture (marks, output) so the result stays on screen
    else:
      state = item[1]
      st["state"] = state
      show_code(state["step"])
      say(state["message"], state.get("kind", "info"))
    st["moving"] = animate_it and item[0] == "step"
    try:
      paint()
    finally:
      st["moving"] = False
    show_counts()
    show_complexity(st["op"])

  def advance():
    if st["gen"] is None:
      return False
    try:
      item = next(st["gen"])
    except StopIteration:
      st["gen"] = None
      st["running"] = False
      return False
    if st["ops"]:
      st["ops"][-1][2] += 1
    st["taken"] += 1
    if item[0] == "step":
      logic.count_step(st["counts"], item[1])
    show_item(item)
    return True

  def step_back():
    target = st["taken"] - 1
    if target < 0:
      say("Already at the start.")
      return
    tree = st["base"].copy()
    counts = logic.empty_counts()
    kept, gen, last, left = [], None, None, target
    last_state = {}
    for op, args, shown in st["ops"]:
      if left == 0:
        break
      gen = make_steps(op, args, tree)
      take = min(shown, left)
      for _ in range(take):
        last = next(gen)
        if last[0] == "step":
          logic.count_step(counts, last[1])
          last_state = last[1]
      left -= take
      kept.append([op, args, take])
    st.update(tree=tree, counts=counts, ops=kept, taken=target,
              gen=gen if kept else None, running=False,
              op=kept[-1][0] if kept else None)
    if kept:
      show_listing(kept[-1][0])
    if last:
      st["state"] = last_state   # (an end message keeps the last picture)
      show_item(last, animate_it=False)
    else:
      st["state"] = {}
      show_code(None)
      say("Back to the start.")
      paint()
      show_counts()
      show_complexity()

  def on_back(e):
    stop()
    step_back()
    page.update()

  async def run():
    st["running"] = True
    st["token"] += 1
    token = st["token"]
    while st["running"] and st["token"] == token:
      if not advance():
        break
      page.update()
      await asyncio.sleep(neo_ui.step_delay(handles, STEP_SECONDS))
    page.update()

  def begin(op, *args):
    stop()
    st["op"] = op
    st["ops"].append([op, args, 0])
    st["gen"] = make_steps(op, args, st["tree"])
    st["state"] = {}
    show_listing(op)

  async def start(op, *args):
    begin(op, *args)
    await run()

  def busy():
    if st["running"]:
      say("An operation is running. Pause or Reset it first.", "error")
      page.update()
      return True
    return False

  # ------------------------------------------------------------- the inputs
  def bad_input(message):
    say(message, "error")
    neo_ui.flag_field(handles["value_field"])
    neo_ui.focus_field(handles["value_field"])
    page.update()

  def read_value():
    """The whole number in the Value box, or None (after saying why)."""
    text = (handles["value_field"].value or "").strip()
    try:
      value = int(text)
    except ValueError:
      bad_input("Type a whole number in the Value box, e.g. 42.")
      return None
    if not -logic.MAX_VALUE <= value <= logic.MAX_VALUE:
      bad_input(f"Use a number from -{logic.MAX_VALUE} to "
                f"{logic.MAX_VALUE}.")
      return None
    handles["value_field"].value = ""
    return value

  async def on_insert(e):
    if busy():
      return
    if st["tree"].size() >= logic.MAX_NODES:
      say(f"The drawing has room for {logic.MAX_NODES} nodes. Delete some "
          "or press Clear.", "error")
      page.update()
      return
    value = read_value()
    if value is not None:
      await start("insert", value)

  async def on_delete(e):
    if not busy():
      value = read_value()
      if value is not None:
        await start("delete", value)

  async def on_search(e):
    if not busy():
      value = read_value()
      if value is not None:
        await start("search", value)

  async def on_min(e):
    if not busy():
      await start("min")

  async def on_max(e):
    if not busy():
      await start("max")

  async def on_height(e):
    if not busy():
      await start("height")

  def new_tree(tree, message):
    stop()
    st.update(tree=tree, base=tree.copy(), gen=None, state={}, op=None,
              ops=[], taken=0, counts=logic.empty_counts())
    show_listing(logic.traversal_op(st["order"]))
    show_code(None)
    show_counts()
    show_complexity()
    say(message)
    paint()

  def on_random(e):
    if busy():
      return
    count = int(nodes_slider.value or DEFAULT_NODES)
    new_tree(logic.random_tree(st["kind"], count),
             f"A random {st['kind'].lower()} with {count} node(s). "
             + ready())
    page.update()

  def on_nodes(e):
    # Applies at once, even mid-operation (new_tree stops it).
    count = int(e.control.value)
    new_tree(logic.random_tree(st["kind"], count),
             f"A random {st['kind'].lower()} with {count} node(s). "
             + ready())
    page.update()

  def on_clear(e):
    if busy():
      return
    new_tree(logic.Tree(tree_kind()), "Cleared. Insert values to build a "
                                      "new tree.")
    page.update()

  # ---------------------------------------------------------------- playback
  async def on_play(e):
    if st["running"]:
      return
    if st["gen"] is None:
      begin(logic.traversal_op(st["order"]))   # no operation: traverse
    await run()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused. Press Play to continue or Step to go one step.")
      page.update()

  def on_step(e):
    stop()
    if st["gen"] is None:
      begin(logic.traversal_op(st["order"]))
    advance()
    page.update()

  def on_reset(e):
    stop()
    st.update(gen=None, state={}, op=None)
    show_code(None)
    say(ready())
    show_complexity()
    paint()
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  def on_order(name):
    """Pick the traversal that Play runs."""
    stop()
    st.update(order=name, gen=None, state={}, op=None)
    show_listing(logic.traversal_op(name))
    show_code(None)
    show_complexity()
    say(ready())
    paint()
    page.update()

  def show_kind_buttons():
    """Min and Max are for the binary search tree only."""
    for name in ("Min", "Max"):
      handles["buttons"][name].visible = st["kind"] == "Binary Search Tree"

  def on_kind(name):
    """Switch Binary Tree <-> Binary Search Tree. A BST is already a binary
    tree, so it keeps its shape; a binary tree's values are inserted into a
    new BST (in level order), which usually gives a different shape."""
    stop()
    old = st["tree"]
    st["kind"] = name
    if name == "Binary Search Tree":
      values = old.values()
      tree = logic.build(name, values)
      dropped = len(values) - tree.size()
      message = (f"The same values, inserted into a binary search tree: "
                 f"smaller ones go left, bigger ones right."
                 + (f" ({dropped} repeated value(s) left out: a BST keeps "
                    "each value once.)" if dropped else ""))
    else:
      tree = old.copy()
      tree.kind = "bt"
      message = ("Every BST is a binary tree, so the shape stays. New "
                 "values now fill the tree level by level.")
    if "set_title" in handles:
      handles["set_title"](name)
    show_kind_buttons()
    new_tree(tree, message)
    st["listing"] = None     # the operations' code differs: redraw it
    show_listing(logic.traversal_op(st["order"]))
    page.update()

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_kind)
  handles.update(built)
  viz = handles["viz_area"]

  legend_row = ft.Row(
      [ft.Row([ft.Container(width=12, height=12, border_radius=6,
                            bgcolor=color),
               ft.Text(text, size=12, color=neo_ui.TEXT_MUTED)],
              spacing=6, tight=True)
       for color, text in LEGEND],
      spacing=14, wrap=True)
  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language)
  handles["lang_row"] = lang_row   # main.py remembers the language
  order_row, _get_order = neo_chip_group(
      logic.TRAVERSALS, selected=st["order"], on_change=on_order)
  handles["order_row"] = order_row
  viz.alignment = None
  viz.content = ft.Column(
      [ft.Row([ft.Text("Traversal", size=12, weight=ft.FontWeight.BOLD,
                       color=neo_ui.TEXT_MUTED), order_row],
              spacing=10, wrap=True,
              vertical_alignment=ft.CrossAxisAlignment.CENTER),
       drawing],
      spacing=8, expand=True)
  handles["value_field"].width = 130
  nodes_box, nodes_slider = neo_slider(1, 15, DEFAULT_NODES,
                                       width=neo_ui.DOCK_SLIDER_WIDTH,
                                       on_change=on_nodes)
  nodes_slider.divisions = 14
  handles["nodes_slider"] = nodes_slider
  buttons = handles["buttons"]
  view = neo_ui.dock_page(
      handles, title=st["kind"], legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Insert"], buttons["Delete"],
               buttons["Search"], buttons["Min"], buttons["Max"],
               buttons["Height"], buttons["Random"], buttons["Clear"]],
      sliders=[("Nodes", nodes_box)],
      # Min, Max, Height, Random and Clear are round icon buttons (their
      # names are in the tooltip).
      compact=[buttons["Min"], buttons["Max"], buttons["Height"],
               buttons["Random"], buttons["Clear"]],
  )

  buttons["Insert"].on_click = on_insert
  handles["value_field"].on_submit = on_insert   # Enter = Insert
  buttons["Delete"].on_click = on_delete
  buttons["Search"].on_click = on_search
  buttons["Min"].on_click = on_min
  buttons["Max"].on_click = on_max
  buttons["Height"].on_click = on_height
  buttons["Random"].on_click = on_random
  buttons["Clear"].on_click = on_clear
  handles["is_running"] = lambda: st["running"]
  playback = handles["playback"]
  playback["play"].on_click = on_play
  playback["pause"].on_click = on_pause
  playback["step"].on_click = on_step
  playback["reset"].on_click = on_reset
  neo_ui.enable_step_back(handles, on_back)   # the ◀ button and the ← key

  show_kind_buttons()
  st["listing"] = None
  show_listing(logic.traversal_op(st["order"]))
  paint()
  show_counts()
  show_complexity()
  say(ready())
  return view, handles
