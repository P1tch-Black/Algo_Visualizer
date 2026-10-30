"""The live code box with a draggable divider, for topic pages.

Works like the one on the Sorting page:
  * one row per code line, each with a fixed height, so the box can scroll
    to a line by position (controls with a `key` get frozen in newer Flet,
    so keys are never used here)
  * comments are drawn in the muted color
  * the divider to the left of the box can be dragged to resize it, and
    double-clicked to reset its width

Usage:
    code = CodePanel(width=470)
    code.follow(lang_cell)            # cells that keep the box's width
    row = ft.Row([drawing, code.splitter, code.box], ...)
    code.set_code(text, comment_mark="#")
    code.highlight(5, 12)             # lines 5..12 (1-based), or code.clear()
    code.highlight_lines([5, 9])      # any set of lines
"""

import asyncio

import flet as ft

import neo_ui
from neo_ui import neo_inset

CODE_FONT = "Consolas"
ROW_HEIGHT = 22      # fixed height of each code line (used for scrolling)
SCROLL_FROM = 16     # only scroll listings longer than this many lines


def _safe_update(control):
  try:
    control.update()
  except Exception:
    pass  # the control isn't on the page yet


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


def _highlight_color():
  # theme.py swaps this when the theme changes
  return getattr(neo_ui, "HIGHLIGHT", "#EBD6CF")


