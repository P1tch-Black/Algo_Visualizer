"""Queues page: the queue drawing, the live code panel and the controls.

Two implementations (the switcher in the top bar):
    Array        a list with a capacity, drawn as a row of slots
    Linked List  nodes from front to rear, drawn as a chain
All the queue logic lives in queues_logic.py; linear_draw.py draws the
linked version and motion.py animates both. This file connects them.

Layout:
    title ............................................... legend
    [ queue drawing ..........................  | live code box ]
    dock: Data Enqueue Dequeue Peek Clear | reset (PLAY) step | speed capacity
"""

import asyncio
import random

import flet as ft

import neo_ui
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_slider

from . import linear_draw
from . import motion
from . import queues_logic as logic
from .code_panel import CODE_FONT, CodePanel

# isEmpty / isFull: an empty and a full battery, a pair anyone reads as
# "nothing in it" and "no room left".
EMPTY_ICON = getattr(ft.Icons, "BATTERY_0_BAR_ROUNDED", ft.Icons.CROP_SQUARE_ROUNDED)
FULL_ICON = getattr(ft.Icons, "BATTERY_FULL_ROUNDED", ft.Icons.SQUARE_ROUNDED)

NAME = "Queues"
ICON = ft.Icons.LINEAR_SCALE_ROUNDED

CONFIG = dict(
    title="Queues",
    subtitle="FIFO Operations: Enqueue, Dequeue, Peek",
    placeholder="The horizontal queue will be drawn here.",
    algorithms=logic.IMPLEMENTATIONS,      # Array | Linked List
    actions=[
        ("Enqueue", ft.Icons.ADD_ROUNDED, "Add to the rear  (Enter)"),
        ("Dequeue", ft.Icons.REMOVE_ROUNDED, "Remove from the front"),
        ("Peek", ft.Icons.VISIBILITY_ROUNDED, "Look at the front item"),
        ("isEmpty", EMPTY_ICON, "Is the queue empty? (is_empty)"),
        ("isFull", FULL_ICON, "Is the queue full? (is_full)"),
        ("Clear", getattr(ft.Icons, "CLEAR_ALL_ROUNDED", ft.Icons.REMOVE_ROUNDED),
         "Empty the queue"),
    ],
    input_hint="Data (blank = random)",
)

CODE_PANEL_WIDTH = 470
STEP_SECONDS = 0.6   # one step at 1x speed (see neo_ui.SPEEDS)
WINDOW_MIN = (1150, 680)   # main.MIN_SIZE: the smallest the window gets
READY = "Ready. Type some data and press Enqueue (blank adds a random number)."

# Items are pastel in both themes, so their text and outline stay dark.
ITEM_TEXT = neo_ui.INK_ON_PASTEL
ITEM_EDGE = neo_ui.PASTEL_EDGE
EMPTY_SLOT = "#1A808080"   # 10% grey: visible on light and dark backgrounds
ROLE_COLORS = {
    None: STATE_COLORS["default"],
    "new": STATE_COLORS["sorted"],
    "remove": STATE_COLORS["swapping"],
    "peek": STATE_COLORS["comparing"],
}
LEGEND = [
    (STATE_COLORS["default"], "Item"),
    (STATE_COLORS["sorted"], "Enqueued"),
    (STATE_COLORS["comparing"], "Peeked"),
    (STATE_COLORS["swapping"], "Dequeued / full"),
]

MARK_HEIGHT = 54    # FRONT / REAR labels above the slots
SLOT_HEIGHT = 54
INDEX_HEIGHT = 18
END_WIDTH = 70      # the OUT / IN arrows at both ends
SLOT_SPACING = 4

# The drawing grows to fill the stage, between these sizes (1 = the base
# sizes above). Everything (slots, arrows, labels, gaps) grows together.
ARRAY_SCALE = (0.7, 2.0)
LINKED_SCALE = (0.5, 2.0)
LINKED_COLS = 5     # the linked drawing has room for at least this many nodes


