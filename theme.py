"""Light / dark mode for AlgoLens.

How it works: every control in the app was built with the light colors, so
switching themes walks through all of them and swaps each light color for
its dark twin (and back). The neo_ui palette variables are swapped too, so
anything styled later (hover, pressed-in items, selected chips) follows the
current theme.

The colors themselves (LIGHT, DARK and the fixed ones) are in palette.py.
"""

import flet as ft

import neo_ui
from palette import DARK, LIGHT, POINTER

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


def _table(roles, src, dst):
  return {src[r].lower(): dst[r] for r in roles}


def _with_fixed(color_map, src):
  """Add the colors that have a light and a dark version outside the
  palette roles (the pointer purple)."""
  to_dark = src is LIGHT
  table = dict(color_map)
  a, b = (POINTER["light"], POINTER["dark"]) if to_dark else (
      POINTER["dark"], POINTER["light"])
  table[a.lower()] = b
  return table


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

  color_map = _with_fixed(_table(_COLOR_ROLES, src, dst), src)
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
  color_map = _with_fixed(_table(_COLOR_ROLES, LIGHT, DARK), LIGHT)
  _recolor_tree(
      roots,
      color_map,
      _table(_SURFACE_ROLES, LIGHT, DARK),
      _table(_SHADOW_ROLES, LIGHT, DARK),
      _text_table(color_map, LIGHT, DARK),
  )
