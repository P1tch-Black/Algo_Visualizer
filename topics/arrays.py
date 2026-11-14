"""Arrays page: the array drawing, the live code panel and the controls.

All the array logic lives in arrays_logic.py. This file draws the array and
connects the buttons to that logic.

Layout:
    title ............................................... legend
    [   size = 6   capacity = 12   i = 3   value = 42    | live code box ]
    [   [ 4 ][ 7 ][ 2 ][   ][   ] ...                     |               ]
    [    0    1    2    3    4      (index)               |               ]
    [         ^ i                   (pointers)            |               ]
    dock: Value Index Access Update Insert Delete Search | reset (PLAY) step
          | speed size

Play with no operation picked traverses the array.
"""

import asyncio

import flet as ft

import neo_ui
import palette
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_slider

from . import arrays_logic as logic
from . import motion
from .code_panel import CODE_FONT, CodePanel

NAME = "Arrays"
ICON = getattr(ft.Icons, "DATA_ARRAY_ROUNDED", ft.Icons.VIEW_WEEK_ROUNDED)

CONFIG = dict(
    title="Arrays",
    subtitle="Access, Update, Insert, Delete, Search",
    placeholder="The array's slots will be drawn here.",
    actions=[
        ("Access", ft.Icons.VISIBILITY_ROUNDED, "Read data[index]"),
        ("Update", ft.Icons.EDIT_ROUNDED, "Write the value into data[index]"),
        ("Insert", ft.Icons.ADD_ROUNDED,
         "Insert the value at the index (no index = at the end)  (Enter)"),
        ("Delete", ft.Icons.REMOVE_ROUNDED, "Delete the value at the index"),
        ("Search", ft.Icons.SEARCH_ROUNDED, "Find the value (linear search)"),
        ("Random", ft.Icons.SHUFFLE_ROUNDED, "Make a random array"),
    ],
    input_hint="Value",
)

CODE_PANEL_WIDTH = 470
STEP_SECONDS = 0.6   # one step at 1x speed (see neo_ui.SPEEDS)
WINDOW_MIN = (1150, 680)   # main.MIN_SIZE: the smallest the window gets
READY = ("Press Play to traverse the array, or type a value and/or an index "
         "and pick an operation.")

# Values are on pastel boxes in both themes, so their text stays dark.
ITEM_TEXT = neo_ui.INK_ON_PASTEL
ITEM_EDGE = neo_ui.PASTEL_EDGE
EMPTY_SLOT = "#1A808080"   # 10% grey: visible on light and dark backgrounds
ROLE_COLORS = {
    None: STATE_COLORS["default"],
    "compare": STATE_COLORS["comparing"],
    "found": STATE_COLORS["sorted"],
    "new": STATE_COLORS["sorted"],
    "visit": STATE_COLORS["sorted"],
    "write": STATE_COLORS["active"],
    "remove": STATE_COLORS["swapping"],
}
LEGEND = [
    (STATE_COLORS["default"], "Value"),
    (STATE_COLORS["comparing"], "Checking"),
    (STATE_COLORS["active"], "Written"),
    (STATE_COLORS["sorted"], "Found / new"),
    (STATE_COLORS["swapping"], "Removed / error"),
]
POINTER_COLOR = palette.POINTER["light"]   # theme.py swaps it for dark

# The drawing's base sizes; it grows (or shrinks) to fill the stage.
SLOT, GAP = 64, 8
MIN_SCALE, MAX_SCALE = 0.6, 1.7
MOVE_MS = 380   # a shifted value slides at most this long


