"""Draws the Linked List versions of the stack and the queue.

    linked stack (top to bottom):     top -> [ 7 | • ]
                                                 |
                                             [ 4 | • ] -> None
      it grows up from a fixed bottom: a new node waits above the top, in
      the place it will have; a popped one stays there, faded.

    linked queue (front to rear):     front
                                        v
                                      [ 4 | • ] -> [ 7 | • ] -> None
                                                      ^
                                                     rear
      a new node waits after the rear; a dequeued one stays in its place,
      faded, until the operation ends.

Both return (control, width, height, parts): parts maps "top" / "front" /
"pending" / "detached" (and item indexes) to the node controls, so the page
can animate them (topics/motion.py). Arrows and pointers use the same look
as the Linked List page (linked_list_draw.py).
"""

import flet as ft

try:
  import flet.canvas as cv
except Exception:  # pragma: no cover
  cv = None

import neo_ui
import palette

from .motion import DETACHED_OPACITY, DETACHED_SCALE

from .linked_list_draw import (LINK, LINK_GONE, LINK_HOT, NODE_EDGE, NODE_TEXT,
                               POINTER, _head, _node_box, _pointer)


def _paint(color, width):
  return ft.Paint(color=color, stroke_width=width,
                  style=ft.PaintingStyle.STROKE,
                  stroke_cap=ft.StrokeCap.ROUND)


def _theme():
  return "dark" if neo_ui.BASE == palette.DARK["BASE"] else "light"


def _arrow(shapes, a, b, z, hot=False, faded=False):
  if cv is None:
    return
  color = LINK_HOT if hot else (LINK_GONE if faded else LINK)
  shapes += [cv.Line(*a, *b, paint=_paint(color, 3.4 if hot else 2.2)),
             _head(a, b, color, z)]


def _none(x, y, z, align=-1):
  return ft.Container(
      left=x if align < 0 else x - z(46), top=y - z(9), width=z(46),
      height=z(18), alignment=ft.Alignment(align, 0),
      content=ft.Text("None", size=z(12), italic=True,
                      color=neo_ui.TEXT_MUTED))


def _side_pointer(shapes, text, tip_x, y, z):
  """A pointer coming from the left: "top ->" (always violet)."""
  color = POINTER[_theme()]
  tail = tip_x - z(34)
  if cv is not None:
    shapes += [cv.Line(tail, y, tip_x, y, paint=_paint(color, 2.4)),
               _head((tail, y), (tip_x, y), color, z)]
  return ft.Container(
      left=tail - z(62), top=y - z(9), width=z(60), height=z(18),
      alignment=ft.Alignment(1, 0),
      content=ft.Text(text, size=z(13), weight=ft.FontWeight.BOLD,
                      color=color, font_family="Consolas"))


# ------------------------------------------------------------ linked stack
STACK_NODE = (170, 52)
STACK_GAP = 34


def stack_size(rows, scale):
  """(width, height) of a linked stack drawing with room for `rows` nodes."""
  z = lambda size: size * scale
  return (z(110) + z(STACK_NODE[0]) + z(90),
          z(10) + rows * z(STACK_NODE[1] + STACK_GAP) + z(30))


def draw_linked_stack(values, state, colors, scale, rows=0):
  """values: bottom to top. state: the step ("pending", "linked",
  "detached", "flash", "hot"). colors: role -> color. rows: room for at
  least this many nodes (the page keeps it the same during an operation,
  so nothing jumps).

  The stack grows up from a fixed bottom: a new node waits just above the
  top, in the place it will have, and a popped node stays in its old place
  (faded) above the new top. So nothing else moves."""
  z = lambda size: size * scale
  w, h, gap = z(STACK_NODE[0]), z(STACK_NODE[1]), z(STACK_GAP)
  left = z(110)                       # room for "top ->"
  n = len(values)
  pending, detached = state.get("pending"), state.get("detached")
  flash = state.get("flash")
  hot = state.get("hot")
  rows = max(rows, n + 1, 2)
  width, height = stack_size(rows, scale)
  shapes, parts, overlays = [], {}, []
  cx = left + w - z(10)               # where the next arrows run

  def y_of(k):                        # k = index from the bottom (0)
    return z(10) + (rows - 1 - k) * (h + gap)

  # the nodes on the stack, each pointing to the one below
  for k, value in enumerate(values):
    role = flash[1] if flash and flash[0] == k else None
    box = _node_box(value, left, y_of(k), w, h, "single", colors[role],
                    thick=k == n - 1, z=z, faded=False)
    parts[k] = box
    overlays.append(box)
    if k:
      _arrow(shapes, (cx, y_of(k) + h), (cx, y_of(k - 1)), z)
    else:
      _arrow(shapes, (cx, y_of(0) + h), (cx, y_of(0) + h + z(22)), z)
      overlays.append(_none(cx + z(6), y_of(0) + h + z(22), z))

  # a node above the top: being pushed (pending) or just popped (detached).
  # On an empty stack a new node waits one row up, above "top -> None".
  above = pending if pending is not None else detached
  if above is not None:
    k = n if n else 1
    role = "push" if pending is not None else "pop"
    box = _node_box(above, left, y_of(k), w, h, "single", colors[role],
                    thick=False, z=z, faded=detached is not None)
    parts["pending" if pending is not None else "detached"] = box
    if detached is not None:
      box.scale, box.opacity = DETACHED_SCALE, DETACHED_OPACITY
    overlays.append(box)
    if detached is not None or state.get("linked"):
      if n:
        _arrow(shapes, (cx, y_of(k) + h), (cx, y_of(n - 1)), z,
               hot=hot == "pending", faded=detached is not None)
      else:
        _arrow(shapes, (cx, y_of(k) + h), (cx, y_of(k) + h + z(22)), z,
               hot=hot == "pending")
        overlays.append(_none(cx + z(6), y_of(k) + h + z(22), z))
    else:
      overlays.append(ft.Container(
          left=left + w + z(8), top=y_of(k) + h / 2 - z(9), width=z(90),
          height=z(18), alignment=ft.Alignment(-1, 0),
          content=ft.Text("next = None", size=z(11.5), italic=True,
                          color=neo_ui.TEXT_MUTED)))

  # the top pointer
  y = y_of(max(n - 1, 0)) + h / 2
  overlays.append(_side_pointer(shapes, "top", left, y, z))
  if not n:
    overlays.append(_none(left + z(4), y, z))
  return _stack(shapes, overlays, width, height), width, height, parts


