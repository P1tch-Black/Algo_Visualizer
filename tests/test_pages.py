"""Every page builds and every control works, without opening a window."""

import random
import unittest

import neo_ui
import theme
from about_page import build_about, build_help_overlay
from home_page import build_home
from topics import TOPICS, linked_list, queues, sorting, stacks, trees
from topics.trees import _layout

from tests.helpers import (FakeEvent, FakePage, chips, colors, no_waiting, run,
                           state_of, walk)


def _recording_status(said):
  """Replace neo_ui.make_status so every status message is recorded as
  (text, kind). Returns the function that puts the original back."""
  original = neo_ui.make_status

  def make_status(*args, **kwargs):
    row, say = original(*args, **kwargs)

    def record(message, kind="info"):
      said.append((message, kind))
      say(message, kind)
    return row, record

  neo_ui.make_status = make_status
  return lambda: setattr(neo_ui, "make_status", original)


class EveryControl(unittest.TestCase):

  def test_press_everything_on_every_page(self):
    with no_waiting():
      for topic in TOPICS:
        view, h = topic.build(FakePage())
        pb = h["playback"]
        algos = chips(h["algo_row"]) if "algo_row" in h else {None: None}
        for algo, algo_chip in algos.items():
          with self.subTest(page=topic.NAME, algorithm=algo):
            if algo_chip:
              algo_chip.on_click(None)
            for lang_chip in chips(h["lang_row"]).values():
              lang_chip.on_click(None)
            for button in (h.get("buttons") or {}).values():
              for text in ("", "abc", "5", "-3", "9" * 12, "x" * 40):
                h["value_field"].value = text
                if "position_field" in h:
                  h["position_field"].value = "0"
                run(button.on_click(None))
            for _ in range(150):
              pb["step"].on_click(None)
            for _ in range(30):
              run(pb["back"].on_click(None))
            pb["reset"].on_click(None)
            run(pb["back"].on_click(None))   # at the start: just a message


class FixedBugs(unittest.TestCase):

  def test_step_back_after_sorted_shows_the_last_step(self):
    _view, h = sorting.build(FakePage())
    st, pb = state_of(h), h["playback"]
    h["value_field"].value = "3,1,2"
    h["buttons"]["Create"].on_click(None)
    while not st["done"]:
      pb["step"].on_click(None)
    total = st["taken"]
    pb["back"].on_click(None)
    self.assertEqual(st["taken"], total)
    pb["back"].on_click(None)
    self.assertEqual(st["taken"], total - 1)

  def test_sliders_apply_even_while_playing(self):
    cases = [
        (sorting, "size_slider", 40, lambda st: len(st["arr"])),
        (queues, "capacity_slider", 5, lambda st: st["queue"].capacity),
        (trees, "nodes_slider", 12,
         lambda st: len(_layout(st["tree"].root)[0])),
        (linked_list, "nodes_slider", 9, lambda st: st["lst"].size),
    ]
    for module, slider_name, value, measure in cases:
      with self.subTest(page=module.NAME):
        _view, h = module.build(FakePage())
        st = state_of(h)
        st["running"] = True
        slider = h[slider_name]
        slider.value = value
        slider.on_change(FakeEvent(slider))
        self.assertEqual(measure(st), value)
        self.assertFalse(st["running"])

  def test_problems_are_shown_as_errors_and_nothing_else(self):
    said = []
    restore = _recording_status(said)
    try:
      with no_waiting():
        _view, h = stacks.build(FakePage())
        run(h["buttons"]["Pop"].on_click(None))         # underflow
        for i in range(9):                               # 9th push overflows
          h["value_field"].value = str(i)
          run(h["buttons"]["Push"].on_click(None))
        _view, h = queues.build(FakePage())
        run(h["buttons"]["Dequeue"].on_click(None))     # underflow
        _view, h = linked_list.build(FakePage())
        h["value_field"].value = "zzz"
        run(h["buttons"]["Search"].on_click(None))      # not found
    finally:
      restore()
    errors = [m for m, kind in said if kind == "error"]
    for expected in ("Stack Underflow", "Stack Overflow", "UNDERFLOW",
                     "was not found"):
      self.assertTrue(any(expected in m for m in errors), expected)
    self.assertFalse(any("so it is empty" in m for m in errors))
    self.assertTrue(all(kind == "info" for m, kind in said
                        if m.startswith("Pushed")))

  def test_long_values_are_cut_with_the_full_value_on_hover(self):
    with no_waiting():
      for module, button, value, shown in (
          (stacks, "Push", "abcdefghijklmnopqrstuvwxyz", "abcdefghijklmno~"),
          (queues, "Enqueue", "1234567", "123~")):
        with self.subTest(page=module.NAME):
          _view, h = module.build(FakePage())
          h["value_field"].value = value
          run(h["buttons"][button].on_click(None))
          nodes = list(walk(h["viz_area"]))
          self.assertIn(shown, [getattr(n, "value", None) for n in nodes])
          self.assertIn(value, [getattr(n, "tooltip", None) for n in nodes])

  def test_speed_is_the_same_scale_on_every_page(self):
    self.assertEqual(neo_ui.SPEEDS[neo_ui.DEFAULT_SPEED - 1], 1)
    for topic in TOPICS:
      _view, h = topic.build(FakePage())
      with self.subTest(page=topic.NAME):
        h["speed_slider"].value = neo_ui.DEFAULT_SPEED
        self.assertEqual(neo_ui.step_delay(h, 0.6), 0.6)
        h["speed_slider"].value = len(neo_ui.SPEEDS)
        self.assertEqual(neo_ui.speed_multiplier(h), neo_ui.SPEEDS[-1])


