"""Stacks and Queues: the Array and Linked List implementations."""

import unittest

from topics import linear_draw, queues, queues_logic, stacks, stacks_logic

from tests.helpers import FakePage, chips, no_waiting, run, state_of, walk

COLORS = {None: "#BBBBBB", "push": "#00AA00", "pop": "#AA0000",
          "peek": "#AAAA00", "new": "#00AA00", "remove": "#AA0000"}


def stack_ops(items, kind, *args):
  return list(stacks_logic.steps_for("Linked List", kind)(items, *args))


def queue_ops(items, kind, *args):
  return list(queues_logic.linked_steps(kind, items, *args))


class LinkedLogic(unittest.TestCase):

  def test_every_linked_stack_step_has_a_code_line(self):
    for lang in stacks_logic.LINKED_LANGUAGES:
      _text, lines = stacks_logic.code_for("Linked List", lang)
      for start, kind, args in (([], "push", (1,)), ([1, 2], "push", (3,)),
                                ([1, 2], "pop", ()), ([], "pop", ()),
                                ([1], "peek", ()), ([], "peek", ())):
        for step, _state in stack_ops(list(start), kind, *args):
          with self.subTest(language=lang, step=step):
            self.assertIn(step, lines)

  def test_every_linked_queue_step_has_its_code_line(self):
    for lang in queues_logic.LINKED_LANGUAGES:
      text = queues_logic.LINKED_LANGUAGES[lang].split("\n")
      lines = queues_logic.linked_line_map(lang)
      index = queues_logic._LANG_INDEX[lang]
      for step, (_method, texts, *_after) in queues_logic._LINKED_STEPS.items():
        with self.subTest(language=lang, step=step):
          if texts:
            self.assertIn(texts[index], text[lines[step] - 1])
      # rear = node comes after rear.next = node, not inside
      # "front = rear = node"
      self.assertGreater(lines["set_rear"], lines["link_rear"])

  def test_linked_stack_is_last_in_first_out(self):
    items = []
    for value in (4, 7, 2):
      stack_ops(items, "push", value)
    self.assertEqual(items, [4, 7, 2])
    stack_ops(items, "pop")
    self.assertEqual(items, [4, 7])
    stack_ops(items, "peek")
    self.assertEqual(items, [4, 7])

  def test_linked_queue_is_first_in_first_out(self):
    items = []
    for value in (4, 7, 2):
      queue_ops(items, "enqueue", value)
    self.assertEqual(items, [4, 7, 2])
    steps = queue_ops(items, "dequeue")
    self.assertEqual(items, [7, 2])
    self.assertIn("Dequeued 4", steps[-1]["message"])
    self.assertEqual(queue_ops([], "dequeue")[-1].get("kind"), "error")

  def test_the_last_node_leaving_clears_rear(self):
    steps = [s["line"] for s in queue_ops([5], "dequeue")]
    self.assertIn("clear_rear", steps)
    steps = [s["line"] for s in queue_ops([5, 6], "dequeue")]
    self.assertNotIn("clear_rear", steps)


