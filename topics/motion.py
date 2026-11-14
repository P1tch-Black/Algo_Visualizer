"""Small animations for the Stacks and Queues drawings.

The pages redraw after every step, so an item is a fresh control each time.
To animate it, it starts out of place (or see-through) and, a moment after
it is on screen, is set to where it belongs; Flet animates the change:

    enter(page, c, dx, dy)   slides in from (dx, dy) and fades in
                             (dx, dy in multiples of the control's own size)
    leave(page, c, dx, dy)   slides out to (dx, dy) and fades to half
    slide(page, c, dx, dy)   moves from (dx, dy) into place (no fading)
    shrink(page, c)          shrinks and fades a little, and stays so (a
                             node that was just unlinked)
    pulse(page, c)           grows a little and back (a "look at me")
"""

import asyncio

import flet as ft

DURATION_MS = 380
DELAY = 0.04   # seconds to wait so the control is on screen first


def _later(page, change, control):
  async def run():
    await asyncio.sleep(DELAY)
    change()
    try:
      control.update()
    except Exception:
      pass   # the page moved on (another step, another page)
  try:
    page.run_task(run)
  except Exception:
    change()   # no task runner (tests): just show the end result


def enter(page, control, dx=0.0, dy=-0.8, ms=DURATION_MS):
  control.offset = ft.Offset(dx, dy)
  control.opacity = 0
  control.animate_offset = ft.Animation(ms, ft.AnimationCurve.EASE_OUT_BACK)
  control.animate_opacity = ft.Animation(ms, ft.AnimationCurve.EASE_OUT)

  def settle():
    control.offset = ft.Offset(0, 0)
    control.opacity = 1
  _later(page, settle, control)


def leave(page, control, dx=0.0, dy=-0.5, opacity=0.45, ms=DURATION_MS):
  control.offset = ft.Offset(0, 0)
  control.animate_offset = ft.Animation(ms, ft.AnimationCurve.EASE_OUT)
  control.animate_opacity = ft.Animation(ms, ft.AnimationCurve.EASE_OUT)

  def away():
    control.offset = ft.Offset(dx, dy)
    control.opacity = opacity
  _later(page, away, control)


def slide(page, control, dx=0.0, dy=0.0, ms=DURATION_MS):
  control.offset = ft.Offset(dx, dy)
  control.animate_offset = ft.Animation(ms, ft.AnimationCurve.EASE_IN_OUT)

  def settle():
    control.offset = ft.Offset(0, 0)
  _later(page, settle, control)


DETACHED_SCALE, DETACHED_OPACITY = 0.9, 0.55   # see shrink()


def shrink(page, control, ms=DURATION_MS):
  control.scale, control.opacity = 1, 1
  control.animate_scale = ft.Animation(ms, ft.AnimationCurve.EASE_OUT)
  control.animate_opacity = ft.Animation(ms, ft.AnimationCurve.EASE_OUT)

  def away():
    control.scale, control.opacity = DETACHED_SCALE, DETACHED_OPACITY
  _later(page, away, control)


def pulse(page, control, ms=200):
  control.scale = 1
  control.animate_scale = ft.Animation(ms, ft.AnimationCurve.EASE_OUT)

  async def run():
    await asyncio.sleep(DELAY)
    for size in (1.12, 1):
      control.scale = size
      try:
        control.update()
      except Exception:
        return
      await asyncio.sleep(ms / 1000)
  try:
    page.run_task(run)
  except Exception:
    pass