class DarkMode(unittest.TestCase):

  def test_switching_to_dark_and_back_restores_every_color(self):
    page, roots = FakePage(), []
    for topic in TOPICS:
      random.seed(0)
      roots.append(topic.build(page)[0])
    roots.append(build_home({t.NAME: (t.ICON, t.CONFIG) for t in TOPICS},
                            lambda name: None)[0])
    roots += [build_about(), build_help_overlay()[0]]
    light = [colors(r) for r in roots]
    try:
      theme.apply_theme("dark", page, roots)
      dark = [colors(r) for r in roots]
      self.assertEqual(neo_ui.BASE, theme.DARK["BASE"])
    finally:
      theme.apply_theme("light", page, roots)
    self.assertNotEqual(light, dark)
    self.assertEqual([colors(r) for r in roots], light)
    self.assertEqual(neo_ui.BASE, theme.LIGHT["BASE"])


class LinkedListTraversal(unittest.TestCase):

  def test_play_with_no_operation_traverses_every_node(self):
    said = []
    restore = _recording_status(said)
    try:
      with no_waiting():
        for kind in ("Singly", "Doubly", "Circular"):
          with self.subTest(list_type=kind):
            _view, h = linked_list.build(FakePage())
            chips(h["algo_row"])[kind].on_click(None)
            st = state_of(h)
            before = st["lst"].to_list()
            said.clear()
            run(h["playback"]["play"].on_click(None))
            self.assertEqual(st["counts"]["Nodes visited"], len(before))
            self.assertEqual(st["lst"].to_list(), before)   # unchanged
            self.assertTrue(said[-1][0].startswith("Traversal done"))
            self.assertFalse(any("Pick an operation first" in m
                                 for m, _ in said))
    finally:
      restore()

  def test_step_starts_a_traversal_and_back_undoes_it(self):
    _view, h = linked_list.build(FakePage())
    st, pb = state_of(h), h["playback"]
    pb["step"].on_click(None)            # the "Traversal: start..." step
    pb["step"].on_click(None)            # at the head
    self.assertEqual(st["marks"], {0: "current"})
    self.assertEqual(st["counts"]["Nodes visited"], 1)
    run(pb["back"].on_click(None))
    self.assertEqual(st["counts"]["Nodes visited"], 0)

  def test_empty_list_says_there_is_nothing_to_traverse(self):
    said = []
    restore = _recording_status(said)
    try:
      with no_waiting():
        _view, h = linked_list.build(FakePage())
        h["nodes_slider"].value = 0
        h["nodes_slider"].on_change(FakeEvent(h["nodes_slider"]))
        run(h["playback"]["play"].on_click(None))
    finally:
      restore()
    self.assertIn("nothing to traverse", said[-1][0])


