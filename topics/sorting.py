"""Sorting page: the visualization, the live code panel, and the controls.

All the sorting logic lives in sorting_logic.py. This file only draws things
and connects the buttons to that logic.

Layout (built on top of the standard build_view page):
    title ............................................ legend
    algorithm chips + value field + Create/Random | language chips
    [ bars canvas ................................ | live code box ]
    playback bar: Play Pause Step Reset  status  Speed  Size
"""

import asyncio
import math
import time

import flet as ft

import neo_ui
import palette
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_slider

from . import motion
from . import sorting_logic as logic
from .code_panel import CodePanel

NAME = "Sorting"
ICON = ft.Icons.SORT_ROUNDED

CONFIG = dict(
    title="Sorting Algorithms",
    subtitle="Bubble, Selection, Insertion, Merge, Counting & Radix, Quick",
    placeholder="Interactive sorting bars will be drawn here.",
    algorithms=[
        "Bubble", "Selection", "Insertion", "Merge",
        "Counting", "Radix", "Quick",
    ],
    actions=[
        ("Create", ft.Icons.ADD_ROUNDED,
         "Use the numbers you typed  (Enter)"),
        ("Random", ft.Icons.SHUFFLE_ROUNDED, "Make a random array"),
    ],
    input_hint="e.g. 5, 3, 8, 1",
    legend=["default", "comparing", "swapping", "sorted"],
)

CODE_PANEL_WIDTH = 470      # starting width of the code box (drag to change)
CODE_PANEL_MIN_WIDTH = 260  # narrowest the code box can be dragged
CODE_PANEL_MAX_WIDTH = 900  # widest the code box can be dragged
SPLITTER_WIDTH = 16         # the draggable gap between the bars and the code
DEFAULT_SIZE = 25
MAX_STEPS_PER_FRAME = 8     # most sorting steps drawn as one frame at top speed
STEP_SECONDS = 0.09         # one step at 1x speed
# Above this many bars, a number laid out sideways is wider than its bar, so
# the digits are stacked top to bottom instead (185 -> 1 / 8 / 5).
STACK_FROM = 30
# Value text inside the bars. The bars are pastel in both themes, so the text
# stays dark in both (this color isn't in the theme palette on purpose).
BAR_LABEL_COLOR = neo_ui.INK_ON_PASTEL

# Under the bars: each bar's index, and the pointers of the step (i, j,
# min_idx...) as a small arrow up to the bar with the name under it, in the
# same purple as the other pages' pointers. Their names come from the code.
POINTER_COLOR = palette.POINTER["light"]   # theme.py swaps it for dark
# The row's height: three lines (index, arrow, name) of about 1.45x the
# font size each, plus a little room, so even the biggest names fit.
POINTER_LINES, POINTER_PAD = 3 * 1.45, 10

# Moving bars: a swap or a shift slides the bars to their new places, a
# value written from elsewhere (Merge Sort) drops in. The slide lasts a
# bit longer than one step (SLIDE_STEPS steps), up to SLIDE_MS; at speeds
# where that is under MIN_SLIDE_MS, bars just jump.
SLIDE_STEPS, SLIDE_MS, MIN_SLIDE_MS = 1.6, 280, 60


def _pointer_font(n):
  """Pointer names are a little smaller than the bar numbers."""
  return 15 if n <= 12 else 14 if n <= 20 else 13 if n <= 25 else 12


def _label_size(n):
  """Bigger numbers when there are fewer (wider) bars."""
  if n <= 8:
    return 18
  if n <= 15:
    return 15
  if n <= 22:
    return 13
  if n <= 30:
    return 11
  if n <= 45:
    return 10
  return 9


# Radix Sort marks the digit of the current pass inside each number: that
# digit is deep maroon, extra bold, a little bigger and underlined, and the
# other digits fade to half strength. (The bars are pastel in both themes,
# so these fixed colors read in light and dark mode.)
DIGIT_COLOR = palette.MAROON_FIXED
DIGIT_GROW = 1.2                 # the marked digit's size, times the label's
OTHER_DIGITS = "#802B2622"       # INK_ON_PASTEL at 50%


