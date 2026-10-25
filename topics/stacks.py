"""Stacks page: the stack drawing, the live code panel and the controls.

All the stack logic lives in stacks_logic.py. This file only draws things
and connects the buttons to that logic.

Layout:
    title ............................................... legend
    Value  Push Pop Peek Clear                     | language chips
    [ stack drawing ..........................  | live code box ]
    playback bar: Play Pause Step Reset   status   Speed
"""

import asyncio

import flet as ft

import neo_ui
from neo_ui import STATE_COLORS, build_view, neo_chip_group

from . import stacks_logic as logic
from .code_panel import CodePanel

NAME = "Stacks"
ICON = ft.Icons.LAYERS_ROUNDED

CONFIG = dict(
    title="Stacks",
    subtitle="LIFO Operations: Push, Pop, Peek",
    placeholder="The vertical stack will be drawn here.",
    actions=[
        ("Push", ft.Icons.ADD_ROUNDED, "Add to the top  (Enter)"),
        ("Pop", ft.Icons.REMOVE_ROUNDED, "Remove the top item"),
        ("Peek", ft.Icons.VISIBILITY_ROUNDED, "Look at the top item"),
        ("Clear", getattr(ft.Icons, "CLEAR_ALL_ROUNDED", ft.Icons.REMOVE_ROUNDED),
         "Empty the stack"),
    ],
    input_hint="Value (blank = random)",
)

CODE_PANEL_WIDTH = 470

# Items are pastel in both themes, so their text stays dark.
ITEM_TEXT = "#2B2622"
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

# The stack never grows past its capacity, so it is drawn large to use the
# stage: DRAW_SCALE x the base sizes (1.35 = 35% larger). Everything in the
# drawing (slots, walls, numbers, labels) scales together.
DRAW_SCALE = 1.35


def _z(size):
  return round(size * DRAW_SCALE, 1)


SLOT_HEIGHT = _z(34)
SLOT_WIDTH = _z(200)
WALL = _z(3)


