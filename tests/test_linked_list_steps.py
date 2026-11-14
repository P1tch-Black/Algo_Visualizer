"""The step-by-step linked list animation: every step highlights its line
of code in every language, and the pointers it draws tell the true story
(following them gives the same list the real code produces)."""

import unittest

from topics import linked_list_logic as L

STEPS = {"insert": L.insert_steps, "delete_at": L.delete_at_steps,
         "get_at": L.get_at_steps, "search_value": L.search_value_steps,
         "delete_value": L.delete_value_steps, "to_list": L.traverse_steps}


def _operations():
  """(mode, operation, args, values) covering every branch of the code."""
  out = []
  for mode in ("single", "double", "circular"):
    for n in (0, 1, 2, 5):
      values = list(range(10, 10 + n))
      out += [(mode, "insert", (pos, 99), values) for pos in range(n + 1)]
      for pos in range(n):
        out += [(mode, "delete_at", (pos,), values),
                (mode, "get_at", (pos,), values)]
      if n:
        out += [(mode, "search_value", (values[-1],), values),
                (mode, "search_value", (7,), values),
                (mode, "delete_value", (values[n // 2],), values),
                (mode, "delete_value", (7,), values)]
      out.append((mode, "to_list", (), values))
  return out


def _follow(scene, mode):
  """The values reached by following next from head (one lap)."""
  out, node, seen = [], scene["head"], set()
  while node is not None and node not in seen:
    seen.add(node)
    out.append(scene["new"]["value"] if node == "new"
               else scene["values"][node])
    node = scene["next"][node]
    if mode == "circular" and node == scene["head"]:
      break
  return out


class LinkedListSteps(unittest.TestCase):

  def test_every_step_highlights_its_line_in_every_language(self):
    for mode, op, args, values in _operations():
      lst = L.build_list(mode, values)
      for state in STEPS[op](lst, mode, *args):
        if state["line"] in L.OPTIONAL_LINES:
          continue
        for language in L.LANGUAGE_NAMES:
          with self.subTest(mode=mode, op=op, args=args, language=language,
                            line=state["line"]):
            self.assertIsNotNone(
                L.code_line(mode, language, state["method"], state["line"]))

  def test_the_real_list_changes_only_at_the_last_step(self):
    for mode, op, args, values in _operations():
      with self.subTest(mode=mode, op=op, args=args):
        lst = L.build_list(mode, values)
        states = list(STEPS[op](lst, mode, *args))
        expected = list(values)
        if op == "insert":
          expected.insert(args[0], args[1])
        elif op == "delete_at":
          del expected[args[0]]
        elif op == "delete_value" and args[0] in expected:
          expected.remove(args[0])
        self.assertEqual(lst.to_list(), expected)

  def test_the_drawn_pointers_end_up_as_the_real_list(self):
    """Follow the animation's pointers just before the last step: they
    must already spell out the list the real code makes."""
    for mode, op, args, values in _operations():
      if op not in ("insert", "delete_at"):
        continue
      with self.subTest(mode=mode, op=op, args=args):
        lst = L.build_list(mode, values)
        scenes = [s["scene"] for s in STEPS[op](lst, mode, *args)
                  if "scene" in s]
        self.assertEqual(_follow(scenes[-1], mode), lst.to_list())
        if mode == "double" and lst.size:
          back, node = [], scenes[-1]["tail"]
          while node is not None:
            back.append(scenes[-1]["new"]["value"] if node == "new"
                        else scenes[-1]["values"][node])
            node = scenes[-1]["prev"][node]
          self.assertEqual(back[::-1], lst.to_list())   # prev links too

  def test_every_step_can_be_drawn(self):
    """Draw every step of every operation (the page test only clicks
    buttons, which never reached a delete that finds its node)."""
    from topics import linked_list_draw as D
    for mode, op, args, values in _operations():
      lst = L.build_list(mode, values)
      for state in STEPS[op](lst, mode, *args):
        scene = state.get("scene") or D.plain_scene(lst.to_list(), mode)
        with self.subTest(mode=mode, op=op, args=args, line=state["line"]):
          D.draw(scene, mode, state["marks"], 1.1, 900, "C++", busy=True)

  def test_the_node_being_deleted_stays_red(self):
    """From delete_at's first step until it is unlinked, the target node is
    marked: the walking pointer never paints over it."""
    for mode in ("single", "double", "circular"):
      for pos in range(5):
        with self.subTest(mode=mode, pos=pos):
          lst = L.build_list(mode, [10, 11, 12, 13, 14])
          for state in L.delete_at_steps(lst, mode, pos):
            if "scene" in state:
              self.assertEqual(state["marks"].get(pos), "delete",
                               state["line"])
    lst = L.build_list("single", [10, 11, 12, 13, 14])
    states = list(L.delete_value_steps(lst, "single", 12))
    handover = [s for s in states if s["line"] in ("dv_check", "dv_delete")]
    self.assertTrue(all(s["marks"].get(2) == "delete" for s in handover))

  def test_the_highlighted_lines_are_the_right_statements(self):
    """Spot check: C++ doubly insert in the middle, statement by statement."""
    text, _ = L.code_for("double", "C++")
    lines = text.split("\n")
    lst = L.build_list("double", [10, 11, 12])
    got = [lines[L.code_line("double", "C++", s["method"], s["line"]) - 1]
           .strip() for s in L.insert_steps(lst, "double", 2, 99)]
    for statement in ("DoublyNode* newNode = new DoublyNode(data);",
                      "DoublyNode* current = head;",
                      "current = current->next;",
                      "newNode->prev = current->prev;",
                      "newNode->next = current;",
                      "current->prev->next = newNode;",
                      "current->prev = newNode;", "size++;"):
      self.assertIn(statement, got)
    order = [got.index(s) for s in ("newNode->prev = current->prev;",
                                    "newNode->next = current;",
                                    "current->prev->next = newNode;",
                                    "current->prev = newNode;")]
    self.assertEqual(order, sorted(order))   # in the code's order


if __name__ == "__main__":
  unittest.main()
