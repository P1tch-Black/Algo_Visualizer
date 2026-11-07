"""Graphs: BFS / DFS, random graphs, and editing the graph on the page."""

import itertools
import unittest

from topics import dijkstra_logic as D
from topics import graph_search_logic as S
from topics import graphs

from tests.helpers import FakePage, chips, state_of, walk


def _graphs():
  return [D.PRESETS["Classic"]] + [D.random_graph(n, seed=s)
                                   for n in range(3, 11) for s in range(10)]


def _hops(graph, source):
  """Plain BFS distances (in edges), for checking."""
  dist, frontier = {source: 0}, [source]
  while frontier:
    nxt = []
    for u in frontier:
      for v, _w in graph.adj[u]:
        if v not in dist:
          dist[v] = dist[u] + 1
          nxt.append(v)
    frontier = nxt
  return dist


def _dfs_order(graph, u, seen=None):
  seen = [] if seen is None else seen
  seen.append(u)
  for v, _w in sorted(graph.adj[u]):
    if v not in seen:
      _dfs_order(graph, v, seen)
  return seen


class Searches(unittest.TestCase):

  def test_bfs_levels_are_the_fewest_hops(self):
    for graph in _graphs():
      for source in graph.nodes:
        last = S.bfs(graph, source)[-1]
        self.assertEqual(last.extra["level"], _hops(graph, source))
        self.assertEqual(sorted(last.extra["order"]),
                         sorted(_hops(graph, source)))

  def test_dfs_order_matches_a_plain_dfs(self):
    for graph in _graphs():
      for source in graph.nodes:
        last = S.dfs(graph, source)[-1]
        self.assertEqual(last.extra["order"], _dfs_order(graph, source))
        self.assertEqual(last.extra["stack"], [])

  def test_tree_edges_reach_every_visited_node_once(self):
    for graph in _graphs():
      for algo in (S.bfs, S.dfs):
        last = algo(graph, "A")[-1]
        self.assertEqual(len(last.extra["parent"]),
                         len(last.extra["order"]) - 1)

  def test_every_frame_has_a_code_line(self):
    graph = D.PRESETS["Classic"]
    for key, algo in (("bfs", S.bfs), ("dfs", S.dfs)):
      used = {f.pseudocode_line for f in algo(graph, "A")}
      self.assertTrue(used <= set(range(len(S.PSEUDOCODE[key]))))
      for language in S.LANGUAGES:
        _lines, mapping = S.load(key, language)
        self.assertEqual(used - set(mapping), set(), (key, language))

  def test_about_examples(self):
    g = D.Graph({n: (0, 0) for n in "ABCDE"},
                [("A", "B", 1), ("A", "C", 1), ("B", "D", 1), ("C", "D", 1),
                 ("D", "E", 1)])
    self.assertIn(", ".join(S.bfs(g, "A")[-1].extra["order"]),
                  S.ABOUT["bfs"]["example"])
    self.assertIn(", ".join(S.dfs(g, "A")[-1].extra["order"]),
                  S.ABOUT["dfs"]["example"])


class RandomGraphs(unittest.TestCase):

  def test_connected_and_no_edges_cross(self):
    for graph in _graphs()[1:]:
      self.assertEqual(len(_hops(graph, "A")), len(graph.nodes))
      pos = graph.nodes
      for (a, b, _), (c, d, _) in itertools.combinations(graph.edges, 2):
        if len({a, b, c, d}) == 4:
          self.assertFalse(D._crosses(pos[a], pos[b], pos[c], pos[d]),
                           (a, b, c, d))

  def test_nodes_stay_in_the_drawing_area(self):
    for graph in _graphs():
      for x, y in graph.nodes.values():
        self.assertTrue(0 < x < 640 and 0 < y < 380)


class ThePage(unittest.TestCase):

  def test_edit_the_graph(self):
    _view, h = graphs.build(FakePage())
    st = state_of(h)
    edges = lambda: {D.edge_key(u, v): w for u, v, w in st["graph"].edges}
    h["value_field"].value = "a-f 9"
    h["buttons"]["Add edge"].on_click(None)
    self.assertEqual(edges()["A-F"], 9)
    h["value_field"].value = "A F 3"           # change the weight
    h["buttons"]["Add edge"].on_click(None)
    self.assertEqual(edges()["A-F"], 3)
    h["value_field"].value = "A-F"
    h["buttons"]["Remove edge"].on_click(None)
    self.assertNotIn("A-F", edges())
    before = edges()
    for bad in ("A-Z 3", "A-A 2", "hello", "A-B 500", "A-B"):
      h["value_field"].value = bad
      h["buttons"]["Add edge"].on_click(None)
    self.assertEqual(edges(), before)

  def test_random_and_the_nodes_slider_make_new_graphs(self):
    _view, h = graphs.build(FakePage())
    st = state_of(h)
    h["nodes_slider"].value = 9
    h["nodes_slider"].on_change(type("E", (), {"control": h["nodes_slider"]}))
    self.assertEqual(len(st["graph"].nodes), 9)
    self.assertIn(st["source"], st["graph"].nodes)
    h["buttons"]["Classic"].on_click(None)
    self.assertEqual(len(st["graph"].nodes), 6)

  def test_every_algorithm_and_view_plays_to_the_end(self):
    _view, h = graphs.build(FakePage())
    st = state_of(h)
    for algo, chip in chips(h["algo_row"]).items():
      chip.on_click(None)
      for name, view_chip in chips(h["view_row"]).items():
        view_chip.on_click(None)
        with self.subTest(algorithm=algo, view=name):
          for _ in range(400):
            h["playback"]["step"].on_click(None)
            if st["index"] >= len(st["steps"]) - 1:
              break
          self.assertTrue(st["steps"][-1].description.startswith("Done"))
          self.assertTrue(list(walk(h["viz_area"])))
          h["playback"]["reset"].on_click(None)