def build(page):
  st = dict(
      model=logic.ArrayModel(logic.random_values(logic.DEFAULT_SIZE)),
      lang="Python", lines={}, gen=None, running=False, token=0,
      state={}, code_at=None, kind=None,
      # Step back: the array as the history started, every operation since
      # as [kind, args, steps shown], and the total steps shown.
      base=[], ops=[], taken=0, counts=logic.empty_counts(), moving=False,
  )
  st["base"] = st["model"].values()
  handles = {}

  # ------------------------------------------------------------ status text
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    text, st["lines"] = logic.code_for(st["lang"])
    code.set_code(text, logic.COMMENT_MARK[st["lang"]])
    show_code(st["code_at"])

  def show_code(step):
    st["code_at"] = step
    line = st["lines"].get(step) if step else None
    if line:
      code.highlight(line)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  drawing = ft.Column([], spacing=0, expand=True,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                      alignment=ft.MainAxisAlignment.CENTER,
                      scroll=ft.ScrollMode.AUTO)

  def scale():
    """How big to draw: the 12 slots fill the stage's width."""
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, WINDOW_MIN[0])
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    room = max(300, win_w - 100 - code_w - 60)
    natural = logic.CAPACITY * (SLOT + GAP)
    return max(MIN_SCALE, min(MAX_SCALE, room / natural))

  def chip(name, value, strong=False):
    """One variable, like "i = 3", above the array."""
    return ft.Container(
        content=ft.Text(f"{name} = {value}", size=14, font_family=CODE_FONT,
                        weight=ft.FontWeight.BOLD if strong else None,
                        color=POINTER_COLOR if strong
                        else neo_ui.TEXT_PRIMARY),
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border_radius=10, bgcolor=EMPTY_SLOT)

  def paint():
    model, state = st["model"], st["state"]
    s = scale()
    z = lambda size: round(size * s, 1)
    marks = state.get("marks") or {}
    at = {}
    for name, index in (state.get("pointers") or {}).items():
      at.setdefault(index, []).append(name)
    boxes = {}
    columns = []
    font = z(18)
    for i in range(logic.CAPACITY):
      value = model.data[i]
      used = i < model.size or value is not None
      if used:
        text, cut = neo_ui.shorten(value, 5)
        box = ft.Container(
            content=ft.Text(text, size=font, weight=ft.FontWeight.BOLD,
                            color=ITEM_TEXT, no_wrap=True),
            bgcolor=ROLE_COLORS[marks.get(i)],
            border=ft.Border.all(2.4 if marks.get(i) else 1.5, ITEM_EDGE),
            tooltip=str(value) if cut else None)
        boxes[i] = box
      else:
        box = ft.Container(bgcolor=EMPTY_SLOT)
      box.width, box.height = z(SLOT), z(SLOT)
      box.border_radius = z(8)
      box.alignment = ft.Alignment(0, 0)
      names = ", ".join(at.get(i, []))
      columns.append(ft.Column(
          [
              # the empty slot stays behind a value while it slides
              ft.Stack([ft.Container(width=z(SLOT), height=z(SLOT),
                                     border_radius=z(8), bgcolor=EMPTY_SLOT),
                        box], width=z(SLOT), height=z(SLOT))
              if used else box,
              ft.Container(height=z(6)),
              ft.Text(str(i), size=z(12), color=neo_ui.TEXT_MUTED),
              ft.Text("▲", size=z(12), color=POINTER_COLOR,
                      visible=bool(names)),
              ft.Text(names, size=z(14), weight=ft.FontWeight.BOLD,
                      color=POINTER_COLOR, font_family=CODE_FONT,
                      no_wrap=True, overflow=ft.TextOverflow.VISIBLE),
          ],
          spacing=0, tight=True, width=z(SLOT),
          horizontal_alignment=ft.CrossAxisAlignment.CENTER))
    variables = dict(state.get("vars") or {})
    chips = [chip("size", variables.pop("size", model.size)),
             chip("capacity", variables.pop("capacity", logic.CAPACITY))]
    chips += [chip(name, value, strong=True)
              for name, value in variables.items()]
    drawing.controls = [
        ft.Row(chips, spacing=10, wrap=True,
               alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=z(26)),
        ft.Row([ft.Row(columns, spacing=z(GAP), tight=True,
                       vertical_alignment=ft.CrossAxisAlignment.START)],
               scroll=ft.ScrollMode.AUTO,
               alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=z(18)),
        ft.Text(f"data = {model.values()}", size=13, font_family=CODE_FONT,
                color=neo_ui.TEXT_MUTED),
    ]
    if st["moving"]:
      animate(state, boxes)

  def animate(state, boxes):
    """A shifted value slides over from its old slot; an inserted value
    drops in; a found or rewritten value pulses."""
    ms = int(min(MOVE_MS, neo_ui.step_delay(handles, STEP_SECONDS) * 900))
    if ms < 60:
      return
    moved = state.get("moved")
    if moved and moved[1] in boxes:
      src, dst = moved
      motion.slide(page, boxes[dst], (src - dst) * (SLOT + GAP) / SLOT, 0,
                   ms=ms)
    elif state.get("step") == "ins_write" and state.get("wrote") in boxes:
      motion.enter(page, boxes[state["wrote"]], 0, -0.9, ms=ms)
    elif state.get("step") in ("set_write", "get_ret", "srch_found"):
      target = state.get("wrote")
      if target is None:
        target = next((i for i, role in state["marks"].items()
                       if role == "found"), None)
      if target in boxes:
        motion.pulse(page, boxes[target])

  # Redraw at the right size when the window size changes.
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

  def show_complexity(kind=None):
    if "set_complexity" in handles:
      entry = logic.COMPLEXITY.get(kind)
      handles["set_complexity"](
          logic.complexity_rows(), note=entry[2] if entry else logic.OVERVIEW,
          active=entry[0] if entry else None, about=logic.ABOUT)

  def make_steps(kind, args, model):
    """One operation's steps, then its final message, as ("step", state)
    ... ("end", message, kind). The final message counts as a step too."""
    raw = logic.OPERATIONS[kind](model, *args)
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
      st.update(gen=None, running=False, state={})
      show_code(None)
      say(message, "error" if kind == "error" else "info")
      paint()
    else:
      state = item[1]
      st["state"] = state
      show_code(state["step"])
      say(state["message"], state.get("kind", "info"))
      st["moving"] = animate_it
      try:
        paint()
      finally:
        st["moving"] = False
    show_counts()
    show_complexity(st["kind"])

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
    """Go back one step: rebuild the array as the history started and
    replay every operation up to the step before (later ones are dropped,
    like undo)."""
    target = st["taken"] - 1
    if target < 0:
      say("Already at the start.")
      return
    model = logic.ArrayModel(st["base"])
    counts = logic.empty_counts()
    kept, gen, last, left = [], None, None, target
    for kind, args, shown in st["ops"]:
      if left == 0:
        break
      gen = make_steps(kind, args, model)
      take = min(shown, left)
      for _ in range(take):
        last = next(gen)
        if last[0] == "step":
          logic.count_step(counts, last[1])
      left -= take
      kept.append([kind, args, take])
    st.update(model=model, counts=counts, ops=kept, taken=target,
              gen=gen if kept else None, running=False,
              kind=kept[-1][0] if kept else None)
    if last:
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

  def begin(kind, *args):
    stop()
    st["kind"] = kind
    st["ops"].append([kind, args, 0])
    st["gen"] = make_steps(kind, args, st["model"])
    st["state"] = {}

  async def start(kind, *args):
    begin(kind, *args)
    await run()

  def busy():
    if st["running"]:
      say("An operation is running. Pause or Reset it first.", "error")
      page.update()
      return True
    return False

  # ------------------------------------------------------------- the inputs
  def fail(message, field=None):
    say(message, "error")
    if field is not None:
      neo_ui.flag_field(field)
      neo_ui.focus_field(field)
    page.update()

  def read_number(field, name, required=True):
    """The whole number typed in `field`; None (after saying why) when it
    is missing or not a number. Returns "" for a blank optional field."""
    text = (field.value or "").strip()
    if not text:
      if required:
        fail(f"Type {name} in the {name.split()[-1].capitalize()} box.",
             field)
        return None
      return ""
    number = logic.parse_int(text)
    if number is None:
      fail(f"{name.capitalize()} must be a whole number.", field)
      return None
    low, high = logic.VALUE_RANGE
    if name.endswith("value") and not low <= number <= high:
      fail(f"Use a value from {low} to {high}.", field)
      return None
    return number

  def clear_inputs():
    handles["value_field"].value = ""
    index_field.value = ""

  async def on_access(e):
    if busy():
      return
    index = read_number(index_field, "an index")
    if index is not None:
      clear_inputs()
      await start("get", index)

  async def on_update(e):
    if busy():
      return
    index = read_number(index_field, "an index")
    if index is None:
      return
    value = read_number(handles["value_field"], "a value")
    if value is not None:
      clear_inputs()
      await start("set", index, value)

  async def on_insert(e):
    if busy():
      return
    value = read_number(handles["value_field"], "a value", required=False)
    if value is None:
      return
    index = read_number(index_field, "an index", required=False)
    if index is None:
      return
    if value == "":
      value = logic.random_values(1)[0]
    if index == "":
      index = st["model"].size   # no index: at the end
    clear_inputs()
    await start("insert", index, value)

  async def on_delete(e):
    if busy():
      return
    index = read_number(index_field, "an index")
    if index is not None:
      clear_inputs()
      await start("delete", index)

  async def on_search(e):
    if busy():
      return
    value = read_number(handles["value_field"], "a value")
    if value is not None:
      clear_inputs()
      await start("search", value)

  def new_array(values, message):
    stop()
    st["model"] = logic.ArrayModel(values)
    st.update(gen=None, state={}, base=list(values), kind=None, ops=[],
              taken=0, counts=logic.empty_counts())
    show_code(None)
    show_counts()
    show_complexity()
    say(message)
    paint()

  def on_random(e):
    if busy():
      return
    count = int(size_slider.value or 0)
    new_array(logic.random_values(count),
              f"New random array with {count} values. {READY}")
    page.update()

  def on_size(e):
    # Applies at once, even mid-operation (new_array stops it).
    count = int(e.control.value)
    new_array(logic.random_values(count),
              f"New random array with {count} values. {READY}")
    page.update()

  # ---------------------------------------------------------------- playback
  async def on_play(e):
    if st["running"]:
      return
    if st["gen"] is None:
      begin("traverse")      # no operation picked: traverse the array
    await run()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused. Press Play to continue or Step to go one step.")
      page.update()

  def on_step(e):
    stop()
    if st["gen"] is None:
      begin("traverse")
    advance()
    page.update()

  def on_reset(e):
    stop()
    st.update(gen=None, state={})
    show_code(None)
    say(READY)
    paint()
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG)
  handles.update(built)
  viz = handles["viz_area"]

  legend_row = ft.Row(
      [ft.Row([ft.Container(width=12, height=12, border_radius=6,
                            bgcolor=color),
               ft.Text(text, size=12, color=neo_ui.TEXT_MUTED)],
              spacing=6, tight=True)
       for color, text in LEGEND],
      spacing=18, wrap=True)
  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language)
  handles["lang_row"] = lang_row   # main.py remembers the language
  viz.alignment = None
  viz.content = drawing
  handles["value_field"].width = 80
  index_box, index_field = neo_ui.neo_text_field("Index", width=72,
                                                 on_submit=on_insert)
  handles["position_field"] = index_field   # (the tests fill it in)
  size_box, size_slider = neo_slider(0, logic.CAPACITY, logic.DEFAULT_SIZE,
                                     width=neo_ui.DOCK_SLIDER_WIDTH,
                                     on_change=on_size)
  size_slider.divisions = logic.CAPACITY
  handles["size_slider"] = size_slider
  buttons = handles["buttons"]
  view = neo_ui.dock_page(
      handles, title="Array", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], index_box, buttons["Access"],
               buttons["Update"], buttons["Insert"], buttons["Delete"],
               buttons["Search"], buttons["Random"]],
      sliders=[("Size", size_box)],
      # Access, Update and Search are icon-only (eye, pencil, magnifier;
      # their tooltips say what they do), so the dock fits the smallest
      # window on one row.
      compact=[buttons["Access"], buttons["Update"], buttons["Search"],
               buttons["Random"]],
  )

  buttons["Access"].on_click = on_access
  buttons["Update"].on_click = on_update
  buttons["Insert"].on_click = on_insert
  buttons["Delete"].on_click = on_delete
  buttons["Search"].on_click = on_search
  buttons["Random"].on_click = on_random
  handles["value_field"].on_submit = on_insert   # Enter = Insert
  handles["is_running"] = lambda: st["running"]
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
