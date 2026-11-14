"""The code shown beside each drawing: every step highlights a real line,
and the C / C++ listings declare each function before they call it (the
mistake that made them fail to compile)."""

import re
import unittest

from topics import dijkstra_logic as D
from topics import graphs_logic as G
from topics import linked_list_logic as LL
from topics import queues_logic as Q
from topics import sorting_logic as S
from topics import stacks_logic as SK
from topics import trees_logic as T


def _lines(line_map, step):
  target = (line_map.get(step) if isinstance(line_map, dict)
            else line_map[step - 1] if 0 < step <= len(line_map) else None)
  if target is None:
    return None
  if isinstance(target, tuple):
    return list(range(target[0], target[1] + 1))
  return [target]


# A function definition or prototype at the start of a line, e.g.
# "void merge(int arr[], ...) {" or "int partition(...);"
_DECLARATION = re.compile(r"^(?:static\s+)?[A-Za-z_][\w<>:&\s\*]*?\b(\w+)\s*\(")
_CALL = re.compile(r"\b(\w+)\s*\(")
_NOT_FUNCTIONS = {"if", "for", "while", "switch", "return", "sizeof", "free",
                  "malloc", "calloc", "memcpy", "swap", "printf", "qsort",
                  "max_element", "throw", "sort", "iota"}


def undeclared_calls(code):
  """[(function, line)] for calls to a function of this listing that come
  before its first declaration."""
  declared_at = {}
  for number, line in enumerate(code.split("\n"), 1):
    match = _DECLARATION.match(line)
    if match and match.group(1) not in _NOT_FUNCTIONS:
      declared_at.setdefault(match.group(1), number)
  problems = []
  for number, line in enumerate(code.split("\n"), 1):
    body = line.split("//")[0]
    match = _DECLARATION.match(line)
    for name in _CALL.findall(body):
      if match and name == match.group(1):
        continue   # the declaration itself
      if name in declared_at and declared_at[name] > number:
        problems.append((name, number))
  return problems


class Listings(unittest.TestCase):

  def test_sorting_steps_point_at_real_lines(self):
    for name, info in S.ALGORITHMS.items():
      steps = set()
      for _ in info["steps"]([5, 3, 8, 1, 9, 2, 7, 0, 4]):
        steps.add(_[0])
      for language, (code, line_map) in info["code"].items():
        count = code.count("\n") + 1
        for step in steps:
          with self.subTest(algorithm=name, language=language, step=step):
            lines = _lines(line_map, step)
            self.assertIsNotNone(lines, "step has no line")
            self.assertTrue(all(1 <= n <= count for n in lines), lines)

  def test_every_language_is_listed(self):
    for name, info in S.ALGORITHMS.items():
      self.assertEqual(set(info["code"]), set(S.LANGUAGE_NAMES), name)
    self.assertEqual(set(SK.LANGUAGES), set(SK.LANGUAGE_NAMES))

  def test_stack_steps_point_at_real_lines(self):
    for language, (code, line_map) in SK.LANGUAGES.items():
      count = code.count("\n") + 1
      for step, line in line_map.items():
        self.assertTrue(1 <= line <= count, (language, step, line))

  def test_queue_and_list_methods_are_found_in_every_listing(self):
    for language in Q.LANGUAGE_NAMES:
      _text, steps = Q.code_for(language)
      for method in ("enqueue", "dequeue", "peek"):
        self.assertTrue(steps[method]["check"], (language, method))
    for mode in ("single", "double", "circular"):
      for language in LL.LANGUAGE_NAMES:
        _text, ranges = LL.code_for(mode, language)
        self.assertEqual(set(LL.METHODS) - set(ranges), set(),
                         (mode, language))

  def test_tree_steps_have_their_code_lines(self):
    ops = [("preorder", ()), ("inorder", ()), ("postorder", ()),
           ("levelorder", ()), ("height", ()), ("insert", (7,)),
           ("insert", (5,)), ("search", (8,)), ("search", (99,)),
           ("delete", (3,)), ("delete", (5,)), ("delete", (99,)),
           ("min", ()), ("max", ())]
    for kind in T.KINDS:
      for op, args in ops:
        if op in ("min", "max") and kind == "Binary Tree":
          continue
        for values in ([5, 3, 8, 1, 4], []):
          tree = T.build(kind, values)
          listing = T.listing_for(tree.kind, op)
          steps = {s["step"] for s in T.run(T.operation(tree, op, *args))}
          for language in T.LANGUAGE_NAMES:
            with self.subTest(kind=kind, op=op, language=language):
              lines = T.line_map(listing, language)
              self.assertEqual(steps - set(lines), set())
              code = T.CODE[listing][language].split("\n")
              i = T._ORDER[language]
              for step, texts in T.STEPS[listing]:
                self.assertIn(texts[i], code[lines[step] - 1])

  def test_graph_steps_have_code_lines(self):
    graph = D.PRESETS["Classic"]
    cases = [(D.load, "dijkstra", D.dijkstra(graph, "A", "F")),
              (G.load, "prim", G.prim(graph, "A")),
              (G.load, "kruskal", G.kruskal(graph))]
    for load, algo, steps in cases:
      used = {s.pseudocode_line for s in steps}
      for language in ("Python", "C", "C++", "Java"):
        _lines_, mapping = load(algo, language)
        self.assertEqual(used - set(mapping), set(), (algo, language))

  def test_c_and_cpp_declare_functions_before_calling_them(self):
    listings = []
    for name, info in S.ALGORITHMS.items():
      for language in ("C", "C++"):
        listings.append((f"{name} sort, {language}", info["code"][language][0]))
    for mode in ("single", "double", "circular"):
      listings.append((f"{mode} linked list, C", LL.code_for(mode, "C")[0]))
    listings.append(("queue, C", Q.code_for("C")[0]))
    listings.append(("stack, C", SK.LANGUAGES["C"][0]))
    for label, code in listings:
      with self.subTest(listing=label):
        self.assertEqual(undeclared_calls(code), [])

  def test_the_checker_catches_a_missing_prototype(self):
    code = "void a() {\n    b();\n}\n\nvoid b() {\n}"
    self.assertEqual(undeclared_calls(code), [("b", 2)])

  def test_c_listings_that_use_bool_include_stdbool(self):
    texts = [LL.code_for(m, "C")[0] for m in ("single", "double", "circular")]
    texts.append(Q.code_for("C")[0])
    for text in texts:
      if re.search(r"\bbool\b", text):
        self.assertIn("#include <stdbool.h>", text)


if __name__ == "__main__":
  unittest.main()