def build(page):
  st = dict(items=[], lang="Python", gen=None, running=False, token=0,
            step=None, flash=None,
            # Step back: every operation since the stack was emptied, as
            # [kind, args, steps shown], plus the total steps shown.
            kind=None, ops=[], taken=0, counts=logic.empty_counts())
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status()

  # -------------------------------------------------------------- live code
  code = CodePanel(width=CODE_PANEL_WIDTH)

  def render_code():
    text, _ = logic.LANGUAGES[st["lang"]]
    code.set_code(text, logic.COMMENT_MARK[st["lang"]])
    show_step(st["step"])

  def show_step(step):
    """Highlight the line for this step (None = no line)."""
    st["step"] = step
    line = logic.LANGUAGES[st["lang"]][1].get(step) if step else None
    if line:
      code.highlight(line)
    else:
      code.clear()

  # ---------------------------------------------------------------- drawing
  drawing = ft.Column([], spacing=10, expand=True,
                      horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                      alignment=ft.MainAxisAlignment.CENTER,
                      scroll=ft.ScrollMode.AUTO)

  def slot(i):
    """One slot of the stack (index 0 is the bottom)."""
    items = st["items"]
    if i < len(items):
      flash = st["flash"]
      role = flash[1] if flash and flash[0] == i else None
      inner = ft.Container(
          content=ft.Text(str(items[i]), size=_z(16), weight=ft.FontWeight.BOLD,
                          color=ITEM_TEXT, no_wrap=True),
          bgcolor=FLASH_COLORS[role],
          border_radius=_z(6),
          alignment=ft.Alignment(0, 0),
          expand=True,
      )
    elif i == 0 and not items:
      inner = ft.Container(
          content=ft.Text("(empty) Push a value", size=_z(13), italic=True,
                          color=neo_ui.TEXT_MUTED),
          alignment=ft.Alignment(0, 0),
          expand=True,
      )
    else:
      inner = None
    return ft.Container(content=inner, width=SLOT_WIDTH, height=SLOT_HEIGHT,
                        padding=ft.Padding.symmetric(horizontal=_z(4), vertical=_z(2)))

  def paint():
    items = st["items"]
    order = list(range(logic.CAPACITY - 1, -1, -1))  # top slot first
    top = len(items) - 1
    muted = neo_ui.TEXT_MUTED
    tube_height = SLOT_HEIGHT * logic.CAPACITY

    # Index numbers on the left, "<- TOP" on the right, same slot heights.
    indexes = ft.Column(
        [ft.Container(width=_z(28), height=SLOT_HEIGHT,
                      alignment=ft.Alignment(1, 0),
                      content=ft.Text(str(i), size=_z(12), color=muted))
         for i in order],
        spacing=0, tight=True,
    )
    pointer = ft.Column(
        [ft.Container(
            width=_z(90), height=SLOT_HEIGHT, alignment=ft.Alignment(-1, 0),
            content=ft.Text("← TOP", size=_z(14), weight=ft.FontWeight.BOLD,
                            color=neo_ui.PRESSED_TEXT) if i == top else None)
         for i in order],
        spacing=0, tight=True,
    )
    # The tube: open at the top, walls on the sides and bottom. The walls
    # are divider lines so the light/dark theme recolors them.
    tube = ft.Column(
        [
            ft.Row(
                [
                    ft.VerticalDivider(width=WALL, thickness=WALL, color=muted),
                    ft.Column([slot(i) for i in order], spacing=0, tight=True),
                    ft.VerticalDivider(width=WALL, thickness=WALL, color=muted),
                ],
                spacing=0,
                height=tube_height,
                tight=True,
            ),
            ft.Container(
                width=SLOT_WIDTH + 2 * WALL,
                content=ft.Divider(height=WALL, thickness=WALL, color=muted),
            ),
        ],
        spacing=0,
        tight=True,
    )
    drawing.controls = [
        ft.Text(f"Size: {len(items)} / {logic.CAPACITY}", size=_z(14),
                weight=ft.FontWeight.BOLD, color=neo_ui.TEXT_PRIMARY),
        ft.Row([indexes, tube, pointer], spacing=_z(8), tight=True,
               vertical_alignment=ft.CrossAxisAlignment.START),
    ]

  # -------------------------------------------------------------- operations
  def stop():
    st["running"] = False
    st["token"] += 1

  def finish(message=None):
    """End the operation: clear the highlights, keep the message."""
    st["gen"] = None
    st["running"] = False
    st["flash"] = None
    show_step(None)
    if message:
      say(message, neo_ui.message_kind(message))
    paint()

  def delay_seconds():
    speed = handles["speed_slider"].value or 5
    return 3.0 / speed

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles:
      handles["set_counts"](st["counts"])

  def show_complexity(kind=None):
    if "set_complexity" in handles:
      active = kind.capitalize() if kind in logic.COMPLEXITY else None
      note = logic.COMPLEXITY[kind][1] if active else logic.OVERVIEW
      handles["set_complexity"](logic.complexity_rows(), note=note,
                                active=active)

  def make_steps(kind, args, items):
    """One operation's steps, then its final message, as
    ("step", step, state) ... ("end", message, None). The final message
    counts as a step too, so going back can land on it."""
    raw = {"push": logic.push_steps, "pop": logic.pop_steps,
           "peek": logic.peek_steps}[kind](items, *args)
    try:
      while True:
        step, state = next(raw)
        yield "step", step, state
    except StopIteration as done:
      yield "end", done.value, None

  def show_state(item):
    what, a, state = item
    if what == "end":
      finish(a)           # the operation's final message
    else:
      st["flash"] = state["flash"]
      show_step(a)
      say(state["message"], neo_ui.message_kind(state["message"]))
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
    run backwards, so an empty stack replays every operation up to the
    step before; later operations are dropped (like undo)."""
    target = st["taken"] - 1
    if target < 0:
      say("Already at the start. Type a value and press Push.")
      return
    items = []
    counts = logic.empty_counts()
    kept, gen, last, left = [], None, None, target
    for kind, args, shown in st["ops"]:
      if left == 0:
        break
      gen = make_steps(kind, args, items)
      take = min(shown, left)
      for _ in range(take):
        last = next(gen)
        logic.count_step(counts, last[2])
      left -= take
      kept.append([kind, args, take])
    st.update(items=items, counts=counts, ops=kept, taken=target,
              gen=gen if kept else None, running=False,
              kind=kept[-1][0] if kept else None)
    if last:
      show_state(last)
    else:
      st["flash"] = None
      show_step(None)
      say("Back to the start: the stack is empty again.")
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
    st["kind"] = kind
    st["ops"].append([kind, args, 0])
    st["gen"] = make_steps(kind, args, st["items"])
    st["flash"] = None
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

  def on_clear(e):
    if busy():
      return
    st["gen"] = None
    st["items"].clear()
    st.update(kind=None, ops=[], taken=0, counts=logic.empty_counts())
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
    finish("Ready. Type a value and press Push (blank pushes a random one).")
    page.update()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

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
  handles["value_field"].width = 150
  buttons = handles["buttons"]
  # Floating Dock layout (see neo_ui.dock_page).
  view = neo_ui.dock_page(
      handles, title="Stack", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Push"], buttons["Pop"],
               buttons["Peek"], buttons["Clear"]],
  )

  buttons["Push"].on_click = on_push
  handles["value_field"].on_submit = on_push  # Enter = Push
  handles["is_running"] = lambda: st["running"]
  buttons["Pop"].on_click = on_pop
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
  say("Ready. Type a value and press Push (blank pushes a random one).")
  return view, handles