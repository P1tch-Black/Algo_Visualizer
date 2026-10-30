"""Queues page: the queue drawing, the live code panel and the controls.

All the queue logic lives in queues_logic.py. This file only draws things
and connects the buttons to that logic.

Layout:
    title ............................................... legend
    Data  Enqueue Dequeue Peek Clear               | language chips
    [ queue drawing ..........................  | live code box ]
    playback bar: Play Pause Step Reset   status   Speed   Capacity
"""

import asyncio
import random

import flet as ft

import neo_ui
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_slider

from . import queues_logic as logic
from .code_panel import CODE_FONT, CodePanel

NAME = "Queues"
ICON = ft.Icons.LINEAR_SCALE_ROUNDED

CONFIG = dict(
    title="Queues",
    subtitle="FIFO Operations: Enqueue, Dequeue, Peek",
    placeholder="The horizontal queue will be drawn here.",
    actions=[
        ("Enqueue", ft.Icons.ADD_ROUNDED, "Add to the rear  (Enter)"),
        ("Dequeue", ft.Icons.REMOVE_ROUNDED, "Remove from the front"),
        ("Peek", ft.Icons.VISIBILITY_ROUNDED, "Look at the front item"),
        ("Clear", getattr(ft.Icons, "CLEAR_ALL_ROUNDED", ft.Icons.REMOVE_ROUNDED),
         "Empty the queue"),
    ],
    input_hint="Data (blank = random)",
)

CODE_PANEL_WIDTH = 470

# Items are pastel in both themes, so their text and outline stay dark.
ITEM_TEXT = "#2B2622"
ITEM_EDGE = "#4A443F"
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

# The drawing is drawn DRAW_SCALE x the sizes above (1.25 = 25% larger), to
# use the stage. Everything (slots, arrows, labels, gaps) grows together, so
# the layout stays the same. If a big queue wouldn't fit the stage's width at
# that size, it is drawn a bit smaller (never below MIN_SCALE).
DRAW_SCALE = 1.25
MIN_SCALE = 1.0
WINDOW_MIN_WIDTH = 1150   # main.py never lets the window get narrower


