"""Light / dark themes for AlgoLens, plus the sun/moon toggle switch.

How it works: every control in the app was built with the light colors, so
switching themes walks through all of them and swaps each light color for
its dark twin (and back). The neo_ui palette variables are swapped too, so
anything styled later (hover, pressed-in items, selected chips) follows the
current theme.

To tweak a color, edit LIGHT or DARK below. Each role is used like this:
    BASE            page and card background
    SHADOW_DARK     the shadow on the bottom-right of raised items
    SHADOW_LIGHT    the highlight on the top-left of raised items
    TEXT_PRIMARY    main text            TEXT_MUTED   secondary text
    DIVIDER         thin lines           PRESSED_TEXT text of selected items
    NAV_ICON        sidebar icons        CARD_ICON    Home card icons
    INSET_A/B       pressed-in fill (dark corner / light corner)
    INSET_BORDER    pressed-in outline   PILL         (old switch track, unused)
    HIGHLIGHT       the active line in the live code panel (Sorting page)
    ACCENT          play button, sliders and other highlighted controls
"""

import flet as ft

import neo_ui

LIGHT = dict(
    BASE="#EFE9E0",
    SHADOW_DARK="#CDC1AF",
    SHADOW_LIGHT="#FDFCFA",
    TEXT_PRIMARY="#3A3430",
    TEXT_MUTED="#6F655C",
    DIVIDER="#DED4C6",
    PRESSED_TEXT="#801414",
    NAV_ICON="#5A524C",
    CARD_ICON="#801414",
    INSET_A="#E2D9CB",
    INSET_B="#F7F2EA",
    INSET_BORDER="#DCD2C3",
    HIGHLIGHT="#EBD6CF",
    ACCENT="#801414",
    PILL="#C4BAAB",
)

DARK = dict(
    BASE="#2A2724",
    SHADOW_DARK="#1A1816",
    SHADOW_LIGHT="#38342F",
    TEXT_PRIMARY="#EDE6DC",
    TEXT_MUTED="#A39A8F",
    DIVIDER="#3D3935",
    # Red text and icons in dark mode (selected chips, highlighted code,
    # complexity values, job titles, card icons...): a brighter red, because
    # the sidebar maroon is hard to see on the dark background.
    PRESSED_TEXT="#D21404",
    NAV_ICON="#CFC6BA",
    CARD_ICON="#D21404",      # Home/About icons (same red as the text)
    INSET_A="#211F1C",
    INSET_B="#2F2B28",
    INSET_BORDER="#3A3631",
    HIGHLIGHT="#4A3634",
    ACCENT="#801414",         # play, sliders, hero: the sidebar maroon (was #C04848)
    PILL="#1D1B19",
)

# Which roles count as text-like colors, surfaces, and shadows.
_COLOR_ROLES = (
    "TEXT_PRIMARY", "TEXT_MUTED", "DIVIDER", "PRESSED_TEXT",
    "NAV_ICON", "CARD_ICON",
)
_SURFACE_ROLES = (
    "BASE", "INSET_A", "INSET_B", "INSET_BORDER", "HIGHLIGHT", "ACCENT",
)
_SHADOW_ROLES = ("BASE", "SHADOW_DARK", "SHADOW_LIGHT")

_state = {"mode": "light"}

# The accent (play button, sliders) lives here. Setting it on neo_ui at import
# time means every control built afterwards uses it, with no neo_ui edit.
neo_ui.ACCENT = LIGHT["ACCENT"]


def current_mode():
  return _state["mode"]


def _table(roles, src, dst):
  return {src[r].lower(): dst[r] for r in roles}


def _swap(value, table):
  if isinstance(value, str):
    return table.get(value.lower(), value)
  return value


def _text_table(color_map, src, dst):
  """Like color_map, but red text follows PRESSED_TEXT. In light mode red
  text and icons share one maroon, and the plain table sends that maroon to
  CARD_ICON's dark value (maroon icons); text gets the brighter red."""
  table = dict(color_map)
  table[src["PRESSED_TEXT"].lower()] = dst["PRESSED_TEXT"]
  return table


