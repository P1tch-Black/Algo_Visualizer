"""Reusable neomorphic building blocks for the DSA Visualizer UI.

Everything here is a plain function that returns Flet controls, so your
classmates can import it and plug their logic into the layout:

    from neo_ui import build_view, STATE_COLORS
    column, handles = build_view("Stack Visualizer", "LIFO", "placeholder",
                                 actions=[("Push", ft.Icons.ADD_ROUNDED)])
    handles["buttons"]["Push"].on_click = my_push_function
    handles["viz_area"].content = my_drawing
"""

import flet as ft

# ---------------------------------------------------------
# Palette
# ---------------------------------------------------------
BASE = "#EFE9E0"   # a step below white so the white highlight shows
SHADOW_DARK = "#CDC1AF"
SHADOW_LIGHT = "#FDFCFA"  # white toned down 15% toward the page color
TEXT_PRIMARY = "#3A3430"
TEXT_MUTED = "#6F655C"  # a bit darker to stay readable on the new base
DIVIDER = "#DED4C6"
ACCENT = "#4C7BD9"
PRESSED_TEXT = "#5C0C20"  # text/icon color for pressed-in items
NAV_ICON = "#5A524C"                      # sidebar icon color (unselected)
INSET_GRADIENT = ["#E2D9CB", "#F7F2EA"]   # pressed-in fill
INSET_BORDER = "#DCD2C3"                  # pressed-in outline

# Colors for visualization states (soft pastels that suit neomorphism).
STATE_COLORS = {
    "default": "#B8C7E0",
    "comparing": "#F2C879",
    "swapping": "#F09A9A",
    "sorted": "#8FD6B0",
    "pivot": "#B79BE6",
    "active": "#7C9FE8",
}


# ---------------------------------------------------------
# Core surface styles (raised vs. pressed-in)
# ---------------------------------------------------------
# How far the white highlight sits from an element, compared with the dark
# shadow (1.0 = same distance, 0.9 = 10% closer).
LIGHT_SHADOW_DISTANCE = 0.9


def raised_shadow(distance=6, blur=12):
  light = distance * LIGHT_SHADOW_DISTANCE
  return [
      ft.BoxShadow(
          blur_radius=blur,
          spread_radius=1,
          color=SHADOW_DARK,
          offset=ft.Offset(distance, distance),
      ),
      ft.BoxShadow(
          blur_radius=blur,
          spread_radius=1,
          color=SHADOW_LIGHT,
          offset=ft.Offset(-light, -light),
      ),
  ]


def make_raised(c, distance=6, blur=12):
  """Style a container as a surface that sticks out of the background."""
  c.gradient = None
  c.bgcolor = BASE
  c.border = None
  c.shadow = raised_shadow(distance, blur)


def make_inset(c):
  """Style a container as a recessed surface (Flet has no inner shadow, so
  this fakes it with a dark-to-light gradient and a thin border)."""
  c.bgcolor = None
  c.gradient = ft.LinearGradient(
      begin=ft.Alignment(-1, -1),
      end=ft.Alignment(1, 1),
      #colors=["#EBE4D8", "#FDFBF8"],
      colors=INSET_GRADIENT,
  )
  #c.border = ft.Border.all(1, "#E2DACD")
  c.border = ft.Border.all(1, INSET_BORDER)
  c.shadow = None


# ---------------------------------------------------------
# Press feedback: a clicked control sinks in for a moment, then pops back.
# ---------------------------------------------------------
PRESS_SCALE = 0.95    # how small a pressed control gets (1 = no shrink)
PRESS_MS = 90         # how long it stays pressed before popping back


def add_press_effect(control, rest_shadow=None, hover_shadow=None):
  """Make `control` shrink (and flatten its shadow) while it is clicked.
  rest_shadow / hover_shadow: functions returning the normal and hovered
  shadow, for raised buttons. Leave them out to only shrink (chips, nav)."""
  import asyncio

  control.scale = 1
  control.animate_scale = ft.Animation(PRESS_MS, ft.AnimationCurve.EASE_OUT)
  state = {"hover": False, "token": 0}

  async def on_tap_down(e):
    state["token"] += 1
    token = state["token"]
    control.scale = PRESS_SCALE
    if rest_shadow:
      control.shadow = raised_shadow(1, 3)  # almost flat: pressed in
    _safe_update(control)
    await asyncio.sleep(PRESS_MS / 1000 + 0.04)
    if token != state["token"]:
      return  # pressed again meanwhile
    control.scale = 1
    if rest_shadow:
      control.shadow = (hover_shadow if state["hover"] and hover_shadow
                        else rest_shadow)()
    _safe_update(control)

  control.on_tap_down = on_tap_down
  return state