# ------------------------------------------------------------ linked queue
QUEUE_NODE = (96, 52)
QUEUE_GAP = 52
QUEUE_WAIT = 36    # a new node waits this far past the rear's "None"


def queue_size(cols, scale):
  """(width, height) of a linked queue drawing with room for `cols` nodes."""
  z = lambda size: size * scale
  return (z(20) + cols * z(QUEUE_NODE[0] + QUEUE_GAP) + z(40),
          z(46) + z(QUEUE_NODE[1]) + z(54))


def draw_linked_queue(values, state, colors, scale, cols=0):
  """values: front to rear. state: the step ("pending", "linked",
  "detached", "marks", "hot"). colors: role -> color. cols: room for at
  least this many nodes (kept the same during an operation).

  Nodes keep their places during an operation: a new node waits past the
  rear, and a dequeued node stays where it was (faded), with the rest of
  the queue still behind it."""
  z = lambda size: size * scale
  w, h, gap = z(QUEUE_NODE[0]), z(QUEUE_NODE[1]), z(QUEUE_GAP)
  pending, detached = state.get("pending"), state.get("detached")
  marks, hot = state.get("marks") or {}, state.get("hot")
  slot = w + gap
  first_x = z(20)
  y = z(46)                           # room for "front" above
  n = len(values)
  shift = 1 if detached is not None else 0   # the dequeued node's place
  shapes, parts, overlays = [], {}, []

  def x_of(i):                        # the place of value i
    return first_x + (i + shift) * slot

  # a new node waits a little past the rear's "None" (past the
  # "front = None" labels when the queue is empty)
  wait_x = x_of(max(n, 1)) + z(QUEUE_WAIT)
  right = x_of(n - 1) + w + z(70) if n else x_of(0) + z(160)
  if pending is not None:
    right = max(right, wait_x + w + z(54))
  base_w, height = queue_size(cols, scale)
  width = max(base_w, right + z(10))

  ym = y + h / 2
  for i, value in enumerate(values):
    box = _node_box(value, x_of(i), y, w, h, "single",
                    colors[marks.get(i)], thick=i == 0, z=z, faded=False)
    parts[i] = box
    overlays.append(box)
    start = (x_of(i) + w - z(10), ym)
    if i + 1 < n:
      _arrow(shapes, start, (x_of(i + 1), ym), z)
    elif pending is not None and state.get("linked"):
      _arrow(shapes, start, (wait_x, ym), z, hot=hot == "pending")
    else:
      _arrow(shapes, start, (start[0] + z(30), ym), z)
      overlays.append(_none(start[0] + z(34), ym, z))

  if pending is not None:
    box = _node_box(pending, wait_x, y, w, h, "single", colors["new"],
                    thick=False, z=z, faded=False)
    parts["pending"] = box
    overlays.append(box)
    overlays.append(_none(wait_x + w + z(4), ym, z))    # its next is None
    if cv is not None:
      _arrow(shapes, (wait_x + w - z(10), ym), (wait_x + w + z(2), ym), z)
  if detached is not None:
    box = _node_box(detached, first_x, y, w, h, "single", colors["remove"],
                    thick=False, z=z, faded=True)
    parts["detached"] = box
    box.scale, box.opacity = DETACHED_SCALE, DETACHED_OPACITY
    overlays.append(box)
    if n:
      _arrow(shapes, (first_x + w - z(10), ym), (x_of(0), ym), z,
             faded=True)

  # front (above) and rear (below)
  theme = _theme()
  if n:
    tip, name = _pointer("front", x_of(0) + w / 2, y - z(2), z, False)
    shapes += tip
    overlays.append(name)
    tip, name = _pointer("rear", x_of(n - 1) + w / 2, y + h + z(2), z, False,
                         up=True)
    shapes += tip
    overlays.append(name)
  else:
    for label, ty in (("front", y + h * 0.28), ("rear", y + h * 0.72)):
      overlays.append(ft.Container(
          left=x_of(0) - z(10), top=ty - z(9), width=z(160), height=z(18),
          alignment=ft.Alignment(-1, 0),
          content=ft.Text(f"{label} = None", size=z(13),
                          weight=ft.FontWeight.BOLD, font_family="Consolas",
                          color=POINTER[theme])))
  return _stack(shapes, overlays, width, height), width, height, parts


def _stack(shapes, overlays, width, height):
  return ft.Stack(
      ([cv.Canvas(shapes=shapes, left=0, top=0, width=width, height=height)]
       if cv is not None else []) + overlays,
      width=width, height=height)
