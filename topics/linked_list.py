"""Linked List page: the node drawing, the live code panel and the controls.

All the list logic lives in linked_list_logic.py. This file only draws things
and connects the buttons to that logic.

Layout:
    title ............................................... legend
    Singly Doubly Circular   Random                | language chips
    Data  Position  Insert Delete Search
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

from . import linked_list_draw as draw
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
        ("Delete", ft.Icons.REMOVE_ROUNDED,
         "Delete the data you typed (or, with only a position, the node "
         "at that position)"),
        ("Search", ft.Icons.SEARCH_ROUNDED,
         "Find the data you typed (or, with only a position, read the "
         "value at that position)"),
        ("Random", ft.Icons.SHUFFLE_ROUNDED, "Make a random list"),
    ],
    input_hint="Data",
)

CODE_PANEL_WIDTH = 470
WINDOW_MIN = (1150, 680)   # main.MIN_SIZE: the smallest the window gets
STEP_SECONDS = 0.6    # one step (one statement) at 1x speed
# What the status line says when nothing is running.
READY = ("Press Play to traverse the list, or pick an operation: Insert, "
         "Delete or Search.")
MAX_INSERT = 30  # the drawing gets crowded beyond this many nodes

LEGEND = [
    (STATE_COLORS["default"], "Node"),
    (draw.VISITED, "Visited"),
    (STATE_COLORS["comparing"], "Visiting"),
    (STATE_COLORS["sorted"], "Found / inserted"),
    (STATE_COLORS["swapping"], "Deleting"),
    (draw.BADGE, "Pointer (prev, current...)"),
]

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


def build(page):
  st = dict(
      type="Singly", mode="single", lang="Python",
      lst=logic.build_list("single", logic.random_values(logic.DEFAULT_NODES)),
      count=logic.DEFAULT_NODES,
      gen=None, running=False, token=0,
      method="", line=None, ranges={}, marks={}, scene=None, scale=1.0,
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
    show_line(st["method"], st["line"])
    paint()   # the pointer names follow the language (new_node / newNode)

  def show_line(method, key):
    """Highlight the statement this step runs, in the selected language
    (see logic.code_line). None: no line."""
    st["method"], st["line"] = method, key
    number = (logic.code_line(st["mode"], st["lang"], method, key)
              if method and key else None)
    if number:
      code.highlight(number)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  # linked_list_draw.py draws the list from the current step's pointers
  # (or the list at rest). The drawing is centered in the stage. Flet
  # ignores centering on a column that scrolls, so the column only scrolls
  # (and starts at the top) when the drawing is too tall to fit.
  nodes_holder = ft.Column([], expand=True,
                           alignment=ft.MainAxisAlignment.CENTER,
                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
  # The loop counter while a loop runs ("i = 1 of 2"), in sync with the
  # code's for loop.
  loop_text = ft.Text("", size=12.5, weight=ft.FontWeight.BOLD,
                      color=neo_ui.TEXT_PRIMARY, font_family=CODE_FONT)
  loop_chip = ft.Container(
      content=ft.Row([ft.Text("Loop", size=12, color=neo_ui.TEXT_MUTED),
                      loop_text], spacing=8, tight=True),
      padding=ft.Padding.symmetric(horizontal=12, vertical=5),
      border_radius=12, visible=False)
  neo_ui.make_inset(loop_chip)

  def room():
    """(width, height) the stage has for the drawing, estimated from the
    window: minus the side padding and the code card (width), and the top
    bar, title, counters and dock (height). The page is built behind the
    splash screen, while the window is still splash-sized, so the window is
    taken to be at least its smallest size; on_resize checks again once the
    real window is up."""
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, WINDOW_MIN[0])
    win_h = max(getattr(page, "height", None)
                or getattr(page.window, "height", None) or 0, WINDOW_MIN[1])
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    return max(260, win_w - 100 - code_w - 40), win_h - 380

  def place(fits):
    """Centered in the stage if the drawing fits, else scrolling from the
    top (Flet can't center a column that scrolls)."""
    st["fits"] = fits
    nodes_holder.scroll = None if fits else ft.ScrollMode.AUTO
    nodes_holder.alignment = (ft.MainAxisAlignment.CENTER if fits
                              else ft.MainAxisAlignment.START)

  # Redraw when the window size changes (the splash growing into the app
  # window, maximizing, dragging an edge): the nodes may fit more per row.
  # Any resize handler that was already there keeps working.
  earlier_resize = getattr(page, "on_resize", None)

  def on_resize(e):
    if earlier_resize:
      earlier_resize(e)
    if room() != st.get("room"):
      paint()
      neo_ui._safe_update(nodes_holder)

  try:
    page.on_resize = on_resize
  except Exception:
    pass   # no resize events: the drawing updates on the next change

  def paint():
    """Draw the list: the current step's pointers, or the list at rest."""
    values = st["lst"].to_list()
    scene = st.get("scene") or draw.plain_scene(values, st["mode"])
    st["room"] = room()
    room_w, room_h = st["room"]
    if not scene["values"] and not scene.get("new"):
      place(True)
      nodes_holder.controls = [ft.Container(
          content=ft.Text("The list is empty (head = None)", size=15,
                          italic=True, color=neo_ui.TEXT_MUTED),
          alignment=ft.Alignment(0, 0), padding=40)]
    else:
      st["scale"] = scale_for(len(scene["values"]) + bool(scene.get("new")))
      drawing, _width, height = draw.draw(
          scene, st["mode"], st["marks"], st["scale"], room_w, st["lang"],
          busy=st.get("scene") is not None)
      place(height <= room_h)
      nodes_holder.controls = [ft.Row([drawing],
                                      alignment=ft.MainAxisAlignment.CENTER)]
    loop = scene.get("loop")
    loop_chip.visible = bool(loop)
    if loop:
      name, value, total = loop
      loop_text.value = (f"{name} = {value} of {total}" if total is not None
                         else f"{name} = {value}")

  # -------------------------------------------------------------- operations
  def stop():
    st["running"] = False
    st["token"] += 1

  def cancel():
    """Stop and forget the current operation. The list only changes at the
    last step of an operation, so stopping early leaves it as it was."""
    stop()
    st["gen"] = None
    st["scene"] = None   # back to the list at rest

  def delay_seconds():
    return neo_ui.step_delay(handles, STEP_SECONDS)

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      handles["set_counts"](st["counts"])

  def show_complexity(method=None):
    if "set_complexity" in handles:
      handles["set_complexity"](logic.complexity_rows(),
                                note=logic.why(method, st["mode"]),
                                active=logic.OPERATION.get(method),
                                about=logic.ABOUT[st["mode"]])

  STEPS = {
      "insert": logic.insert_steps,
      "delete_at": logic.delete_at_steps,
      "delete_value": logic.delete_value_steps,
      "search_value": logic.search_value_steps,
      "get_at": logic.get_at_steps,
      "to_list": logic.traverse_steps,   # Play / Step with nothing picked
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
    st["scene"] = state.get("scene")   # None: the list at rest
    show_line(state["method"], state.get("line"))
    say(state["message"], state.get("kind", "info"))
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
      say("Already at the start. " + READY)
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
      st["scene"] = None
      show_line(None, None)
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

  def begin(kind, *args):
    """Get an operation ready (its steps run with Play or Step)."""
    cancel()
    st["marks"] = {}
    st["ops"].append([kind, args, 0])
    st["gen"] = make_steps(kind, args, st["lst"])

  async def start(kind, *args):
    begin(kind, *args)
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
      hint = ("" if purpose == "insert" else
              " (or only a position, to " + purpose.split()[0] + " by position)")
      fail(f"Type the data to {purpose} in the Data box{hint}.",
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

  def by_position(purpose):
    """Delete and Search work by data (the usual way). Only when the Data
    box is empty and a Position is typed do they work by position
    (delete_at / get_at). Both empty: read_data() asks for data."""
    has_data = bool((handles["value_field"].value or "").strip())
    has_position = bool((position_field.value or "").strip())
    return not has_data and has_position

  async def on_delete(e):
    if busy():
      return
    lst = st["lst"]
    if lst.size == 0:
      fail("The list is empty, so there is nothing to delete.")
      return
    if by_position("delete"):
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
    if by_position("search for"):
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
    show_line(None, None)
    say(f"Made a {st['type'].lower()} linked list with {st['lst'].size} "
        f"node(s).")
    paint()

  def on_random(e):
    new_random_list()
    page.update()

  def on_nodes(e):
    # Applies at once, even mid-operation (new_random_list stops it), so
    # the list always matches the slider.
    st["count"] = int(e.control.value)
    new_random_list()
    page.update()

  # ---------------------------------------------------------------- playback
  # With no operation picked (or the last one finished), Play and Step
  # traverse the list: every node from the head, one step each.
  async def on_play(e):
    if st["running"]:
      return
    if st["gen"] is None:
      begin("to_list")
    await run()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused. Press Play to continue or Step to go one step.")
      page.update()

  def on_step(e):
    stop()
    if st["gen"] is None:
      begin("to_list")
    advance()
    page.update()

  def on_reset(e):
    cancel()
    st["marks"] = {}
    show_line(None, None)
    say(READY)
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
    st["method"], st["line"] = "", None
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
  # Inputs: Data (from build_view) + Position. Delete and Search use the
  # data, or the position when only a position is typed (by_position).
  handles["value_field"].width = 96
  position_box, position_field = neo_text_field("Position", width=84,
                                                on_submit=on_insert)
  handles["position_field"] = position_field
  buttons = handles["buttons"]
  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  viz.alignment = None
  viz.content = ft.Column(
      [ft.Row([loop_chip]),
       ft.Container(content=nodes_holder, expand=True,
                    alignment=ft.Alignment(0, 0))],   # centered in the stage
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
  say(READY)
  return view, handles