def _set_bar_label(label, value, place=None, stacked=False):
  """Write a bar's number. With `place` (1, 10, 100...), the digit in that
  place is marked (see DIGIT_COLOR) so you can see which digit is being
  sorted. A number too short to have that digit gets a marked leading 0
  (9 in the tens pass shows as 09: it goes to bucket 0). With `stacked`,
  the digits go top to bottom (for thin bars)."""
  if label is None:
    return
  digits = str(value)
  sep = "\n" if stacked else ""
  if not place or value is None or digits.startswith("-"):
    label.spans = None
    label.value = sep.join(digits)
    return
  width = len(str(place))            # 10 -> the 2nd digit from the right
  if len(digits) < width:
    digits = digits.zfill(width)     # 9 -> "09" in the tens pass
  pos = len(digits) - width
  size = label.size or 14
  label.value = ""
  spans = []
  for k, ch in enumerate(digits):
    text = ch + (sep if k < len(digits) - 1 else "")
    if k == pos:
      style = ft.TextStyle(
          color=DIGIT_COLOR, weight=ft.FontWeight.W_900,
          size=round(size * DIGIT_GROW, 1),
          decoration=ft.TextDecoration.UNDERLINE,
          decoration_color=DIGIT_COLOR, decoration_thickness=2.2)
    else:
      style = ft.TextStyle(color=OTHER_DIGITS)
    spans.append(ft.TextSpan(text, style=style))
  label.spans = spans


def _strip_height(n, digits=1):
  """Height of the fixed strip at the bottom of each bar that holds its
  number. Every bar gets the same strip, so even a value of 1 has room for
  its label and the bars still compare correctly. Stacked numbers need one
  line per digit."""
  size = _label_size(n)
  if n > STACK_FROM:
    return digits * round(size * 1.35) + 10
  return size + 12


def _corners(top):
  """Round only the top (or only the bottom) corners of a bar part, so the
  body and the label strip join into one smooth bar."""
  try:
    if top:
      return ft.BorderRadius.only(top_left=4, top_right=4)
    return ft.BorderRadius.only(bottom_left=4, bottom_right=4)
  except Exception:
    return 0  # older Flet: square corners, still one solid bar


def _flex(amount):
  """Flex weight for a bar part. 0 is passed as False (not expanded)."""
  return amount if amount > 0 else False


