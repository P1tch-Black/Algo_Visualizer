"""Reusable neomorphic building blocks for the DSA Visualizer UI.

Everything here is a plain function that returns Flet controls, so your
classmates can import it and plug their logic into the layout:

    from neo_ui import build_view, STATE_COLORS
    column, handles = build_view("Stack Visualizer", "LIFO", "placeholder",
                                 actions=[("Push", ft.Icons.ADD_ROUNDED)])
    handles["buttons"]["Push"].on_click = my_push_function
    handles["viz_area"].content = my_drawing
"""

import asyncio

import flet as ft

import palette
# Also re-exported for the pages (neo_ui.STATE_COLORS, neo_ui.INK_ON_PASTEL…).
from palette import (CREAM_ON_MAROON, INK_ON_PASTEL, LINE_GREY, MAROON,  # noqa: F401
                     MAROON_FIXED, PASTEL_EDGE, STATE_COLORS)

# ---------------------------------------------------------
# Palette: the current theme's colors (palette.py has every value). They
# start as the light theme; theme.apply_theme swaps them for dark mode, so
# read them as neo_ui.BASE etc. (not copied at import) to follow the theme.
# ---------------------------------------------------------
BASE = palette.LIGHT["BASE"]
SHADOW_DARK = palette.LIGHT["SHADOW_DARK"]
SHADOW_LIGHT = palette.LIGHT["SHADOW_LIGHT"]
TEXT_PRIMARY = palette.LIGHT["TEXT_PRIMARY"]
TEXT_MUTED = palette.LIGHT["TEXT_MUTED"]
DIVIDER = palette.LIGHT["DIVIDER"]
ACCENT = palette.LIGHT["ACCENT"]               # play button, sliders
PRESSED_TEXT = palette.LIGHT["PRESSED_TEXT"]   # text/icon of pressed-in items
NAV_ICON = palette.LIGHT["NAV_ICON"]           # sidebar icon (unselected)
INSET_GRADIENT = [palette.LIGHT["INSET_A"], palette.LIGHT["INSET_B"]]
INSET_BORDER = palette.LIGHT["INSET_BORDER"]   # pressed-in outline
HIGHLIGHT = palette.LIGHT["HIGHLIGHT"]         # the active code line


# ---------------------------------------------------------
# Core surface styles (raised vs. pressed-in)
# ---------------------------------------------------------
# How far the white highlight sits from an element, compared with the dark
# shadow (1.0 = same distance, 0.9 = 10% closer).
LIGHT_SHADOW_DISTANCE = 0.9
# Scales every raised shadow in the app: how far it falls and how soft it
# spreads (1.0 = the original size, 0.6 = 40% smaller).
SHADOW_SCALE = 0.6


def raised_shadow(distance=6, blur=12):
  distance *= SHADOW_SCALE
  blur *= SHADOW_SCALE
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
  known = _inner_contents.get(id(c))
  if known is not None and known[0] is c:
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
  # Keyed by id, but the container is kept too: Python reuses the id of a
  # discarded control, and a new one must not be mistaken for it.
  _inner_contents[id(c)] = (c, original)
  return c


def inner_content(c):
  """The content a container was built with, even after hand_cursor()."""
  known = _inner_contents.get(id(c))
  return known[1] if known is not None and known[0] is c else c.content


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
# The sidebar is a maroon rail (same in light and dark mode). Items are cream
# on maroon; the active one is a cream tile with maroon ink.
RAIL_COLOR = MAROON
RAIL_INK = palette.RAIL_CREAM
RAIL_ACTIVE_BG = palette.RAIL_CREAM
RAIL_ACTIVE_INK = MAROON_FIXED   # stays maroon in dark mode (see palette.py)
RAIL_HOVER = "#26FFFFFF"   # faint light tint under the mouse (15%)
_nav_active = set()


def neo_nav_item(title, icon, on_click):
  item = ft.Container(
      content=ft.Row(
          [
              ft.Icon(icon, color=RAIL_INK, size=20),
              ft.Text(
                  title,
                  size=15,
                  weight=ft.FontWeight.W_500,
                  color=RAIL_INK,
                  no_wrap=True,
              ),
          ],
          alignment=ft.MainAxisAlignment.START,
          spacing=12,
      ),
      padding=ft.Padding.symmetric(vertical=12, horizontal=15),
      border_radius=13,
      ink=True,
      on_click=on_click,
  )

  def on_hover(e):
    if id(item) in _nav_active:
      return
    item.bgcolor = RAIL_HOVER if _is_hover(e) else None
    _safe_update(item)

  item.on_hover = on_hover
  add_press_effect(item)
  return hand_cursor(item)