class LinkedListDeleteAndSearch(unittest.TestCase):
  """No by-data / by-position switch: the boxes decide."""

  def _run(self, button, data, position):
    with no_waiting():
      _view, h = linked_list.build(FakePage())
      st = state_of(h)
      before = st["lst"].to_list()
      h["value_field"].value = data
      h["position_field"].value = position
      run(h["buttons"][button].on_click(None))
      return before, st

  def test_data_is_used_when_typed(self):
    before, st = self._run("Delete", "", "")   # (just to read the list)
    before, st = self._run("Delete", str(before[3]), "1")
    self.assertEqual(st["ops"][-1][0], "delete_value")   # data wins

  def test_only_a_position_works_by_position(self):
    before, st = self._run("Delete", "", "1")
    self.assertEqual(st["ops"][-1][0], "delete_at")
    self.assertEqual(st["lst"].to_list(), before[:1] + before[2:])
    _before, st = self._run("Search", "", "2")
    self.assertEqual(st["ops"][-1][0], "get_at")

  def test_both_empty_asks_for_data_or_a_position(self):
    said = []
    restore = _recording_status(said)
    try:
      self._run("Delete", "", "")
    finally:
      restore()
    self.assertIn("or only a position", said[-1][0])


class LinkedListPlacement(unittest.TestCase):

  def test_list_is_centered_on_first_open_and_follows_resizes(self):
    page = FakePage()
    page.width, page.height = 960, 538       # built behind the splash
    _view, h = linked_list.build(page)
    st = state_of(h)
    self.assertTrue(st["fits"], "a short list starts centered")
    page.width, page.height = 1700, 1000     # the app window opens
    page.on_resize(FakeEvent())
    self.assertTrue(st["fits"])
    st["lst"] = linked_list.logic.build_list("single", list(range(1, 21)))
    h["nodes_slider"].value = 20             # a long list...
    h["nodes_slider"].on_change(FakeEvent(h["nodes_slider"]))
    page.width, page.height = 1150, 500      # ...in a short window scrolls
    page.on_resize(FakeEvent())
    self.assertFalse(st["fits"])
    page.width, page.height = 1900, 1040     # maximized: centered again
    page.on_resize(FakeEvent())
    self.assertTrue(st["fits"])


class HomePage(unittest.TestCase):

  def test_narrow_windows_get_the_compact_layout(self):
    import home_page
    view, _refresh = build_home({t.NAME: (t.ICON, t.CONFIG) for t in TOPICS},
                                lambda name: None)
    fit = view.data["fit"]

    def compact_shown():
      return [n.visible for n in walk(view)
              if getattr(n, "data", None) == "compact card"]

    self.assertTrue(fit(home_page.COMPACT_BELOW - 1))      # narrow: switches
    self.assertTrue(all(compact_shown()) and compact_shown())
    self.assertFalse(fit(home_page.COMPACT_BELOW - 100))   # still narrow
    self.assertTrue(fit(home_page.COMPACT_BELOW + 200))    # wide again
    self.assertFalse(any(compact_shown()))


class Readability(unittest.TestCase):

  def test_text_colors_are_readable_in_both_themes(self):
    """Contrast of the main text / background pairs, at least 4.5:1 (the
    WCAG level for normal text)."""
    def luminance(color):
      rgb = [int(color.lstrip("#")[-6:][i:i + 2], 16) / 255 for i in (0, 2, 4)]
      rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
             for c in rgb]
      return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]

    def contrast(a, b):
      high, low = sorted((luminance(a), luminance(b)), reverse=True)
      return (high + 0.05) / (low + 0.05)

    pairs = [("TEXT_PRIMARY", "BASE"), ("TEXT_MUTED", "BASE"),
             ("PRESSED_TEXT", "BASE"), ("TEXT_MUTED", "INSET_A"),
             ("PRESSED_TEXT", "HIGHLIGHT"),   # the active code line
             ("TEXT_PRIMARY", "HIGHLIGHT")]
    for name, colors in (("light", theme.LIGHT), ("dark", theme.DARK)):
      for fg, bg in pairs:
        with self.subTest(theme=name, text=fg, background=bg):
          self.assertGreaterEqual(contrast(colors[fg], colors[bg]), 4.5)