def _recolor_node(node, color_map, surface_map, shadow_map, text_map=None):
  # Plain color properties (text uses its own table, see _text_table)
  is_text = isinstance(node, ft.Text) and text_map is not None
  for attr in ("color", "inactive_color"):
    old = getattr(node, attr, None)
    new = _swap(old, text_map if is_text else color_map)
    if new != old:
      setattr(node, attr, new)

  old = getattr(node, "bgcolor", None)
  new = _swap(old, surface_map)
  if new != old:
    node.bgcolor = new

  # Slider colors use the accent
  for attr in ("active_color", "thumb_color"):
    old = getattr(node, attr, None)
    new = _swap(old, surface_map)
    if new != old:
      setattr(node, attr, new)

  # Gradient (pressed-in fill)
  grad = getattr(node, "gradient", None)
  if grad is not None and getattr(grad, "colors", None):
    swapped = [_swap(c, surface_map) for c in grad.colors]
    if swapped != list(grad.colors):
      node.gradient = ft.LinearGradient(
          begin=grad.begin, end=grad.end, colors=swapped
      )

  # Border (pressed-in outline)
  border = getattr(node, "border", None)
  side = getattr(border, "top", None) if border is not None else None
  if side is not None:
    old = getattr(side, "color", None)
    new = _swap(old, surface_map)
    if new != old:
      node.border = ft.Border.all(getattr(side, "width", 1), new)

  # Shadows
  shadows = getattr(node, "shadow", None)
  if shadows:
    items = shadows if isinstance(shadows, (list, tuple)) else [shadows]
    rebuilt, changed = [], False
    for s in items:
      new = _swap(s.color, shadow_map)
      if new != s.color:
        changed = True
      rebuilt.append(
          ft.BoxShadow(
              blur_radius=s.blur_radius,
              spread_radius=s.spread_radius,
              color=new,
              offset=s.offset,
          )
      )
    if changed:
      node.shadow = rebuilt

  # Placeholder text in input fields
  hint = getattr(node, "hint_style", None)
  if hint is not None and getattr(hint, "color", None) is not None:
    new = _swap(hint.color, color_map)
    if new != hint.color:
      node.hint_style = ft.TextStyle(color=new, size=hint.size)


def _recolor_tree(roots, color_map, surface_map, shadow_map, text_map=None):
  seen = set()
  stack = list(roots)
  while stack:
    node = stack.pop()
    if node is None or isinstance(node, (str, int, float)):
      continue
    if id(node) in seen:
      continue
    seen.add(id(node))
    try:
      _recolor_node(node, color_map, surface_map, shadow_map, text_map)
    except Exception:
      pass  # never let one odd control break the whole switch
    content = getattr(node, "content", None)
    if content is not None:
      stack.append(content)
    children = getattr(node, "controls", None)
    if children:
      stack.extend(children)


def apply_theme(mode, page, roots):
  """Switch the whole app to "light" or "dark".
  roots: every top-level control to recolor (including pages that aren't
  currently shown, so they're already correct when you open them)."""
  if mode == _state["mode"]:
    return
  src, dst = (LIGHT, DARK) if mode == "dark" else (DARK, LIGHT)

  color_map = _table(_COLOR_ROLES, src, dst)
  surface_map = _table(_SURFACE_ROLES, src, dst)
  shadow_map = _table(_SHADOW_ROLES, src, dst)

  # 1) neo_ui palette: used by anything styled after the switch.
  for role in (
      "BASE", "SHADOW_DARK", "SHADOW_LIGHT", "TEXT_PRIMARY", "TEXT_MUTED",
      "DIVIDER", "PRESSED_TEXT", "NAV_ICON", "INSET_BORDER", "HIGHLIGHT",
      "ACCENT",
  ):
    setattr(neo_ui, role, dst[role])
  neo_ui.INSET_GRADIENT = [dst["INSET_A"], dst["INSET_B"]]

  # 2) Everything that already exists.
  _recolor_tree(roots, color_map, surface_map, shadow_map,
                _text_table(color_map, src, dst))

  page.bgcolor = dst["BASE"]
  _state["mode"] = mode
  page.update()


