"""Stacks page: the stack drawing, the live code panel and the controls.

Two implementations (the switcher in the top bar):
    Array        a fixed-size array (capacity 8), drawn as a tube
    Linked List  nodes linked from a top pointer, drawn as a chain
All the stack logic lives in stacks_logic.py; linear_draw.py draws the
linked version and motion.py animates both. This file connects them.

Layout:
    title ............................................... legend
    [ stack drawing ..........................  | live code box ]
    dock: Value  Push Pop Peek Clear | reset (PLAY) step | speed
"""

import asyncio

import flet as ft

import neo_ui
from neo_ui import STATE_COLORS, build_view, neo_chip_group

from . import linear_draw
from . import motion
from . import stacks_logic as logic
from .code_panel import CodePanel

def _icon(name, fallback):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


# isEmpty / isFull: an empty and a full battery, a pair anyone reads as
# "nothing in it" and "no room left".
EMPTY_ICON = getattr(ft.Icons, "BATTERY_0_BAR_ROUNDED", ft.Icons.CROP_SQUARE_ROUNDED)
FULL_ICON = getattr(ft.Icons, "BATTERY_FULL_ROUNDED", ft.Icons.SQUARE_ROUNDED)


NAME = "Stacks"
ICON = ft.Icons.LAYERS_ROUNDED

CONFIG = dict(
    title="Stacks",
    subtitle="LIFO Operations: Push, Pop, Peek",
    placeholder="The vertical stack will be drawn here.",
    algorithms=logic.IMPLEMENTATIONS,      # Array | Linked List
    actions=[
        ("Push", ft.Icons.ADD_ROUNDED, "Add to the top  (Enter)"),
        ("Pop", ft.Icons.REMOVE_ROUNDED, "Remove the top item"),
        ("Peek", ft.Icons.VISIBILITY_ROUNDED, "Look at the top item"),
        ("isEmpty", EMPTY_ICON, "Is the stack empty? (is_empty)"),
        ("isFull", FULL_ICON, "Is the stack full? (is_full)"),
        ("Clear", getattr(ft.Icons, "CLEAR_ALL_ROUNDED", ft.Icons.REMOVE_ROUNDED),
         "Empty the stack"),
    ],
    input_hint="Value (blank = random)",
)

CODE_PANEL_WIDTH = 470
STEP_SECONDS = 0.6   # one step at 1x speed (see neo_ui.SPEEDS)
WINDOW_MIN = (1150, 680)   # main.MIN_SIZE: the smallest the window gets
READY = "Ready. Type a value and press Push (blank pushes a random one)."

# Items are pastel in both themes, so their text stays dark.
ITEM_TEXT = neo_ui.INK_ON_PASTEL
FLASH_COLORS = {
    None: STATE_COLORS["default"],
    "push": STATE_COLORS["sorted"],
    "peek": STATE_COLORS["comparing"],
    "pop": STATE_COLORS["swapping"],
}
LEGEND = [
    (STATE_COLORS["default"], "Item"),
    (STATE_COLORS["sorted"], "Pushed"),
    (STATE_COLORS["comparing"], "Peeked"),
    (STATE_COLORS["swapping"], "Popped"),
]

# The drawing grows to fill the stage, between these sizes (1 = the base
# sizes below). The array tube's base size:
MIN_SCALE, MAX_SCALE = 0.7, 2.0
SLOT_HEIGHT, SLOT_WIDTH, WALL = 34, 200, 3
ITEM_CHARS = 16   # longer values are cut to fit a slot (full value on hover)
LINKED_ROWS = 5   # the linked drawing has room for at least this many nodes