def _icon(name, fallback="ARROW_BACK_ROUNDED"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


def _slot_size(capacity):
  """(slot width, font size): narrower slots for bigger queues."""
  if capacity <= 6:
    return 64, 16
  if capacity <= 8:
    return 54, 15
  if capacity <= 10:
    return 46, 14
  return 40, 13


def build(page):
  st = dict(
      queue=logic.Queue(logic.DEFAULT_CAPACITY), lang="Python",
      gen=None, running=False, token=0,
      method="", part="", steps={}, marks={},
      # Step back: every operation since the queue was made, as
      # [kind, args, steps shown], plus the total steps shown.
      ops=[], taken=0, counts=logic.empty_counts(),
  )
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    text, st["steps"] = logic.code_for(st["lang"])
    code.set_code(text, logic.COMMENT_MARK[st["lang"]])
    show_step(st["method"], st["part"])

  def show_step(method, part):
    """Highlight only the line(s) being executed, like the prototype."""
    st["method"], st["part"] = method, part
    lines = st["steps"].get(method, {}).get(part, [])
    if lines:
      code.highlight_lines(lines)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  drawing = ft.Column([], spacing=18, expand=True,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                      alignment=ft.MainAxisAlignment.CENTER)
  scale = {"v": DRAW_SCALE}

  def z(size):
    """A size scaled for the drawing (see DRAW_SCALE)."""
    return round(size * scale["v"], 1)

  def fit_scale(capacity):
    """DRAW_SCALE, or less if the queue would be wider than the stage. The
    stage is the window minus the side padding and the code card."""
    width, _font = _slot_size(capacity)
    natural = 2 * END_WIDTH + capacity * width + (capacity + 1) * 4
    # (while the splash shows, the window is splash-sized: use the size the
    # app opens at instead)
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, WINDOW_MIN_WIDTH)
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    room = max(300, win_w - 100 - code_w - 40)
    return max(MIN_SCALE, min(DRAW_SCALE, room / natural))

  def marker(i, n):
    """FRONT / REAR label and arrow above slot i."""
    front, rear = i == 0 and n > 0, i == n - 1 and n > 0
    if not (front or rear):
      return None
    parts = []
    if front:
      parts.append(ft.Text("FRONT", size=z(11), weight=ft.FontWeight.BOLD,
                           color=neo_ui.PRESSED_TEXT))
    if rear:
      parts.append(ft.Text("REAR", size=z(11), weight=ft.FontWeight.BOLD,
                           color=neo_ui.TEXT_PRIMARY))
    parts.append(ft.Icon(_icon("ARROW_DOWNWARD_ROUNDED"), size=z(16),
                         color=neo_ui.PRESSED_TEXT if front
                         else neo_ui.TEXT_PRIMARY))
    return ft.Column(parts, spacing=0, tight=True,
                     horizontal_alignment=ft.CrossAxisAlignment.CENTER)

  def slot(i, items, width, font):
    if i < len(items):
      role = st["marks"].get(i)
      box = ft.Container(
          content=ft.Text(str(items[i]), size=z(font),
                          weight=ft.FontWeight.BOLD,
                          color=ITEM_TEXT, no_wrap=True),
          bgcolor=ROLE_COLORS[role],
          border=ft.Border.all(1.5, ITEM_EDGE),
      )
    else:
      box = ft.Container(bgcolor=EMPTY_SLOT)
    width = z(width)
    box.width, box.height = width, z(SLOT_HEIGHT)
    box.border_radius = z(8)
    box.alignment = ft.Alignment(0, 0)
    return ft.Column(
        [
            ft.Container(width=width, height=z(MARK_HEIGHT),
                         alignment=ft.Alignment(0, 1),
                         content=marker(i, len(items))),
            box,
            ft.Container(width=width, height=z(INDEX_HEIGHT),
                         alignment=ft.Alignment(0, 0),
                         content=ft.Text(f"[{i}]", size=z(11),
                                         color=neo_ui.TEXT_MUTED)),
        ],
        spacing=z(4),
        tight=True,
        width=width,
    )

  def end_arrow(top, bottom):
    """The OUT (left) and IN (right) arrows; both point left like the
    prototype, because items move toward the front."""
    color = neo_ui.PRESSED_TEXT if top == "OUT" else neo_ui.TEXT_PRIMARY
    width = z(END_WIDTH)
    return ft.Column(
        [
            ft.Container(width=width, height=z(MARK_HEIGHT),
                         alignment=ft.Alignment(0, 1),
                         content=ft.Text(top, size=z(12),
                                         weight=ft.FontWeight.BOLD,
                                         color=color)),
            ft.Container(width=width, height=z(SLOT_HEIGHT),
                         alignment=ft.Alignment(0, 0),
                         content=ft.Icon(_icon("ARROW_BACK_ROUNDED"),
                                         size=z(30), color=color)),
            ft.Container(width=width, height=z(INDEX_HEIGHT),
                         alignment=ft.Alignment(0, 0),
                         content=ft.Text(bottom, size=z(11), italic=True,
                                         color=neo_ui.TEXT_MUTED)),
        ],
        spacing=z(4),
        tight=True,
        width=width,
    )

  def paint():
    queue = st["queue"]
    items, cap = queue.items, queue.capacity
    scale["v"] = fit_scale(cap)
    width, font = _slot_size(cap)
    drawing.spacing = z(18)
    row = ft.Row(
        [end_arrow("OUT", "dequeue")]
        + [slot(i, items, width, font) for i in range(cap)]
        + [end_arrow("IN", "enqueue")],
        spacing=z(4),
        tight=True,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )
    n = len(items)
    drawing.controls = [
        ft.Text("Queue is empty. Type a value and press Enqueue."
                if n == 0 else "", size=z(15), italic=True,
                color=neo_ui.TEXT_MUTED),
        ft.Row([row], scroll=ft.ScrollMode.AUTO,
               alignment=ft.MainAxisAlignment.CENTER),
        ft.Text(f"size = {n}    capacity = {cap}    is_empty = {n == 0}    "
                f"is_full = {n == cap}", size=z(12), font_family=CODE_FONT,
                color=neo_ui.TEXT_PRIMARY),
        ft.Text(f"items = {items}", size=z(12), font_family=CODE_FONT,
                color=neo_ui.TEXT_MUTED),
    ]

  # -------------------------------------------------------------- operations
  def stop():
    st["running"] = False
    st["token"] += 1

  def delay_seconds():
    speed = handles["speed_slider"].value or 5
    return 3.0 / speed

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      handles["set_counts"](st["counts"])

  def show_complexity(method=None):
    if "set_complexity" in handles:
      active = method.capitalize() if method in logic.COMPLEXITY else None
      note = logic.COMPLEXITY[method][1] if active else logic.OVERVIEW
      handles["set_complexity"](logic.complexity_rows(), note=note,
                                active=active)

  def make_steps(kind, args, queue):
    """The step generator for one operation on `queue`."""
    if kind == "enqueue":
      return logic.enqueue_steps(queue, *args)
    if kind == "dequeue":
      return logic.dequeue_steps(queue)
    return logic.peek_steps(queue)

  def show_state(state):
    st["marks"] = dict(state["marks"])
    show_step(state["method"], state["part"])
    say(state["message"], neo_ui.message_kind(state["message"]))
    paint()
    show_counts()
    show_complexity(state["method"])

  def advance():
    """Show the next step. False when the operation is done (its last step
    stays on screen, like the prototype)."""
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
    run backwards, so a fresh queue replays every operation up to the step
    before; later operations are dropped (like undo)."""
    target = st["taken"] - 1
    if target < 0:
      say("Already at the start. Enqueue something first.")
      return
    queue = logic.Queue(st["queue"].capacity)
    counts = logic.empty_counts()
    kept, gen, last, left = [], None, None, target
    for kind, args, shown in st["ops"]:
      if left == 0:
        break
      gen = make_steps(kind, args, queue)
      take = min(shown, left)
      for _ in range(take):
        last = next(gen)
        logic.count_step(counts, last)
      left -= take
      kept.append([kind, args, take])
    st.update(queue=queue, counts=counts, ops=kept, taken=target,
              gen=gen if kept else None)
    if last:
      show_state(last)
    else:
      st["marks"] = {}
      show_step("", "")
      say("Back to the start: the queue is empty again.")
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
    st["ops"].append([kind, args, 0])
    st["gen"] = make_steps(kind, args, st["queue"])
    st["marks"] = {}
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

  def new_queue(capacity):
    stop()
    st["gen"] = None
    st["queue"] = logic.Queue(capacity)
    st["marks"] = {}
    st.update(ops=[], taken=0, counts=logic.empty_counts())
    show_counts()
    show_complexity()
    show_step("", "")
    say(f"New empty queue created with capacity {capacity}.")
    paint()

  def on_clear(e):
    if not busy():
      new_queue(st["queue"].capacity)
      page.update()

  def on_capacity(e):
    if st["running"]:
      return  # change it once the operation has stopped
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
    st["gen"] = None
    st["marks"] = {}
    show_step("", "")
    say("Ready. Type some data and press Enqueue (blank adds a random number).")
    paint()
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  # Redraw at the right size when the window is resized (e.g. maximized),
  # keeping any resize handler that was already there.
  earlier_resize = getattr(page, "on_resize", None)

  def on_resize(e):
    if earlier_resize:
      earlier_resize(e)
    if fit_scale(st["queue"].capacity) != scale["v"]:
      paint()
      neo_ui._safe_update(drawing)

  if hasattr(page, "on_resize"):
    try:
      page.on_resize = on_resize
    except Exception:
      pass   # an older Flet: the size updates on the next change instead

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG)
  handles.update(built)
  viz = handles["viz_area"]
  title_block, divider, actions_row = view.controls[:3]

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
                                   logic.DEFAULT_CAPACITY, width=neo_ui.DOCK_SLIDER_WIDTH,
                                   on_change=on_capacity)
  cap_slider.divisions = logic.MAX_CAPACITY - 1
  handles["capacity_slider"] = cap_slider
  buttons = handles["buttons"]
  # Floating Dock layout (see neo_ui.dock_page).
  view = neo_ui.dock_page(
      handles, title="Queue", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Enqueue"], buttons["Dequeue"],
               buttons["Peek"], buttons["Clear"]],
      sliders=[("Capacity", cap_box)],
      # Enqueue / Dequeue / Peek keep their labels (like Stacks);
      # Clear is icon-only.
      compact=[buttons["Clear"]],
  )

  buttons["Enqueue"].on_click = on_enqueue
  handles["value_field"].on_submit = on_enqueue  # Enter = Enqueue
  handles["is_running"] = lambda: st["running"]
  buttons["Dequeue"].on_click = on_dequeue
  buttons["Peek"].on_click = on_peek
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
  say("Empty queue created. Type some data and press Enqueue "
      "(blank adds a random number).")
  return view, handles