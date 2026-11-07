"""Draws a linked list from a pointer snapshot (a "scene").

The Linked List page calls draw() after every step. A scene says where
every node's next (and prev) points, where head and tail point, and which
pointer variables (prev, current, tail, new_node) are on which node; see
linked_list_logic._Scene. Every arrow is drawn from those pointers, so when
a step re-points one link, its arrow moves:

    insert:  the new node appears under the gap, then its next arrow, then
             prev's arrow swings down to it
    delete:  prev's arrow curves past the node being deleted, which fades

Layout, per row of nodes (top to bottom):
    pointer badges (prev, current...)     HEAD / TAIL labels     [index]
    the nodes, with arrows between them
    a lane below for the new node, bypass curves and the circular wrap
"""

import math

import flet as ft

try:
  import flet.canvas as cv
except Exception:  # pragma: no cover
  cv = None

import neo_ui
import palette
from neo_ui import STATE_COLORS

from . import linked_list_logic as logic

# Nodes are pastel in both themes, so their text and outline stay dark.
NODE_TEXT = neo_ui.INK_ON_PASTEL
NODE_EDGE = neo_ui.PASTEL_EDGE
VISITED = "#F6E7C1"
ROLE_COLORS = {
    None: STATE_COLORS["default"],
    "visited": VISITED,
    "current": STATE_COLORS["comparing"],
    "found": STATE_COLORS["sorted"],
    "new": STATE_COLORS["sorted"],
    "delete": STATE_COLORS["swapping"],
}
# Arrows (fixed colors that read on both themes' stage).
LINK = neo_ui.LINE_GREY
LINK_HOT = "#D9A53A"          # the pointer this step just set
LINK_GONE = "#809A9088"       # links of a node being deleted (faded)
# Pointer variables (prev, current...): a name with an arrow, in the
# theme's purple (palette.POINTER).
POINTER = palette.POINTER
BADGE = POINTER["light"]   # (the legend's color for them)

# Sizes before scaling (see draw's `scale`).
NODE_W = {"single": 78, "double": 100, "circular": 78}
NODE_H = 44
GAP = 46            # space between two nodes (the arrow)
BADGE_LANE = 38     # pointer variables: the name, and an arrow down to the node
POINTER_ARROW = 18  # the length of that arrow
LABEL_LANE = 16     # HEAD / TAIL
INDEX_LANE = 15     # [i]
BELOW_LANE = 78     # during an operation: new node, bypass curves
REST_LANE = {"single": 26, "double": 26, "circular": 34}   # at rest
MIN_FIT_SCALE = 0.8   # how far a list may shrink to stay on one row
WRAP_LANE = 14        # the circular wrap runs this far under the nodes
END_ROOM = 64       # right of the last node: "-> None"
START_ROOM = 64     # left of a doubly list's first node: "None <-"


def _role(marks, node):
  return ROLE_COLORS.get(marks.get(node), ROLE_COLORS[None])