def set_nav_active(item, active):
  """The active item is a cream tile; the others sit flat on the rail."""
  icon, text = inner_content(item).controls
  item.gradient = None
  item.border = None
  if active:
    _nav_active.add(id(item))
    item.bgcolor = RAIL_ACTIVE_BG
    item.shadow = [ft.BoxShadow(blur_radius=10, spread_radius=0,
                                color="#40000000", offset=ft.Offset(0, 4))]
    icon.color = RAIL_ACTIVE_INK
    text.color = RAIL_ACTIVE_INK
    text.weight = ft.FontWeight.W_700
  else:
    _nav_active.discard(id(item))
    item.bgcolor = None
    item.shadow = None
    icon.color = RAIL_INK
    text.color = RAIL_INK
    text.weight = ft.FontWeight.W_500


# ---------------------------------------------------------
# Inputs
# ---------------------------------------------------------
# main.py puts the "open the help card" function here, for the "?" buttons.
HELP = {"open": None}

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
      # (InputBorder.NONE is deprecated and goes away in Flet 1.3)
      border=ft.NoInputBorder(),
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
  _marquees.append({"field": field, "box": box, "hint": hint})
  return box, field


# ---------------------------------------------------------
# Scrolling hint: a placeholder too long for its box slides slowly to show
# its end, pauses, then slides back (only the text moves; the box keeps its
# size). It hides while you type or once the box has a value.
# start_marquees(page) runs it; boxes made later join in automatically.
# ---------------------------------------------------------
_marquees = []
MARQUEE_SPEED = 30        # pixels per second while sliding
MARQUEE_HOLD_START = 1.8  # seconds to rest at the start of the text
MARQUEE_HOLD_END = 1.2    # seconds to rest at the end
_NARROW = set(" ,.;:'!|()[]ilj1")
TEXT_WIDTH_FIX = 1.1      # scales the width guess (raise if a hint is cut)


def _text_width(text, size):
  """Rough width of text in pixels. Measured against the app: the real
  text runs about 10% wider than the per-letter guesses below."""
  total = 0.0
  for ch in text:
    if ch in _NARROW:
      total += 0.33
    elif ch.isupper() or ch in "mwMW=+":
      total += 0.72
    else:
      total += 0.58
  return total * size * TEXT_WIDTH_FIX


def _setup_marquee(m):
  """Swap the field's own hint for a sliding one, if it doesn't fit."""
  m["ready"] = True
  field, box = m["field"], m["box"]
  pad = field.content_padding
  left = getattr(pad, "left", 14) or 0
  right = getattr(pad, "right", 14) or 0
  size = getattr(field.hint_style, "size", None) or 13
  room = (field.width or 170) - left - right
  text_w = _text_width(m["hint"], size)
  if text_w <= room + 4:        # a few pixels over: still readable
    return                      # it fits: keep the normal hint
  label = ft.Container(
      content=ft.Text(m["hint"], size=size, color=TEXT_MUTED, no_wrap=True),
      width=text_w,
      offset=ft.Offset(0, 0),
  )
  layer = ft.Container(
      # A row that can scroll lets the text be wider than the box without
      # an overflow error; the box clips it.
      content=ft.Row([label], scroll=ft.ScrollMode.HIDDEN, spacing=0,
                     vertical_alignment=ft.CrossAxisAlignment.CENTER),
      left=left, top=0, bottom=0, width=room,
      alignment=ft.Alignment(-1, 0),
      clip_behavior=ft.ClipBehavior.HARD_EDGE,
  )
  field.hint_text = None
  # The sliding text sits UNDER the (see-through) field, so clicks still
  # go to the field.
  box.content = ft.Stack([layer, field])
  m.update(label=label, layer=layer, shift=(text_w - room) / text_w,
           ms=int(max(700, min(4000, (text_w - room) / MARQUEE_SPEED * 1000))))
  _safe_update(box)


def _sync_marquee(m):
  """Hide the sliding hint while typing or once there is a value."""
  field, layer = m["field"], m["layer"]
  show = not getattr(field, "value", None) and _typing["field"] != id(field)
  if getattr(layer, "visible", True) != show:
    layer.visible = show
    _safe_update(layer)


async def _marquee_wait(seconds):
  steps = max(1, int(seconds / 0.2))
  for _ in range(steps):
    for m in _marquees:
      if not m.get("ready"):
        _setup_marquee(m)
      if m.get("layer") is not None:
        _sync_marquee(m)
    await asyncio.sleep(seconds / steps)


async def _marquee_loop():
  while True:
    await _marquee_wait(MARQUEE_HOLD_START)
    moving = [m for m in _marquees if m.get("label") is not None]
    if not moving:
      await _marquee_wait(1.0)
      continue
    for to_end in (True, False):
      for m in moving:
        label = m["label"]
        label.animate_offset = ft.Animation(m["ms"],
                                            ft.AnimationCurve.EASE_IN_OUT)
        label.offset = ft.Offset(-m["shift"] if to_end else 0, 0)
        _safe_update(label)
      await _marquee_wait(max(m["ms"] for m in moving) / 1000
                          + (MARQUEE_HOLD_END if to_end else 0))