def build(page):
  st = dict(items=[], impl="Array", lang="Python", gen=None, running=False,
            token=0, step=None, state={}, lines={}, anim=None,
            rows=LINKED_ROWS,   # the linked drawing's room (see plan_room)
            # Step back: the stack as the history started (base: empty, or
            # what it held when the implementation was switched), every
            # operation since as [kind, args, steps shown], and the total.
            base=[], kind=None, ops=[], taken=0, counts=logic.empty_counts())
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    text, st["lines"] = logic.code_for(st["impl"], st["lang"])
    code.set_code(text, logic.COMMENT_MARK[st["lang"]])
    show_step(st["step"])

  def show_step(step):
    """Highlight the line for this step (None = no line)."""
    st["step"] = step
    line = st["lines"].get(step) if step else None
    if line:
      code.highlight(line)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  drawing = ft.Column([], spacing=10, expand=True,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                      alignment=ft.MainAxisAlignment.CENTER,
                      scroll=ft.ScrollMode.AUTO)

  def room():
    """(width, height) the stage has for the drawing (see linked_list.py:
    the window is at least its smallest size while the splash shows)."""
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, WINDOW_MIN[0])
    win_h = max(getattr(page, "height", None)
                or getattr(page.window, "height", None) or 0, WINDOW_MIN[1])
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    return max(300, win_w - 100 - code_w - 40), max(200, win_h - 400)

  def plan_room():
    """Room for the linked drawing: the nodes there are plus one being
    pushed. Set only between operations, so the drawing keeps its size
    (and nothing jumps) while one runs."""
    st["rows"] = max(LINKED_ROWS, len(st["items"]) + 2)

  def fit(base_w, base_h):
    room_w, room_h = room()
    return max(MIN_SCALE, min(MAX_SCALE, room_w / base_w, room_h / base_h))

  def array_drawing(items, s):
    """The fixed-size array as a tube: index numbers on the left, the slots
    (top slot first), "<- TOP" on the right. s: the scale."""
    z = lambda size: round(size * s, 1)
    flash = st["state"].get("flash")
    order = list(range(logic.CAPACITY - 1, -1, -1))   # top slot first
    top = len(items) - 1
    muted = neo_ui.TEXT_MUTED
    parts = {}

    def slot(i):
      if i < len(items):
        role = flash[1] if flash and flash[0] == i else None
        text, cut = neo_ui.shorten(items[i], ITEM_CHARS)
        inner = ft.Container(
            content=ft.Text(text, size=z(16), weight=ft.FontWeight.BOLD,
                            color=ITEM_TEXT, no_wrap=True),
            bgcolor=FLASH_COLORS[role], border_radius=z(6),
            alignment=ft.Alignment(0, 0), expand=True,
            tooltip=str(items[i]) if cut else None)   # the full value
        parts[i] = inner
      elif i == 0 and not items:
        inner = ft.Container(
            content=ft.Text("(empty) Push a value", size=z(13), italic=True,
                            color=muted),
            alignment=ft.Alignment(0, 0), expand=True)
      else:
        inner = None
      return ft.Container(content=inner, width=z(SLOT_WIDTH),
                          height=z(SLOT_HEIGHT),
                          padding=ft.Padding.symmetric(horizontal=z(4),
                                                       vertical=z(2)))

    indexes = ft.Column(
        [ft.Container(width=z(28), height=z(SLOT_HEIGHT),
                      alignment=ft.Alignment(1, 0),
                      content=ft.Text(str(i), size=z(12), color=muted))
         for i in order], spacing=0, tight=True)
    pointer = ft.Column(
        [ft.Container(
            width=z(90), height=z(SLOT_HEIGHT), alignment=ft.Alignment(-1, 0),
            content=ft.Text("← TOP", size=z(14), weight=ft.FontWeight.BOLD,
                            color=neo_ui.PRESSED_TEXT) if i == top else None)
         for i in order], spacing=0, tight=True)
    # Open at the top, walls on the sides and bottom (divider lines, so the
    # light/dark theme recolors them).
    tube = ft.Column(
        [ft.Row([ft.VerticalDivider(width=z(WALL), thickness=z(WALL),
                                    color=muted),
                 ft.Column([slot(i) for i in order], spacing=0, tight=True),
                 ft.VerticalDivider(width=z(WALL), thickness=z(WALL),
                                    color=muted)],
                spacing=0, height=z(SLOT_HEIGHT) * logic.CAPACITY, tight=True),
         ft.Container(width=z(SLOT_WIDTH) + 2 * z(WALL),
                      content=ft.Divider(height=z(WALL), thickness=z(WALL),
                                         color=muted))],
        spacing=0, tight=True)
    row = ft.Row([indexes, tube, pointer], spacing=z(8), tight=True,
                 vertical_alignment=ft.CrossAxisAlignment.START)
    return row, parts

  def paint():
    items = st["items"]
    state = st["state"]
    if st["impl"] == "Array":
      s = fit(350, SLOT_HEIGHT * logic.CAPACITY + 60)
      figure, parts = array_drawing(items, s)
      size = f"Size: {len(items)} / {logic.CAPACITY}"
    else:
      rows = max(st["rows"], len(items) + 1)
      s = fit(*linear_draw.stack_size(rows, 1))
      figure, _w, _h, parts = linear_draw.draw_linked_stack(
          items, state, FLASH_COLORS, s, rows=rows)
      size = f"Size: {len(items)}  (no capacity: it grows as needed)"
    drawing.controls = [
        ft.Text(size, size=round(14 * min(s, 1.4), 1),
                weight=ft.FontWeight.BOLD, color=neo_ui.TEXT_PRIMARY),
        figure,
    ]
    animate(parts)

  def animate(parts):
    """Play the animation the step asked for (show_state sets it)."""
    anim, st["anim"] = st["anim"], None
    if not anim:
      return
    kind, target, *args = anim
    control = parts.get(target)
    if control is None:
      return
    if kind == "drop":
      motion.enter(page, control, dy=-0.9)
    elif kind == "lift":
      motion.leave(page, control, dy=-0.55, opacity=0.7)
    elif kind == "slide":
      motion.slide(page, control, *args)
    elif kind == "shrink":
      motion.shrink(page, control)
    elif kind == "pulse":
      motion.pulse(page, control)

  def animation_for(step, state):
    """Which animation a newly shown step plays, if any."""
    flash = state.get("flash")
    if st["impl"] == "Array" and flash and flash[1] == "push":
      return ("drop", flash[0])
    if st["impl"] == "Array" and flash and flash[1] == "pop":
      return ("lift", flash[0])
    if step == "create":
      return ("drop", "pending")
    if step == "set_top" and len(st["items"]) == 1:
      # on an empty stack the new node waited one row up: it moves down
      node, gap = linear_draw.STACK_NODE[1], linear_draw.STACK_GAP
      return ("slide", 0, 0, -(node + gap) / node)
    if step == "unlink":
      return ("shrink", "detached")
    if flash and flash[1] == "peek":
      return ("pulse", flash[0])
    return None

  # Redraw at the right size when the window size changes (keeping any
  # resize handler that was already there).
  earlier_resize = getattr(page, "on_resize", None)

  def on_resize(e):
    if earlier_resize:
      earlier_resize(e)
    st["anim"] = None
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

  def finish(message=None, kind="info"):
    """End the operation: clear the highlights, keep the message."""
    st["gen"] = None
    st["running"] = False
    st["state"] = {}
    show_step(None)
    if message:
      say(message, kind)
    paint()

  def delay_seconds():
    return neo_ui.step_delay(handles, STEP_SECONDS)

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      handles["set_counts"](st["counts"])

  def show_complexity(kind=None):
    if "set_complexity" in handles:
      linked = st["impl"] == "Linked List"
      table = logic.LINKED_COMPLEXITY if linked else logic.COMPLEXITY
      active = kind.capitalize() if kind in table else None
      overview = logic.LINKED_OVERVIEW if linked else logic.OVERVIEW
      handles["set_complexity"](
          logic.complexity_rows(), note=table[kind][1] if active else overview,
          active=active, about=logic.LINKED_ABOUT if linked else logic.ABOUT)

  def make_steps(kind, args, items):
    """One operation's steps, then its final message, as
    ("step", step, state) ... ("end", message, {"kind": ...}). The final
    message counts as a step too, so going back can land on it. It is a
    problem (overflow / underflow) when the operation's last step was."""
    raw = logic.steps_for(st["impl"], kind)(items, *args)
    last_kind = "info"
    try:
      while True:
        step, state = next(raw)
        last_kind = state.get("kind", "info")
        yield "step", step, state
    except StopIteration as done:
      yield "end", done.value, {"kind": last_kind}

  def show_state(item, animate_it=True):
    what, a, state = item
    if what == "end":
      finish(a, state["kind"])   # the operation's final message
    else:
      st["state"] = state
      st["anim"] = animation_for(a, state) if animate_it else None
      show_step(a)
      say(state["message"], state.get("kind", "info"))
      paint()
    show_counts()
    show_complexity(st["kind"])

  def advance():
    """Show the next step. False when the operation is done."""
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
    logic.count_step(st["counts"], item[2])
    show_state(item)
    return True

  def step_back():
    """Go back one step, even into an earlier operation. Generators can't
    run backwards, so the stack is rebuilt as the history started and every
    operation is replayed up to the step before; later operations are
    dropped (like undo)."""
    target = st["taken"] - 1
    if target < 0:
      say("Already at the start. Type a value and press Push.")
      return
    items = list(st["base"])
    counts = logic.empty_counts()
    kept, gen, last, left = [], None, None, target
    rows = LINKED_ROWS
    for kind, args, shown in st["ops"]:
      if left == 0:
        break
      rows = max(LINKED_ROWS, len(items) + 2)   # as plan_room did
      gen = make_steps(kind, args, items)
      take = min(shown, left)
      for _ in range(take):
        last = next(gen)
        logic.count_step(counts, last[2])
      left -= take
      kept.append([kind, args, take])
    st.update(items=items, counts=counts, ops=kept, taken=target,
              gen=gen if kept else None, running=False,
              kind=kept[-1][0] if kept else None, rows=rows)
    if last:
      show_state(last, animate_it=False)
    else:
      st["state"] = {}
      show_step(None)
      say("Back to the start: the stack is as it was before the first "
          "operation.")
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
    stop()
    plan_room()
    st["kind"] = kind
    st["ops"].append([kind, args, 0])
    st["gen"] = make_steps(kind, args, st["items"])
    st["state"] = {}
    await run()

  def busy():
    if st["running"]:
      say("An operation is running. Pause or Reset it first.", "error")
      page.update()
      return True
    return False

  async def on_push(e):
    if busy():
      return
    if (st["impl"] == "Linked List"
        and len(st["items"]) >= logic.LINKED_LIMIT):
      say(f"A linked stack never fills up, but the drawing has room for "
          f"{logic.LINKED_LIMIT} nodes. Pop or Clear first.", "error")
      page.update()
      return
    field = handles["value_field"]
    value = (field.value or "").strip() or logic.random_value()
    field.value = ""
    await start("push", value)

  async def on_pop(e):
    if not busy():
      await start("pop")

  async def on_peek(e):
    if not busy():
      await start("peek")

  async def on_is_empty(e):
    if not busy():
      await start("is_empty")

  async def on_is_full(e):
    if not busy():
      await start("is_full")

  def on_clear(e):
    if busy():
      return
    st["gen"] = None
    st["items"].clear()
    st.update(base=[], kind=None, ops=[], taken=0,
              counts=logic.empty_counts())
    plan_room()
    finish("Stack cleared.")
    show_counts()
    show_complexity()
    page.update()

  # ---------------------------------------------------------------- playback
  async def on_play(e):
    if st["running"]:
      return
    if st["gen"] is None:
      say("Pick an operation first: Push, Pop or Peek.", "error")
      page.update()
      return
    await run()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused. Press Play to continue or Step to go one step.")
      page.update()

  def on_step(e):
    if st["gen"] is None:
      say("Pick an operation first: Push, Pop or Peek.", "error")
      page.update()
      return
    stop()
    advance()
    page.update()

  def on_reset(e):
    stop()
    finish(READY)
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  def on_implementation(name):
    """Switch Array <-> Linked List, keeping the items on the stack (the
    array keeps at most its capacity). A new history starts here."""
    stop()
    st["impl"] = name
    if name == "Array":
      del st["items"][logic.CAPACITY:]
    elif len(st["items"]) > logic.LINKED_LIMIT:
      del st["items"][logic.LINKED_LIMIT:]
    st.update(gen=None, state={}, step=None, base=list(st["items"]),
              kind=None, ops=[], taken=0, counts=logic.empty_counts())
    plan_room()
    if "set_title" in handles:
      handles["set_title"](f"Stack ({name})")
    render_code()
    paint()
    show_counts()
    show_complexity()
    say(f"Now a stack built on {'an array' if name == 'Array' else 'a linked list'}"
        f", with the same items. {READY}")
    page.update()

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_implementation)
  handles.update(built)
  viz = handles["viz_area"]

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
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  viz.alignment = None
  viz.content = drawing
  handles["value_field"].width = 150
  buttons = handles["buttons"]
  # Floating Dock layout (see neo_ui.dock_page).
  view = neo_ui.dock_page(
      handles, title="Stack (Array)", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Push"], buttons["Pop"],
               buttons["Peek"], buttons["Clear"], buttons["isEmpty"],
               buttons["isFull"]],
      # isEmpty / isFull are round icon buttons (their names are in the
      # tooltip), like Reset.
      compact=[buttons["isEmpty"], buttons["isFull"]],
  )

  buttons["Push"].on_click = on_push
  handles["value_field"].on_submit = on_push  # Enter = Push
  handles["is_running"] = lambda: st["running"]
  buttons["Pop"].on_click = on_pop
  buttons["Peek"].on_click = on_peek
  buttons["isEmpty"].on_click = on_is_empty
  buttons["isFull"].on_click = on_is_full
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
  say(READY)
  return view, handles
