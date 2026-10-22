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

SLOT_HEIGHT = 34
SLOT_WIDTH = 200
WALL = 3


def build(page):
  st = dict(items=[], lang="Python", gen=None, running=False, token=0,
            step=None, flash=None)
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
          content=ft.Text(str(items[i]), size=16, weight=ft.FontWeight.BOLD,
                          color=ITEM_TEXT, no_wrap=True),
          bgcolor=FLASH_COLORS[role],
          border_radius=6,
          alignment=ft.Alignment(0, 0),
          expand=True,
      )
    elif i == 0 and not items:
      inner = ft.Container(
          content=ft.Text("(empty) Push a value", size=13, italic=True,
                          color=neo_ui.TEXT_MUTED),
          alignment=ft.Alignment(0, 0),
          expand=True,
      )
    else:
      inner = None
    return ft.Container(content=inner, width=SLOT_WIDTH, height=SLOT_HEIGHT,
                        padding=ft.Padding.symmetric(horizontal=4, vertical=2))

  def paint():
    items = st["items"]
    order = list(range(logic.CAPACITY - 1, -1, -1))  # top slot first
    top = len(items) - 1
    muted = neo_ui.TEXT_MUTED
    tube_height = SLOT_HEIGHT * logic.CAPACITY

    # Index numbers on the left, "<- TOP" on the right, same slot heights.
    indexes = ft.Column(
        [ft.Container(width=28, height=SLOT_HEIGHT,
                      alignment=ft.Alignment(1, 0),
                      content=ft.Text(str(i), size=12, color=muted))
         for i in order],
        spacing=0, tight=True,
    )
    pointer = ft.Column(
        [ft.Container(
            width=90, height=SLOT_HEIGHT, alignment=ft.Alignment(-1, 0),
            content=ft.Text("← TOP", size=14, weight=ft.FontWeight.BOLD,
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
        ft.Text(f"Size: {len(items)} / {logic.CAPACITY}", size=14,
                weight=ft.FontWeight.BOLD, color=neo_ui.TEXT_PRIMARY),
        ft.Row([indexes, tube, pointer], spacing=8, tight=True,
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

  def advance():
    """Show the next step. False when the operation is done."""
    if st["gen"] is None:
      return False
    try:
      step, state = next(st["gen"])
    except StopIteration as done:
      finish(done.value)
      return False
    st["flash"] = state["flash"]
    show_step(step)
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
    stop()
    st["gen"] = steps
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
    await start(logic.push_steps(st["items"], value))

  async def on_pop(e):
    if not busy():
      await start(logic.pop_steps(st["items"]))

  async def on_peek(e):
    if not busy():
      await start(logic.peek_steps(st["items"]))

  def on_clear(e):
    if busy():
      return
    st["gen"] = None
    st["items"].clear()
    finish("Stack cleared.")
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
  title_row = ft.Row(
      [title_block, legend_row],
      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )

  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  lang_cell = ft.Container(content=lang_row)
  code.follow(lang_cell)
  handles["value_field"].width = 190
  actions_row.expand = True
  top_row = ft.Row(
      [actions_row, lang_cell],
      spacing=16,
      vertical_alignment=ft.CrossAxisAlignment.START,
  )

  viz.alignment = None
  viz.content = drawing
  middle_row = ft.Row(
      [viz, code.splitter, code.box],
      expand=True,
      spacing=0,
      vertical_alignment=ft.CrossAxisAlignment.STRETCH,
  )
  view.controls[:4] = [title_row, divider, top_row, middle_row]

  # Playback bar: status text in the middle.
  playback_row = view.controls[-1].content
  for i, control in enumerate(playback_row.controls):
    if (getattr(control, "expand", None) is True
        and getattr(control, "content", None) is None):
      playback_row.controls[i] = ft.Container(
          content=status, expand=True,
          padding=ft.Padding.symmetric(horizontal=12),
      )
      break

  buttons = handles["buttons"]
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

  render_code()
  paint()
  say("Ready. Type a value and press Push (blank pushes a random one).")
  return view, handles