# ---------------------------------------------------------
# Hand pointer over clickable things
# ---------------------------------------------------------
# Flet containers can't change the mouse pointer, but a GestureDetector can.
# hand_cursor() puts one inside the container, covering all of it (padding
# included), so the pointer becomes a hand while clicks still reach the
# container as before.
_inner_contents = {}


def hand_cursor(c):
  """Show the hand pointer while the mouse is over container `c`.
  Call it after the container is built. Returns `c`."""
  if id(c) in _inner_contents:
    return c
  original = c.content
  # The padding and alignment move to an inner box, so the pointer area
  # covers the padding too and the content stays where it was.
  inner = ft.Container(content=original,
                       padding=getattr(c, "padding", None),
                       alignment=getattr(c, "alignment", None))
  c.padding = None
  c.alignment = None
  c.content = ft.GestureDetector(
      content=inner, mouse_cursor=ft.MouseCursor.CLICK
  )
  _inner_contents[id(c)] = original
  return c


def inner_content(c):
  """The content a container was built with, even after hand_cursor()."""
  return _inner_contents.get(id(c), c.content)


def _is_hover(e):
  hovered = getattr(e, "hovered", None)
  if hovered is not None:
    return bool(hovered)
  return str(e.data).lower() == "true"


# ---------------------------------------------------------
# Containers
# ---------------------------------------------------------
def icon_well(icon, color, size=52, icon_size=26):
  """An icon sitting in a small pressed-in circle (a neomorphic detail)."""
  well = ft.Container(
      content=ft.Icon(icon, size=icon_size, color=color),
      width=size,
      height=size,
      border_radius=size / 2,
      alignment=ft.Alignment(0, 0),
  )
  make_inset(well)
  return well


def neo_card(content, padding=20, radius=20, **kwargs):
  card = ft.Container(
      content=content, padding=padding, border_radius=radius, **kwargs
  )
  make_raised(card)
  return card


def neo_inset(content, padding=20, radius=16, **kwargs):
  box = ft.Container(
      content=content, padding=padding, border_radius=radius, **kwargs
  )
  make_inset(box)
  return box


# ---------------------------------------------------------
# Buttons
# ---------------------------------------------------------
def neo_button(text, icon=None, on_click=None, accent=False, width=None,
               tooltip=None):
  fg = "#FFFFFF" if accent else TEXT_PRIMARY
  items = []
  if icon:
    items.append(ft.Icon(icon, size=18, color=fg))
  items.append(
      ft.Text(text, size=14, weight=ft.FontWeight.W_500, color=fg)
  )

  btn = ft.Container(
      content=ft.Row(
          items,
          tight=True,
          spacing=8,
          alignment=ft.MainAxisAlignment.CENTER,
      ),
      padding=ft.Padding.symmetric(vertical=10, horizontal=18),
      border_radius=12,
      ink=True,
      width=width,
      tooltip=tooltip,
      on_click=on_click,
  )
  make_raised(btn, 5, 10)
  if accent:
    btn.bgcolor = ACCENT

  press = add_press_effect(btn, lambda: raised_shadow(5, 10),
                           lambda: raised_shadow(7, 14))

  def on_hover(e):
    press["hover"] = _is_hover(e)
    if press["hover"]:
      e.control.shadow = raised_shadow(7, 14)
    else:
      e.control.shadow = raised_shadow(5, 10)
    e.control.update()

  btn.on_hover = on_hover
  return hand_cursor(btn)


def neo_icon_button(icon, tooltip=None, on_click=None, accent=False, size=44):
  fg = "#FFFFFF" if accent else TEXT_PRIMARY
  btn = ft.Container(
      content=ft.Icon(icon, size=22, color=fg),
      width=size,
      height=size,
      border_radius=size / 2,
      alignment=ft.Alignment(0, 0),
      ink=True,
      tooltip=tooltip,
      on_click=on_click,
  )
  make_raised(btn, 4, 8)
  if accent:
    btn.bgcolor = ACCENT

  press = add_press_effect(btn, lambda: raised_shadow(4, 8),
                           lambda: raised_shadow(6, 12))

  def on_hover(e):
    press["hover"] = _is_hover(e)
    e.control.shadow = (
        raised_shadow(6, 12) if press["hover"] else raised_shadow(4, 8)
    )
    e.control.update()

  btn.on_hover = on_hover
  return hand_cursor(btn)


