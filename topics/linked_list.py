"""Linked List page: the node drawing, the live code panel and the controls.

All the list logic lives in linked_list_logic.py. This file only draws things
and connects the buttons to that logic.

Layout:
    title ............................................... legend
    Singly Doubly Circular   Random                | language chips
    Data  Position  Insert Delete Search  by: data | position
    [ node drawing ..........................  | live code box ]
    playback bar: Play Pause Step Reset   status   Speed   Nodes
"""

import asyncio

import flet as ft

import neo_ui
from neo_ui import (
    STATE_COLORS,
    build_view,
    neo_chip_group,
    neo_slider,
    neo_text_field,
)

from . import linked_list_logic as logic
from .code_panel import CODE_FONT, CodePanel

NAME = "Linked List"
ICON = ft.Icons.LINK_ROUNDED

CONFIG = dict(
    title="Linked List",
    subtitle="Singly, Doubly, Circular: Insertion, Deletion, Search",
    placeholder="Visual node boxes and pointer links will be drawn here.",
    algorithms=["Singly", "Doubly", "Circular"],
    actions=[
        ("Insert", ft.Icons.ADD_ROUNDED,
         "Insert the data at the position  (Enter)"),
        ("Delete", ft.Icons.REMOVE_ROUNDED, "Delete by data or by position"),
        ("Search", ft.Icons.SEARCH_ROUNDED, "Find by data or by position"),
        ("Random", ft.Icons.SHUFFLE_ROUNDED, "Make a random list"),
    ],
    input_hint="Data",
)

CODE_PANEL_WIDTH = 470
MAX_INSERT = 30  # the drawing gets crowded beyond this many nodes

# Nodes are pastel in both themes, so their text and outline stay dark.
NODE_TEXT = "#2B2622"
NODE_EDGE = "#4A443F"
VISITED = "#F6E7C1"
ROLE_COLORS = {
    None: STATE_COLORS["default"],
    "visited": VISITED,
    "current": STATE_COLORS["comparing"],
    "found": STATE_COLORS["sorted"],
    "new": STATE_COLORS["sorted"],
    "delete": STATE_COLORS["swapping"],
}
LEGEND = [
    (STATE_COLORS["default"], "Node"),
    (VISITED, "Visited"),
    (STATE_COLORS["comparing"], "Visiting"),
    (STATE_COLORS["sorted"], "Found / inserted"),
    (STATE_COLORS["swapping"], "Deleting"),
]

NODE_HEIGHT = 44
LABEL_HEIGHT = 18   # HEAD / TAIL labels
INDEX_HEIGHT = 16   # the [i] above each node
POINTER_WIDTH = 20
# Every piece of the drawing has a fixed width. Without one, Flet stretches a
# piece across the whole row, and the nodes end up stacked on top of each
# other instead of flowing left to right.
NODE_WIDTH = {"single": 78, "double": 100, "circular": 78}
LINK_WIDTH = {"next": 30, "both": 30, "end": 64, "start": 64, "wrap": 118}

# Drawing size. A short list is drawn 10% larger than the sizes above;
# as nodes are added it shrinks gradually, by 10% at most (back to the
# sizes above), so a long list still fits.
SCALE_LARGEST = 1.1      # up to FULL_SIZE_NODES nodes
SCALE_SMALLEST = 1.0     # from SMALLEST_NODES nodes on (10% smaller)
FULL_SIZE_NODES = 8
SMALLEST_NODES = 16


def scale_for(n):
  """How big to draw a list of n nodes (1.1 down to 1.0)."""
  if n <= FULL_SIZE_NODES:
    return SCALE_LARGEST
  if n >= SMALLEST_NODES:
    return SCALE_SMALLEST
  t = (n - FULL_SIZE_NODES) / (SMALLEST_NODES - FULL_SIZE_NODES)
  return SCALE_LARGEST + (SCALE_SMALLEST - SCALE_LARGEST) * t


def _icon(name, fallback="ARROW_FORWARD_ROUNDED"):
  """An icon by name, falling back if this Flet version doesn't have it."""
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