def draw(scene, mode, marks, scale, room_w, language="Python", busy=False):
  """The drawing as (control, width, height). room_w: the width there is,
  in pixels (the nodes wrap onto more rows when they don't fit). busy:
  an operation is running, so leave room below the nodes for the new
  node and the bypass curves (for the whole operation, so the drawing
  doesn't jump between steps)."""
  values = scene["values"]
  n = len(values)
  # Shrink a little (down to MIN_FIT_SCALE) if that keeps the list on one
  # row: one row is much easier to follow than arrows between rows.
  one_row = ((START_ROOM if mode == "double" else 8) + n * NODE_W[mode]
             + max(0, n - 1) * GAP + END_ROOM)
  if n and one_row * scale > room_w and one_row * MIN_FIT_SCALE <= room_w:
    scale = room_w / one_row * 0.995   # (a hair under, so rounding
                                       # can't push the last node off)
  z = lambda size: size * scale
  w, h, gap = z(NODE_W[mode]), z(NODE_H), z(GAP)
  left_room = z(START_ROOM) if mode == "double" else z(8)
  # (the pointer lane is only needed while an operation runs)
  top = z((BADGE_LANE if busy else 6) + LABEL_LANE + INDEX_LANE)
  below = z(BELOW_LANE if busy else REST_LANE[mode])
  row_h = top + h + below
  cols = max(1, int((room_w - left_room - z(END_ROOM) + gap) / (w + gap)
                    + 1e-6))
  cols = min(cols, max(1, n))

  pos = {}   # node -> (x, y) of its top-left corner
  for i in range(n):
    r, c = divmod(i, cols)
    pos[i] = (left_room + c * (w + gap), r * row_h + top)
  rows = max(1, -(-n // cols))
  new = scene.get("new")
  if new is not None:
    pos["new"] = _new_node_place(new["gap"], n, pos, w, h, gap, left_room,
                                 top, z)
  width = max([x for x, _ in pos.values()] + [left_room]) + w + z(END_ROOM)
  # (room for the waiting new node and the badge under it)
  height = max([rows * row_h] + [y + h + z(BADGE_LANE) + z(8)
                                 for _x, y in pos.values()])

  hot = {tuple(x) for x in scene.get("hot", [])}
  gone = set(scene.get("gone", []))
  shapes, overlays = [], []

  # ---- arrows
  def mid(node):
    x, y = pos[node]
    return x, y + h / 2

  for node in pos:
    for kind in ("next", "prev"):
      links = scene["next"] if kind == "next" else scene["prev"]
      if node not in links:
        continue
      target = links[node]
      color, width_px = LINK, 2.2
      if (node, kind) in hot:
        color, width_px = LINK_HOT, 3.6
      elif node in gone:
        color = LINK_GONE
      shapes += _arrow(node, target, kind, pos, mode, w, h, z, color,
                       width_px, overlays)

  # ---- nodes
  pointers = scene.get("pointers", {})
  badge_hot = {name for name, kind in hot if kind == "ptr"}
  labels = {}
  if scene.get("head") is not None:
    labels.setdefault(scene["head"], []).append("HEAD")
  if mode == "double" and scene.get("tail") is not None:
    labels.setdefault(scene["tail"], []).append("TAIL")
  on_node = {}
  for name, node in pointers.items():
    if node is not None and node in pos:
      on_node.setdefault(node, []).append(name)

  nodes = []
  for node, (x, y) in pos.items():
    value = new["value"] if node == "new" else values[node]
    nodes.append(_node_box(value, x, y, w, h, mode, _role(marks, node),
                           thick=node == scene.get("head"), z=z,
                           faded=node in gone))
    above = y - z(INDEX_LANE)
    if node != "new":
      nodes.append(ft.Container(
          left=x, top=above, width=w, height=z(INDEX_LANE),
          alignment=ft.Alignment(0, 0),
          content=ft.Text(f"[{node}]", size=z(10.5), color=neo_ui.TEXT_MUTED)))
    if node in labels:
      head_hot = any(k in ("head", "tail") for _n, k in hot
                     if _n is None)
      nodes.append(ft.Container(
          left=x - z(10), top=above - z(LABEL_LANE), width=w + z(20),
          height=z(LABEL_LANE), alignment=ft.Alignment(0, 1),
          content=ft.Text(" · ".join(labels[node]), size=z(11),
                          weight=ft.FontWeight.BOLD,
                          color=LINK_HOT if head_hot else neo_ui.PRESSED_TEXT)))
    if node in on_node:
      names = [_label(nm, language, mode) for nm in on_node[node]]
      is_hot = any(nm in badge_hot for nm in on_node[node])
      # The name with an arrow pointing down at the node (just above its
      # HEAD / TAIL label, if it has one). The new node waits under the
      # row, so its pointer sits under it, pointing up.
      if node == "new" and n:
        tip, up = y + h + z(3), True
      else:
        tip = above - (z(LABEL_LANE) if node in labels else 0) - z(1)
        up = False
      arrow, name = _pointer(" · ".join(names), x + w / 2, tip, z, is_hot, up)
      shapes += arrow
      nodes.append(name)

  stack = ft.Stack(
      ([cv.Canvas(shapes=shapes, left=0, top=0, width=width, height=height)]
       if cv is not None else []) + overlays + nodes,
      width=width, height=height)
  return stack, width, height


def _new_node_place(gap_at, n, pos, w, h, gap, left_room, top, z):
  """Where the new node waits before it is linked in: under the gap it
  goes into (the very first node of an empty list sits in the row)."""
  if n == 0:
    return left_room, top
  if gap_at == 0:
    x, y = pos[0]
  elif gap_at >= n:
    x, y = pos[n - 1]
    x += (w + gap) / 2
  else:
    (x1, y1), (x2, y2) = pos[gap_at - 1], pos[gap_at]
    x, y = ((x1 + x2) / 2, y1) if y1 == y2 else (x2, y2)
  return x, y + h + z(26)


def _label(name, language, mode):
  """The variable as the selected language's code names it."""
  if name == "new_node" and language in ("C++", "Java"):
    return "newNode"
  return name


def _pointer(text, cx, tip, z, hot, up=False):
  """A pointer variable: its name, and an arrow from the name to the node
  (the arrow's tip at `tip`). Always violet, also in the step it moves."""
  theme = "dark" if neo_ui.BASE == palette.DARK["BASE"] else "light"
  color = POINTER[theme]
  length = z(POINTER_ARROW)
  tail = tip + length if up else tip - length
  arrow = []
  if cv is not None:
    paint = ft.Paint(color=color, stroke_width=2.4,
                     style=ft.PaintingStyle.STROKE,
                     stroke_cap=ft.StrokeCap.ROUND)
    arrow = [cv.Line(cx, tail, cx, tip, paint=paint),
             _head((cx, tail), (cx, tip), color, z)]
  height = z(16)
  name = ft.Container(
      left=cx - z(70), top=tail + z(1) if up else tail - height - z(1),
      width=z(140), height=height, alignment=ft.Alignment(0, 0),
      content=ft.Text(text, size=z(12), weight=ft.FontWeight.BOLD,
                      color=color, no_wrap=True, font_family="Consolas"))
  return arrow, name


def _node_box(value, x, y, w, h, mode, color, thick, z, faded):
  dot = lambda: ft.Container(
      width=z(20), alignment=ft.Alignment(0, 0),
      content=ft.Container(width=z(7), height=z(7), border_radius=z(4),
                           bgcolor=NODE_TEXT))
  line = lambda: ft.Container(width=1.5, bgcolor=NODE_EDGE)
  data = ft.Container(
      content=ft.Text(logic.shorten(value), size=z(15),
                      weight=ft.FontWeight.BOLD, color=NODE_TEXT, no_wrap=True),
      expand=True, alignment=ft.Alignment(0, 0))
  cells = [data, line(), dot()]          # [ data | next ]
  if mode == "double":
    cells = [dot(), line()] + cells      # [ prev | data | next ]
  return ft.Container(
      content=ft.Row(cells, spacing=0,
                     vertical_alignment=ft.CrossAxisAlignment.STRETCH),
      left=x, top=y, width=w, height=h, bgcolor=color,
      border_radius=z(8), border=ft.Border.all(2.4 if thick else 1.5,
                                               NODE_EDGE),
      opacity=0.45 if faded else 1)


# ---------------------------------------------------------------- arrows
def _arrow(node, target, kind, pos, mode, w, h, z, color, width_px,
           overlays):
  """One pointer as canvas shapes. Doubly lists draw next a little above
  the middle and prev a little below, so both directions show."""
  if cv is None:
    return []
  x, y = pos[node]
  dy = 0 if mode != "double" else (-z(7) if kind == "next" else z(7))
  ym = y + h / 2 + dy
  paint = ft.Paint(color=color, stroke_width=width_px,
                   style=ft.PaintingStyle.STROKE,
                   stroke_cap=ft.StrokeCap.ROUND,
                   stroke_join=ft.StrokeJoin.ROUND)
  start = (x + w - z(10), ym) if kind == "next" else (x + z(10), ym)

  if target is None:   # "-> None" (or "None <-" for prev)
    beside = (node + 1 if kind == "next" else node - 1) if node != "new" else None
    if beside in pos and pos[beside][1] == y:
      # A node still sits right there (it is being deleted): bend the arrow
      # down under the gap, so "None" doesn't land on that node.
      gap_x = x + w + (pos[beside][0] - x - w) / 2 if kind == "next" else \
          pos[beside][0] + w + (x - pos[beside][0] - w) / 2
      end = (gap_x, y + h + z(30))
      overlays.append(ft.Container(
          left=gap_x - z(22), top=end[1] + z(2), width=z(44), height=z(16),
          alignment=ft.Alignment(0, -1),
          content=ft.Text("None", size=z(11.5), italic=True,
                          color=neo_ui.TEXT_MUTED)))
      pts = [start, (gap_x, ym), end]
      return _polyline(pts, paint, color, z)
    if kind == "next":
      end = (x + w + z(22), ym)
      overlays.append(_null_text(end[0] + z(3), ym, z, right=True))
    else:
      end = (x - z(22), ym)
      overlays.append(_null_text(end[0] - z(3), ym, z, right=False))
    return [cv.Line(*start, *end, paint=paint), _head(start, end, color, z)]

  tx, ty = pos[target]
  tym = ty + h / 2 + dy
  if kind == "next":
    adjacent = (node != "new" and target != "new" and target == node + 1
                and ty == y)
    end_left = (tx, tym)
    if adjacent:
      return [cv.Line(*start, *end_left, paint=paint),
              _head(start, end_left, color, z)]
  else:
    adjacent = (node != "new" and target != "new" and target == node - 1
                and ty == y)
    end_right = (tx + w, tym)
    if adjacent:
      return [cv.Line(*start, *end_right, paint=paint),
              _head(start, end_right, color, z)]

  if node == "new" or target == "new":
    # to or from the new node waiting below: a straight slanted arrow
    if kind == "next":
      end = ((tx, tym) if target != "new" or tx > x + w
             else (tx + w * 0.3, ty))
      if target != "new" and ty < y:          # up from the new node
        end = (tx + w * 0.3, ty + h)
    else:
      end = (tx + w, tym) if target != "new" else (tx + w * 0.7, ty)
      if target != "new" and ty < y:
        end = (tx + w * 0.7, ty + h)
    if target == node:                        # points to itself
      return _loop_back(start, (tx, tym), y + h + z(22), z, paint, color)
    return [cv.Line(*start, *end, paint=paint), _head(start, end, color, z)]

  forward = (target > node) if kind == "next" else (target < node)
  if forward and ty == y:
    # skips one or more nodes (prev.next = prev.next.next): curve below
    s = (start[0], y + h) if kind == "next" else (start[0], y + h)
    e = (tx + w * (0.3 if kind == "next" else 0.7), ty + h)
    # (prev curves a little deeper, so a doubly list's two bypasses show)
    control = ((s[0] + e[0]) / 2, y + h + z(48 if kind == "next" else 66))
    path = cv.Path([cv.Path.MoveTo(*s), cv.Path.QuadraticTo(*control, *e)],
                   paint=paint)
    return [path, _head(control, e, color, z)]
  if forward:
    # to the next row (next) or back to the row above (prev), through the
    # gap between the two rows; prev runs a little lower so both show
    lane = (min(y, ty) + h + z(REST_LANE["single"]) * 0.45
            + (z(8) if kind == "prev" else 0))
    entry = (tx, tym) if kind == "next" else (tx + w, tym)
    side = entry[0] - z(16) if kind == "next" else entry[0] + z(16)
    pts = [start, (start[0] + z(18) * (1 if kind == "next" else -1), ym),
           (start[0] + z(18) * (1 if kind == "next" else -1), lane),
           (side, lane), (side, tym), entry]
    return _polyline(pts, paint, color, z)
  # back to an earlier node (circular: the tail to the head)
  entry = (tx, tym)
  return _loop_back(start, entry, max(y, ty) + h + z(WRAP_LANE), z,
                    paint, color)


def _loop_back(start, entry, lane, z, paint, color):
  pts = [start, (start[0] + z(20), start[1]), (start[0] + z(20), lane),
         (entry[0] - z(20), lane), (entry[0] - z(20), entry[1]), entry]
  return _polyline(pts, paint, color, z)


def _polyline(pts, paint, color, z):
  elements = [cv.Path.MoveTo(*pts[0])] + [cv.Path.LineTo(*p) for p in pts[1:]]
  return [cv.Path(elements, paint=paint), _head(pts[-2], pts[-1], color, z)]


def _head(frm, to, color, z):
  """A filled arrowhead at `to`, pointing away from `frm`."""
  angle = math.atan2(to[1] - frm[1], to[0] - frm[0])
  size = z(8)
  left = (to[0] - size * math.cos(angle - 0.45),
          to[1] - size * math.sin(angle - 0.45))
  right = (to[0] - size * math.cos(angle + 0.45),
           to[1] - size * math.sin(angle + 0.45))
  return cv.Path([cv.Path.MoveTo(*to), cv.Path.LineTo(*left),
                  cv.Path.LineTo(*right), cv.Path.Close()],
                 paint=ft.Paint(color=color, style=ft.PaintingStyle.FILL))


def _null_text(x, ym, z, right):
  width = z(40)
  return ft.Container(
      left=x if right else x - width, top=ym - z(9), width=width,
      height=z(18), alignment=ft.Alignment(-1 if right else 1, 0),
      content=ft.Text("None", size=z(11.5), italic=True,
                      color=neo_ui.TEXT_MUTED))


def plain_scene(values, mode):
  """The scene of a list at rest (no operation running)."""
  n = len(values)
  return {
      "values": list(values), "new": None,
      "next": {i: (i + 1 if i < n - 1 else (0 if mode == "circular" else None))
               for i in range(n)},
      "prev": ({i: (i - 1 if i else None) for i in range(n)}
               if mode == "double" else {}),
      "head": 0 if n else None,
      "tail": (n - 1 if n else None) if mode == "double" else None,
      "pointers": {}, "gone": [], "hot": [], "loop": None,
  }