class LinkedDrawings(unittest.TestCase):

  def test_every_stack_step_draws(self):
    for start, kind, args in (([], "push", (1,)), ([1, 2, 3], "push", (9,)),
                              ([1, 2, 3], "pop", ()), ([1], "pop", ()),
                              ([], "pop", ()), ([1, 2], "peek", ())):
      items = list(start)
      for step, state in stacks_logic.steps_for("Linked List", kind)(
          items, *args):
        with self.subTest(start=start, kind=kind, step=step):
          _c, w, h, parts = linear_draw.draw_linked_stack(
              items, state, COLORS, 1.2, rows=6)
          self.assertGreater(w, 0)
          self.assertGreater(h, 0)
          for key in ("pending", "detached"):
            if state.get(key) is not None:
              self.assertIn(key, parts)

  def test_every_queue_step_draws(self):
    for start, kind, args in (([], "enqueue", (1,)),
                              ([1, 2, 3], "enqueue", (9,)),
                              ([1, 2, 3], "dequeue", ()), ([1], "dequeue", ()),
                              ([], "dequeue", ()), ([1, 2], "peek", ())):
      items = list(start)
      for state in queues_logic.linked_steps(kind, items, *args):
        with self.subTest(start=start, kind=kind, step=state["line"]):
          _c, w, h, parts = linear_draw.draw_linked_queue(
              items, state, COLORS, 0.8, cols=5)
          self.assertGreater(w, 0)
          for key in ("pending", "detached"):
            if state.get(key) is not None:
              self.assertIn(key, parts)

  def test_a_pushed_node_waits_where_it_will_be(self):
    """Bottom-anchored: the waiting node is drawn where it ends up, so
    nothing jumps when it joins the stack."""
    items = [1, 2, 3]
    _c, _w, _h, before = linear_draw.draw_linked_stack(
        items, {"pending": 9}, COLORS, 1, rows=6)
    _c, _w, _h, after = linear_draw.draw_linked_stack(
        items + [9], {}, COLORS, 1, rows=6)
    self.assertEqual(before["pending"].top, after[3].top)
    for k in range(3):
      self.assertEqual(before[k].top, after[k].top)

  def test_dequeue_keeps_the_rest_of_the_queue_in_place(self):
    _c, _w, _h, before = linear_draw.draw_linked_queue(
        [1, 2, 3], {}, COLORS, 1, cols=5)
    _c, _w, _h, during = linear_draw.draw_linked_queue(
        [2, 3], {"detached": 1}, COLORS, 1, cols=5)
    self.assertEqual(during["detached"].left, before[0].left)
    self.assertEqual(during[0].left, before[1].left)
    self.assertEqual(during[1].left, before[2].left)


class Pages(unittest.TestCase):

  def _switch(self, h, name):
    chips(h["algo_row"])[name].on_click(None)

  def test_switching_keeps_the_items(self):
    with no_waiting():
      for module, button, key in ((stacks, "Push", "items"),
                                  (queues, "Enqueue", "queue")):
        with self.subTest(page=module.NAME):
          _view, h = module.build(FakePage())
          st = state_of(h)
          for value in ("4", "7", "2"):
            h["value_field"].value = value
            run(h["buttons"][button].on_click(None))
          held = st[key] if key == "items" else st[key].items
          self.assertEqual([str(v) for v in held], ["4", "7", "2"])
          self._switch(h, "Linked List")
          held = st[key] if key == "items" else st[key].items
          self.assertEqual([str(v) for v in held], ["4", "7", "2"])
          self.assertEqual(st["impl"], "Linked List")

  def test_step_back_in_linked_mode_replays_from_the_switch(self):
    with no_waiting():
      _view, h = queues.build(FakePage())
      st, pb = state_of(h), h["playback"]
      h["value_field"].value = "5"
      run(h["buttons"]["Enqueue"].on_click(None))
      self._switch(h, "Linked List")
      run(h["buttons"]["Dequeue"].on_click(None))
      self.assertEqual(st["queue"].items, [])
      while st["taken"]:
        pb["back"].on_click(None)
      self.assertEqual(st["queue"].items, [5])   # as it was at the switch

  def test_capacity_is_for_the_array_queue_only(self):
    _view, h = queues.build(FakePage())
    label = h["slider_labels"]["Capacity"]
    self.assertTrue(label.visible is not False)
    self._switch(h, "Linked List")
    self.assertFalse(label.visible)
    self._switch(h, "Array")
    self.assertTrue(label.visible)

  def test_linked_versions_stop_at_the_drawing_limit(self):
    with no_waiting():
      for module, button, limit, held in (
          (stacks, "Push", stacks_logic.LINKED_LIMIT,
           lambda st: st["items"]),
          (queues, "Enqueue", queues_logic.LINKED_LIMIT,
           lambda st: st["queue"].items)):
        with self.subTest(page=module.NAME):
          _view, h = module.build(FakePage())
          st = state_of(h)
          self._switch(h, "Linked List")
          for i in range(limit + 3):
            h["value_field"].value = str(i)
            run(h["buttons"][button].on_click(None))
          self.assertEqual(len(held(st)), limit)

  def test_linked_code_highlights_the_running_line(self):
    with no_waiting():
      _view, h = queues.build(FakePage())
      st = state_of(h)
      self._switch(h, "Linked List")
      h["value_field"].value = "3"
      run(h["buttons"]["Enqueue"].on_click(None))
      self.assertEqual(st["code_at"]["line"], "size_inc")
      texts = [getattr(n, "value", None) for n in walk(h["viz_area"])]
      self.assertTrue(any(t and "no capacity" in str(t) for t in texts))