# ---------------------------------------------------------
# Sidebar navigation item
# ---------------------------------------------------------
def neo_nav_item(title, icon, on_click):
  item = ft.Container(
      content=ft.Row(
          [
              ft.Icon(icon, color=NAV_ICON, size=20),
              ft.Text(
                  title,
                  size=15,
                  weight=ft.FontWeight.W_500,
                  color=TEXT_PRIMARY,
              ),
          ],
          alignment=ft.MainAxisAlignment.START,
          spacing=12,
      ),
      padding=ft.Padding.symmetric(vertical=12, horizontal=15),
      border_radius=12,
      ink=True,
      on_click=on_click,
  )
  make_raised(item, 5, 10)
  add_press_effect(item)
  return hand_cursor(item)


def set_nav_active(item, active):
  """Active items look pressed in; inactive ones stick out."""
  icon, text = inner_content(item).controls
  if active:
    make_inset(item)
    icon.color = PRESSED_TEXT
    text.color = PRESSED_TEXT
  else:
    make_raised(item, 5, 10)
    icon.color = NAV_ICON
    text.color = TEXT_PRIMARY


# ---------------------------------------------------------
# Header bar
# ---------------------------------------------------------
HEADER_COLOR = BASE  # the header sits on the page color
HEADER_TEXT = "#821515"      # the "AlgoLens" wordmark (dark mode recolors it)
HEADER_SUBTEXT = TEXT_MUTED