def start_marquees(page):
  """Start the sliding hints (call once, after the app is on the page).
  Also starts keeping the Play / Pause buttons' icons in step."""
  try:
    page.run_task(_marquee_loop)
  except Exception:
    pass  # no background tasks here: hints just stay cut off
  try:
    page.run_task(_play_pause_loop)
  except Exception:
    pass  # the icon still flips when the button itself is clicked


# ---------------------------------------------------------
# Play / Pause: one button, like a music player. It shows Play while the
# page is stopped and Pause while it runs; a click does the page's own
# play or pause. A small loop keeps the icon right when a run starts or
# ends some other way (Space key, Push / Insert buttons, reaching the end).
# ---------------------------------------------------------
_play_pause_buttons = []   # (button, handles)
PLAY_PAUSE_CHECK = 0.12    # seconds between icon checks


def _is_running(handles):
  try:
    return bool(handles.get("is_running", lambda: False)())
  except Exception:
    return False


def _show_play_pause(button, running):
  """Pause icon while running, Play icon otherwise."""
  if button.data == running:
    return False
  button.data = running
  _set_icon(inner_content(button), ft.Icons.PAUSE_ROUNDED if running
            else ft.Icons.PLAY_ARROW_ROUNDED)
  button.tooltip = "Pause  (Space)" if running else "Play  (Space)"
  return True


def play_pause_button(handles):
  """The dock's round Play / Pause button for a topic page."""
  button = neo_icon_button(ft.Icons.PLAY_ARROW_ROUNDED, "Play  (Space)",
                           accent=True)
  button.data = False   # showing Play

  async def on_click(e):
    pb = handles["playback"]
    running = _is_running(handles)
    target = pb["pause"] if running else pb["play"]
    _show_play_pause(button, not running)   # flip right away
    _safe_update(button)
    result = target.on_click(e) if target.on_click else None
    if asyncio.iscoroutine(result):
      await result
    if _show_play_pause(button, _is_running(handles)):
      _safe_update(button)   # e.g. Play did nothing (no operation picked)

  button.on_click = on_click
  _play_pause_buttons.append((button, handles))
  return button


async def _play_pause_loop():
  while True:
    await asyncio.sleep(PLAY_PAUSE_CHECK)
    for button, handles in _play_pause_buttons:
      if _show_play_pause(button, _is_running(handles)):
        _safe_update(button)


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


def shorten(value, limit):
  """The value as text, cut to `limit` characters ("~" marks a cut), so a
  long value can't overflow its box. Returns (text, was_cut)."""
  text = str(value)
  if len(text) <= limit:
    return text, False
  return text[:max(1, limit - 1)] + "~", True


# (Whether a step message is a problem comes from the step itself: the logic
# files mark them with "kind": "error". Never guess it from the wording.)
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
  state = {"value": selected or options[0], "style": "chips"}
  chips = {}

  def refresh():
    segmented = state["style"] == "segmented"
    for name, chip in chips.items():
      label = inner_content(chip)
      on = name == state["value"]
      if segmented:
        # one sunken track; the chosen option is a raised tile inside it
        if on:
          make_raised(chip, 3, 7)
        else:
          chip.gradient = None
          chip.border = None
          chip.shadow = None
          chip.bgcolor = None
      elif on:
        make_inset(chip)
      else:
        make_raised(chip, 4, 8)
      label.color = PRESSED_TEXT if on else TEXT_PRIMARY
      label.weight = ft.FontWeight.W_700 if on else ft.FontWeight.W_500

  def make_click(name):
    def handler(e):
      state["value"] = name
      refresh()
      for chip in chips.values():
        # Safe even when the row isn't on screen yet (e.g. main.py
        # re-selecting the saved choice while a page is being built).
        _safe_update(chip)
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
  _chip_groups[id(row)] = (state, refresh, chips)
  return row, lambda: state["value"]


_chip_groups = {}