if __name__ == "__main__":
  unittest.main()


class EmptyAndFullChecks(unittest.TestCase):
  """isEmpty / isFull on both pages, in both implementations."""

  def test_array_stack_checks_answer_right_and_change_nothing(self):
    for items, empty, full in (([], True, False), ([1, 2], False, False),
                               (list(range(stacks_logic.CAPACITY)),
                                False, True)):
      for kind, want in (("is_empty", empty), ("is_full", full)):
        with self.subTest(size=len(items), kind=kind):
          held = list(items)
          gen = stacks_logic.steps_for("Array", kind)(held)
          steps = []
          try:
            while True:
              steps.append(next(gen))
          except StopIteration as done:
            final = done.value
          self.assertIn(f"returned {want}", final)
          self.assertEqual(held, items)
          _text, lines = stacks_logic.code_for("Array", "Python")
          for step, _state in steps:
            self.assertIn(step, lines)

  def test_push_asks_is_full_first(self):
    steps = [s for s, _ in stacks_logic.steps_for("Array", "push")([], 5)]
    self.assertEqual(steps[:4], [6, 7, 23, 24])

  def test_linked_versions_are_never_full(self):
    for language in stacks_logic.LANGUAGE_NAMES:
      text, lines = stacks_logic.code_for("Linked List", language)
      ret = text.split("\n")[lines["isfull_ret"] - 1].lower()
      self.assertTrue("false" in ret or "return 0" in ret, (language, ret))
    many = list(range(9))
    steps = list(queues_logic.linked_steps("is_full", many))
    self.assertIn("False", steps[-1]["message"])
    steps = list(queues_logic.linked_steps("is_empty", []))
    self.assertIn("returns True", steps[-1]["message"])
    self.assertEqual(many, list(range(9)))

  def test_array_queue_checks(self):
    q = queues_logic.Queue(3)
    self.assertIn("returns True", next(queues_logic.is_empty_steps(q))["message"])
    for v in (1, 2, 3):
      q.enqueue(v)
    state = next(queues_logic.is_full_steps(q))
    self.assertIn("returns True", state["message"])
    _text, steps = queues_logic.code_for("Java")
    self.assertTrue(steps["is_full"]["act"])
    self.assertEqual(q.items, [1, 2, 3])

  def test_the_buttons_are_in_the_dock_on_both_pages(self):
    with no_waiting():
      for module in (stacks, queues):
        for impl in ("Array", "Linked List"):
          with self.subTest(page=module.NAME, impl=impl):
            view, h = module.build(FakePage())
            chips(h["algo_row"])[impl].on_click(None)
            shown = list(walk(view))
            self.assertNotIn(h["buttons"]["isEmpty"],
                             list(walk(h["viz_area"])))
            for name in ("isEmpty", "isFull"):
              self.assertIn(h["buttons"][name], shown)
              run(h["buttons"][name].on_click(None))
            self.assertEqual(state_of(h)["counts"]["Checks"], 2)
