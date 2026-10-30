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
from neo_ui import STATE_COLORS, build_view, neo_chip_group, neo_inset, neo_slider

from . import sorting_logic as logic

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
CODE_FONT = "Consolas"
CODE_ROW_HEIGHT = 22   # fixed height of each code line (used for scrolling)
CODE_SCROLL_FROM = 16  # only scroll listings longer than this many lines
DEFAULT_SIZE = 25
MAX_STEPS_PER_FRAME = 8     # most sorting steps drawn as one frame at top speed
# Above this many bars, a number laid out sideways is wider than its bar, so
# the digits are stacked top to bottom instead (185 -> 1 / 8 / 5).
STACK_FROM = 30
# Value text inside the bars. The bars are pastel in both themes, so the text
# stays dark in both (this color isn't in the theme palette on purpose).
BAR_LABEL_COLOR = "#2B2622"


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


# Radix Sort colors the digit of the current pass inside each number.
DIGIT_COLOR = "#977474"


def _set_bar_label(label, value, place=None, stacked=False):
  """Write a bar's number. With `place` (1, 10, 100...), the digit in that
  place is drawn in DIGIT_COLOR so you can see which digit is being sorted.
  With `stacked`, the digits go top to bottom (for thin bars)."""
  if label is None:
    return
  digits = str(value)
  sep = "\n" if stacked else ""
  pos = len(digits) - len(str(place)) if place else -1
  if pos < 0:  # no digit in that place (or no place given): plain number
    label.spans = None
    label.value = sep.join(digits)
    return
  label.value = ""
  spans = []
  for k, ch in enumerate(digits):
    text = ch + (sep if k < len(digits) - 1 else "")
    if k == pos:
      spans.append(ft.TextSpan(
          text,
          style=ft.TextStyle(color=DIGIT_COLOR, weight=ft.FontWeight.W_900),
      ))
    else:
      spans.append(ft.TextSpan(text))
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


def _on_page(control):
  """True if the control is currently shown. Newer Flet raises an error
  (instead of returning None) when a control isn't on the page yet."""
  try:
    return control.page is not None
  except Exception:
    return False


async def _quietly(coro):
  """Run a background Flet call and ignore its errors (e.g. the user
  switched to another page before the scroll finished)."""
  try:
    await coro
  except Exception:
    pass


def _safe_update(control):
  try:
    control.update()
  except Exception:
    pass  # the control isn't on the page yet


def _flex(amount):
  """Flex weight for a bar part. 0 is passed as False (not expanded)."""
  return amount if amount > 0 else False


def _highlight_color():
  # theme.py swaps this when the theme changes
  return getattr(neo_ui, "HIGHLIGHT", "#EBD6CF")