class CodePanel:

  def __init__(self, width=470, min_width=260, max_width=900,
               splitter_width=16):
    self.default_width = width
    self.min_width = min_width
    self.max_width = max_width
    self.rows = []         # one Container per line
    self.code_texts = []   # the code part of each line (recolored on highlight)
    self.marks = []        # the accent bar at the left of each line
    self.active = ()       # highlighted line numbers
    self.linked = []       # cells that keep the same width as the box
    self.lines = ft.Column([], spacing=0, scroll=ft.ScrollMode.AUTO,
                           expand=True)
    self.box = neo_inset(self.lines, padding=12, width=width)
    self.splitter = self._make_splitter(splitter_width)
    self.text = ""
    self.comment_mark = None
    neo_ui.on_code_zoom(self._rezoom)   # the − / + buttons in the header

  def _row_height(self):
    return round(ROW_HEIGHT * neo_ui.code_zoom())

  def _rezoom(self):
    """Redraw the listing at the new zoom, keeping the highlight."""
    active = self.active
    self.set_code(self.text, self.comment_mark)
    self.highlight_lines(active)
    _safe_update(self.lines)

  # ------------------------------------------------------------ code text
  def _make_row(self, number, text, comment_mark):
    code, comment = text, ""
    if comment_mark:
      at = text.find(comment_mark)
      if at != -1:
        code, comment = text[:at], text[at:]
    zoom = neo_ui.code_zoom()
    code_text = ft.Text(
        code if code else " ", size=round(12.5 * zoom, 1), no_wrap=True,
        color=neo_ui.TEXT_PRIMARY, font_family=CODE_FONT,
    )
    parts = [code_text]
    if comment:
      parts.append(ft.Text(
          comment, size=round(12.5 * zoom, 1), no_wrap=True, italic=True,
          color=neo_ui.TEXT_MUTED, font_family=CODE_FONT,
      ))
    # Thin bar at the left edge; colored only on the highlighted line(s).
    mark = ft.VerticalDivider(width=3, thickness=3,
                         color=ft.Colors.TRANSPARENT)
    row = ft.Container(
        content=ft.Row(
            [
                mark,
                ft.Text(
                    str(number), width=round(26 * zoom), size=round(12 * zoom, 1),
                    color=neo_ui.TEXT_MUTED, font_family=CODE_FONT,
                    text_align=ft.TextAlign.RIGHT,
                ),
                ft.Row(parts, spacing=0, tight=True),
            ],
            spacing=10,
        ),
        padding=ft.Padding.only(left=0, right=6, top=2, bottom=2),
        border_radius=6,
        height=self._row_height(),
        alignment=ft.Alignment(-1, 0),
    )
    return row, code_text, mark

  def set_code(self, text, comment_mark=None):
    """Show a new listing (no line highlighted)."""
    self.text, self.comment_mark = text, comment_mark
    self.rows, self.code_texts, self.marks = [], [], []
    for number, line in enumerate(text.split("\n"), start=1):
      row, code_text, mark = self._make_row(number, line, comment_mark)
      self.rows.append(row)
      self.code_texts.append(code_text)
      self.marks.append(mark)
    self.lines.controls = list(self.rows)
    self.active = ()
    self._scroll_to(1)

  # ------------------------------------------------------------ highlight
  def _style(self, number, on):
    self.rows[number - 1].bgcolor = _highlight_color() if on else None
    self.code_texts[number - 1].color = (
        neo_ui.PRESSED_TEXT if on else neo_ui.TEXT_PRIMARY
    )
    self.marks[number - 1].color = (
        neo_ui.PRESSED_TEXT if on else ft.Colors.TRANSPARENT
    )

  def highlight(self, first, last=None):
    """Highlight lines first..last (1-based) and scroll them into view."""
    last = first if last is None else last
    self.highlight_lines(range(first, last + 1))

  def highlight_lines(self, numbers):
    """Highlight any set of lines (1-based), e.g. [5, 9, 10]."""
    lines = tuple(sorted(n for n in set(numbers)
                         if 1 <= n <= len(self.rows)))
    if lines == self.active:
      return
    for n in self.active:
      self._style(n, False)
    for n in lines:
      self._style(n, True)
    self.active = lines
    if lines:
      self._scroll_to(lines[0])

  def clear(self):
    for n in self.active:
      self._style(n, False)
    self.active = ()

  def _scroll_to(self, number):
    # Only scroll a long listing that is on screen: the page is built before
    # it is shown, and Flet can't scroll a control that isn't on the page.
    if len(self.rows) <= SCROLL_FROM or not _on_page(self.lines):
      return
    offset = max(0, (number - 3) * self._row_height())
    try:
      result = self.lines.scroll_to(offset=offset, duration=150)
    except Exception:
      return
    if asyncio.iscoroutine(result):  # newer Flet versions make this async
      try:
        asyncio.get_running_loop().create_task(_quietly(result))
      except RuntimeError:
        result.close()

  # -------------------------------------------------------------- divider
  def follow(self, *cells):
    """Keep these cells (e.g. the language chips) as wide as the box."""
    for cell in cells:
      cell.width = self.box.width
      self.linked.append(cell)

  def set_width(self, width):
    width = max(self.min_width, min(self.max_width, width))
    if width == self.box.width:
      return
    self.box.width = width
    for cell in self.linked:
      cell.width = width
    for control in [self.box] + self.linked:
      _safe_update(control)

  def _make_splitter(self, splitter_width):
    # A short vertical line; it uses a text-style color so the light/dark
    # theme switch recolors it.
    grip = ft.VerticalDivider(width=4, thickness=4, color=neo_ui.DIVIDER)

    def drag_amount(e):
      """Horizontal movement of a drag event (the name varies by version)."""
      for name in ("delta_x", "primary_delta"):
        value = getattr(e, name, None)
        if isinstance(value, (int, float)):
          return value
      delta = getattr(e, "local_delta", None) or getattr(e, "delta", None)
      return getattr(delta, "x", 0) or 0

    def on_drag(e):
      # Dragging right makes the code box narrower, left makes it wider.
      self.set_width(self.box.width - drag_amount(e))

    def on_double_tap(e):
      self.set_width(self.default_width)

    def on_hover(active):
      def handler(e):
        grip.color = neo_ui.PRESSED_TEXT if active else neo_ui.DIVIDER
        _safe_update(grip)
      return handler

    return ft.GestureDetector(
        content=ft.Container(
            content=ft.Container(content=grip, height=44),
            width=splitter_width,
            alignment=ft.Alignment(0, 0),
            tooltip="Drag to resize, double-click to reset",
        ),
        mouse_cursor=ft.MouseCursor.RESIZE_LEFT_RIGHT,
        drag_interval=10,
        on_horizontal_drag_update=on_drag,
        on_double_tap=on_double_tap,
        on_enter=on_hover(True),
        on_exit=on_hover(False),
    )