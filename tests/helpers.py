"""Shared tools for the tests: build pages without opening a window."""

import asyncio
import collections


class _Window:
  width = 1150
  height = 750


class FakePage:
  """Stands in for the Flet page: big enough for the layouts, and update()
  does nothing (there is no window to draw)."""
  width = 1150
  height = 750

  def __init__(self):
    self.window = _Window()
    self.overlay = []
    self.on_resize = None
    self.bgcolor = None

  def update(self, *args):
    pass

  def run_task(self, *args):
    pass


class FakeEvent:
  def __init__(self, control=None):
    self.control = control


def run(result):
  """Run a click handler's result to the end if it is async (the pages'
  pauses between steps are skipped, see no_waiting)."""
  if asyncio.iscoroutine(result):
    loop = asyncio.new_event_loop()
    try:
      loop.run_until_complete(result)
    finally:
      loop.close()


class no_waiting:
  """with no_waiting(): ... makes every asyncio.sleep instant, so playing a
  whole operation takes no time."""

  def __enter__(self):
    self._sleep = asyncio.sleep

    async def instant(seconds, *args):
      await self._sleep(0)

    asyncio.sleep = instant
    return self

  def __exit__(self, *exc):
    asyncio.sleep = self._sleep


def state_of(handles):
  """A page's private state dict (each page's is_running reads it)."""
  return handles["is_running"].__closure__[0].cell_contents


def chips(row):
  """{label: chip} of a chip row (algorithm or language picker)."""
  import neo_ui
  return {neo_ui.inner_content(c).value: c for c in row.controls}


def walk(root):
  """Every control under root (content and controls, depth first)."""
  seen, stack = set(), [root]
  while stack:
    node = stack.pop()
    if node is None or id(node) in seen or isinstance(node, (str, int, float)):
      continue
    seen.add(id(node))
    yield node
    stack.append(getattr(node, "content", None))
    stack.extend(getattr(node, "controls", None) or [])


def colors(root):
  """How often each color is used under root (text, fills, borders...)."""
  found = collections.Counter()
  for node in walk(root):
    kind = type(node).__name__
    for attr in ("color", "bgcolor", "active_color", "thumb_color"):
      value = getattr(node, attr, None)
      if isinstance(value, str):
        found[f"{kind}.{attr}={value.upper()}"] += 1
    gradient = getattr(node, "gradient", None)
    if gradient is not None and getattr(gradient, "colors", None):
      found[f"{kind}.gradient={[c.upper() for c in gradient.colors]}"] += 1
    border = getattr(node, "border", None)
    side = getattr(border, "top", None) if border is not None else None
    if side is not None and getattr(side, "color", None):
      found[f"{kind}.border={side.color.upper()}"] += 1
  return found