def build(page):
  st = dict(
      arr=[], original=[],
      gen=None, running=False, token=0, done=False,
      pair=None, swap=False, sorted_from=None, sorted_to=None, marks={}, lift=None, extra=None,
      step=None, line=None,
      algo="Bubble", lang="Python", size=DEFAULT_SIZE,
      taken=0,       # steps shown so far in this run (for Step back)
      counts={},     # live counters, e.g. {"Comparisons": 12, "Swaps": 5}
  )
  bars = dict(spacers=[], labels=[], rects=[], strips=[], gaps=[], shown=[],
              colors=[],
              top=1, lift=0, base=0, place=None, stacked=False,
              strip_h=0)
  # Extra panels for Counting Sort (count array + output array).
  extra_ui = dict(count_box=None, count_cells=[], output_box=None,
                  out_cols=[], out_shown=[], out_colors=[],
                  input_title=None, input_default="")
  code_rows = []
  handles = {}

  # ------------------------------------------------------------ status text
  # say(text) for normal messages, say(text, "error") for problems
  status, say = neo_ui.make_status("Press Play to start", max_lines=1)

  def say_step(state):
    # Each algorithm writes its own status text into state["message"].
    say(state.get("message") or "Sorting...")

  # -------------------------------------------------------------- live code
  code_lines = ft.Column([], spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)

  def algo_info():
    return logic.ALGORITHMS.get(st["algo"])

  def make_code_row(number, text):
    # [accent bar | line number | code]; the bar shows on the current line.
    # Sizes follow the code zoom (the − / + buttons in the code header).
    zoom = neo_ui.code_zoom()
    return ft.Container(
        content=ft.Row(
            [
                ft.VerticalDivider(width=3, thickness=3,
                                  color=ft.Colors.TRANSPARENT),
                ft.Text(
                    str(number), width=round(26 * zoom),
                    size=round(12 * zoom, 1),
                    color=neo_ui.TEXT_MUTED, font_family=CODE_FONT,
                    text_align=ft.TextAlign.RIGHT,
                ),
                ft.Text(
                    text if text else " ", size=round(12.5 * zoom, 1),
                    no_wrap=True,
                    color=neo_ui.TEXT_PRIMARY, font_family=CODE_FONT,
                ),
            ],
            spacing=10,
        ),
        padding=ft.Padding.only(left=0, right=6, top=2, bottom=2),
        border_radius=6,
        height=round(CODE_ROW_HEIGHT * zoom),
        alignment=ft.Alignment(-1, 0),
    )

  def render_code():
    info = algo_info()
    if info:
      code, _ = info["code"][st["lang"]]
      lines = code.split("\n")
    else:
      lines = [
          f"// Code for {st['algo']} sort",
          "// isn't connected yet.",
      ]
    code_rows.clear()
    code_rows.extend(make_code_row(i + 1, t) for i, t in enumerate(lines))
    code_lines.controls = list(code_rows)
    st["line"] = None
    set_step(st["step"])

  def style_line(number, active):
    row = code_rows[number - 1]
    row.bgcolor = _highlight_color() if active else None
    bar, _number, code_text = row.content.controls
    code_text.color = neo_ui.PRESSED_TEXT if active else neo_ui.TEXT_PRIMARY
    bar.color = neo_ui.PRESSED_TEXT if active else ft.Colors.TRANSPARENT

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
    return tuple(n for n in lines if 1 <= n <= len(code_rows))

  def scroll_to_line(number):
    """Keep the highlighted line in view (long listings like Merge Sort).

    Every code line has the same fixed height, so the scroll position can be
    worked out from the line number: the active line sits a few lines below
    the top of the box. Short listings fit in the box and never scroll."""
    if len(code_rows) <= CODE_SCROLL_FROM or not _on_page(code_lines):
      return
    offset = max(0, (number - 5) * round(CODE_ROW_HEIGHT * neo_ui.code_zoom()))
    try:
      result = code_lines.scroll_to(offset=offset, duration=150)
    except Exception:
      return
    if asyncio.iscoroutine(result):  # newer Flet versions make this async
      try:
        asyncio.get_running_loop().create_task(_quietly(result))
      except RuntimeError:
        result.close()

  def set_step(step):
    """Highlight the line(s) of code for this logical step (None = none)."""
    st["step"] = step
    lines = lines_for(step)
    old = st["line"] or ()
    if lines == old:
      return
    for number in old:
      style_line(number, False)
    for number in lines:
      style_line(number, True)
    st["line"] = lines or None
    if lines:
      scroll_to_line(lines[0])

  def on_language(name):
    st["lang"] = name
    render_code()
    page.update()

  def on_zoom():
    render_code()   # rebuilds the rows at the new size, keeps the line
    _safe_update(code_lines)

  neo_ui.on_code_zoom(on_zoom)

  lang_row, _get_language = neo_chip_group(
      logic.LANGUAGE_NAMES, selected=st["lang"], on_change=on_language
  )
  handles["lang_row"] = lang_row  # main.py remembers the language
  # The recessed code box. Its height comes from the row it sits in, so it
  # always matches the height of the bars canvas next to it.
  code_box = neo_inset(code_lines, padding=12, width=CODE_PANEL_WIDTH)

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

  def rebuild_bars():
    arr = st["arr"]
    n = len(arr)
    show_labels = n > 0
    for key in ("spacers", "labels", "rects", "strips", "gaps", "shown",
                "colors"):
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
      columns.append(
          ft.Column(
              [spacer, rect, strip, gap], spacing=0, expand=True,
              horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
          )
      )
      bars["spacers"].append(spacer)
      bars["labels"].append(label)
      bars["rects"].append(rect)
      bars["strips"].append(strip)
      bars["gaps"].append(gap)
      bars["colors"].append(STATE_COLORS["default"])
      value, lifted = shown(i)
      bars["shown"].append((value, lifted))
      shape_bar(i, value, lifted)
    bar_row = ft.Row(
        columns,
        spacing=3 if n <= 30 else 1,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        expand=True,
    )
    handles["viz_area"].alignment = None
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
    speed = handles["speed_slider"].value or 5
    return max(0.02, 1.0 / (speed ** 1.5))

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
        handles["set_complexity"](rows, note=why)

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
    show_state(step, state)
    return True

  def show_state(step, state):
    """Draw one step: colors, code line, status text and counters."""
    st["pair"] = state.get("pair")
    st["swap"] = state.get("swap", False)
    st["sorted_from"] = state.get("sorted_from")
    st["sorted_to"] = state.get("sorted_to")
    st["marks"] = dict(state.get("marks") or {})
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
    drawing), then that step is drawn. Counts come out the same too."""
    target = st["taken"] - 1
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
    st["size"] = int(e.control.value)
    if st["running"]:
      return  # change the size once the sort has stopped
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

  # 2) The code box can be resized with a draggable splitter (double-click
  #    to reset). Cells that must stay as wide as the box are "linked".
  linked = []

  def link_width(cell):
    cell.width = code_box.width
    linked.append(cell)

  # The grip is a short vertical line; it uses a text-style color so the
  # light/dark theme switch recolors it.
  grip = ft.VerticalDivider(width=4, thickness=4, color=neo_ui.DIVIDER)

  def set_code_width(width):
    width = max(CODE_PANEL_MIN_WIDTH, min(CODE_PANEL_MAX_WIDTH, width))
    if width == code_box.width:
      return
    code_box.width = width
    for cell in linked:
      cell.width = width
    for control in [code_box] + linked:
      _safe_update(control)

  def drag_amount(e):
    """Horizontal movement of a drag event (the name varies by Flet version)."""
    for name in ("delta_x", "primary_delta"):
      value = getattr(e, name, None)
      if isinstance(value, (int, float)):
        return value
    delta = getattr(e, "local_delta", None) or getattr(e, "delta", None)
    return getattr(delta, "x", 0) or 0

  def on_drag(e):
    # Dragging right makes the code box narrower, left makes it wider.
    set_code_width(code_box.width - drag_amount(e))

  def on_reset_width(e):
    set_code_width(CODE_PANEL_WIDTH)

  def on_grip_hover(active):
    def handler(e):
      grip.color = neo_ui.PRESSED_TEXT if active else neo_ui.DIVIDER
      _safe_update(grip)
    return handler

  splitter = ft.GestureDetector(
      content=ft.Container(
          content=ft.Container(content=grip, height=44),
          width=SPLITTER_WIDTH,
          alignment=ft.Alignment(0, 0),
          tooltip="Drag to resize, double-click to reset",
      ),
      mouse_cursor=ft.MouseCursor.RESIZE_LEFT_RIGHT,
      drag_interval=10,
      on_horizontal_drag_update=on_drag,
      on_double_tap=on_reset_width,
      on_enter=on_grip_hover(True),
      on_exit=on_grip_hover(False),
  )
  handles["code_box"] = code_box
  handles["set_code_width"] = set_code_width

  # 3) The Size slider joins the dock (after Speed).
  size_box, size_slider = neo_slider(
      logic.MIN_SIZE, logic.MAX_SIZE, DEFAULT_SIZE, width=neo_ui.DOCK_SLIDER_WIDTH,
      on_change=on_size,
  )
  size_slider.divisions = logic.MAX_SIZE - logic.MIN_SIZE
  handles["size_slider"] = size_slider
  handles["value_field"].width = 160

  # 4) Floating Dock layout (see neo_ui.dock_page).
  buttons = handles["buttons"]
  view = neo_ui.dock_page(
      handles, title=f"{st['algo']} Sort", legend=legend_row,
      code_box=code_box, splitter=splitter, lang_row=lang_row,
      status=status, link_width=link_width,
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