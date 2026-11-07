"""Arrays: the steps match the code shown, and the page's controls work."""

import random
import unittest

from topics import arrays, arrays_logic as logic

from tests.helpers import FakePage, no_waiting, run, state_of, walk


def real_array(values):
  """The Python class from the code panel, run for real."""
  space = {}
  exec(logic.PYTHON, space)
  a = space["Array"](logic.CAPACITY)
  for i, v in enumerate(values):
    a.insert(i, v)
  return a


def play(op, model, *args):
  steps = []
  gen = logic.OPERATIONS[op](model, *args)
  try:
    while True:
      steps.append(next(gen))
  except StopIteration as done:
    return steps, done.value


class TheSteps(unittest.TestCase):

  def test_every_step_has_its_line_in_every_language(self):
    for language in logic.LANGUAGE_NAMES:
      lines = logic.LISTINGS[language].split("\n")
      found = logic.line_map(language)
      for step, (_method, text, other) in logic._STEPS.items():
        with self.subTest(language=language, step=step):
          text = other.get(language, text)
          if text:
            self.assertIn(text, lines[found[step] - 1])

  def test_every_yielded_step_is_in_the_line_map(self):
    known = set(logic.line_map("Python"))
    model = logic.ArrayModel([5, 3, 8])
    for op, args in (("get", (1,)), ("get", (9,)), ("set", (0, 7)),
                     ("set", (-1, 7)), ("insert", (1, 4)), ("insert", (9, 4)),
                     ("delete", (0,)), ("delete", (9,)), ("search", (8,)),
                     ("search", (42,)), ("traverse", ())):
      steps, _end = play(op, model.copy(), *args)
      for state in steps:
        with self.subTest(op=op, args=args, step=state["step"]):
          self.assertIn(state["step"], known)

  def test_operations_match_the_real_python_class(self):
    rng = random.Random(7)
    for _ in range(300):
      values = [rng.randint(1, 30) for _ in range(rng.randint(0, 12))]
      model, real = logic.ArrayModel(values), real_array(values)
      op = rng.choice(["get", "set", "insert", "delete", "search"])
      index = rng.randint(-2, 14)
      value = rng.randint(1, 30)
      args = {"get": (index,), "set": (index, value),
              "insert": (index, value), "delete": (index,),
              "search": (value,)}[op]
      with self.subTest(values=values, op=op, args=args):
        steps, _end = play(op, model, *args)
        method = {"delete": "delete"}.get(op, op)
        try:
          result = getattr(real, method)(*args)
          error = False
        except (IndexError, OverflowError):
          result, error = None, True
        self.assertEqual(error, steps[-1].get("kind") == "error"
                         and op != "search")
        self.assertEqual(model.values(), real.data[:real.size])
        if op == "search":
          self.assertEqual(result, next(
              (s["pointers"]["i"] for s in steps
               if s["step"] == "srch_found"), -1))

  def test_insert_shifts_one_slot_at_a_time(self):
    model = logic.ArrayModel([1, 2, 3, 4])
    steps, _end = play("insert", model, 1, 9)
    moves = [s["moved"] for s in steps if s.get("moved")]
    self.assertEqual(moves, [(3, 4), (2, 3), (1, 2)])
    self.assertEqual(model.values(), [1, 9, 2, 3, 4])

  def test_a_full_array_overflows(self):
    model = logic.ArrayModel(range(logic.CAPACITY))
    steps, end = play("insert", model, 0, 5)
    self.assertEqual(steps[-1]["step"], "ins_overflow")
    self.assertIn("full", end)
    self.assertEqual(model.size, logic.CAPACITY)


class ThePage(unittest.TestCase):

  def _press(self, h, button, value="", index=""):
    h["value_field"].value = value
    h["position_field"].value = index
    run(h["buttons"][button].on_click(None))

  def test_buttons_change_the_array_like_the_code(self):
    with no_waiting():
      _view, h = arrays.build(FakePage())
      st = state_of(h)
      start = st["model"].values()
      self._press(h, "Insert", "77", "0")
      self.assertEqual(st["model"].values(), [77] + start)
      self._press(h, "Update", "5", "0")
      self.assertEqual(st["model"].values()[0], 5)
      self._press(h, "Delete", "", "0")
      self.assertEqual(st["model"].values(), start)
      self._press(h, "Insert", "42")             # no index: at the end
      self.assertEqual(st["model"].values()[-1], 42)

  def test_play_with_no_operation_traverses(self):
    with no_waiting():
      _view, h = arrays.build(FakePage())
      st = state_of(h)
      run(h["playback"]["play"].on_click(None))
      self.assertEqual(st["counts"]["Reads"], st["model"].size)

  def test_missing_or_bad_input_says_why(self):
    with no_waiting():
      _view, h = arrays.build(FakePage())
      st = state_of(h)
      before = st["model"].values()
      self._press(h, "Delete")                    # no index
      self._press(h, "Update", "x", "1")          # not a number
      self._press(h, "Access", "", "abc")
      self.assertEqual(st["model"].values(), before)
      self.assertEqual(st["ops"], [])

  def test_step_back_undoes_a_shift(self):
    with no_waiting():
      _view, h = arrays.build(FakePage())
      st = state_of(h)
      start = st["model"].values()
      self._press(h, "Insert", "9", "0")
      while st["taken"]:
        h["playback"]["back"].on_click(None)
      self.assertEqual(st["model"].values(), start)

  def test_the_pointers_show_under_the_slots(self):
    _view, h = arrays.build(FakePage())
    h["playback"]["step"].on_click(None)      # traverse(): no pointer yet
    h["playback"]["step"].on_click(None)      # i = 0
    texts = [getattr(n, "value", None) for n in walk(h["viz_area"])]
    self.assertIn("i", texts)
    self.assertIn("i = 0", texts)


if __name__ == "__main__":
  unittest.main()