class AboutThisAlgorithm(unittest.TestCase):
  """The (i) card: every algorithm and data structure has one, and the
  worked examples match what the code really does."""

  SECTIONS = ("title", "summary", "steps", "example", "use", "tips")

  def _cards(self):
    """(page, choice, card) for every algorithm / list type / order."""
    from topics import TOPICS
    for topic in TOPICS:
      _view, h = topic.build(FakePage())
      choices = chips(h["algo_row"]) if "algo_row" in h else {None: None}
      for name, chip in choices.items():
        if chip:
          chip.on_click(None)
        yield topic.NAME, name, h["about_card"]()

  def test_every_choice_has_a_complete_card(self):
    seen = 0
    for page, choice, card in self._cards():
      with self.subTest(page=page, choice=choice):
        self.assertIsNotNone(card, "the (i) button has nothing to show")
        about, rows, note, _active = card
        for key in self.SECTIONS:
          self.assertTrue(about.get(key), f"missing {key}")
        self.assertTrue(rows and note, "missing the complexity part")
        seen += 1
    # the array, 7 sorts, 3 list types, 2 stacks and 2 queues (array,
    # linked list), 2 trees (binary tree, BST), 5 graph algorithms
    self.assertEqual(seen, 22)

  def test_the_card_opens_and_closes(self):
    page = FakePage()
    _view, h = sorting.build(page)
    neo_ui.open_about_card(page, *h["about_card"]())
    self.assertTrue(neo_ui.about_card_open())
    self.assertEqual(len(page.overlay), 1)
    neo_ui.close_about_card()
    self.assertFalse(neo_ui.about_card_open())
    self.assertEqual(page.overlay, [])

  def test_sorting_examples_match_the_algorithms(self):
    from topics import sorting_logic as S
    for name, info in S.ALGORITHMS.items():
      example = info["about"]["example"]
      start = example.split("\n")[0].split("]")[0] + "]"
      values = [int(v) for v in start.strip("[]").split(",")]
      final = example.split("[")[-1].split("]")[0]
      with self.subTest(algorithm=name):
        a = list(values)
        for _ in info["steps"](a):
          pass
        self.assertEqual(a, sorted(values))
        self.assertEqual([int(v) for v in final.split(",")], sorted(values))

  def test_graph_and_tree_examples_match_the_algorithms(self):
    from topics import dijkstra_logic as D
    from topics import graphs_logic as G
    from topics import trees_logic as T
    tree = T.build("Binary Search Tree", [8, 3, 10, 1, 6])
    end = T.run(T.operation(tree, "inorder"))[-1]["output"]
    self.assertIn(", ".join(map(str, end)), T.ABOUT["bst"]["example"])
    tree = T.build("Binary Tree", [1, 2, 3, 4, 5])
    end = T.run(T.operation(tree, "levelorder"))[-1]["output"]
    self.assertIn(", ".join(map(str, end)), T.ABOUT["bt"]["example"])
    self.assertIn(f"height: {tree.height()}", T.ABOUT["bt"]["example"])
    small = D.Graph({n: (0, 0) for n in "ABC"},
                    [("A", "B", 4), ("A", "C", 2), ("B", "C", 1)])
    self.assertEqual(D.dijkstra(small, "A")[-1].extra["dist"]["B"], 3)
    mst = D.Graph({n: (0, 0) for n in "ABCD"},
                  [("A", "B", 4), ("A", "C", 2), ("B", "C", 1), ("C", "D", 5)])
    self.assertEqual(G.prim(mst, "A")[-1].extra["total"], 8)
    self.assertEqual(G.kruskal(mst)[-1].extra["total"], 8)


class AboutPage(unittest.TestCase):

  def test_screens_and_team_cards(self):
    view = build_about()
    view.data["go"]("team")
    self.assertEqual(view.data["state"]["at"], "team")
    view.data["go"]("intro")
    self.assertEqual(view.data["state"]["at"], "intro")
    team = next(n for n in walk(view)
                if isinstance(getattr(n, "data", None), dict)
                and "toggle" in n.data)
    with no_waiting():
      run(team.data["toggle"](1))     # open a card
      run(team.data["toggle"](1))     # and close it again
      team.data["filter"]("Backend")


if __name__ == "__main__":
  unittest.main()


class SortingAfterSwitching(unittest.TestCase):

  def test_bars_still_update_after_switching_algorithm(self):
    """Switching algorithm rebuilds the bars with the same numbers. The new
    bars must be the ones on screen (Flet skips setting a property to an
    equal value), or no colors or pointers would show."""
    import flet as ft
    for name in ("Bubble", "Selection", "Insertion", "Merge", "Quick"):
      with self.subTest(algorithm=name):
        _view, h = sorting.build(FakePage())
        chips(h["algo_row"])[name].on_click(None)
        for _ in range(9):
          h["playback"]["step"].on_click(None)
        shown = {name for t in walk(h["viz_area"])
                 if isinstance(t, ft.Text) and t.font_family == "Consolas"
                 and t.value for name in t.value.split(", ")}
        self.assertEqual(shown, set(state_of(h)["pointers"]))