def build(page):
  st = dict(
      arr=[], original=[],
      gen=None, running=False, token=0, done=False,
      pair=None, swap=False, sorted_from=None, sorted_to=None, marks={}, lift=None, extra=None,
      step=None,
      algo="Bubble", lang="Python", size=DEFAULT_SIZE,
      taken=0,       # steps shown so far in this run (for Step back)
      pointers={},   # this step's pointers: {name: index}
      moving=False,  # True while advance() draws a step: bars may slide
      counts={},     # live counters, e.g. {"Comparisons": 12, "Swaps": 5}
  )
  bars = dict(spacers=[], labels=[], rects=[], strips=[], gaps=[], shown=[],
              colors=[], bodies=[], ptr_cells=[], ptr_names=[], spacing=3,
              top=1, lift=0, base=0, place=None, stacked=False,
              strip_h=0)
  # Extra panels for Counting Sort (count array + output array).
  extra_ui = dict(count_box=None, count_cells=[], output_box=None,
                  out_cols=[], out_shown=[], out_colors=[],
                  input_title=None, input_default="")
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status("Press Play to start", max_lines=1)

  def say_step(state):
    # Each algorithm writes its own status text into state["message"].
    say(state.get("message") or "Sorting...")

  # -------------------------------------------------------------- live code
  # The shared code box (code_panel.py, like every other page): one row per
  # line, the highlight, the code zoom and the draggable divider.
  code = CodePanel(width=CODE_PANEL_WIDTH, min_width=CODE_PANEL_MIN_WIDTH,
                   max_width=CODE_PANEL_MAX_WIDTH,
                   splitter_width=SPLITTER_WIDTH)

  def algo_info():
    return logic.ALGORITHMS.get(st["algo"])

  def render_code():
    info = algo_info()
    if info:
      text, _ = info["code"][st["lang"]]
    else:
      text = f"// Code for {st['algo']} sort\n// isn't connected yet."
    code.set_code(text)
    set_step(st["step"])

  def lines_for(step):
    """The code line(s) to highlight for a step, as a tuple of numbers.

    A line map is either a list (line_map[step - 1]) or a dict
    ({step: line}). A line can also be a (first, last) range, for steps
    that span several lines (e.g. copying an array in C)."""
    info = algo_info()
    if not step or not info:
      return ()
    _, line_map = info["code"][st["lang"]]
    if isinstance(line_map, dict):
      target = line_map.get(step)
    else:
      target = line_map[step - 1] if 0 < step <= len(line_map) else None
    if target is None:
      return ()
    if isinstance(target, tuple):
      first, last = target
      lines = range(first, last + 1)
    else:
      lines = (target,)
    return tuple(n for n in lines if 1 <= n <= len(code.rows))

  def set_step(step):
    """Highlight the line(s) of code for this logical step (None = none).
    The code box scrolls long listings (like Merge Sort) to the line."""
    st["step"] = step
    lines = lines_for(step)
    if lines:
      code.highlight_lines(lines)
    else:
      code.clear()

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language

  # ------------------------------------------------------------------- bars
  # Each bar is a column of three flexible parts, top to bottom:
  #   spacer (empty) | the colored bar | a gap under it
  # The gap is only used to "lift" a bar off the floor (Insertion Sort holds
  # its key above an empty slot). Algorithms that lift reserve LIFT_SHARE of
  # the height for it, so lifted and normal bars keep the same scale.
  LIFT_SHARE = 0.12

  def color_for(i):
    if st["done"]:
      return STATE_COLORS["sorted"]
    if i in st["marks"]:
      return STATE_COLORS[st["marks"][i]]
    if st["sorted_from"] is not None and i >= st["sorted_from"]:
      return STATE_COLORS["sorted"]
    if st["sorted_to"] is not None and i < st["sorted_to"]:
      return STATE_COLORS["sorted"]
    if st["pair"] and i in st["pair"]:
      return STATE_COLORS["swapping" if st["swap"] else "comparing"]
    return STATE_COLORS["default"]

  def lift_units():
    info = algo_info()
    if not info or not info.get("lift"):
      return 0
    return max(1, round(bars["top"] * LIFT_SHARE))

  def shown(i):
    """(value to draw, lifted?) for bar i."""
    lift = st["lift"]
    if lift and lift["index"] == i:
      return lift["value"], True
    return st["arr"][i], False

  def shape_bar(i, value, lifted):
    top, extra = bars["top"], bars["lift"]
    bars["spacers"][i].expand = _flex(top - value + (0 if lifted else extra))
    bars["rects"][i].expand = _flex(value + bars["base"])
    gap = bars["gaps"][i]
    if lifted:
      gap.expand = _flex(extra)
      gap.height = None
      gap.content = ft.Container(  # small marker for the empty slot
          height=4, border_radius=2, bgcolor=STATE_COLORS["default"],
      )
    else:
      gap.expand = False
      gap.height = 0
      gap.content = None
    _set_bar_label(bars["labels"][i], value, bars["place"], bars["stacked"])

  class _Cell:
    """One bar's index and pointer names (under the bar)."""

    def __init__(self, i, n):
      font = _pointer_font(n)
      self.arrow = ft.Text("\u25B2", size=font - 1, color=POINTER_COLOR,
                           visible=False)
      self.names = ft.Text("", size=font, weight=ft.FontWeight.BOLD,
                           color=POINTER_COLOR, font_family="Consolas",
                           no_wrap=True, text_align=ft.TextAlign.CENTER,
                           overflow=ft.TextOverflow.VISIBLE)
      self.container = ft.Container(
          height=round(font * POINTER_LINES + POINTER_PAD),
          padding=ft.Padding.only(top=3),
          alignment=ft.Alignment(0, -1),
          content=ft.Column(
              [ft.Text(str(i), size=font - 1, color=neo_ui.TEXT_MUTED),
               self.arrow, self.names],
              spacing=0, tight=True,
              horizontal_alignment=ft.CrossAxisAlignment.CENTER))

  def show_pointers():
    """Write each bar's pointer names ("i", "j", "i, j"...)."""
    at = {}
    for name, index in (st["pointers"] or {}).items():
      at.setdefault(index, []).append(name)
    for i, cell in enumerate(bars["ptr_cells"]):
      names = ", ".join(at.get(i, []))
      if names == bars["ptr_names"][i]:
        continue
      bars["ptr_names"][i] = names
      cell.names.value = names
      cell.arrow.visible = bool(names)

  def slide_ms():
    ms = min(SLIDE_MS, delay_seconds() * 1000 * SLIDE_STEPS)
    return int(ms) if ms >= MIN_SLIDE_MS else 0

  def bar_step():
    """How far one bar is from the next, in bar widths (an offset of 1
    moves a bar by its own width; bars also have a gap between them)."""
    n = max(1, len(st["arr"]))
    win_w = max(getattr(page, "width", None)
                or getattr(page.window, "width", None) or 0, 1150)
    code_w = code.box.width if isinstance(getattr(code.box, "width", None),
                                          (int, float)) else CODE_PANEL_WIDTH
    row_w = max(200, win_w - 100 - code_w - SPLITTER_WIDTH - 60)
    gap = bars["spacing"]
    width = max(1.0, (row_w - gap * (n - 1)) / n)
    return 1 + gap / width

  def animate_moves(old, new):
    """Slide the bars that moved; drop in the ones written from elsewhere.
    old / new: the (value, lifted) of each bar before and after the step."""
    ms = slide_ms()
    if not ms or uses_counting_view():
      return
    changed = [i for i in range(len(new)) if old[i] != new[i]]
    if not changed or len(changed) > 6:   # (a step moves one or two bars)
      return
    free = set(changed)
    unit = bar_step()
    for c in changed:
      sources = [x for x in free if x != c and old[x] == new[c]]
      if sources:
        src = min(sources, key=lambda x: abs(x - c))
        free.discard(src)
        motion.slide(page, bars["bodies"][c], (src - c) * unit, 0, ms=ms)
      elif old[c][0] != new[c][0]:      # a new value: it drops in
        motion.enter(page, bars["bodies"][c], 0, -0.12, ms=ms)

  def rebuild_bars():
    arr = st["arr"]
    n = len(arr)
    show_labels = n > 0
    for key in ("spacers", "labels", "rects", "strips", "gaps", "shown",
                "colors", "bodies", "ptr_cells", "ptr_names"):
      bars[key] = []
    bars["stacked"] = n > STACK_FROM
    digits = max(len(str(v)) for v in arr) if arr else 1
    strip_h = _strip_height(n, digits)
    bars["strip_h"] = strip_h
    bars["top"] = max(arr) if arr else 1
    bars["base"] = 1 if arr and min(arr) == 0 else 0  # keeps 0 visible
    bars["place"] = (st["extra"] or {}).get("digit") if uses_counting_view() else None
    bars["lift"] = lift_units()
    columns = []
    for i in range(n):
      label = None
      if show_labels:
        label = ft.Text(
            "",
            size=_label_size(n),
            weight=ft.FontWeight.BOLD,
            color=BAR_LABEL_COLOR,
            no_wrap=True,
            text_align=ft.TextAlign.CENTER,
        )
      spacer = ft.Container()
      # The bar is two parts with the same color: a body that grows with the
      # value, and a fixed strip at the bottom that holds the number.
      rect = ft.Container(
          bgcolor=STATE_COLORS["default"],
          border_radius=_corners(top=True) if strip_h else 4,
          animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
      )
      strip = ft.Container(
          content=label,
          height=strip_h,
          bgcolor=STATE_COLORS["default"],
          border_radius=_corners(top=False),
          alignment=ft.Alignment(0, 0),
      )
      gap = ft.Container(alignment=ft.Alignment(0, 1))
      # the bar itself (it slides when it moves, see animate_moves) ...
      body = ft.Column(
          [spacer, rect, strip, gap], spacing=0, expand=True,
          horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
      )
      bars["bodies"].append(body)
      if uses_counting_view():   # (its own panels show the indexes)
        columns.append(body)
      else:                      # ... and, under it, its index and pointers
        cell = _Cell(i, n)
        bars["ptr_cells"].append(cell)
        bars["ptr_names"].append("")
        columns.append(ft.Column(
            [body, cell.container], spacing=0, expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
      bars["spacers"].append(spacer)
      bars["labels"].append(label)
      bars["rects"].append(rect)
      bars["strips"].append(strip)
      bars["gaps"].append(gap)
      bars["colors"].append(STATE_COLORS["default"])
      value, lifted = shown(i)
      bars["shown"].append((value, lifted))
      shape_bar(i, value, lifted)
    bars["spacing"] = 3 if n <= 30 else 1
    show_pointers()
    bar_row = ft.Row(
        columns,
        spacing=bars["spacing"],
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        expand=True,
    )
    handles["viz_area"].alignment = None
    # Flet skips setting a property to a value equal to the one it has, and
    # a new row of the same numbers compares equal to the old one: the old
    # (no longer painted) bars would stay on screen. Clear it first.
    handles["viz_area"].content = None
    if uses_counting_view():
      handles["viz_area"].content = counting_layout(bar_row)
    else:
      handles["viz_area"].content = bar_row

  # ------------------------------------------- Counting Sort's extra panels
  # The visualization box is split into three sections:
  #   Input array (the normal bars) | Count array (cells) | Output array (bars)
  COUNT_ROW_HEIGHT = 64

  def uses_counting_view():
    info = algo_info()
    return bool(info and info.get("view") == "counting")

  def section_title(text):
    return ft.Text(text, size=12, weight=ft.FontWeight.BOLD,
                   color=neo_ui.TEXT_MUTED)

  def placeholder(text):
    return ft.Container(
        content=ft.Text(text, size=12, italic=True, color=neo_ui.TEXT_MUTED),
        alignment=ft.Alignment(-1, 0),
    )

  def counting_layout(bar_row):
    titles = (algo_info() or {}).get("titles") or (
        "Input array (arr)", "Count array (index = value)", "Output array")
    extra_ui["input_default"] = titles[0]
    extra_ui["input_title"] = section_title(titles[0])
    extra_ui["count_box"] = ft.Container(
        height=COUNT_ROW_HEIGHT, content=placeholder("(not created yet)"),
    )
    extra_ui["output_box"] = ft.Container(
        expand=2, content=placeholder("(not created yet)"),
    )
    extra_ui["count_cells"] = []
    extra_ui["out_cols"] = []
    return ft.Column(
        [
            extra_ui["input_title"],
            ft.Container(content=bar_row, expand=3),
            section_title(titles[1]),
            extra_ui["count_box"],
            section_title(titles[2]),
            extra_ui["output_box"],
        ],
        spacing=6,
        expand=True,
    )

  def build_count_cells(size):
    caption = (algo_info() or {}).get("count_caption", "{i}")
    cells = []
    for index in range(size):
      value_text = ft.Text("0", size=15, weight=ft.FontWeight.BOLD,
                           color=BAR_LABEL_COLOR)
      index_text = ft.Text(caption.format(i=index), size=10,
                           color=BAR_LABEL_COLOR)
      cell = ft.Container(
          content=ft.Column(
              [value_text, index_text], spacing=0, tight=True,
              horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          ),
          bgcolor=STATE_COLORS["default"],
          border_radius=6,
          alignment=ft.Alignment(0, 0),
          expand=True,
      )
      cells.append((cell, value_text))
    extra_ui["count_cells"] = cells
    extra_ui["count_box"].content = ft.Row(
        [c for c, _ in cells], spacing=3,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    )

  def build_output_bars(n):
    cols = []
    for _ in range(n):
      label = ft.Text("", size=_label_size(n), weight=ft.FontWeight.BOLD,
                      color=BAR_LABEL_COLOR, no_wrap=True,
                      text_align=ft.TextAlign.CENTER)
      spacer = ft.Container(expand=1)
      rect = ft.Container(
          bgcolor=STATE_COLORS["default"], height=0,
          border_radius=_corners(top=True) if label else 4,
      )
      strip = ft.Container(
          content=label, bgcolor=STATE_COLORS["default"], height=4,
          border_radius=_corners(top=False), alignment=ft.Alignment(0, 0),
      )
      cols.append((ft.Column([spacer, rect, strip], spacing=0, expand=True,
                             horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                   spacer, rect, strip, label))
    extra_ui["out_cols"] = cols
    extra_ui["out_shown"] = [object()] * n   # force the first paint
    extra_ui["out_colors"] = [None] * n
    extra_ui["output_box"].content = ft.Row(
        [c for c, *_ in cols], spacing=3 if n <= 30 else 1,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    )

  def paint_counting():
    extra = st["extra"] or {}
    title = extra.get("title") or extra_ui["input_default"]
    if extra_ui["input_title"] is not None:
      extra_ui["input_title"].value = title
    count = extra.get("count")
    if count is None:
      if extra_ui["count_cells"]:
        extra_ui["count_cells"] = []
        extra_ui["count_box"].content = placeholder("(not created yet)")
    else:
      if len(extra_ui["count_cells"]) != len(count):
        build_count_cells(len(count))
      active = extra.get("count_idx")
      for index, (cell, value_text) in enumerate(extra_ui["count_cells"]):
        value_text.value = str(count[index])
        color = STATE_COLORS["active" if index == active else "default"]
        if cell.bgcolor != color:
          cell.bgcolor = color

    output = extra.get("output")
    if output is None:
      if extra_ui["out_cols"]:
        extra_ui["out_cols"] = []
        extra_ui["output_box"].content = placeholder("(not created yet)")
      return
    if len(extra_ui["out_cols"]) != len(output):
      build_output_bars(len(output))
    top, base = bars["top"], bars["base"]
    out_marks = extra.get("out_marks") or {}
    strip_h = bars.get("strip_h", _strip_height(len(output)))
    for i, value in enumerate(output):
      _, spacer, rect, strip, label = extra_ui["out_cols"][i]
      if extra_ui["out_shown"][i] != value:
        extra_ui["out_shown"][i] = value
        if value is None:  # empty slot: a thin line on the floor
          spacer.expand = 1
          rect.expand = False
          rect.height = 0
          strip.height = 4
          if label is not None:
            label.spans = None
            label.value = ""
        else:
          spacer.expand = _flex(top - value)
          rect.expand = _flex(value + base)
          rect.height = None
          strip.height = strip_h
          _set_bar_label(label, value, bars["place"], bars["stacked"])
      if st["done"] and value is not None:
        color = STATE_COLORS["sorted"]
      else:
        color = STATE_COLORS[out_marks.get(i, "default")]
      if extra_ui["out_colors"][i] != color:
        extra_ui["out_colors"][i] = color
        rect.bgcolor = color
        strip.bgcolor = color

  def paint():
    """Update only what changed: bar heights, value labels and colors."""
    place = (st["extra"] or {}).get("digit") if uses_counting_view() else None
    if place != bars["place"]:
      bars["place"] = place
      for i, (value, _) in enumerate(bars["shown"]):
        _set_bar_label(bars["labels"][i], value, place, bars["stacked"])
      extra_ui["out_shown"] = [object()] * len(extra_ui["out_shown"])
    old = list(bars["shown"])
    for i in range(len(st["arr"])):
      now = shown(i)
      if bars["shown"][i] != now:
        bars["shown"][i] = now
        shape_bar(i, *now)
      color = color_for(i)
      if bars["colors"][i] != color:
        bars["colors"][i] = color
        bars["rects"][i].bgcolor = color
        bars["strips"][i].bgcolor = color
    show_pointers()
    if st["moving"]:
      animate_moves(old, bars["shown"])
    if uses_counting_view():
      paint_counting()

  # ------------------------------------------------------------ array state
  def clear_run_state():
    st["step"] = None
    st["gen"] = None
    st["taken"] = 0
    st["counts"] = logic.empty_counts(algo_info())
    st["done"] = False
    st["pair"] = None
    st["swap"] = False
    st["sorted_from"] = None
    st["sorted_to"] = None
    st["marks"] = {}
    st["pointers"] = {}
    st["lift"] = None
    st["extra"] = None

  def stop():
    st["running"] = False
    st["token"] += 1

  def new_array(values):
    stop()
    st["arr"] = list(values)
    st["original"] = list(values)
    clear_run_state()
    rebuild_bars()
    set_step(None)
    show_counts()
    say("Press Play to start")

  def reset_array():
    stop()
    st["arr"][:] = st["original"]
    clear_run_state()
    set_step(None)
    paint()
    show_counts()
    say("Press Play to start")

  # --------------------------------------------------------------- playback
  def delay_seconds():
    # Sorting has many small steps, so 1x is quick (see neo_ui.SPEEDS).
    return neo_ui.step_delay(handles, STEP_SECONDS)

  def supported():
    if algo_info():
      return True
    say(f"{st['algo']} sort isn't connected yet", "error")
    page.update()
    return False

  def finish():
    stop()
    st["done"] = True
    st["pair"] = None
    st["swap"] = False
    st["marks"] = {}
    st["pointers"] = {}
    st["lift"] = None
    st["gen"] = None
    if st["extra"]:
      st["extra"]["count_idx"] = None
      st["extra"]["out_marks"] = {}
      st["extra"]["digit"] = None
      st["extra"]["title"] = None
    set_step(None)
    paint()
    show_counts()
    say("Sorted!", "success")

  # ------------------------------------------------------ learning extras
  def show_counts():
    if "set_counts" in handles and st["counts"]:
      handles["set_counts"](st["counts"])

  def show_complexity():
    if "set_complexity" in handles:
      rows, why = logic.complexity_rows(algo_info())
      if rows:
        handles["set_complexity"](rows, note=why,
                                  about=(algo_info() or {}).get("about"))

  def advance():
    """Run one step of the algorithm. Returns False when it has finished."""
    if st["gen"] is None:
      st["gen"] = algo_info()["steps"](st["arr"])
    try:
      step, state = next(st["gen"])
    except StopIteration:
      finish()
      return False
    st["taken"] += 1
    logic.count_step(algo_info(), st["counts"], step, state)
    st["moving"] = True    # only real steps slide bars (not step back)
    try:
      show_state(step, state)
    finally:
      st["moving"] = False
    return True

  def show_state(step, state):
    """Draw one step: colors, code line, status text and counters."""
    st["pair"] = state.get("pair")
    st["swap"] = state.get("swap", False)
    st["sorted_from"] = state.get("sorted_from")
    st["sorted_to"] = state.get("sorted_to")
    st["marks"] = dict(state.get("marks") or {})
    st["pointers"] = dict(state.get("pointers") or {})
    lift = state.get("lift")
    st["lift"] = dict(lift) if lift else None
    if uses_counting_view():
      st["extra"] = {
          "count": state.get("count"),
          "count_idx": state.get("count_idx"),
          "output": state.get("output"),
          "out_marks": dict(state.get("out_marks") or {}),
          "digit": state.get("digit"),     # Radix: place being sorted
          "title": state.get("title"),     # Radix: e.g. "Pass 2: tens digit"
      }
    set_step(step)
    say_step(state)
    paint()
    show_counts()

  def step_back():
    """Go back one step. A generator can't run backwards, so the run is
    replayed from the original array up to the step before (without
    drawing), then that step is drawn. Counts come out the same too.
    After the run has finished ("Sorted!"), going back shows its last step
    first (the finished view isn't one of the algorithm's steps)."""
    target = st["taken"] if st["done"] else st["taken"] - 1
    if target < 0 or not algo_info():
      say("Already at the start. Press Play or Step to begin.")
      return
    st["arr"][:] = st["original"]
    clear_run_state()
    info = algo_info()
    gen = info["steps"](st["arr"])
    last = None
    for _ in range(target):
      step, state = next(gen)
      logic.count_step(info, st["counts"], step, state)
      last = (step, state)
    st["gen"] = gen
    st["taken"] = target
    if last:
      show_state(*last)
    else:
      st["gen"] = None   # back at the very start: Play begins a fresh run
      set_step(None)
      paint()
      show_counts()
      say("Back at the start")

  def on_back(e):
    if not supported():
      return
    stop()
    step_back()
    page.update()

  async def on_play(e):
    if st["running"] or not supported():
      return
    if st["done"]:
      reset_array()  # replay from the original order
    st["running"] = True
    st["token"] += 1
    token = st["token"]
    # At high speeds, drawing a frame can take longer than the pause between
    # steps. Then several steps are done per frame, so the speed you pick is
    # the speed you get (up to MAX_STEPS_PER_FRAME).
    batch = 1
    while st["running"] and st["token"] == token:
      started = time.perf_counter()
      finished = False
      for _ in range(batch):
        if not advance():
          finished = True
          break
      page.update()
      if finished:
        break
      delay = delay_seconds()
      spent = time.perf_counter() - started
      batch = max(1, min(MAX_STEPS_PER_FRAME, math.ceil(spent / delay)))
      await asyncio.sleep(max(0.0, delay * batch - spent))
    page.update()

  def on_pause(e):
    if st["running"]:
      stop()
      say("Paused")
      page.update()

  def on_step(e):
    if not supported():
      return
    stop()
    if st["done"]:
      reset_array()
    advance()
    page.update()

  def on_reset(e):
    reset_array()
    page.update()

  def value_limits():
    info = algo_info() or {}
    return info.get("values", logic.DEFAULT_VALUES)

  def random_values():
    return logic.random_array(st["size"], *value_limits()[:2])

  def on_create(e):
    low, _, high = value_limits()
    try:
      values = logic.parse_numbers(
          handles["value_field"].value or "", low=low, high=high
      )
    except ValueError as err:
      say(str(err), "error")
      neo_ui.flag_field(handles["value_field"])
      neo_ui.focus_field(handles["value_field"])
      page.update()
      return
    neo_ui.flag_field(handles["value_field"], False)
    new_array(values)
    say(f"Created an array of {len(values)} numbers. Press Play to sort it.")
    page.update()

  def on_random(e):
    new_array(random_values())
    page.update()

  def on_size(e):
    # Applies at once, even mid-run (new_array stops the run), so the bars
    # always match the slider.
    st["size"] = int(e.control.value)
    new_array(random_values())
    page.update()

  def on_algorithm(name):
    stop()
    st["algo"] = name
    if "set_title" in handles:
      handles["set_title"](f"{name} Sort")
    st["arr"][:] = st["original"]  # each algorithm starts from the same array
    clear_run_state()
    render_code()
    set_legend()
    show_complexity()
    show_counts()
    message = (
        "Press Play to start" if algo_info()
        else f"{name} sort isn't connected yet"
    )
    low, _, high = value_limits()
    if st["original"] and not all(low <= v <= high for v in st["original"]):
      # e.g. Counting Sort only takes small numbers: make a fitting array
      new_array(random_values())
      message = f"New array with values {low} to {high} for {name} sort"
    else:
      rebuild_bars()  # some algorithms need a different bar layout
      paint()
    say(message)
    page.update()

  # ------------------------------------------------------------ build the UI
  view, built = build_view(**CONFIG, on_algorithm_change=on_algorithm)
  handles.update(built)

  # Rearrange the standard page:
  #   title row:   title + subtitle ............................ legend
  #   top row:     algorithm chips + inputs  |  language chips
  #   middle row:  bars canvas               |  code box   (same height)
  #   bottom bar:  playback controls with the status text in the middle
  viz = handles["viz_area"]
  viz_index = view.controls.index(viz)
  algo_row, actions_row, legend_row = view.controls[2:viz_index]

  # 1) Legend moves up to the right end of the title row.
  view.controls[0] = ft.Row(
      [view.controls[0], legend_row],
      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )

  def legend_item(color_key, label):
    if color_key == "digit":   # Radix: a digit marked like on the bars
      sample = ft.Container(
          content=ft.Text("7", size=12, weight=ft.FontWeight.W_900,
                          color=DIGIT_COLOR,
                          style=ft.TextStyle(
                              decoration=ft.TextDecoration.UNDERLINE,
                              decoration_color=DIGIT_COLOR,
                              decoration_thickness=2)),
          width=18, height=18, border_radius=5,
          bgcolor=STATE_COLORS["default"], alignment=ft.Alignment(0, 0))
      return ft.Row([sample, ft.Text(label, size=12,
                                     color=neo_ui.TEXT_MUTED)],
                    spacing=6, tight=True)
    return ft.Row(
        [
            ft.Container(
                width=12, height=12, border_radius=6,
                # a STATE_COLORS name, or a plain color like "#821515"
                bgcolor=STATE_COLORS.get(color_key, color_key),
            ),
            ft.Text(label, size=12, color=neo_ui.TEXT_MUTED),
        ],
        spacing=6,
        tight=True,
    )

  def set_legend():
    """Show the colors used by the selected algorithm."""
    info = algo_info()
    entries = (info or {}).get("legend") or logic.DEFAULT_LEGEND
    legend_row.controls = [legend_item(k, label) for k, label in entries]

  # 2) The Size slider joins the dock (after Speed).
  size_box, size_slider = neo_slider(
      logic.MIN_SIZE, logic.MAX_SIZE, DEFAULT_SIZE, width=neo_ui.DOCK_SLIDER_WIDTH,
      on_change=on_size,
  )
  size_slider.divisions = logic.MAX_SIZE - logic.MIN_SIZE
  handles["size_slider"] = size_slider
  handles["value_field"].width = 160

  # 3) Floating Dock layout (see neo_ui.dock_page).
  buttons = handles["buttons"]
  view = neo_ui.dock_page(
      handles, title=f"{st['algo']} Sort", legend=legend_row,
      code_box=code.box, splitter=code.splitter, lang_row=lang_row,
      status=status, link_width=code.follow,
      actions=[handles["value_box"], buttons["Create"], buttons["Random"]],
      sliders=[("Size", size_box)],
      compact=[buttons["Random"]],   # Create keeps its label

  )

  # Wire the buttons to the logic.
  handles["buttons"]["Create"].on_click = on_create
  handles["value_field"].on_submit = on_create  # Enter = Create
  handles["is_running"] = lambda: st["running"]
  handles["buttons"]["Random"].on_click = on_random
  playback = handles["playback"]
  playback["play"].on_click = on_play
  playback["pause"].on_click = on_pause
  playback["step"].on_click = on_step
  playback["reset"].on_click = on_reset
  neo_ui.enable_step_back(handles, on_back)   # the ◀ button and the ← key

  # First array, code listing, legend, counters and complexity.
  new_array(logic.random_array(DEFAULT_SIZE, *logic.DEFAULT_VALUES[:2]))
  render_code()
  set_legend()
  show_complexity()
  return view, handles