def match_theme(roots):
  """Recolor controls created after a theme switch (e.g. a page that is
  built the first time it is opened) so they match the current theme.
  Doesn't update the page; the caller does that."""
  if _state["mode"] != "dark":
    return  # everything is built with the light colors already
  color_map = _table(_COLOR_ROLES, LIGHT, DARK)
  _recolor_tree(
      roots,
      color_map,
      _table(_SURFACE_ROLES, LIGHT, DARK),
      _table(_SHADOW_ROLES, LIGHT, DARK),
      _text_table(color_map, LIGHT, DARK),
  )


# ---------------------------------------------------------
# Sun / moon toggle switch
# ---------------------------------------------------------
def build_theme_switch(on_toggle, dark=False):
  """A neomorphic switch: a pressed-in track with a raised knob.
  The knob carries the current mode's icon (sun or moon) and slides to the
  other side; the empty side shows the other mode's icon, faded.
  on_toggle(is_dark) is called when it is clicked.
  Returns (control, set_dark)."""
  width, height, pad = 64, 34, 4
  knob_size = height - 2 * pad
  slide = ft.Animation(260, ft.AnimationCurve.EASE_IN_OUT)

  def icon_for(is_dark):
    return ft.Icons.DARK_MODE_ROUNDED if is_dark else ft.Icons.LIGHT_MODE_ROUNDED

  # The faded icon on the empty side of the track.
  hint_icon = ft.Icon(icon_for(True), size=15, color=neo_ui.TEXT_MUTED)
  hint_layer = ft.Container(
      content=hint_icon,
      width=width,
      height=height,
      padding=ft.Padding.symmetric(horizontal=10),
  )
  # The raised knob, with the current mode's icon.
  knob_icon = ft.Icon(icon_for(False), size=16, color=neo_ui.PRESSED_TEXT)
  knob = ft.Container(
      content=knob_icon,
      width=knob_size,
      height=knob_size,
      border_radius=knob_size / 2,
      alignment=ft.Alignment(0, 0),
      bgcolor=neo_ui.BASE,
      shadow=neo_ui.raised_shadow(2, 5),
  )
  knob_layer = ft.Container(
      content=knob,
      width=width,
      height=height,
      padding=pad,
      animate=slide,
  )
  pill = ft.Container(
      width=width,
      height=height,
      border_radius=height / 2,
      tooltip="Light / dark mode",
      content=ft.Stack([hint_layer, knob_layer], width=width, height=height),
  )
  neo_ui.make_inset(pill)  # pressed-in track, like the text boxes
  neo_ui.hand_cursor(pill)

  def set_picture(icon_control, value):
    if hasattr(icon_control, "icon"):  # newer Flet
      icon_control.icon = value
    else:
      icon_control.name = value

  def paint(is_dark):
    # Only positions and pictures change here; colors follow the theme
    # switch itself (apply_theme recolors everything).
    knob_layer.alignment = ft.Alignment(1 if is_dark else -1, 0)
    hint_layer.alignment = ft.Alignment(-1 if is_dark else 1, 0)
    set_picture(knob_icon, icon_for(is_dark))
    set_picture(hint_icon, icon_for(not is_dark))

  is_dark_now = {"v": dark}
  paint(dark)

  def set_dark(value):
    is_dark_now["v"] = value
    paint(value)
    pill.update()

  def on_click(e):
    set_dark(not is_dark_now["v"])
    on_toggle(is_dark_now["v"])

  pill.on_click = on_click
  return pill, set_dark