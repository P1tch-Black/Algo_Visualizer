"""The algorithms give the right answers, checked against simple reference
versions (not against themselves)."""

import itertools
import random
import unittest

from topics import dijkstra_logic as D
from topics import graphs_logic as G
from topics import linked_list_logic as LL
from topics import sorting_logic as S
from topics import trees_logic as T


def _test_arrays(low, high):
  rng = random.Random(1)
  arrays = [[0, 0, 1], [high, low, high // 2, 10 % (high + 1)]]
  for n in (2, 3, 5, 8, 13, 25, 60):
    arrays += [[rng.randint(low, high) for _ in range(n)],   # random
               list(range(n)), list(range(n, 0, -1)),        # sorted, reversed
               [min(7, high)] * n]                           # all equal
  return [[min(max(v, low), high) for v in a] for a in arrays]


class Sorting(unittest.TestCase):

  def test_every_algorithm_sorts(self):
    for name, info in S.ALGORITHMS.items():
      low, _, high = info.get("values", S.DEFAULT_VALUES)
      for arr in _test_arrays(low, high):
        with self.subTest(algorithm=name, array=arr):
          a = list(arr)
          for _step, state in info["steps"](a):
            for i in state.get("marks") or {}:
              self.assertTrue(0 <= i < len(a), f"mark {i} out of range")
          self.assertEqual(a, sorted(arr))

  def _counts(self, name, arr):
    info = S.ALGORITHMS[name]
    counts, a = S.empty_counts(info), list(arr)
    for step, state in info["steps"](a):
      S.count_step(info, counts, step, state)
    return counts

  def _real_swaps(self, name, arr):
    """Steps after which the array really changed."""
    a, before, n = list(arr), list(arr), 0
    for _step, _state in S.ALGORITHMS[name]["steps"](a):
      n += a != before
      before = list(a)
    return n

  def test_swap_counters_count_only_real_swaps(self):
    rng = random.Random(3)
    for _ in range(200):
      arr = [rng.randint(0, 20) for _ in range(rng.randint(2, 25))]
      for name in ("Selection", "Quick"):
        with self.subTest(algorithm=name, array=arr):
          self.assertEqual(self._counts(name, arr)["Swaps"],
                           self._real_swaps(name, arr))

  def test_quick_sort_on_sorted_array_makes_no_swaps(self):
    self.assertEqual(self._counts("Quick", [1, 2, 3, 4, 5])["Swaps"], 0)

  def test_insertion_comparisons_match_reference(self):
    def reference(arr):
      a, n = list(arr), 0
      for i in range(1, len(a)):
        key, j = a[i], i - 1
        while j >= 0:
          n += 1
          if a[j] <= key:
            break
          a[j + 1], j = a[j], j - 1
        a[j + 1] = key
      return n
    rng = random.Random(4)
    for _ in range(200):
      arr = [rng.randint(0, 20) for _ in range(rng.randint(2, 25))]
      self.assertEqual(self._counts("Insertion", arr)["Comparisons"],
                       reference(arr))

  def test_parse_numbers(self):
    self.assertEqual(S.parse_numbers("5,3,8"), [5, 3, 8])
    self.assertEqual(S.parse_numbers(" 4 ; 5 "), [4, 5])
    self.assertEqual(S.parse_numbers("5 3 8 1"), [5, 3, 8, 1])
    self.assertEqual(len(S.parse_numbers(",".join(["1"] * S.MAX_SIZE))),
                     S.MAX_SIZE)
    too_many = ",".join(["1"] * (S.MAX_SIZE + 1))
    for bad in ("", "1", "a,b", "1.5,2", "-1,2", "1000,1", too_many):
      with self.subTest(text=bad), self.assertRaises(ValueError):
        S.parse_numbers(bad)


class LinkedLists(unittest.TestCase):

  def test_random_operations_match_a_python_list(self):
    rng = random.Random(5)
    for mode in ("single", "double", "circular"):
      for _trial in range(150):
        model = [rng.randint(1, 9) for _ in range(rng.randint(0, 6))]
        lst = LL.build_list(mode, model)
        for _ in range(12):
          n, op = len(model), rng.choice(["ins", "del_at", "del_val",
                                          "search", "get"])
          if op == "ins":
            pos, value = rng.randint(0, n), rng.randint(1, 9)
            steps = LL.insert_steps(lst, mode, pos, value)
            model.insert(pos, value)
          elif not n:
            continue
          elif op == "del_at":
            pos = rng.randint(0, n - 1)
            steps = LL.delete_at_steps(lst, mode, pos)
            del model[pos]
          elif op == "del_val":
            value = rng.randint(1, 9)
            steps = LL.delete_value_steps(lst, mode, value)
            if value in model:
              model.remove(value)
          elif op == "search":
            steps = LL.search_value_steps(lst, mode, rng.randint(1, 9))
          else:
            steps = LL.get_at_steps(lst, mode, rng.randint(0, n - 1))
          for _state in steps:
            pass
          self.assertEqual(lst.to_list(), model, f"{mode} after {op}")
          self.assertEqual(lst.size, len(model))


class Trees(unittest.TestCase):
  """Every tree operation, on hundreds of random trees, against plain
  reference code."""

  @staticmethod
  def play(gen):
    try:
      while True:
        next(gen)
    except StopIteration as done:
      return done.value

  @staticmethod
  def order(node, how):
    if node is None:
      return []
    left, right = Trees.order(node.left, how), Trees.order(node.right, how)
    return {"preorder": [node.value] + left + right,
            "inorder": left + [node.value] + right,
            "postorder": left + right + [node.value]}[how]

  @staticmethod
  def is_bst(node, low=-10 ** 9, high=10 ** 9):
    return node is None or (low < node.value < high
                            and Trees.is_bst(node.left, low, node.value)
                            and Trees.is_bst(node.right, node.value, high))

  def test_every_operation_on_random_trees(self):
    rng = random.Random(6)
    for _ in range(300):
      kind = rng.choice(T.KINDS)
      values = rng.sample(range(1, 60), rng.randint(0, 12))
      tree = T.build(kind, values)
      bst = kind == "Binary Search Tree"
      with self.subTest(kind=kind, values=values):
        if bst:
          self.assertTrue(self.is_bst(tree.root))
          self.assertEqual(self.order(tree.root, "inorder"), sorted(values))
        else:   # filled level by level, in insert order
          self.assertEqual(tree.values(), values)
        for how in ("preorder", "inorder", "postorder"):
          end = self.play(T.operation(tree.copy(), how))
          if values:
            self.assertIn(", ".join(map(str, self.order(tree.root, how))),
                          end)
        if values:
          self.assertIn(", ".join(map(str, tree.values())),
                        self.play(T.operation(tree.copy(), "levelorder")))
        self.assertIn(str(tree.height()),
                      self.play(T.operation(tree.copy(), "height")))
        x = rng.choice(values + [99])
        end = self.play(T.operation(tree.copy(), "search", x))
        self.assertEqual("Found" in end, x in values)
        after = tree.copy()
        self.play(T.operation(after, "delete", x))
        self.assertEqual(sorted(after.values()),
                         sorted(v for v in values if v != x))
        if bst:
          self.assertTrue(self.is_bst(after.root))
        if bst and values:
          self.assertIn(str(min(values)),
                        self.play(T.operation(tree.copy(), "min")))
          self.assertIn(str(max(values)),
                        self.play(T.operation(tree.copy(), "max")))
        grown = tree.copy()
        y = rng.randint(1, 80)
        self.play(T.operation(grown, "insert", y))
        if bst:
          self.assertEqual(self.order(grown.root, "inorder"),
                           sorted(set(values + [y])))
        else:
          self.assertEqual(grown.values(), values + [y])

  def test_bst_delete_covers_all_three_cases(self):
    # 8 has two children, 10 only a right one (14), 6 only a left one (4),
    # 1 is a leaf
    for value, want in ((8, "succ_start"), (10, "ret_right"),
                        (6, "ret_left"), (1, "ret_right")):
      tree = T.build("Binary Search Tree", [8, 3, 10, 1, 6, 14, 4])
      steps = [s["step"] for s in T.run(T.operation(tree, "delete", value))]
      self.assertIn(want, steps, value)
      self.assertNotIn(value, tree.values())

  def test_duplicates_are_refused_by_the_bst(self):
    tree = T.build("Binary Search Tree", [5])
    steps = [s["step"] for s in T.run(T.operation(tree, "insert", 5))]
    self.assertEqual(steps[-1], "dup")
    self.assertEqual(tree.values(), [5])


def _graphs():
  return (list(D.PRESETS.values())
          + [D.random_graph(n, seed=s) for n in range(3, 8) for s in range(12)])


class Graphs(unittest.TestCase):

  def test_dijkstra_matches_floyd_warshall(self):
    for graph in _graphs():
      inf = float("inf")
      dist = {a: {b: 0 if a == b else inf for b in graph.nodes}
              for a in graph.nodes}
      for u, v, w in graph.edges:
        dist[u][v] = min(dist[u][v], w)
        dist[v][u] = min(dist[v][u], w)
      for k in graph.nodes:
        for i in graph.nodes:
          for j in graph.nodes:
            dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j])
      for source in graph.nodes:
        final = D.dijkstra(graph, source)[-1].extra["dist"]
        self.assertEqual(final, dist[source])

  def test_prim_and_kruskal_find_the_minimum_spanning_tree(self):
    for graph in _graphs():
      names = list(graph.nodes)
      if len(graph.edges) > 14:
        continue   # the brute force below would be slow
      best = None
      for combo in itertools.combinations(graph.edges, len(names) - 1):
        parent = {n: n for n in names}

        def find(x):
          while parent[x] != x:
            x = parent[x]
          return x
        if all(find(u) != find(v) and not parent.update({find(u): find(v)})
               for u, v, _ in combo):
          weight = sum(w for *_, w in combo)
          best = weight if best is None else min(best, weight)
      prim = G.prim(graph, sorted(names)[0])[-1].extra["total"]
      kruskal = G.kruskal(graph)[-1].extra["total"]
      self.assertEqual((prim, kruskal), (best, best))


if __name__ == "__main__":
  unittest.main()


class SortingPointers(unittest.TestCase):
  """The pointers under the bars (i, j, min_idx...) point at real bars and
  are named as in the code."""

  def test_pointers_are_real_indexes_named_as_in_the_code(self):
    import random as _random
    from topics import sorting_logic as logic
    for name in ("Bubble", "Selection", "Insertion", "Merge", "Quick"):
      info = logic.ALGORITHMS[name]
      code = info["code"]["Python"][0]
      seen = set()
      for trial in range(20):
        arr = [_random.randint(1, 40) for _ in range(_random.randint(1, 12))]
        for _step, state in info["steps"](arr):
          for pointer, index in (state.get("pointers") or {}).items():
            seen.add(pointer)
            with self.subTest(sort=name, pointer=pointer):
              self.assertTrue(0 <= index < len(arr), (pointer, index, arr))
      with self.subTest(sort=name):
        self.assertTrue(seen, "no pointers at all")
        for pointer in seen:
          self.assertIn(pointer.replace("+", " + "), code)
