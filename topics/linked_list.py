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


def _icon(name, fallback="ARROW_FORWARD_ROUNDED"):
  """An icon by name, falling back if this Flet version doesn't have it."""
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


def build(page):
  st = dict(
      type="Singly", mode="single", lang="Python",
      lst=logic.build_list("single", logic.random_values(logic.DEFAULT_NODES)),
      count=logic.DEFAULT_NODES, by="By data",
      gen=None, running=False, token=0,
      method="", ranges={}, marks={}, shape=None, boxes=[],
  )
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
  def label(text, align, width):
    return ft.Container(
        width=width,
        height=LABEL_HEIGHT,
        alignment=align,
        content=ft.Text(text, size=11, weight=ft.FontWeight.BOLD,
                        color=neo_ui.PRESSED_TEXT) if text else None,
    )

  def pointer_cell():
    return ft.Container(
        width=POINTER_WIDTH,
        alignment=ft.Alignment(0, 0),
        content=ft.Container(width=7, height=7, border_radius=4,
                             bgcolor=NODE_TEXT),
    )

  def divider_line():
    return ft.Container(width=1.5, bgcolor=NODE_EDGE)

  def node_view(i, value, n):
    doubly = st["mode"] == "double"
    data_cell = ft.Container(
        content=ft.Text(logic.shorten(value), size=15,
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
        width=NODE_WIDTH[st["mode"]],
        height=NODE_HEIGHT,
        bgcolor=ROLE_COLORS[None],
        border_radius=8,
        border=ft.Border.all(2 if i == 0 else 1.5, NODE_EDGE),
    )
    is_tail = st["mode"] in ("double", "circular") and i == n - 1
    width = NODE_WIDTH[st["mode"]]
    column = ft.Column(
        [
            label("HEAD" if i == 0 else "", ft.Alignment(0, 1), width),
            ft.Container(
                width=width,
                height=INDEX_HEIGHT,
                alignment=ft.Alignment(0, 0),
                content=ft.Text(f"[{i}]", size=11, color=neo_ui.TEXT_MUTED),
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
      return ft.Icon(_icon(name), size=22, color=muted)

    def none_text():
      return ft.Text("None", size=12, italic=True, color=muted)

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
           ft.Text("back to HEAD", size=11, italic=True,
                   weight=ft.FontWeight.BOLD, color=neo_ui.PRESSED_TEXT)],
          spacing=2, tight=True)
    width = LINK_WIDTH[kind]
    return ft.Column(
        [
            ft.Container(width=width, height=LABEL_HEIGHT + INDEX_HEIGHT),
            ft.Container(width=width, height=NODE_HEIGHT,
                         alignment=ft.Alignment(0, 0), content=middle),
            ft.Container(width=width, height=LABEL_HEIGHT),
        ],
        spacing=0,
        tight=True,
        width=width,
    )

  nodes_holder = ft.Column([], scroll=ft.ScrollMode.AUTO, expand=True,
                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
  list_text = ft.Text("", size=12, color=neo_ui.TEXT_MUTED,
                      font_family=CODE_FONT)

  def rebuild_nodes(values):
    n = len(values)
    st["boxes"] = []
    if n == 0:
      nodes_holder.controls = [ft.Container(
          content=ft.Text("The list is empty (head = None)", size=15,
                          italic=True, color=neo_ui.TEXT_MUTED),
          alignment=ft.Alignment(0, 0),
          padding=40,
      )]
      return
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
    nodes_holder.controls = [ft.Row(
        items, wrap=True, spacing=4, run_spacing=14,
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
    st["marks"] = dict(state["marks"])
    show_method(state["method"])
    say(state["message"], neo_ui.message_kind(state["message"]))
    paint()
    return True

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

  async def start(steps):
    cancel()
    st["marks"] = {}
    st["gen"] = steps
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
    await start(logic.insert_steps(lst, st["mode"], pos, value))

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
        await start(logic.delete_at_steps(lst, st["mode"], pos))
    else:
      value = read_data("delete")
      if value is not None:
        await start(logic.delete_value_steps(lst, st["mode"], value))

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
        await start(logic.get_at_steps(lst, st["mode"], pos))
    else:
      value = read_data("search for")
      if value is not None:
        await start(logic.search_value_steps(lst, st["mode"], value))

  def new_random_list():
    cancel()
    st["lst"] = logic.build_list(st["mode"], logic.random_values(st["count"]))
    st["marks"] = {}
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
    st["mode"] = logic.TYPES[name][0]
    st["lst"] = logic.build_list(st["mode"], values)
    st["marks"] = {}
    st["method"] = ""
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
  title_row = ft.Row(
      [title_block, legend_row],
      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )

  # Inputs: Data (from build_view) + Position, and the "by" switch.
  value_box = actions_row.controls[0]
  handles["value_field"].width = 120
  position_box, position_field = neo_text_field("Position", width=110,
                                                on_submit=on_insert)
  handles["position_field"] = position_field
  buttons = handles["buttons"]
  by_row, _get_by = neo_chip_group(["By data", "By position"],
                                   selected=st["by"], on_change=on_by)

  first_row = ft.Row(
      type_row.controls + [ft.Container(width=8), buttons["Random"]],
      wrap=True, spacing=12, run_spacing=12,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )
  second_row = ft.Row(
      [
          value_box, position_box,
          buttons["Insert"], buttons["Delete"], buttons["Search"],
          ft.Container(width=4),
          ft.Text("Delete / Search", size=12, color=neo_ui.TEXT_MUTED),
      ] + by_row.controls,
      wrap=True, spacing=12, run_spacing=12,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )

  # Language chips sit above the code box and keep its width.
  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  lang_cell = ft.Container(content=lang_row)
  code.follow(lang_cell)

  top_row = ft.Row(
      [
          ft.Column([first_row, second_row], spacing=12, expand=True),
          lang_cell,
      ],
      spacing=16,
      vertical_alignment=ft.CrossAxisAlignment.START,
  )

  # Drawing | divider | code box, stretched to the same height.
  viz.alignment = None
  viz.content = ft.Column(
      [ft.Container(content=nodes_holder, expand=True), list_text],
      spacing=10,
      expand=True,
  )
  middle_row = ft.Row(
      [viz, code.splitter, code.box],
      expand=True,
      spacing=0,
      vertical_alignment=ft.CrossAxisAlignment.STRETCH,
  )
  view.controls[:5] = [title_row, divider, top_row, middle_row]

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
  nodes_box, nodes_slider = neo_slider(0, logic.MAX_NODES,
                                       logic.DEFAULT_NODES, width=120,
                                       on_change=on_nodes)
  nodes_slider.divisions = logic.MAX_NODES
  handles["nodes_slider"] = nodes_slider
  playback_row.controls.extend(
      [ft.Text("Nodes", size=13, color=neo_ui.TEXT_MUTED), nodes_box]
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

  render_code()
  paint()
  say("Pick an operation: Insert, Delete or Search.")
  return view, handles