def build(page):
  st = dict(
      type="Singly", mode="single", lang="Python",
      lst=logic.build_list("single", logic.random_values(logic.DEFAULT_NODES)),
      count=logic.DEFAULT_NODES, by="By data",
      gen=None, running=False, token=0,
      method="", ranges={}, marks={}, shape=None, boxes=[], scale=1.0,
      # Step back: the list as it was made (base), every operation since
      # then as [kind, args, steps shown], and the total steps shown.
      base=[], ops=[], taken=0, counts=logic.empty_counts(),
  )
  st["base"] = st["lst"].to_list()
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    text, st["ranges"] = logic.code_for(st["mode"], st["lang"])
    code.set_code(text, logic.COMMENT_MARK[st["lang"]])
    show_method(st["method"])

  def show_method(name):
    """Highlight a whole method, like the prototype does."""
    st["method"] = name
    lines = st["ranges"].get(name)
    if lines:
      code.highlight(*lines)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  def z(size):
    """A size scaled for the current list (see scale_for)."""
    return round(size * st["scale"], 1)

  def label(text, align, width):
    return ft.Container(
        width=width,
        height=z(LABEL_HEIGHT),
        alignment=align,
        content=ft.Text(text, size=z(11), weight=ft.FontWeight.BOLD,
                        color=neo_ui.PRESSED_TEXT) if text else None,
    )

  def pointer_cell():
    return ft.Container(
        width=z(POINTER_WIDTH),
        alignment=ft.Alignment(0, 0),
        content=ft.Container(width=z(7), height=z(7), border_radius=z(4),
                             bgcolor=NODE_TEXT),
    )

  def divider_line():
    return ft.Container(width=1.5, bgcolor=NODE_EDGE)

  def node_view(i, value, n):
    doubly = st["mode"] == "double"
    data_cell = ft.Container(
        content=ft.Text(logic.shorten(value), size=z(15),
                        weight=ft.FontWeight.BOLD, color=NODE_TEXT,
                        no_wrap=True),
        expand=True,
        alignment=ft.Alignment(0, 0),
    )
    # singly / circular: [ data | next ]     doubly: [ prev | data | next ]
    cells = [data_cell, divider_line(), pointer_cell()]
    if doubly:
      cells = [pointer_cell(), divider_line()] + cells
    box = ft.Container(
        content=ft.Row(cells, spacing=0,
                       vertical_alignment=ft.CrossAxisAlignment.STRETCH),
        width=z(NODE_WIDTH[st["mode"]]),
        height=z(NODE_HEIGHT),
        bgcolor=ROLE_COLORS[None],
        border_radius=z(8),
        border=ft.Border.all(2 if i == 0 else 1.5, NODE_EDGE),
    )
    is_tail = st["mode"] in ("double", "circular") and i == n - 1
    width = z(NODE_WIDTH[st["mode"]])
    column = ft.Column(
        [
            label("HEAD" if i == 0 else "", ft.Alignment(0, 1), width),
            ft.Container(
                width=width,
                height=z(INDEX_HEIGHT),
                alignment=ft.Alignment(0, 0),
                content=ft.Text(f"[{i}]", size=z(11), color=neo_ui.TEXT_MUTED),
            ),
            box,
            label("TAIL" if is_tail else "", ft.Alignment(0, -1), width),
        ],
        spacing=0,
        tight=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    column.width = width
    return column, box

  def link_view(kind):
    """The arrow between two nodes (or at the ends of the list)."""
    muted = neo_ui.TEXT_MUTED

    def arrow(name):
      return ft.Icon(_icon(name), size=z(22), color=muted)

    def none_text():
      return ft.Text("None", size=z(12), italic=True, color=muted)

    if kind == "next":
      middle = arrow("ARROW_FORWARD_ROUNDED")
    elif kind == "both":
      middle = arrow("SYNC_ALT_ROUNDED")
    elif kind == "end":
      middle = ft.Row([arrow("ARROW_FORWARD_ROUNDED"), none_text()],
                      spacing=2, tight=True)
    elif kind == "start":
      middle = ft.Row([none_text(), arrow("ARROW_BACK_ROUNDED")],
                      spacing=2, tight=True)
    else:  # "wrap": circular tail points back to the head
      middle = ft.Row(
          [arrow("ARROW_FORWARD_ROUNDED"),
           ft.Text("back to HEAD", size=z(11), italic=True,
                   weight=ft.FontWeight.BOLD, color=neo_ui.PRESSED_TEXT)],
          spacing=2, tight=True)
    width = z(LINK_WIDTH[kind])
    return ft.Column(
        [
            ft.Container(width=width, height=z(LABEL_HEIGHT) + z(INDEX_HEIGHT)),
            ft.Container(width=width, height=z(NODE_HEIGHT),
                         alignment=ft.Alignment(0, 0), content=middle),
            ft.Container(width=width, height=z(LABEL_HEIGHT)),
        ],
        spacing=0,
        tight=True,
        width=width,
    )

  # The drawing is centered in the stage. Flet ignores centering on a
  # column that scrolls, so the column only scrolls (and starts at the top)
  # when the list is too tall to fit; see fits_in_stage().
  nodes_holder = ft.Column([], expand=True,
                           alignment=ft.MainAxisAlignment.CENTER,
                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
  list_text = ft.Text("", size=12, color=neo_ui.TEXT_MUTED,
                      font_family=CODE_FONT)

  def fits_in_stage(item_widths):
    """Estimate whether the wrapped drawing fits the stage's height.
    The stage is the window minus the side padding and the code card (in
    width), and minus the top bar, title and dock (in height)."""
    win_w = getattr(page, "width", None) or getattr(page.window, "width", None) or 1150
    win_h = getattr(page, "height", None) or getattr(page.window, "height", None) or 750
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    room_w = max(200, win_w - 100 - code_w - 40)
    room_h = win_h - 360
    rows, used = 1, 0
    for w in item_widths:
      if used and used + z(4) + w > room_w:
        rows, used = rows + 1, w
      else:
        used += (z(4) if used else 0) + w
    row_h = z(LABEL_HEIGHT) * 2 + z(INDEX_HEIGHT) + z(NODE_HEIGHT)
    return rows * row_h + (rows - 1) * z(14) <= room_h * 0.9

  def rebuild_nodes(values):
    n = len(values)
    st["boxes"] = []
    if n == 0:
      nodes_holder.scroll = None
      nodes_holder.alignment = ft.MainAxisAlignment.CENTER
      nodes_holder.controls = [ft.Container(
          content=ft.Text("The list is empty (head = None)", size=15,
                          italic=True, color=neo_ui.TEXT_MUTED),
          alignment=ft.Alignment(0, 0),
          padding=40,
      )]
      return
    st["scale"] = scale_for(n)
    mode = st["mode"]
    items = []
    if mode == "double":
      items.append(link_view("start"))
    for i, value in enumerate(values):
      column, box = node_view(i, value, n)
      st["boxes"].append(box)
      items.append(column)
      if i < n - 1:
        items.append(link_view("both" if mode == "double" else "next"))
    items.append(link_view("wrap" if mode == "circular" else "end"))
    fits = fits_in_stage([c.width for c in items])
    nodes_holder.scroll = None if fits else ft.ScrollMode.AUTO
    nodes_holder.alignment = (ft.MainAxisAlignment.CENTER if fits
                              else ft.MainAxisAlignment.START)
    nodes_holder.controls = [ft.Row(
        items, wrap=True, spacing=z(4), run_spacing=z(14),
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )]

  def paint():
    """Redraw the nodes only when the list changed; otherwise just recolor."""
    values = st["lst"].to_list()
    shape = (st["mode"], tuple(values))
    if shape != st["shape"]:
      st["shape"] = shape
      rebuild_nodes(values)
    for i, box in enumerate(st["boxes"]):
      color = ROLE_COLORS.get(st["marks"].get(i), ROLE_COLORS[None])
      if box.bgcolor != color:
        box.bgcolor = color
    list_text.value = logic.describe(st["lst"], st["mode"])

  # -------------------------------------------------------------- operations
  def stop():
    st["running"] = False
    st["token"] += 1

  def cancel():
    """Stop and forget the current operation. The list only changes at the
    last step of an operation, so stopping early leaves it as it was."""
    stop()
    st["gen"] = None

  def delay_seconds():
    speed = handles["speed_slider"].value or 5
    return 1.6 / speed

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      handles["set_counts"](st["counts"])

  def show_complexity(method=None):
    if "set_complexity" in handles:
      handles["set_complexity"](logic.complexity_rows(),
                                note=logic.why(method, st["mode"]),
                                active=logic.OPERATION.get(method))

  STEPS = {
      "insert": logic.insert_steps,
      "delete_at": logic.delete_at_steps,
      "delete_value": logic.delete_value_steps,
      "search_value": logic.search_value_steps,
      "get_at": logic.get_at_steps,
  }

  def make_steps(kind, args, lst):
    """The step generator for one operation on `lst`."""
    return STEPS[kind](lst, st["mode"], *args)

  def reset_history():
    """Start a fresh history from the list as it is now (new list, new type)."""
    st.update(base=st["lst"].to_list(), ops=[], taken=0,
              counts=logic.empty_counts())
    show_counts()
    show_complexity()

  def show_state(state):
    st["marks"] = dict(state["marks"])
    show_method(state["method"])
    say(state["message"], neo_ui.message_kind(state["message"]))
    paint()
    show_counts()
    show_complexity(state["method"])

  def advance():
    """Show the next step of the current operation. False when it's done."""
    if st["gen"] is None:
      return False
    try:
      state = next(st["gen"])
    except StopIteration:
      st["gen"] = None
      st["running"] = False
      return False
    if st["ops"]:
      st["ops"][-1][2] += 1
    st["taken"] += 1
    logic.count_step(st["counts"], state)
    show_state(state)
    return True

  def step_back():
    """Go back one step, even into an earlier operation. Generators can't
    run backwards, so the list is rebuilt as it was made and every
    operation is replayed up to the step before; later operations are
    dropped (like undo)."""
    target = st["taken"] - 1
    if target < 0:
      say("Already at the start. Pick an operation: Insert, Delete or Search.")
      return
    lst = logic.build_list(st["mode"], st["base"])
    counts = logic.empty_counts()
    kept, gen, last, left = [], None, None, target
    for kind, args, shown in st["ops"]:
      if left == 0:
        break
      gen = make_steps(kind, args, lst)
      take = min(shown, left)
      for _ in range(take):
        last = next(gen)
        logic.count_step(counts, last)
      left -= take
      kept.append([kind, args, take])
    st.update(lst=lst, counts=counts, ops=kept, taken=target,
              gen=gen if kept else None)
    if last:
      show_state(last)
    else:
      st["marks"] = {}
      show_method("")
      say("Back to the start: the list is as it was before the first operation.")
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
      await asyncio.sleep(delay_seconds())
    page.update()

  async def start(kind, *args):
    cancel()
    st["marks"] = {}
    st["ops"].append([kind, args, 0])
    st["gen"] = make_steps(kind, args, st["lst"])
    await run()

  def busy():
    if st["running"]:
      say("An operation is running. Pause or Reset it first.", "error")
      page.update()
      return True
    return False

  def fail(message, field=None):
    """Show a problem; `field` is the text box to outline and focus."""
    say(message, "error")
    if field is not None:
      neo_ui.flag_field(field)
      neo_ui.focus_field(field)
    page.update()

  def read_position(low, high):
    """The number in the Position box, or None (after saying why)."""
    text = (position_field.value or "").strip()
    if not text:
      fail("Type a position in the Position box.", position_field)
      return None
    try:
      pos = int(text)
    except ValueError:
      fail("The position must be a whole number.", position_field)
      return None
    if not low <= pos <= high:
      fail(f"The position must be from {low} to {high}.", position_field)
      return None
    return pos

  def read_data(purpose):
    text = (handles["value_field"].value or "").strip()
    if not text:
      fail(f"Type the data to {purpose} in the Data box.",
           handles["value_field"])
      return None
    return logic.parse_value(text)

  async def on_insert(e):
    if busy():
      return
    lst, n = st["lst"], st["lst"].size
    if n >= MAX_INSERT:
      fail(f"The list is full ({MAX_INSERT} nodes). Delete some first.")
      return
    pos = read_position(0, n)
    if pos is None:
      return
    value = read_data("insert")
    if value is None:
      return
    await start("insert", pos, value)

  async def on_delete(e):
    if busy():
      return
    lst = st["lst"]
    if lst.size == 0:
      fail("The list is empty, so there is nothing to delete.")
      return
    if st["by"] == "By position":
      pos = read_position(0, lst.size - 1)
      if pos is not None:
        await start("delete_at", pos)
    else:
      value = read_data("delete")
      if value is not None:
        await start("delete_value", value)

  async def on_search(e):
    if busy():
      return
    lst = st["lst"]
    if lst.size == 0:
      fail("The list is empty, so there is nothing to search.")
      return
    if st["by"] == "By position":
      pos = read_position(0, lst.size - 1)
      if pos is not None:
        await start("get_at", pos)
    else:
      value = read_data("search for")
      if value is not None:
        await start("search_value", value)

  def new_random_list():
    cancel()
    st["lst"] = logic.build_list(st["mode"], logic.random_values(st["count"]))
    st["marks"] = {}
    reset_history()
    show_method("")
    say(f"Made a {st['type'].lower()} linked list with {st['lst'].size} "
        f"node(s).")
    paint()

  def on_random(e):
    new_random_list()
    page.update()

  def on_nodes(e):
    st["count"] = int(e.control.value)
    if st["running"]:
      return  # make the new list once the operation has stopped
    new_random_list()
    page.update()

  # ---------------------------------------------------------------- playback
  async def on_play(e):
    if st["running"]:
      return
    if st["gen"] is None:
      fail("Pick an operation first: Insert, Delete or Search.")
      return
    await run()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused. Press Play to continue or Step to go one step.")
      page.update()

  def on_step(e):
    if st["gen"] is None:
      fail("Pick an operation first: Insert, Delete or Search.")
      return
    stop()
    advance()
    page.update()

  def on_reset(e):
    cancel()
    st["marks"] = {}
    show_method("")
    say("Ready. Pick an operation: Insert, Delete or Search.")
    paint()
    page.update()

  # ------------------------------------------------------- type / language
  def on_type(name):
    cancel()
    values = st["lst"].to_list()
    st["type"] = name
    handles["set_title"](f"{name} Linked List")
    st["mode"] = logic.TYPES[name][0]
    st["lst"] = logic.build_list(st["mode"], values)
    st["marks"] = {}
    st["method"] = ""
    reset_history()   # a new list type starts a new history
    render_code()
    say(f"Switched to a {name.lower()} linked list (same {len(values)} "
        f"value(s), now linked as {name.lower()}).")
    paint()
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  def on_by(name):
    st["by"] = name

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_type)
  handles.update(built)
  viz = handles["viz_area"]
  title_block, divider, type_row, actions_row = view.controls[:4]

  # Legend at the right end of the title row.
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
  # Inputs: Data (from build_view) + Position, and the "by" switch.
  handles["value_field"].width = 96
  position_box, position_field = neo_text_field("Position", width=84,
                                                on_submit=on_insert)
  handles["position_field"] = position_field
  buttons = handles["buttons"]
  by_row, _get_by = neo_chip_group(["By data", "By position"],
                                   selected=st["by"], on_change=on_by)
  by_switch = ft.Row(
      [ft.Text("Delete / Search", size=12, color=neo_ui.TEXT_MUTED),
       neo_ui.segmented(by_row, small=True)],
      spacing=8, tight=True,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )
  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  viz.alignment = None
  viz.content = ft.Column(
      [ft.Container(content=nodes_holder, expand=True,
                    alignment=ft.Alignment(0, 0)),   # centered in the stage
       list_text],
      spacing=10,
      expand=True,
  )
  nodes_box, nodes_slider = neo_slider(0, logic.MAX_NODES,
                                       logic.DEFAULT_NODES, width=neo_ui.DOCK_SLIDER_WIDTH,
                                       on_change=on_nodes)
  nodes_slider.divisions = logic.MAX_NODES
  handles["nodes_slider"] = nodes_slider
  # Floating Dock layout (see neo_ui.dock_page).
  view = neo_ui.dock_page(
      handles, title=f"{st['type']} Linked List", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], position_box, buttons["Insert"],
               buttons["Delete"], buttons["Search"], buttons["Random"]],
      header_extras=[by_switch],
      sliders=[("Nodes", nodes_box)],
      # Insert / Delete / Search keep their labels (like Stacks);
      # Random is icon-only.
      compact=[buttons["Random"]],
  )

  # Wire everything up.
  buttons["Insert"].on_click = on_insert
  handles["value_field"].on_submit = on_insert  # Enter = Insert
  handles["is_running"] = lambda: st["running"]
  buttons["Delete"].on_click = on_delete
  buttons["Search"].on_click = on_search
  buttons["Random"].on_click = on_random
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
  say("Pick an operation: Insert, Delete or Search.")
  return view, handles