"""Tree logic only: no UI code in this file.

Written by a classmate as a small package (step.py, bst.py, traversals.py,
snippets.py). The parts for trees are combined here into one file, with the
code itself unchanged.

How it fits together:
  * BST builds the tree (insert refuses duplicates).
  * traverse(root, order) runs a whole pre-order / in-order / post-order
    traversal and returns a list of Step frames. Each frame has a
    description, the pseudocode line being run, the highlighted nodes and
    the output so far. The page plays these frames one by one.
  * load(order, language) returns the C / C++ / Java / Python code plus
    which code lines belong to each pseudocode line.
"""

import re
from dataclasses import dataclass, field


# =====================================================================
#  step.py
# =====================================================================
@dataclass
class Step:
    """One frame in an algorithm animation."""

    description: str
    pseudocode_line: int
    highlights: dict = field(default_factory=dict)
    counters: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)


# =====================================================================
#  bst.py
# =====================================================================
class Node:
    __slots__ = ("value", "left", "right")

    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None


class BST:
    def __init__(self, values=()):
        self.root = None
        for value in values:
            self.insert(value)

    def insert(self, value):
        """Insert a value. Returns False if the value already exists."""
        if self.root is None:
            self.root = Node(value)
            return True

        current = self.root

        while True:
            if value == current.value:
                return False

            if value < current.value:
                if current.left is None:
                    current.left = Node(value)
                    return True
                current = current.left
            else:
                if current.right is None:
                    current.right = Node(value)
                    return True
                current = current.right

    def height(self):
        """Return the number of levels in the tree."""
        def get_height(node):
            if node is None:
                return 0
            return 1 + max(get_height(node.left), get_height(node.right))

        return get_height(self.root)


# =====================================================================
#  traversals.py
# =====================================================================
PSEUDOCODE = {
    "preorder": [
        "preorder(node):",
        "  if node is null: return",
        "  visit(node)",
        "  preorder(node.left)",
        "  preorder(node.right)",
    ],
    "inorder": [
        "inorder(node):",
        "  if node is null: return",
        "  inorder(node.left)",
        "  visit(node)",
        "  inorder(node.right)",
    ],
    "postorder": [
        "postorder(node):",
        "  if node is null: return",
        "  postorder(node.left)",
        "  postorder(node.right)",
        "  visit(node)",
    ],
}

PARTS = {
    "preorder": [("visit", 2), ("left", 3), ("right", 4)],
    "inorder": [("left", 2), ("visit", 3), ("right", 4)],
    "postorder": [("left", 2), ("right", 3), ("visit", 4)],
}


def traverse(root, order):
    """Return animation steps for a tree traversal."""
    if order not in PARTS:
        raise ValueError(f"Unknown traversal order: {order}")

    steps = []
    output = []
    numbers = {}
    stats = {"calls": 0, "returns": 0}   # for the counters strip

    def snapshot(description, line, event, current=None):
        highlights = {value: "visited" for value in output}

        if current is not None:
            highlights[current] = "current"

        steps.append(
            Step(
                description=description,
                pseudocode_line=line,
                highlights=highlights,
                counters={"visited": len(output), **stats},
                extra={
                    "event": event,
                    "output": list(output),
                    "order": dict(numbers),
                },
            )
        )

    def walk(node):
        if node is None:
            return

        value = node.value
        stats["calls"] += 1
        snapshot(f"Arrive at node {value}", 0, "enter", value)

        for part, line in PARTS[order]:
            if part == "visit":
                output.append(value)
                numbers[value] = len(output)
                snapshot(f"Visit node {value}", line, "visit", value)
            elif part == "left":
                walk(node.left)
            else:
                walk(node.right)

        stats["returns"] += 1
        snapshot(f"Return from node {value}", 1, "return")

    if root is None:
        snapshot("The tree is empty", 1, "empty")
    else:
        walk(root)
        snapshot(f"Done: {order} = {output}", 0, "done")

    return steps


# =====================================================================
#  snippets.py (tree orders only; Dijkstra's code goes in its own file)
# =====================================================================
# Code shown in the code panel, one string per algorithm and language.
# 
# Each line may end with a tag like  @@3  meaning "this line belongs to pseudocode line 3"
# (the index into the algorithm's PSEUDOCODE list). Several code lines can share a tag, and
# lines with no tag (e.g. a closing brace) are shown but never highlighted. Tags are
# removed before display. Keep snippets function-only and start every line at the left edge.
LANGUAGES = ["Python", "C", "C++", "Java"]
_KEY = {"Python": "python", "C": "c", "C++": "cpp", "Java": "java"}
TAG = re.compile(r"\s*@@(\d+)\s*$")

