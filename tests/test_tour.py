"""The first-run tour: every step draws and animates, and the keys and
buttons move through it."""

import asyncio
import unittest

import tour
from topics import TOPICS

from tests.helpers import FakePage, walk


def _build():
  calls = {"done": 0, "start": 0}
  overlay, show, hide, is_open, key = tour.build_tour(
      on_done=lambda: calls.__setitem__("done", calls["done"] + 1),
      start_topic=lambda: calls.__setitem__("start", calls["start"] + 1),
      topics=[(t.NAME, t.ICON) for t in TOPICS], first_topic=TOPICS[0].NAME)
  overlay.data["attach"](FakePage())
  return overlay, show, hide, is_open, key, calls


def _run(coro):
  asyncio.run(coro)


class Tour(unittest.TestCase):

  def test_every_step_draws_and_animates(self):
    overlay, show, _hide, _open, _key, _calls = _build()
    _run(show())
    state = overlay.data["state"]
    for i in range(len(overlay.data["steps"])):
      overlay.data["go"](i)
      self.assertEqual(state["at"], i)
      if state["tick"]:
        for _ in range(40):   # many rounds of each little animation
          state["tick"]()
      self.assertTrue(list(walk(overlay)))

  def test_keys_walk_through_and_the_last_step_starts_a_topic(self):
    overlay, show, _hide, is_open, key, calls = _build()
    _run(show())
    self.assertTrue(is_open())
    _run(key("arrowleft"))                      # already at the first step
    self.assertEqual(overlay.data["state"]["at"], 0)
    for _ in range(len(overlay.data["steps"]) - 1):
      _run(key("arrowright"))
    self.assertEqual(overlay.data["state"]["at"],
                     len(overlay.data["steps"]) - 1)
    labels = [getattr(n, "value", None) for n in walk(overlay)]
    self.assertIn(f"Start with {TOPICS[0].NAME}", labels)
    _run(key("enter"))                          # "Start with Arrays"
    self.assertFalse(is_open())
    self.assertEqual(calls, {"done": 1, "start": 1})

  def test_escape_skips_and_can_reopen(self):
    _overlay, show, _hide, is_open, key, calls = _build()
    _run(show())
    _run(key("escape"))
    self.assertFalse(is_open())
    self.assertEqual(calls["done"], 1)
    self.assertEqual(calls["start"], 0)
    _run(show())                                 # from Help: again
    self.assertTrue(is_open())


if __name__ == "__main__":
  unittest.main()