def segmented(row, small=False):
  """Turn a chip row into a segmented switcher: a sunken track with the
  chosen option raised inside it. Returns the track (place it instead of
  the row). small=True for a compact one (the code card's languages)."""
  state, refresh, chips = _chip_groups[id(row)]
  state["style"] = "segmented"
  for chip in chips.values():
    inner = inner_content(chip)
    inner.size = 12 if small else 12.5
    box = chip.content.content   # hand_cursor's inner box holds the padding
    box.padding = ft.Padding.symmetric(vertical=5 if small else 7,
                                       horizontal=10 if small else 14)
  refresh()
  row.wrap = False
  row.tight = True   # hug the options instead of stretching across
  row.spacing = 2 if small else 4
  track = ft.Container(content=row, padding=4,
                       border_radius=24)
  make_inset(track)
  return track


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

  # The "?" next to the title opens the help card (main.py sets HELP).
  def on_help(e):
    if HELP.get("open"):
      HELP["open"]()

  help_btn = neo_icon_button(
      _icon("QUESTION_MARK_ROUNDED", "HELP_OUTLINE"),
      "Help & shortcuts  (?)", on_click=on_help, size=34,
  )
  inner_content(help_btn).size = 18
  handles["help_button"] = help_btn

  items = [
      ft.Row(
          [
              ft.Column(
                  [
                      ft.Text(
                          title, size=24, weight=ft.FontWeight.BOLD,
                          color=TEXT_PRIMARY,
                      ),
                      ft.Text(subtitle, size=14, color=TEXT_MUTED),
                  ],
                  spacing=4,
                  tight=True,
              ),
              help_btn,
          ],
          spacing=14,
          tight=True,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
      ft.Divider(height=10, color=DIVIDER),
  ]

  # Algorithm picker
  if algorithms:
    algo_row, get_algorithm = neo_chip_group(
        algorithms, on_change=on_algorithm_change
    )
    handles["get_algorithm"] = get_algorithm
    handles["algo_row"] = algo_row  # main.py remembers the choice
    items.append(algo_row)

  # Input + action buttons
  if actions:
    value_box, value_field = neo_text_field(input_hint, width=190)
    handles["value_box"] = value_box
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
    # Step back: hidden until a page supports it (see enable_step_back).
    back = neo_icon_button(ft.Icons.SKIP_PREVIOUS_ROUNDED, "Step back  (←)")
    back.visible = False
    speed_box, speed_slider = neo_slider(1, len(SPEEDS), DEFAULT_SPEED,
                                         width=160)
    speed_slider.divisions = len(SPEEDS) - 1   # whole positions only
    # (no bubble: it could only show the position, not the "2×"; the dock's
    # "Speed 2×" label shows the speed instead, see dock_page)
    handles["playback"] = {
        "play": play,
        "pause": pause,
        "step": step,
        "reset": reset,
        "back": back,
    }
    handles["speed_slider"] = speed_slider
    handles["speed_box"] = speed_box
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

# ---------------------------------------------------------
# Floating Dock layout for the topic pages
# ---------------------------------------------------------
#   top bar (main.py):  [pill]      [algorithm switcher]           [?]
#   stage (sunken):     Title  legend .............  extras | code card
#                       drawing                              | code
#                                                            | step message
#   dock (floating):    [ inputs  actions | reset pause ] (PLAY) [ step | speed ]
# ---------------------------------------------------------
# Speed: one scale for every page. The slider has 10 positions (1..10, the
# value saved in the settings); each is a speed multiplier, 1x in the
# middle. Every page says how long one step takes at 1x (its natural pace)
# and gets its delay from step_delay(), so "2x" means twice as fast as
# normal on every page.
# ---------------------------------------------------------
SPEEDS = (0.25, 0.4, 0.6, 0.8, 1, 1.5, 2, 3, 5, 8)   # slider position 1..10
DEFAULT_SPEED = 5                                    # the position of 1x


def speed_multiplier(handles):
  """The multiplier the page's Speed slider is set to (1 = normal)."""
  position = handles["speed_slider"].value or DEFAULT_SPEED
  index = max(1, min(len(SPEEDS), int(round(position)))) - 1
  return SPEEDS[index]


def step_delay(handles, seconds_at_1x):
  """Seconds between steps: the page's 1x pace, at the slider's speed."""
  return seconds_at_1x / speed_multiplier(handles)


def speed_text(multiplier):
  """0.25 -> "0.25×", 1.0 -> "1×", 1.5 -> "1.5×"."""
  return f"{multiplier:g}×"


PLAY_SIZE = 58          # the big Play button in the dock
DOCK_BUTTON = 38        # the other round buttons in the dock
DOCK_SLIDER_WIDTH = 90   # the sliders in the dock (Speed, Size, Nodes…)


# ---------------------------------------------------------
# Code zoom: the − 100% + control in the code card's header. One zoom level
# for every page (zooming on one topic zooms them all). Code panels call
# on_code_zoom(redraw) to be told, and size their text with code_zoom().
# ---------------------------------------------------------
CODE_ZOOM_LEVELS = (0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6)
CODE_ZOOM_DEFAULT = 2          # index of 1.0 (100%)
_code_zoom = {"i": CODE_ZOOM_DEFAULT, "listeners": [], "controls": []}


def code_zoom():
  """The current code zoom (1.0 = 100%)."""
  return CODE_ZOOM_LEVELS[_code_zoom["i"]]


def on_code_zoom(redraw):
  """Call redraw() whenever the code zoom changes."""
  _code_zoom["listeners"].append(redraw)


def set_code_zoom(index):
  index = max(0, min(len(CODE_ZOOM_LEVELS) - 1, index))
  if index == _code_zoom["i"]:
    return
  _code_zoom["i"] = index
  for redraw in _code_zoom["listeners"]:
    try:
      redraw()
    except Exception:
      pass   # one page failing to redraw shouldn't stop the others
  for refresh in _code_zoom["controls"]:
    refresh()


def zoom_code_by(step):
  """One step bigger (+1) or smaller (-1); used by Ctrl + / Ctrl -."""
  set_code_zoom(_code_zoom["i"] + step)


def code_zoom_control():
  """[−] 100% [+]: smaller / bigger code. Click the percentage to reset.
  The buttons fade at the smallest (80%) and largest (160%) sizes."""
  def small_button(icon, fallback, tip, step):
    btn = ft.Container(
        content=ft.Icon(_icon(icon, fallback), size=15, color=TEXT_PRIMARY),
        width=24, height=24, border_radius=12,
        alignment=ft.Alignment(0, 0), tooltip=tip,
        on_click=lambda e: set_code_zoom(_code_zoom["i"] + step),
    )
    add_press_effect(btn)
    return hand_cursor(btn)

  minus = small_button("ZOOM_OUT_ROUNDED", "REMOVE", "Smaller code  (Ctrl -)",
                       -1)
  plus = small_button("ZOOM_IN_ROUNDED", "ADD", "Bigger code  (Ctrl +)", +1)
  percent = ft.Container(
      content=ft.Text("100%", size=11.5, weight=ft.FontWeight.W_600,
                      color=TEXT_MUTED, no_wrap=True),
      width=36, alignment=ft.Alignment(0, 0),
      tooltip="Code size (click or Ctrl 0 to reset to 100%)",
      on_click=lambda e: set_code_zoom(CODE_ZOOM_DEFAULT),
  )
  hand_cursor(percent)
  track = ft.Container(
      content=ft.Row([minus, percent, plus], spacing=0, tight=True,
                     vertical_alignment=ft.CrossAxisAlignment.CENTER),
      padding=2, border_radius=14,
  )
  make_inset(track)

  def refresh():
    i = _code_zoom["i"]
    inner_content(percent).value = f"{round(code_zoom() * 100)}%"
    minus.opacity = 0.35 if i == 0 else 1
    plus.opacity = 0.35 if i == len(CODE_ZOOM_LEVELS) - 1 else 1
    _safe_update(track)

  _code_zoom["controls"].append(refresh)
  refresh()
  return track


def compact_button(btn, label=None):
  """Make a neo_button an icon-only round button (its text moves into the
  tooltip). Keeps its click handler."""
  box = btn.content.content          # hand_cursor's inner box
  row = box.content
  if len(row.controls) > 1:
    text = row.controls[-1]
    text.visible = False
    label = label or text.value
  btn.width = btn.height = DOCK_BUTTON
  btn.border_radius = DOCK_BUTTON / 2
  box.padding = None
  box.alignment = ft.Alignment(0, 0)
  tip = btn.tooltip
  btn.tooltip = f"{label}: {tip}" if label and tip else (label or tip)
  return btn


def _rule():
  return ft.Container(
      content=ft.VerticalDivider(width=1, thickness=1, color=DIVIDER),
      height=30,
  )


def enable_step_back(handles, on_back):
  """Show the Step back button (and the ← key) on a topic page.
  on_back(e) goes one step back; it may be async."""
  back = handles["playback"]["back"]
  back.on_click = on_back
  back.visible = True


def _info_chip(label, value, strong=False):
  """A small pressed-in pill: "Comparisons 12" or "Worst O(n²)"."""
  value_text = ft.Text(str(value), size=13, weight=ft.FontWeight.BOLD,
                       color=PRESSED_TEXT if strong else TEXT_PRIMARY)
  chip = ft.Container(
      content=ft.Row([ft.Text(label, size=12, color=TEXT_MUTED), value_text],
                     spacing=6, tight=True,
                     vertical_alignment=ft.CrossAxisAlignment.CENTER),
      padding=ft.Padding.symmetric(horizontal=12, vertical=6),
      border_radius=14,
  )
  make_inset(chip)
  return chip, value_text


# ---------------------------------------------------------
# "About this algorithm" card: opened by the (i) button in a topic's info
# strip. It explains the algorithm (or data structure) currently selected:
#   about = {"title": "Bubble Sort", "summary": "...",
#            "steps": ["...", ...],          How it works (numbered)
#            "example": "multi-line\ntrace",  a worked example
#            "use": "...",                   When to use it
#            "tips": ["...", ...]}           Good to know
# plus the complexity chips and their "why" note. Built fresh each time it
# opens, so it always has the current theme's colors.
# ---------------------------------------------------------
ABOUT_CARD = {"overlay": None, "page": None}
ABOUT_CARD_WIDTH = 680


def about_card_open():
  return ABOUT_CARD["overlay"] is not None


def close_about_card(e=None):
  overlay, page = ABOUT_CARD["overlay"], ABOUT_CARD["page"]
  ABOUT_CARD.update(overlay=None, page=None)
  if overlay is not None and page is not None:
    try:
      page.overlay.remove(overlay)
      page.update()
    except Exception:
      pass


def _about_section(title, body):
  return ft.Column(
      [ft.Text(title, size=11.5, weight=ft.FontWeight.BOLD, color=TEXT_MUTED,
               style=ft.TextStyle(letter_spacing=1.1)), body],
      spacing=8, tight=True)


def about_card(about, rows=(), note=None, active=None):
  """The card's content column (see ABOUT_CARD)."""
  text = dict(size=13.5, color=TEXT_PRIMARY)
  close = neo_icon_button(_icon("CLOSE_ROUNDED"), "Close  (Esc)", size=36,
                          on_click=close_about_card)
  parts = [
      ft.Row([ft.Column([ft.Text("ABOUT THIS ALGORITHM", size=11.5,
                                 weight=ft.FontWeight.BOLD,
                                 color=PRESSED_TEXT,
                                 style=ft.TextStyle(letter_spacing=1.2)),
                         ft.Text(about.get("title", ""), size=22,
                                 weight=ft.FontWeight.BOLD,
                                 color=TEXT_PRIMARY)],
                        spacing=2, tight=True, expand=True),
              ft.Container(width=CLOSE_ROOM)],   # the close button's place
             vertical_alignment=ft.CrossAxisAlignment.START),
  ]
  if about.get("summary"):
    parts.append(ft.Text(about["summary"], size=14.5, color=TEXT_PRIMARY))
  if about.get("steps"):
    parts.append(_about_section("HOW IT WORKS", ft.Column(
        [ft.Row([ft.Container(
                    content=ft.Text(str(i), size=11.5,
                                    weight=ft.FontWeight.BOLD,
                                    color=PRESSED_TEXT),
                    width=22, height=22, border_radius=11,
                    alignment=ft.Alignment(0, 0),
                    border=ft.Border.all(1.2, PRESSED_TEXT)),
                 ft.Text(step, expand=True, **text)],
                spacing=10, vertical_alignment=ft.CrossAxisAlignment.START)
         for i, step in enumerate(about["steps"], 1)],
        spacing=8, tight=True)))
  if about.get("example"):
    example = ft.Container(
        content=ft.Text(about["example"], size=13, color=TEXT_PRIMARY,
                        font_family="Consolas", selectable=True),
        padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        border_radius=12)
    make_inset(example)
    parts.append(_about_section("EXAMPLE", ft.Row([example])))
  if rows or note:
    chips = []
    for label, value in rows:
      chip, _ = _info_chip(label, value,
                           strong=(active is None or label == active))
      chips.append(chip)
    body = ([ft.Row(chips, wrap=True, spacing=8, run_spacing=8)]
            if chips else [])
    if note:
      body.append(ft.Text(note, **text))
    parts.append(_about_section("COMPLEXITY",
                                ft.Column(body, spacing=10, tight=True)))
  if about.get("use"):
    parts.append(_about_section("WHEN TO USE IT",
                                ft.Text(about["use"], **text)))
  if about.get("tips"):
    parts.append(_about_section("GOOD TO KNOW", ft.Column(
        [ft.Row([ft.Text("•", size=14, weight=ft.FontWeight.BOLD,
                         color=PRESSED_TEXT),
                 ft.Text(tip, expand=True, **text)],
                spacing=8, vertical_alignment=ft.CrossAxisAlignment.START)
         for tip in about["tips"]],
        spacing=6, tight=True)))
  return with_close_button(
      ft.Column(parts, spacing=18, tight=True, scroll=ft.ScrollMode.AUTO),
      close)


CLOSE_ROOM = 44   # room kept at the top right of a card for its close button


def with_close_button(content, close):
  """`content` with the close button laid over its top-right corner.

  The button can't go inside the scrolling column: a scrolling area clips
  whatever is in it to its edges, which cut off the button's shadow along
  the top. Laid over it (in a stack that doesn't clip), the shadow shows in
  full, and the button stays put while the card scrolls."""
  return ft.Stack(
      [content, ft.Container(content=close, top=0, right=0)],
      clip_behavior=ft.ClipBehavior.NONE,
  )


def floating_shadow():
  """The shadow of a card floating over the dimmed page (the About and Help
  cards): a soft dark drop shadow. The raised_shadow() highlight would show
  as a glowing white rim on the dim backdrop. It is a fixed color, so it
  suits both themes."""
  return [ft.BoxShadow(blur_radius=36, spread_radius=0, color="#4D000000",
                       offset=ft.Offset(0, 14))]


def open_about_card(page, about, rows=(), note=None, active=None):
  """Show the card over the whole window (a click outside it, the x or Esc
  closes it)."""
  close_about_card()
  card = neo_card(about_card(about, rows, note, active), padding=28,
                  radius=22, width=ABOUT_CARD_WIDTH)
  card.shadow = floating_shadow()
  card.on_click = lambda e: None   # clicks on the card don't close it
  overlay = ft.Container(
      content=card, alignment=ft.Alignment(0, 0), bgcolor="#66000000",
      padding=40, left=0, top=0, right=0, bottom=0,
      on_click=close_about_card)
  ABOUT_CARD.update(overlay=overlay, page=page)
  page.overlay.append(overlay)
  page.update()


def make_info_bar(handles):
  """The strip under a topic's drawing: live counters on the left, the
  complexity of the current algorithm / operation on the right, and an (i)
  button that opens the "About this algorithm" card. Hidden until a page
  uses it.

  Adds to handles:
    set_counts({"Comparisons": 12, "Swaps": 5})   values update in place
    set_complexity([("Worst", "O(n²)"), ...], note="why...", active=None,
                   about={...})
        active: the label to emphasize (e.g. the operation that just ran)
        about:  what the (i) card explains (see ABOUT_CARD)
  """
  counters = ft.Row([], spacing=8, wrap=True, run_spacing=8)
  complexity = ft.Row([], spacing=8, wrap=True, run_spacing=8)
  info_icon = ft.Icon(_icon("INFO_OUTLINE_ROUNDED", "INFO_OUTLINE"), size=18,
                      color=TEXT_MUTED)
  info_button = ft.Container(content=info_icon, width=32, height=32,
                             border_radius=16, alignment=ft.Alignment(0, 0),
                             tooltip="About this algorithm", visible=False)
  hand_cursor(info_button)
  state = {"keys": None, "values": {}, "card": None}

  def open_card(e):
    page = getattr(e, "page", None) or getattr(e.control, "page", None)
    if state["card"] and page is not None:
      open_about_card(page, *state["card"])

  info_button.on_click = open_card

  def set_counts(counts):
    keys = tuple(counts)
    if keys != state["keys"]:
      state["keys"] = keys
      state["values"] = {}
      chips = []
      for name in keys:
        chip, value_text = _info_chip(name, counts[name])
        state["values"][name] = value_text
        chips.append(chip)
      counters.controls = chips
    else:
      for name in keys:
        state["values"][name].value = str(counts[name])
    bar.visible = True

  def set_complexity(rows, note=None, active=None, about=None):
    chips = [ft.Text("Complexity", size=12, weight=ft.FontWeight.BOLD,
                     color=TEXT_MUTED)]
    for label, value in rows:
      chip, _ = _info_chip(label, value,
                           strong=(active is None or label == active))
      if active is not None and label != active:
        chip.opacity = 0.7
      chips.append(chip)
    about = dict(about or {})
    state["card"] = ((about, list(rows), note, active)
                     if (about or note) else None)
    info_button.visible = state["card"] is not None
    if about.get("title"):
      info_button.tooltip = f"About {about['title']}"
    complexity.controls = chips + [info_button]
    bar.visible = True

  handles["set_counts"] = set_counts
  handles["set_complexity"] = set_complexity
  handles["about_card"] = lambda: state["card"]   # for the tests
  bar = ft.Column(
      [ft.Row([counters, complexity], wrap=True, spacing=16, run_spacing=8,
              alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
              vertical_alignment=ft.CrossAxisAlignment.CENTER)],
      spacing=8,
      visible=False,
  )
  return bar


def dock_page(handles, *, title, legend, code_box, splitter, lang_row,
              status, actions, link_width, header_extras=(), sliders=(),
              compact=(), subheader=None):
  """Arrange a topic page in the Floating Dock layout.

  handles        the page's handles (from build_view)
  title          the stage title text (handles["set_title"] changes it)
  legend         the legend row
  code_box, splitter, lang_row   the code panel parts
  status         the step message control (from make_status)
  actions        controls for the left of the dock (inputs, buttons)
  link_width(c)  keeps control c as wide as the code box (code.follow)
  header_extras  controls at the right of the stage header
  subheader      an optional row under the title (e.g. From / To)
  sliders        (label, slider_box) pairs for the right of the dock
  compact        buttons to show as round icons
  Returns the page column. Sets handles["dock_center"] (the algorithm
  switcher, shown in main.py's top bar)."""
  for btn in compact:
    compact_button(btn)

  # ---- stage
  title_text = ft.Text(title, size=23, weight=ft.FontWeight.BOLD,
                       color=TEXT_PRIMARY, no_wrap=True)

  def set_title(text):
    title_text.value = text
    _safe_update(title_text)

  handles["set_title"] = set_title
  # The legend sits right after the title on every page. (Sorting's legend
  # comes from build_view, which right-aligns it across the full width;
  # that pushed it onto its own line.)
  if isinstance(legend, ft.Row):
    legend.tight = True
    legend.alignment = ft.MainAxisAlignment.START
    # (Never set legend.expand here, not even to False: Flet treats any
    # value as "stretch", and stretching inside the wrapping header row
    # breaks the whole stage. It shows as a grey box.)
  header = ft.Row(
      [
          ft.Row([title_text, legend], spacing=18, wrap=True, expand=True,
                 vertical_alignment=ft.CrossAxisAlignment.CENTER),
          *header_extras,
      ],
      spacing=14,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )
  viz = handles["viz_area"]
  viz.gradient = None          # the stage itself is the sunken surface
  viz.border = None
  viz.bgcolor = None
  viz.padding = 0
  # STRETCH: the drawing area spans the stage's full width, so drawings
  # that center themselves (Stacks, Queues) end up in the middle.
  info_bar = make_info_bar(handles)
  left = ft.Column([header] + ([subheader] if subheader else [])
                   + [viz, info_bar],
                   spacing=14, expand=True,
                   horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

  code_head = ft.Row(
      [
          ft.Icon(_icon("CODE_ROUNDED", "CODE"), size=18, color=PRESSED_TEXT),
          ft.Text("Code", size=14, weight=ft.FontWeight.BOLD,
                  color=TEXT_PRIMARY),
          ft.Container(expand=True),
          code_zoom_control(),
          segmented(lang_row, small=True),
      ],
      spacing=8,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )
  head_cell = ft.Container(content=code_head)
  status_card = ft.Container(content=status, padding=12, border_radius=14)
  make_raised(status_card, 4, 8)
  link_width(head_cell)
  link_width(status_card)
  code_card = ft.Container(
      content=ft.Column([head_cell, code_box, status_card], spacing=12),
      padding=14,
      border_radius=22,
  )
  make_raised(code_card, 7, 16)
  code_box.expand = True
  stage = ft.Container(
      content=ft.Row([left, splitter, code_card], spacing=0,
                     vertical_alignment=ft.CrossAxisAlignment.STRETCH),
      padding=ft.Padding.only(left=24, top=18, right=18, bottom=18),
      border_radius=28,
      expand=True,
  )
  make_inset(stage)

  # ---- dock
  pb = handles["playback"]
  # One Play / Pause button, like a music player (see play_pause_button).
  # The page's own play and pause buttons stay in handles["playback"] (the
  # page sets their clicks, and the Space key uses them) but aren't shown.
  play = play_pause_button(handles)
  pb["play_pause"] = play
  play.width = play.height = PLAY_SIZE
  play.border_radius = PLAY_SIZE / 2
  play.border = ft.Border.all(4, BASE)     # sits in the dock like a socket
  inner_content(play).size = 28
  play.shadow = raised_shadow(5, 12)
  for key in ("reset", "pause", "step", "back"):   # smaller round buttons
    btn = pb[key]
    btn.width = btn.height = DOCK_BUTTON
    btn.border_radius = DOCK_BUTTON / 2
    inner_content(btn).size = 18
  for control in actions:                  # slimmer text boxes in the dock
    field = getattr(control, "content", None)
    if isinstance(field, ft.TextField):
      field.content_padding = ft.Padding.symmetric(horizontal=12, vertical=7)
      field.text_size = 13
  speed_slider = handles["speed_slider"]
  speed_slider.width = DOCK_SLIDER_WIDTH
  # "Speed 1×", kept in step with the slider (also when main.py restores
  # the saved speed: it calls handles["speed_changed"]).
  speed_label = ft.Text("", size=12, color=TEXT_MUTED, no_wrap=True,
                        width=66)

  def show_speed(e=None):
    text = speed_text(speed_multiplier(handles))
    speed_label.value = f"Speed {text}"
    # the bubble above the thumb while dragging, like the other dock
    # sliders, but showing the speed ("1.5×") instead of the position
    speed_slider.label = text
    _safe_update(speed_label)
    _safe_update(speed_slider)

  speed_slider.on_change = show_speed
  handles["speed_changed"] = show_speed
  show_speed()
  right_items = [pb["back"], pb["step"], _rule(), speed_label,
                 handles["speed_box"]]
  for label, box in sliders:
    # Every dock slider shows its value in a bubble while dragged, like
    # Speed (Capacity, Size, Nodes...). Needs the slider's divisions set.
    slider = box.content
    if getattr(slider, "label", None) is None:
      slider.label = "{value}"
    text = ft.Text(label, size=12, color=TEXT_MUTED)
    # (a page can hide a slider with its label, e.g. Queues' Capacity)
    handles.setdefault("slider_labels", {})[label] = text
    right_items += [text, box]

  def pill(items):
    box = ft.Container(
        content=ft.Row(items, spacing=8, tight=True,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        border_radius=28,
    )
    make_raised(box, 5, 12)
    return box

  # (a page with no inputs, like Graphs, gets no divider in front)
  left_pill = pill(list(actions) + ([_rule()] if actions else [])
                   + [pb["reset"]])
  right_pill = pill(right_items)
  dock = ft.Container(
      # wrap: on a narrow window (or with the sidebar pinned open) the
      # right pill moves under the left one instead of being cut off.
      content=ft.Row([left_pill, play, right_pill], spacing=12,
                     wrap=True, run_spacing=10,
                     alignment=ft.MainAxisAlignment.CENTER,
                     vertical_alignment=ft.CrossAxisAlignment.CENTER),
      padding=ft.Padding.only(bottom=6),   # room for the dock's shadow
  )

  # ---- top bar part: the algorithm switcher
  if "algo_row" in handles:
    handles["dock_center"] = segmented(handles["algo_row"])
  # STRETCH: the dock spans the page's full width, so its row can center
  # the controls under the stage on every page (and at every window size).
  return ft.Column([stage, dock], spacing=20, expand=True,
                   horizontal_alignment=ft.CrossAxisAlignment.STRETCH)