SNIPPETS = {
    # ------------------------------------------------------------------ preorder
    "preorder": {
        "python": r'''
def preorder(node, out):                @@0
    if node is None:                    @@1
        return                          @@1
    out.append(node.value)              @@2
    preorder(node.left, out)            @@3
    preorder(node.right, out)           @@4
''',
        "c": r'''
void preorder(Node *n) {                @@0
    if (n == NULL)                      @@1
        return;                         @@1
    printf("%d ", n->value);            @@2
    preorder(n->left);                  @@3
    preorder(n->right);                 @@4
}
''',
        "cpp": r'''
void preorder(Node* n, vector<int>& out) {   @@0
    if (n == nullptr)                   @@1
        return;                         @@1
    out.push_back(n->value);            @@2
    preorder(n->left, out);             @@3
    preorder(n->right, out);            @@4
}
''',
        "java": r'''
static void preorder(Node n, List<Integer> out) {   @@0
    if (n == null)                      @@1
        return;                         @@1
    out.add(n.value);                   @@2
    preorder(n.left, out);              @@3
    preorder(n.right, out);             @@4
}
''',
    },
    # ------------------------------------------------------------------- inorder
    "inorder": {
        "python": r'''
def inorder(node, out):                 @@0
    if node is None:                    @@1
        return                          @@1
    inorder(node.left, out)             @@2
    out.append(node.value)              @@3
    inorder(node.right, out)            @@4
''',
        "c": r'''
void inorder(Node *n) {                 @@0
    if (n == NULL)                      @@1
        return;                         @@1
    inorder(n->left);                   @@2
    printf("%d ", n->value);            @@3
    inorder(n->right);                  @@4
}
''',
        "cpp": r'''
void inorder(Node* n, vector<int>& out) {    @@0
    if (n == nullptr)                   @@1
        return;                         @@1
    inorder(n->left, out);              @@2
    out.push_back(n->value);            @@3
    inorder(n->right, out);             @@4
}
''',
        "java": r'''
static void inorder(Node n, List<Integer> out) {    @@0
    if (n == null)                      @@1
        return;                         @@1
    inorder(n.left, out);               @@2
    out.add(n.value);                   @@3
    inorder(n.right, out);              @@4
}
''',
    },
    # ----------------------------------------------------------------- postorder
    "postorder": {
        "python": r'''
def postorder(node, out):               @@0
    if node is None:                    @@1
        return                          @@1
    postorder(node.left, out)           @@2
    postorder(node.right, out)          @@3
    out.append(node.value)              @@4
''',
        "c": r'''
void postorder(Node *n) {               @@0
    if (n == NULL)                      @@1
        return;                         @@1
    postorder(n->left);                 @@2
    postorder(n->right);                @@3
    printf("%d ", n->value);            @@4
}
''',
        "cpp": r'''
void postorder(Node* n, vector<int>& out) {  @@0
    if (n == nullptr)                   @@1
        return;                         @@1
    postorder(n->left, out);            @@2
    postorder(n->right, out);           @@3
    out.push_back(n->value);            @@4
}
''',
        "java": r'''
static void postorder(Node n, List<Integer> out) {  @@0
    if (n == null)                      @@1
        return;                         @@1
    postorder(n.left, out);             @@2
    postorder(n.right, out);            @@3
    out.add(n.value);                   @@4
}
''',
    },
}


def has(algo, lang):
    return _KEY.get(lang) in SNIPPETS.get(algo, {})


def load(algo, lang):
    """Return (display_lines, mapping). mapping: pseudocode line -> [0-based code line numbers]."""
    lines, mapping = [], {}
    text = SNIPPETS[algo][_KEY[lang]].strip("\n")
    for n, raw in enumerate(text.splitlines()):
        m = TAG.search(raw)
        if m:
            mapping.setdefault(int(m.group(1)), []).append(n)
        lines.append(TAG.sub("", raw))
    return lines, mapping


# =====================================================================
#  Learning extras (the strip under the drawing)
# =====================================================================
# Each frame's counters (see traverse) shown under the tree, in this order.
COUNTER_LABELS = [("calls", "Calls"), ("visited", "Visited"),
                  ("returns", "Returns")]

ORDER_NOTES = {
    "preorder": "Pre-order visits a node before its children (root first), "
                "which is how you would copy a tree.",
    "inorder": "In-order visits left, node, right. On a binary search tree "
               "that lists the values in sorted order.",
    "postorder": "Post-order visits both children before the node (root "
                 "last), which is how you would delete a tree safely.",
}
COMPLEXITY_NOTE = ("Every traversal visits each of the n nodes once: O(n) time. "
                   "The space is the recursion stack, O(h) for a tree of height h: "
                   "about log2 n when the tree is balanced, but up to n when every "
                   "value goes the same way (e.g. inserting numbers in sorted "
                   "order). Inserting into the BST also walks one path: O(h).")


def counts_for(step):
    """{label: number} for the strip; `step` None gives zeros."""
    counters = step.counters if step is not None else {}
    return {label: counters.get(key, 0) for key, label in COUNTER_LABELS}


def complexity_rows():
    return [("Traversal", "O(n)"), ("Space", "O(h)"), ("BST insert", "O(h)")]


def complexity_note(order):
    return ORDER_NOTES[order] + " " + COMPLEXITY_NOTE