def _icon(name, fallback="ARROW_BACK_ROUNDED"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


def _slot_size(capacity):
  """(slot width, font size, most characters that fit): narrower slots for
  bigger queues. Longer values are cut (the full value shows on hover)."""
  if capacity <= 6:
    return 64, 16, 5
  if capacity <= 8:
    return 54, 15, 4
  if capacity <= 10:
    return 46, 14, 4
  return 40, 13, 3


def build(page):
  st = dict(
      queue=logic.Queue(logic.DEFAULT_CAPACITY), impl="Array", lang="Python",
      gen=None, running=False, token=0,
      code_at=None,     # the step whose line(s) the code shows
      steps={}, lines={}, marks={}, state={}, anim=None,
      cols=LINKED_COLS,   # the linked drawing's room (see plan_room)
      # Step back: the queue as the history started (base: empty, or what
      # it held when the implementation was switched), every operation
      # since as [kind, args, steps shown], and the total steps shown.
      base=[], kind=None, ops=[], taken=0, counts=logic.empty_counts(),
  )
  handles = {}

  def linked():
    return st["impl"] == "Linked List"

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    if linked():
      text = logic.LINKED_LANGUAGES[st["lang"]]
      st["lines"] = logic.linked_line_map(st["lang"])
    else:
      text, st["steps"] = logic.code_for(st["lang"])
    code.set_code(text, logic.COMMENT_MARK[st["lang"]])
    show_code(st["code_at"])

  def show_code(state):
    """Highlight only the line(s) this step runs (None = no line)."""
    st["code_at"] = state
    if not state:
      code.clear()
      return
    if "line" in state:
      line = st["lines"].get(state["line"])
      lines = [line] if line else []
    else:
      lines = st["steps"].get(state["method"], {}).get(state["part"], [])
    if lines:
      code.highlight_lines(lines)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  drawing = ft.Column([], spacing=18, expand=True,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                      alignment=ft.MainAxisAlignment.CENTER,
                      scroll=ft.ScrollMode.AUTO)

  def room():
    """(width, height) the stage has for the drawing (the window is at
    least its smallest size while the splash shows)."""
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, WINDOW_MIN[0])
    win_h = max(getattr(page, "height", None)
                or getattr(page.window, "height", None) or 0, WINDOW_MIN[1])
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    return max(300, win_w - 100 - code_w - 40), max(200, win_h - 400)

  def fit(base_w, base_h, limits):
    room_w, room_h = room()
    low, high = limits
    return max(low, min(high, room_w / base_w, room_h / base_h))

  def plan_room():
    """Room for the linked drawing: the nodes there are plus one being
    enqueued. Set only between operations, so the drawing keeps its size
    (and nothing jumps) while one runs."""
    st["cols"] = max(LINKED_COLS, len(st["queue"].items) + 2)

  def array_drawing(items, cap, s):
    """The array as a row of slots between the OUT and IN arrows."""
    z = lambda size: round(size * s, 1)
    width, font, chars = _slot_size(cap)
    parts = {}

    def marker(i, n):
      """FRONT / REAR label and arrow above slot i."""
      front, rear = i == 0 and n > 0, i == n - 1 and n > 0
      if not (front or rear):
        return None
      labels = []
      if front:
        labels.append(ft.Text("FRONT", size=z(11), weight=ft.FontWeight.BOLD,
                              color=neo_ui.PRESSED_TEXT))
      if rear:
        labels.append(ft.Text("REAR", size=z(11), weight=ft.FontWeight.BOLD,
                              color=neo_ui.TEXT_PRIMARY))
      labels.append(ft.Icon(_icon("ARROW_DOWNWARD_ROUNDED"), size=z(16),
                            color=neo_ui.PRESSED_TEXT if front
                            else neo_ui.TEXT_PRIMARY))
      return ft.Column(labels, spacing=0, tight=True,
                       horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    def slot(i):
      if i < len(items):
        role = st["marks"].get(i)
        text, cut = neo_ui.shorten(items[i], chars)
        box = ft.Container(
            content=ft.Text(text, size=z(font), weight=ft.FontWeight.BOLD,
                            color=ITEM_TEXT, no_wrap=True),
            bgcolor=ROLE_COLORS[role],
            border=ft.Border.all(1.5, ITEM_EDGE),
            tooltip=str(items[i]) if cut else None,   # the full value
        )
        parts[i] = box
      else:
        box = ft.Container(bgcolor=EMPTY_SLOT)
      box.width, box.height = z(width), z(SLOT_HEIGHT)
      box.border_radius = z(8)
      box.alignment = ft.Alignment(0, 0)
      return ft.Column(
          [
              ft.Container(width=z(width), height=z(MARK_HEIGHT),
                           alignment=ft.Alignment(0, 1),
                           content=marker(i, len(items))),
              # the empty slot behind each item stays put while the item
              # slides (motion.py), so the row keeps its shape
              ft.Stack([ft.Container(width=z(width), height=z(SLOT_HEIGHT),
                                     border_radius=z(8), bgcolor=EMPTY_SLOT),
                        box], width=z(width), height=z(SLOT_HEIGHT))
              if i < len(items) else box,
              ft.Container(width=z(width), height=z(INDEX_HEIGHT),
                           alignment=ft.Alignment(0, 0),
                           content=ft.Text(f"[{i}]", size=z(11),
                                           color=neo_ui.TEXT_MUTED)),
          ],
          spacing=z(4), tight=True, width=z(width))

    def end_arrow(top, bottom):
      """The OUT (left) and IN (right) arrows; both point left, because
      items move toward the front."""
      color = neo_ui.PRESSED_TEXT if top == "OUT" else neo_ui.TEXT_PRIMARY
      return ft.Column(
          [
              ft.Container(width=z(END_WIDTH), height=z(MARK_HEIGHT),
                           alignment=ft.Alignment(0, 1),
                           content=ft.Text(top, size=z(12),
                                           weight=ft.FontWeight.BOLD,
                                           color=color)),
              ft.Container(width=z(END_WIDTH), height=z(SLOT_HEIGHT),
                           alignment=ft.Alignment(0, 0),
                           content=ft.Icon(_icon("ARROW_BACK_ROUNDED"),
                                           size=z(30), color=color)),
              ft.Container(width=z(END_WIDTH), height=z(INDEX_HEIGHT),
                           alignment=ft.Alignment(0, 0),
                           content=ft.Text(bottom, size=z(11), italic=True,
                                           color=neo_ui.TEXT_MUTED)),
          ],
          spacing=z(4), tight=True, width=z(END_WIDTH))

    row = ft.Row(
        [end_arrow("OUT", "dequeue")] + [slot(i) for i in range(cap)]
        + [end_arrow("IN", "enqueue")],
        spacing=z(SLOT_SPACING), tight=True,
        vertical_alignment=ft.CrossAxisAlignment.START)
    return row, parts

  def array_base(cap):
    """The array drawing's size at scale 1 (with the text lines)."""
    width = _slot_size(cap)[0]
    return (2 * END_WIDTH + cap * width + (cap + 1) * SLOT_SPACING,
            MARK_HEIGHT + SLOT_HEIGHT + INDEX_HEIGHT + 8 + 140)

  def paint():
    queue = st["queue"]
    items, n = queue.items, len(queue.items)
    if linked():
      cols = max(st["cols"], n + 1)
      s = fit(*linear_draw.queue_size(cols, 1), LINKED_SCALE)
      figure, _w, _h, parts = linear_draw.draw_linked_queue(
          items, dict(st["state"], marks=st["marks"]), ROLE_COLORS, s,
          cols=cols)
      text = min(s, 1.4)
      drawing.spacing = 14
      drawing.controls = [
          ft.Text(f"Size: {n}  (no capacity: it grows as needed)",
                  size=round(14 * text, 1), weight=ft.FontWeight.BOLD,
                  color=neo_ui.TEXT_PRIMARY),
          ft.Row([figure], scroll=ft.ScrollMode.AUTO,
                 alignment=ft.MainAxisAlignment.CENTER),
      ]
    else:
      cap = queue.capacity
      s = fit(*array_base(cap), ARRAY_SCALE)
      figure, parts = array_drawing(items, cap, s)
      text = min(s, 1.4)
      drawing.spacing = round(18 * text, 1)
      drawing.controls = [
          ft.Row([figure], scroll=ft.ScrollMode.AUTO,
                 alignment=ft.MainAxisAlignment.CENTER),
          ft.Text(f"size = {n}    capacity = {cap}    is_empty = {n == 0}"
                  f"    is_full = {n == cap}", size=round(12 * text, 1),
                  font_family=CODE_FONT, color=neo_ui.TEXT_PRIMARY),
          ft.Text(f"items = {items}", size=round(12 * text, 1),
                  font_family=CODE_FONT, color=neo_ui.TEXT_MUTED),
      ]
    animate(parts)

  # ------------------------------------------------------------- animation
  def animate(parts):
    """Play the animation the step asked for (show_state sets it)."""
    anim, st["anim"] = st["anim"], None
    if not anim:
      return
    kind, target, *args = anim
    if kind == "shift_all":           # every item moves one place forward
      for key, control in parts.items():
        if isinstance(key, int):
          motion.slide(page, control, *args)
      return
    control = parts.get(target)
    if control is None:
      return
    if kind == "enter":
      motion.enter(page, control, *args)
    elif kind == "slide":
      motion.slide(page, control, *args)
    elif kind == "shrink":
      motion.shrink(page, control)
    elif kind == "pulse":
      motion.pulse(page, control)

  def animation_for(state):
    """Which animation a newly shown step plays, if any."""
    if state.get("kind") == "error":
      return None
    n = len(st["queue"].items)
    marks = state.get("marks") or {}
    if "line" in state:               # linked
      w = linear_draw.QUEUE_NODE[0]
      slot = w + linear_draw.QUEUE_GAP
      step = state["line"]
      if step == "create":            # a new node comes in from the right
        return ("enter", "pending", 0.8, 0)
      if step == "set_both":          # it waited past "front = None"
        return ("slide", 0, (slot + linear_draw.QUEUE_WAIT) / w, 0)
      if step == "set_rear":          # it waited a little past the rear
        return ("slide", n - 1, linear_draw.QUEUE_WAIT / w, 0)
      if step == "move_front":
        return ("shrink", "detached")
      if step == "return_data":       # the old front is gone: close the gap
        return ("shift_all", None, slot / w, 0)
      if step in ("take", "read_front"):
        return ("pulse", 0)
      return None
    width = _slot_size(st["queue"].capacity)[0]
    method, part = state["method"], state["part"]
    if method == "enqueue" and part == "act":
      return ("enter", n - 1, 0.9, 0)
    if method == "dequeue" and part == "act":
      return ("shift_all", None, (width + SLOT_SPACING) / width, 0)
    if 0 in marks and method in ("dequeue", "peek"):
      return ("pulse", 0)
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
    pass   # an older Flet: the size updates on the next change instead

  # -------------------------------------------------------------- operations
  def stop():
    st["running"] = False
    st["token"] += 1

  def delay_seconds():
    return neo_ui.step_delay(handles, STEP_SECONDS)

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      handles["set_counts"](st["counts"])

  def show_complexity(kind=None):
    if "set_complexity" in handles:
      table = logic.LINKED_COMPLEXITY if linked() else logic.COMPLEXITY
      active = kind.capitalize() if kind in table else None
      overview = logic.LINKED_OVERVIEW if linked() else logic.OVERVIEW
      rows = [(label, table[label.lower()][0]) if label.lower() in table
              else (label, big_o) for label, big_o in logic.complexity_rows()]
      handles["set_complexity"](
          rows, note=table[kind][1] if active else overview, active=active,
          about=logic.LINKED_ABOUT if linked() else logic.ABOUT)

  def make_steps(kind, args, queue):
    """The step generator for one operation on `queue`."""
    if linked():
      return logic.linked_steps(kind, queue.items, *args)
    if kind == "enqueue":
      return logic.enqueue_steps(queue, *args)
    if kind == "dequeue":
      return logic.dequeue_steps(queue)
    if kind == "is_empty":
      return logic.is_empty_steps(queue)
    if kind == "is_full":
      return logic.is_full_steps(queue)
    return logic.peek_steps(queue)

  def fresh_queue(items):
    queue = logic.Queue(st["queue"].capacity)
    queue.items = list(items)
    return queue

  def show_state(state, animate_it=True):
    st["state"] = state
    st["marks"] = dict(state.get("marks") or {})
    st["anim"] = animation_for(state) if animate_it else None
    show_code(state)
    say(state["message"], state.get("kind", "info"))
    paint()
    show_counts()
    show_complexity(st["kind"])

  def advance():
    """Show the next step. False when the operation is done (its last step
    stays on screen)."""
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
    run backwards, so the queue is rebuilt as the history started and every
    operation is replayed up to the step before; later operations are
    dropped (like undo)."""
    target = st["taken"] - 1
    if target < 0:
      say("Already at the start. Enqueue something first.")
      return
    queue = fresh_queue(st["base"])
    counts = logic.empty_counts()
    kept, gen, last, left = [], None, None, target
    cols = LINKED_COLS
    for kind, args, shown in st["ops"]:
      if left == 0:
        break
      cols = max(LINKED_COLS, len(queue.items) + 2)   # as plan_room did
      gen = make_steps(kind, args, queue)
      take = min(shown, left)
      for _ in range(take):
        last = next(gen)
        logic.count_step(counts, last)
      left -= take
      kept.append([kind, args, take])
    st.update(queue=queue, counts=counts, ops=kept, taken=target,
              gen=gen if kept else None, running=False, cols=cols,
              kind=kept[-1][0] if kept else None)
    if last:
      show_state(last, animate_it=False)
    else:
      st.update(marks={}, state={})
      show_code(None)
      say("Back to the start: the queue is as it was before the first "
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
    st["gen"] = make_steps(kind, args, st["queue"])
    st.update(marks={}, state={})
    await run()

  def busy():
    if st["running"]:
      say("An operation is running. Pause or Reset it first.", "error")
      page.update()
      return True
    return False

  async def on_enqueue(e):
    if busy():
      return
    if linked() and len(st["queue"].items) >= logic.LINKED_LIMIT:
      say(f"A linked queue never fills up, but the drawing has room for "
          f"{logic.LINKED_LIMIT} nodes. Dequeue or Clear first.", "error")
      page.update()
      return
    field = handles["value_field"]
    text = (field.value or "").strip()
    value = logic.parse_value(text) if text else random.randint(1, 99)
    field.value = ""
    await start("enqueue", value)

  async def on_dequeue(e):
    if not busy():
      await start("dequeue")

  async def on_peek(e):
    if not busy():
      await start("peek")

  async def on_is_empty(e):
    if not busy():
      await start("is_empty")

  async def on_is_full(e):
    if not busy():
      await start("is_full")

  def new_queue(capacity, message=None):
    stop()
    st["queue"] = logic.Queue(capacity)
    st.update(gen=None, marks={}, state={}, base=[], kind=None, ops=[],
              taken=0, counts=logic.empty_counts())
    plan_room()
    show_counts()
    show_complexity()
    show_code(None)
    say(message or f"New empty queue created with capacity {capacity}.")
    paint()

  def on_clear(e):
    if not busy():
      new_queue(st["queue"].capacity,
                "Queue cleared." if linked() else None)
      page.update()

  def on_capacity(e):
    # Applies at once, even mid-operation (new_queue stops it), so the
    # queue always matches the slider.
    new_queue(int(e.control.value))
    page.update()

  # ---------------------------------------------------------------- playback
  def need_operation():
    say("Pick an operation first: Enqueue, Dequeue or Peek.", "error")
    page.update()

  async def on_play(e):
    if st["running"]:
      return
    if st["gen"] is None:
      need_operation()
      return
    await run()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused. Press Play to continue or Step to go one step.")
      page.update()

  def on_step(e):
    if st["gen"] is None:
      need_operation()
      return
    stop()
    advance()
    page.update()

  def on_reset(e):
    stop()
    st.update(gen=None, marks={}, state={})
    show_code(None)
    say(READY)
    paint()
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  def show_capacity():
    """The capacity slider is for the array only."""
    for control in (cap_box, handles.get("slider_labels", {}).get("Capacity")):
      if control is not None:
        control.visible = not linked()

  def on_implementation(name):
    """Switch Array <-> Linked List, keeping the items in the queue (the
    array keeps at most its capacity). A new history starts here."""
    stop()
    st["impl"] = name
    items = st["queue"].items
    del items[st["queue"].capacity if name == "Array"
              else logic.LINKED_LIMIT:]
    st.update(gen=None, marks={}, state={}, code_at=None, base=list(items),
              kind=None, ops=[], taken=0, counts=logic.empty_counts())
    plan_room()
    if "set_title" in handles:
      handles["set_title"](f"Queue ({name})")
    show_capacity()
    render_code()
    paint()
    show_counts()
    show_complexity()
    say(f"Now a queue built on {'an array' if name == 'Array' else 'a linked list'}"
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
  handles["value_field"].width = 170
  cap_box, cap_slider = neo_slider(1, logic.MAX_CAPACITY,
                                   logic.DEFAULT_CAPACITY,
                                   width=neo_ui.DOCK_SLIDER_WIDTH,
                                   on_change=on_capacity)
  cap_slider.divisions = logic.MAX_CAPACITY - 1
  handles["capacity_slider"] = cap_slider
  buttons = handles["buttons"]
  # Floating Dock layout (see neo_ui.dock_page).
  view = neo_ui.dock_page(
      handles, title="Queue (Array)", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Enqueue"], buttons["Dequeue"],
               buttons["Peek"], buttons["Clear"], buttons["isEmpty"],
               buttons["isFull"]],
      sliders=[("Capacity", cap_box)],
      # Enqueue / Dequeue / Peek keep their labels (like Stacks);
      # Clear, isEmpty and isFull are round icon buttons (their names are
      # in the tooltip), like Reset.
      compact=[buttons["Clear"], buttons["isEmpty"], buttons["isFull"]],
  )

  buttons["Enqueue"].on_click = on_enqueue
  handles["value_field"].on_submit = on_enqueue  # Enter = Enqueue
  handles["is_running"] = lambda: st["running"]
  buttons["Dequeue"].on_click = on_dequeue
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
  say("Empty queue created. " + READY.removeprefix("Ready. "))
  return view, handles