def neo_header(title, subtitle, logo, on_logo_click, logo_size=56):
  """Top header bar. `logo` is any control (an Icon now, an Image later).
  Clicking the logo button calls on_logo_click.
  Returns (header, logo_button)."""
  logo_btn = ft.Container(
      content=logo,
      width=logo_size,
      height=logo_size,
      border_radius=14,
      alignment=ft.Alignment(0, 0),
      bgcolor=None,  # no square behind the logo
      ink=True,
      tooltip="Show / hide menu",
      on_click=on_logo_click,
  )

  def on_hover(e):
    # faint highlight only while hovering (remove this function and the
    # `logo_btn.on_hover = on_hover` line below for no hover effect)
    #e.control.bgcolor = "#D5CCBF" if _is_hover(e) else None
    e.control.update()

  logo_btn.on_hover = on_hover
  hand_cursor(logo_btn)

  header = ft.Container(
      content=ft.Row(
          [
              logo_btn,
              ft.Column(
                  [
                      ft.Text(
                          title,
                          size=22,
                          weight=ft.FontWeight.BOLD,
                          color=HEADER_TEXT,
                      ),
                  ]
                  # an empty subtitle would push the title off-center
                  + ([ft.Text(subtitle, size=12, color=HEADER_SUBTEXT)]
                     if subtitle else []),
                  spacing=0,
                  tight=True,
              ),
          ],
          spacing=16,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
      padding=ft.Padding.symmetric(horizontal=18, vertical=10),
      border_radius=20,
  )
  #make_raised(header, 5, 10)
  header.bgcolor = HEADER_COLOR
  return header, logo_btn


# ---------------------------------------------------------
# Inputs
# ---------------------------------------------------------
# Which text box has the keyboard focus (None = nobody is typing). The
# keyboard shortcuts in main.py are ignored while someone is typing.
_typing = {"field": None}
# Each text field's surrounding box, so a wrong entry can outline it.
_field_boxes = {}
_flagged = set()


def is_typing():
  return _typing["field"] is not None


def stop_typing():
  """Forget the focused box (e.g. after switching pages)."""
  _typing["field"] = None


def _safe_update(control):
  try:
    control.update()
  except Exception:
    pass  # not on the page yet


def _run_quietly(result):
  """Newer Flet makes some methods (focus, scroll_to) async: schedule the
  coroutine and ignore its errors."""
  import asyncio
  if not asyncio.iscoroutine(result):
    return

  async def runner():
    try:
      await result
    except Exception:
      pass

  try:
    asyncio.get_running_loop().create_task(runner())
  except RuntimeError:
    result.close()


def flag_field(field, on=True):
  """Outline a text box in the warning color (on=False removes it).
  The outline also disappears by itself once the user edits the box."""
  box = _field_boxes.get(id(field))
  if box is None:
    return
  if on:
    box.border = ft.Border.all(1.5, PRESSED_TEXT)
    _flagged.add(id(field))
  else:
    box.border = ft.Border.all(1, globals().get("INSET_BORDER", "#DCD2C3"))
    _flagged.discard(id(field))


def focus_field(field):
  """Put the cursor in a text box (ignored if it isn't on screen)."""
  try:
    _run_quietly(field.focus())
  except Exception:
    pass


def neo_text_field(hint, width=170, on_submit=None):
  """Returns (box, field). Read the value from field.value.
  on_submit runs when Enter is pressed in the box."""

  def on_focus(e):
    _typing["field"] = id(field)

  def on_blur(e):
    if _typing["field"] == id(field):
      _typing["field"] = None

  def on_change(e):
    if id(field) in _flagged:
      flag_field(field, False)
      _safe_update(box)

  field = ft.TextField(
      hint_text=hint,
      border=ft.InputBorder.NONE,
      bgcolor=ft.Colors.TRANSPARENT,
      text_size=14,
      color=TEXT_PRIMARY,
      hint_style=ft.TextStyle(color=TEXT_MUTED, size=13),
      content_padding=ft.Padding.symmetric(horizontal=14, vertical=10),
      dense=True,
      width=width,
      on_focus=on_focus,
      on_blur=on_blur,
      on_change=on_change,
      on_submit=on_submit,
  )
  box = ft.Container(content=field, border_radius=12)
  make_inset(box)
  _field_boxes[id(field)] = box
  return box, field


# ---------------------------------------------------------
# Status line (bottom bar of every topic page)
# ---------------------------------------------------------
def _icon(name, fallback="INFO_OUTLINE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback, None))


def _set_icon(icon_control, value):
  """Change an Icon's picture (the property is `icon` in newer Flet and
  `name` in older versions)."""
  if hasattr(icon_control, "icon"):
    icon_control.icon = value
  else:
    icon_control.name = value


# Words that mark a step message as a problem (shown in the warning style).
_PROBLEM_WORDS = ("overflow", "underflow", "not found", "nothing to",
                  "is empty.")


def message_kind(text):
  """"error" for messages about a failed operation, otherwise "info"."""
  lowered = (text or "").lower()
  return "error" if any(w in lowered for w in _PROBLEM_WORDS) else "info"


def make_status(text="", max_lines=2):
  """A status message with an optional icon in front.
  Returns (control, say). Use say(text) for normal messages,
  say(text, "error") for problems (warning icon, accent color) and
  say(text, "success") for finished results (check icon)."""
  icon = ft.Icon(_icon("ERROR_OUTLINE_ROUNDED"), size=16,
                 color=PRESSED_TEXT, visible=False)
  label = ft.Text(text, size=13, color=TEXT_MUTED, max_lines=max_lines,
                  overflow=ft.TextOverflow.ELLIPSIS, expand=True)
  row = ft.Row([icon, label], spacing=6,
               vertical_alignment=ft.CrossAxisAlignment.CENTER)

  def say(message, kind="info"):
    label.value = message
    if kind == "error":
      _set_icon(icon, _icon("ERROR_OUTLINE_ROUNDED"))
      icon.color = PRESSED_TEXT
      icon.visible = True
      label.color = PRESSED_TEXT
      label.weight = ft.FontWeight.W_600
    elif kind == "success":
      _set_icon(icon, _icon("CHECK_CIRCLE_OUTLINE_ROUNDED"))
      icon.color = PRESSED_TEXT
      icon.visible = True
      label.color = TEXT_PRIMARY
      label.weight = ft.FontWeight.W_600
    else:
      icon.visible = False
      label.color = TEXT_MUTED
      label.weight = ft.FontWeight.NORMAL

  return row, say


def neo_slider(min_value, max_value, value, width=170, on_change=None):
  """Returns (box, slider). Read the value from slider.value."""
  slider = ft.Slider(
      min=min_value,
      max=max_value,
      value=value,
      active_color=ACCENT,
      inactive_color=DIVIDER,
      thumb_color=ACCENT,
      width=width,
      on_change=on_change,
  )
  box = ft.Container(
      content=slider,
      padding=ft.Padding.symmetric(horizontal=12, vertical=2),
      border_radius=20,
  )
  make_inset(box)
  return box, slider


def neo_chip_group(options, selected=None, on_change=None):
  """A row of selectable chips (used for the algorithm picker).
  Returns (row, get_value)."""
  state = {"value": selected or options[0]}
  chips = {}

  def refresh():
    for name, chip in chips.items():
      label = inner_content(chip)
      if name == state["value"]:
        make_inset(chip)
        label.color = PRESSED_TEXT
        label.weight = ft.FontWeight.W_700
      else:
        make_raised(chip, 4, 8)
        label.color = TEXT_PRIMARY
        label.weight = ft.FontWeight.W_500

  def make_click(name):
    def handler(e):
      state["value"] = name
      refresh()
      for chip in chips.values():
        chip.update()
      if on_change:
        on_change(name)

    return handler

  for name in options:
    chip = ft.Container(
        content=ft.Text(name, size=13, weight=ft.FontWeight.W_500),
        padding=ft.Padding.symmetric(vertical=8, horizontal=16),
        border_radius=20,
        ink=True,
        on_click=make_click(name),
    )
    add_press_effect(chip)
    hand_cursor(chip)
    chips[name] = chip

  refresh()
  row = ft.Row(
      list(chips.values()), wrap=True, spacing=12, run_spacing=12
  )
  return row, lambda: state["value"]


# ---------------------------------------------------------
# Standard layout for every algorithm page
# ---------------------------------------------------------
def build_view(
    title,
    subtitle,
    placeholder,
    algorithms=None,
    actions=None,
    input_hint="Value",
    playback=True,
    legend=None,
    on_algorithm_change=None,
):
  """Builds one algorithm page. Returns (column, handles).

  handles["viz_area"]       the recessed canvas: set .content to draw
  handles["value_field"]    the text input
  handles["buttons"]        dict: action label -> button (set .on_click)
  handles["get_algorithm"]  function returning the selected algorithm
  handles["playback"]       dict: play / pause / step / reset buttons
  handles["speed_slider"]   the speed slider
  """
  handles = {}

  items = [
      ft.Column(
          [
              ft.Text(
                  title, size=24, weight=ft.FontWeight.BOLD,
                  color=TEXT_PRIMARY,
              ),
              ft.Text(subtitle, size=14, color=TEXT_MUTED),
          ],
          spacing=4,
      ),
      ft.Divider(height=10, color=DIVIDER),
  ]

  # Algorithm picker
  if algorithms:
    algo_row, get_algorithm = neo_chip_group(
        algorithms, on_change=on_algorithm_change
    )
    handles["get_algorithm"] = get_algorithm
    items.append(algo_row)

  # Input + action buttons
  if actions:
    value_box, value_field = neo_text_field(input_hint, width=190)
    handles["value_field"] = value_field
    buttons = {}
    controls = [value_box]
    for action in actions:
      # (label, icon) or (label, icon, tooltip)
      label, icon = action[0], action[1]
      tip = action[2] if len(action) > 2 else None
      buttons[label] = neo_button(label, icon, tooltip=tip)
      controls.append(buttons[label])
    handles["buttons"] = buttons
    items.append(
        ft.Row(
            controls,
            wrap=True,
            spacing=14,
            run_spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
    )

  # Color legend for visualization states
  if legend:
    legend_items = []
    for key in legend:
      legend_items.append(
          ft.Row(
              [
                  ft.Container(
                      width=12,
                      height=12,
                      border_radius=6,
                      bgcolor=STATE_COLORS[key],
                  ),
                  ft.Text(key.capitalize(), size=12, color=TEXT_MUTED),
              ],
              spacing=6,
              tight=True,
          )
      )
    items.append(
        ft.Row(legend_items, spacing=18, alignment=ft.MainAxisAlignment.END)
    )

  # Visualization canvas (recessed)
  viz_area = neo_inset(
      ft.Text(placeholder, color=TEXT_MUTED),
      expand=True,
      alignment=ft.Alignment(0, 0),
  )
  handles["viz_area"] = viz_area
  items.append(viz_area)

  # Playback bar
  if playback:
    # The keys in brackets are the keyboard shortcuts (see main.py).
    play = neo_icon_button(
        ft.Icons.PLAY_ARROW_ROUNDED, "Play  (Space)", accent=True
    )
    pause = neo_icon_button(ft.Icons.PAUSE_ROUNDED, "Pause  (Space)")
    step = neo_icon_button(ft.Icons.SKIP_NEXT_ROUNDED, "Step  (→)")
    reset = neo_icon_button(ft.Icons.REPLAY_ROUNDED, "Reset  (R)")
    speed_box, speed_slider = neo_slider(1, 10, 5, width=160)
    speed_slider.divisions = 9     # whole steps 1..10
    speed_slider.label = "{value}"  # shows the speed while dragging
    handles["playback"] = {
        "play": play,
        "pause": pause,
        "step": step,
        "reset": reset,
    }
    handles["speed_slider"] = speed_slider
    items.append(
        neo_card(
            ft.Row(
                [
                    play,
                    pause,
                    step,
                    reset,
                    ft.Container(expand=True),
                    ft.Text("Speed", size=13, color=TEXT_MUTED),
                    speed_box,
                ],
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=14,
            radius=16,
        )
    )

  return ft.Column(items, spacing=16, expand=True), handles