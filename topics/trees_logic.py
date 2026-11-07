"""Tree logic only: no UI code in this file.

Two kinds of tree (the switcher at the top of the page):
    Binary Tree          each node has up to two children, in no order.
                         Insert fills it level by level (left to right),
                         so it stays complete; search and delete look at
                         every node with a queue (level order, BFS).
    Binary Search Tree   left subtree < node < right subtree, so insert,
                         search, delete, min and max walk one path: O(h).
Both have the four traversals (pre-, in-, post- and level-order) and
height.

Each operation is a generator over a Tree. It changes the tree exactly as
the code in the code panel would, and yields one dict per line of code:
    {"step": a step of the operation's code (see line_map),
     "message": the status line,
     "marks": {node id: "current" | "visited" | "path" | "found" | "new" |
               "remove" | "succ"},
     "labels": {node id: [names]}  pointer names drawn under the node,
     "badges": {node id: text}     a small badge (visit order, height),
     "vars": {name: value}         shown above the tree,
     "queue": [node ids] (BFS), "stack": [node ids] (recursion),
     "output": [values] (traversals),
     "count": a counter name (or a list of them) this step adds one to,
     "kind": "error" for problems (not found, empty tree...),
     "new": the id of a node just linked in}
The generator's return value is the final message.
"""

import random

KINDS = ["Binary Tree", "Binary Search Tree"]
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
COMMENT_MARK = {"Python": "#", "Pseudocode": "//", "C++": "//", "C": "//",
                "Java": "//"}
TRAVERSALS = ["Pre-order", "In-order", "Post-order", "Level-order"]
_TRAVERSAL_OPS = {"Pre-order": "preorder", "In-order": "inorder",
                  "Post-order": "postorder", "Level-order": "levelorder"}
MAX_NODES = 25
MAX_VALUE = 999


# =====================================================================
#  THE TREE
# =====================================================================
class Node:
  __slots__ = ("id", "value", "left", "right")

  def __init__(self, node_id, value):
    self.id = node_id
    self.value = value
    self.left = None
    self.right = None


class Tree:
  """A binary tree (kind "bt") or a binary search tree (kind "bst"). Every
  node has an id, so two nodes with the same value stay apart."""

  def __init__(self, kind="bst"):
    self.kind = kind
    self.root = None
    self.next_id = 1

  def new_node(self, value):
    node = Node(self.next_id, value)
    self.next_id += 1
    return node

  def copy(self):
    other = Tree(self.kind)
    other.next_id = self.next_id

    def dup(node):
      if node is None:
        return None
      twin = Node(node.id, node.value)
      twin.left, twin.right = dup(node.left), dup(node.right)
      return twin
    other.root = dup(self.root)
    return other

  def level_order(self):
    out, queue = [], [self.root] if self.root else []
    while queue:
      node = queue.pop(0)
      out.append(node)
      queue += [c for c in (node.left, node.right) if c is not None]
    return out

  def values(self):
    return [node.value for node in self.level_order()]

  def size(self):
    return len(self.level_order())

  def height(self):
    def h(node):
      return -1 if node is None else 1 + max(h(node.left), h(node.right))
    return h(self.root)

  def leaves(self):
    return sum(1 for n in self.level_order()
               if n.left is None and n.right is None)

  def find(self, node_id):
    return next((n for n in self.level_order() if n.id == node_id), None)

  def add(self, value):
    """Insert without the step by step (for random trees)."""
    for _ in run(insert_steps(self, value)):
      pass


def run(gen):
  """Every state of an operation (the final message is dropped)."""
  out = []
  try:
    while True:
      out.append(next(gen))
  except StopIteration:
    return out


def build(kind, values):
  tree = Tree("bst" if kind == "Binary Search Tree" else "bt")
  for value in values:
    tree.add(value)
  return tree


def random_tree(kind, count):
  return build(kind, random.sample(range(1, 100),
                                   max(0, min(MAX_NODES, count))))


# =====================================================================
#  THE CODE (shown in the code panel)
# =====================================================================
# CODE[operation][language] is the listing. STEPS[operation] lists the
# operation's steps in the order their lines appear, each with the text of
# its line per language (Pseudocode, C, C++, Java, Python): a step's line
# is the first line with that text at or after the previous step's line.
_ORDER = {"Pseudocode": 0, "C": 1, "C++": 2, "Java": 3, "Python": 4}


def _same(text):
  return (text,) * 5


def _dfs_listing(name, parts):
  """Pre-, in- or post-order: the same function with the three parts
  (visit, left, right) in a different order."""
  call = {"left": "{0}(node{1}left)", "right": "{0}(node{1}right)"}
  out = {}
  for lang in LANGUAGE_NAMES:
    dot = "->" if lang in ("C", "C++") else "."
    if lang == "Pseudocode":
      lines = [f"procedure {name}(node)", "    if node = null then return"]
      end = [""]
      tail = ""
    elif lang == "Python":
      lines = [f"def {name}(node):", "    if node is None:", "        return"]
      end, tail = [""], ""
    else:
      null = {"C": "NULL", "C++": "nullptr", "Java": "null"}[lang]
      arg = {"C": "Node *node", "C++": "Node* node", "Java": "Node node"}[lang]
      lines = [f"void {name}({arg}) {{", f"    if (node == {null})",
               "        return;"]
      end, tail = ["}"], ";"
    for part in parts:
      if part == "visit":
        lines.append("    visit(node)" + tail)
      else:
        lines.append("    " + call[part].format(name, dot if lang != "Pseudocode"
                                                  else ".") + tail)
    out[lang] = "\n".join(lines + [e for e in end if e])
  steps = [("enter", (f"procedure {name}(", f"void {name}(", f"void {name}(",
                      f"void {name}(", f"def {name}(")),
           ("check", ("if node = null", "if (node ==", "if (node ==",
                      "if (node ==", "if node is None")),
           ("null_ret", ("then return", "return;", "return;", "return;",
                         "return"))]
  for part in parts:
    if part == "visit":
      steps.append(("visit", _same("visit(node)")))
    else:
      steps.append((part, (f"{name}(node.{part})", f"{name}(node->{part})",
                           f"{name}(node->{part})", f"{name}(node.{part})",
                           f"{name}(node.{part})")))
  return out, steps


_PARTS = {"preorder": ("visit", "left", "right"),
          "inorder": ("left", "visit", "right"),
          "postorder": ("left", "right", "visit")}

CODE, STEPS = {}, {}
for _name, _parts in _PARTS.items():
  CODE[_name], STEPS[_name] = _dfs_listing(_name, _parts)

# ------------------------------------------------------------ level order
CODE["levelorder"] = {
    "Pseudocode": """procedure levelOrder(root)
    if root = null then return
    queue <- [root]
    while queue is not empty do
        node <- dequeue(queue)
        visit(node)
        if node.left != null then enqueue(queue, node.left)
        if node.right != null then enqueue(queue, node.right)""",
    "C": """void levelOrder(Node *root) {
    if (root == NULL)
        return;
    Node *queue[MAX_NODES];
    int head = 0, tail = 0;
    queue[tail++] = root;
    while (head < tail) {
        Node *node = queue[head++];
        visit(node);
        if (node->left != NULL)
            queue[tail++] = node->left;
        if (node->right != NULL)
            queue[tail++] = node->right;
    }
}""",
    "C++": """void levelOrder(Node* root) {
    if (root == nullptr)
        return;
    queue<Node*> q;
    q.push(root);
    while (!q.empty()) {
        Node* node = q.front(); q.pop();
        visit(node);
        if (node->left != nullptr)
            q.push(node->left);
        if (node->right != nullptr)
            q.push(node->right);
    }
}""",
    "Java": """void levelOrder(Node root) {
    if (root == null)
        return;
    Queue<Node> queue = new LinkedList<>();
    queue.add(root);
    while (!queue.isEmpty()) {
        Node node = queue.poll();
        visit(node);
        if (node.left != null)
            queue.add(node.left);
        if (node.right != null)
            queue.add(node.right);
    }
}""",
    "Python": """def level_order(root):
    if root is None:
        return
    queue = deque([root])
    while queue:
        node = queue.popleft()
        visit(node)
        if node.left is not None:
            queue.append(node.left)
        if node.right is not None:
            queue.append(node.right)""",
}
_QUEUE_INIT = ("queue <- [root]", "queue[tail++] = root", "q.push(root)",
               "queue.add(root)", "queue = deque([root])")
_QUEUE_LOOP = ("while queue is not empty", "while (head < tail)",
               "while (!q.empty())", "while (!queue.isEmpty())",
               "while queue:")
_QUEUE_TAKE = ("dequeue(queue)", "queue[head++]", "q.front()", "queue.poll()",
               "queue.popleft()")


def _has(who, side):
  return (f"if {who}.{side} != null", f"if ({who}->{side} != NULL)",
          f"if ({who}->{side} != nullptr)", f"if ({who}.{side} != null)",
          f"if {who}.{side} is not None")


def _push(who, side):
  return (f"enqueue(queue, {who}.{side})", f"queue[tail++] = {who}->{side}",
          f"q.push({who}->{side})", f"queue.add({who}.{side})",
          f"queue.append({who}.{side})")


STEPS["levelorder"] = [
    ("enter", ("procedure levelOrder(", "void levelOrder(", "void levelOrder(",
               "void levelOrder(", "def level_order(")),
    ("check", ("if root = null", "if (root == NULL)", "if (root == nullptr)",
               "if (root == null)", "if root is None")),
    ("null_ret", ("then return", "return;", "return;", "return;", "return")),
    ("init", _QUEUE_INIT), ("loop", _QUEUE_LOOP), ("take", _QUEUE_TAKE),
    ("visit", _same("visit(node)")),
    ("has_left", _has("node", "left")), ("push_left", _push("node", "left")),
    ("has_right", _has("node", "right")), ("push_right", _push("node", "right")),
]

# ----------------------------------------------------------------- height
CODE["height"] = {
    "Pseudocode": """function height(node)
    if node = null then return -1      // an empty tree has height -1
    left <- height(node.left)
    right <- height(node.right)
    return 1 + max(left, right)""",
    "C": """int height(Node *node) {
    if (node == NULL)
        return -1;                     // an empty tree has height -1
    int left = height(node->left);
    int right = height(node->right);
    return 1 + (left > right ? left : right);
}""",
    "C++": """int height(Node* node) {
    if (node == nullptr)
        return -1;                     // an empty tree has height -1
    int left = height(node->left);
    int right = height(node->right);
    return 1 + max(left, right);
}""",
    "Java": """int height(Node node) {
    if (node == null)
        return -1;                     // an empty tree has height -1
    int left = height(node.left);
    int right = height(node.right);
    return 1 + Math.max(left, right);
}""",
    "Python": """def height(node):
    if node is None:
        return -1                      # an empty tree has height -1
    left = height(node.left)
    right = height(node.right)
    return 1 + max(left, right)""",
}
STEPS["height"] = [
    ("enter", ("function height(", "int height(", "int height(", "int height(",
               "def height(")),
    ("check", ("if node = null", "if (node == NULL)", "if (node == nullptr)",
               "if (node == null)", "if node is None")),
    ("null_ret", ("then return -1", "return -1;", "return -1;", "return -1;",
                  "return -1")),
    ("left", ("left <- height(node.left)", "int left = height(node->left)",
              "int left = height(node->left)", "int left = height(node.left)",
              "left = height(node.left)")),
    ("right", ("right <- height(node.right)", "int right = height(node->right)",
               "int right = height(node->right)",
               "int right = height(node.right)", "right = height(node.right)")),
    ("ret", ("return 1 + max", "return 1 + (left > right", "return 1 + max",
             "return 1 + Math.max", "return 1 + max")),
]

# ---------------------------------------------------------- BST: insert
CODE["bst_insert"] = {
    "Pseudocode": """procedure insert(root, value)
    node <- Node(value)
    if root = null then return node
    current <- root
    loop
        if value < current.value then
            if current.left = null then
                current.left <- node
                return root
            current <- current.left
        else if value > current.value then
            if current.right = null then
                current.right <- node
                return root
            current <- current.right
        else
            return root            // already in the tree""",
    "C": """Node *insert(Node *root, int value) {
    Node *node = newNode(value);
    if (root == NULL)
        return node;
    Node *current = root;
    while (1) {
        if (value < current->value) {
            if (current->left == NULL) {
                current->left = node;
                return root;
            }
            current = current->left;
        } else if (value > current->value) {
            if (current->right == NULL) {
                current->right = node;
                return root;
            }
            current = current->right;
        } else {
            free(node);
            return root;           // already in the tree
        }
    }
}""",
    "C++": """Node* insert(Node* root, int value) {
    Node* node = new Node(value);
    if (root == nullptr)
        return node;
    Node* current = root;
    while (true) {
        if (value < current->value) {
            if (current->left == nullptr) {
                current->left = node;
                return root;
            }
            current = current->left;
        } else if (value > current->value) {
            if (current->right == nullptr) {
                current->right = node;
                return root;
            }
            current = current->right;
        } else {
            delete node;
            return root;           // already in the tree
        }
    }
}""",
    "Java": """Node insert(Node root, int value) {
    Node node = new Node(value);
    if (root == null)
        return node;
    Node current = root;
    while (true) {
        if (value < current.value) {
            if (current.left == null) {
                current.left = node;
                return root;
            }
            current = current.left;
        } else if (value > current.value) {
            if (current.right == null) {
                current.right = node;
                return root;
            }
            current = current.right;
        } else {
            return root;           // already in the tree
        }
    }
}""",
    "Python": """def insert(root, value):
    node = Node(value)
    if root is None:
        return node
    current = root
    while True:
        if value < current.value:
            if current.left is None:
                current.left = node
                return root
            current = current.left
        elif value > current.value:
            if current.right is None:
                current.right = node
                return root
            current = current.right
        else:
            return root            # already in the tree""",
}


def _is_null(who, side):
  return (f"if {who}.{side} = null", f"if ({who}->{side} == NULL)",
          f"if ({who}->{side} == nullptr)", f"if ({who}.{side} == null)",
          f"if {who}.{side} is None")


def _assign(target, source):
  """`target = source` in each language (e.g. current.left = node)."""
  arrow = lambda t: t.replace(".", "->")
  return (f"{target} <- {source}", f"{arrow(target)} = {arrow(source)}",
          f"{arrow(target)} = {arrow(source)}", f"{target} = {source}",
          f"{target} = {source}")


def _compare(left, op, right):
  arrow = lambda t: t.replace(".", "->")
  pseudo_op = "=" if op == "==" else op
  return (f"{left} {pseudo_op} {right}", f"({arrow(left)} {op} {arrow(right)})",
          f"({arrow(left)} {op} {arrow(right)})", f"({left} {op} {right})",
          f"{left} {op} {right}")


_MAKE = ("node <- Node(value)", "Node *node = newNode", "Node* node = new Node",
         "Node node = new Node", "node = Node(value)")
_ROOT_NULL = ("if root = null", "if (root == NULL)", "if (root == nullptr)",
              "if (root == null)", "if root is None")
STEPS["bst_insert"] = [
    ("enter", ("procedure insert(", "Node *insert(", "Node* insert(",
               "Node insert(", "def insert(")),
    ("make", _MAKE),
    ("check_empty", _ROOT_NULL),
    ("set_root", ("then return node", "return node;", "return node;",
                  "return node;", "return node")),
    ("start", ("current <- root", "Node *current = root",
               "Node* current = root", "Node current = root",
               "current = root")),
    ("cmp_less", _compare("value", "<", "current.value")),
    ("check_left", _is_null("current", "left")),
    ("link_left", _assign("current.left", "node")),
    ("move_left", _assign("current", "current.left")),
    ("cmp_greater", _compare("value", ">", "current.value")),
    ("check_right", _is_null("current", "right")),
    ("link_right", _assign("current.right", "node")),
    ("move_right", _assign("current", "current.right")),
    ("dup", ("// already in the tree",) * 4 + ("# already in the tree",)),
]

# ---------------------------------------------------------- BST: search
CODE["bst_search"] = {
    "Pseudocode": """procedure search(root, value)
    current <- root
    while current != null do
        if value = current.value then return current
        if value < current.value then
            current <- current.left
        else
            current <- current.right
    return null                    // not in the tree""",
    "C": """Node *search(Node *root, int value) {
    Node *current = root;
    while (current != NULL) {
        if (value == current->value)
            return current;
        if (value < current->value)
            current = current->left;
        else
            current = current->right;
    }
    return NULL;                   // not in the tree
}""",
    "C++": """Node* search(Node* root, int value) {
    Node* current = root;
    while (current != nullptr) {
        if (value == current->value)
            return current;
        if (value < current->value)
            current = current->left;
        else
            current = current->right;
    }
    return nullptr;                // not in the tree
}""",
    "Java": """Node search(Node root, int value) {
    Node current = root;
    while (current != null) {
        if (value == current.value)
            return current;
        if (value < current.value)
            current = current.left;
        else
            current = current.right;
    }
    return null;                   // not in the tree
}""",
    "Python": """def search(root, value):
    current = root
    while current is not None:
        if value == current.value:
            return current
        if value < current.value:
            current = current.left
        else:
            current = current.right
    return None                    # not in the tree""",
}
_NOT_FOUND = ("// not in the tree",) * 4 + ("# not in the tree",)
STEPS["bst_search"] = [
    ("enter", ("procedure search(", "Node *search(", "Node* search(",
               "Node search(", "def search(")),
    ("start", ("current <- root", "Node *current = root",
               "Node* current = root", "Node current = root",
               "current = root")),
    ("loop", ("while current != null", "while (current != NULL)",
              "while (current != nullptr)", "while (current != null)",
              "while current is not None")),
    ("cmp_eq", _compare("value", "==", "current.value")),
    ("found", ("then return current", "return current;", "return current;",
               "return current;", "return current")),
    ("cmp_less", _compare("value", "<", "current.value")),
    ("go_left", _assign("current", "current.left")),
    ("go_right", _assign("current", "current.right")),
    ("not_found", _NOT_FOUND),
]


# ------------------------------------------------------ BST: min and max
def _extreme_listing(side, fname, pyname):
  return {
      "Pseudocode": f"""procedure {fname}(root)
    if root = null then return null
    current <- root
    while current.{side} != null do
        current <- current.{side}
    return current""",
      "C": f"""Node *{fname}(Node *root) {{
    if (root == NULL)
        return NULL;
    Node *current = root;
    while (current->{side} != NULL)
        current = current->{side};
    return current;
}}""",
      "C++": f"""Node* {fname}(Node* root) {{
    if (root == nullptr)
        return nullptr;
    Node* current = root;
    while (current->{side} != nullptr)
        current = current->{side};
    return current;
}}""",
      "Java": f"""Node {fname}(Node root) {{
    if (root == null)
        return null;
    Node current = root;
    while (current.{side} != null)
        current = current.{side};
    return current;
}}""",
      "Python": f"""def {pyname}(root):
    if root is None:
        return None
    current = root
    while current.{side} is not None:
        current = current.{side}
    return current""",
  }, [
      ("enter", (f"procedure {fname}(", f"Node *{fname}(", f"Node* {fname}(",
                 f"Node {fname}(", f"def {pyname}(")),
      ("check", _ROOT_NULL),
      ("empty_ret", ("then return null", "return NULL;", "return nullptr;",
                     "return null;", "return None")),
      ("start", ("current <- root", "Node *current = root",
                 "Node* current = root", "Node current = root",
                 "current = root")),
      ("loop", (f"while current.{side} != null",
                f"while (current->{side} != NULL)",
                f"while (current->{side} != nullptr)",
                f"while (current.{side} != null)",
                f"while current.{side} is not None")),
      ("move", _assign("current", f"current.{side}")),
      ("ret", ("return current", "return current;", "return current;",
               "return current;", "return current")),
  ]


CODE["bst_min"], STEPS["bst_min"] = _extreme_listing("left", "findMin",
                                                     "find_min")
CODE["bst_max"], STEPS["bst_max"] = _extreme_listing("right", "findMax",
                                                     "find_max")

# ---------------------------------------------------------- BST: delete
CODE["bst_delete"] = {
    "Pseudocode": """procedure delete(node, value)
    if node = null then return null          // not in the tree
    if value < node.value then
        node.left <- delete(node.left, value)
    else if value > node.value then
        node.right <- delete(node.right, value)
    else
        if node.left = null then return node.right
        if node.right = null then return node.left
        succ <- node.right                    // two children: the successor
        while succ.left != null do
            succ <- succ.left
        node.value <- succ.value
        node.right <- delete(node.right, succ.value)
    return node""",
    "C": """Node *deleteNode(Node *node, int value) {
    if (node == NULL)
        return NULL;                         // not in the tree
    if (value < node->value)
        node->left = deleteNode(node->left, value);
    else if (value > node->value)
        node->right = deleteNode(node->right, value);
    else {
        if (node->left == NULL) {            // no left child
            Node *right = node->right;
            free(node);
            return right;
        }
        if (node->right == NULL) {           // no right child
            Node *left = node->left;
            free(node);
            return left;
        }
        Node *succ = node->right;            // two children: the successor
        while (succ->left != NULL)
            succ = succ->left;
        node->value = succ->value;
        node->right = deleteNode(node->right, succ->value);
    }
    return node;
}""",
    "C++": """Node* deleteNode(Node* node, int value) {
    if (node == nullptr)
        return nullptr;                      // not in the tree
    if (value < node->value)
        node->left = deleteNode(node->left, value);
    else if (value > node->value)
        node->right = deleteNode(node->right, value);
    else {
        if (node->left == nullptr) {         // no left child
            Node* right = node->right;
            delete node;
            return right;
        }
        if (node->right == nullptr) {        // no right child
            Node* left = node->left;
            delete node;
            return left;
        }
        Node* succ = node->right;            // two children: the successor
        while (succ->left != nullptr)
            succ = succ->left;
        node->value = succ->value;
        node->right = deleteNode(node->right, succ->value);
    }
    return node;
}""",
    "Java": """Node delete(Node node, int value) {
    if (node == null)
        return null;                         // not in the tree
    if (value < node.value)
        node.left = delete(node.left, value);
    else if (value > node.value)
        node.right = delete(node.right, value);
    else {
        if (node.left == null)               // no left child
            return node.right;
        if (node.right == null)              // no right child
            return node.left;
        Node succ = node.right;              // two children: the successor
        while (succ.left != null)
            succ = succ.left;
        node.value = succ.value;
        node.right = delete(node.right, succ.value);
    }
    return node;
}""",
    "Python": """def delete(node, value):
    if node is None:
        return None                          # not in the tree
    if value < node.value:
        node.left = delete(node.left, value)
    elif value > node.value:
        node.right = delete(node.right, value)
    else:
        if node.left is None:                # no left child
            return node.right
        if node.right is None:               # no right child
            return node.left
        succ = node.right                    # two children: the successor
        while succ.left is not None:
            succ = succ.left
        node.value = succ.value
        node.right = delete(node.right, succ.value)
    return node""",
}
STEPS["bst_delete"] = [
    ("enter", ("procedure delete(", "Node *deleteNode(", "Node* deleteNode(",
               "Node delete(", "def delete(")),
    ("null_check", ("if node = null", "if (node == NULL)",
                    "if (node == nullptr)", "if (node == null)",
                    "if node is None")),
    ("not_found", _NOT_FOUND),
    ("cmp_less", _compare("value", "<", "node.value")),
    ("go_left", ("node.left <- delete(", "node->left = deleteNode(",
                 "node->left = deleteNode(", "node.left = delete(",
                 "node.left = delete(")),
    ("cmp_greater", _compare("value", ">", "node.value")),
    ("go_right", ("node.right <- delete(node.right, value)",
                  "node->right = deleteNode(node->right, value)",
                  "node->right = deleteNode(node->right, value)",
                  "node.right = delete(node.right, value)",
                  "node.right = delete(node.right, value)")),
    ("no_left", _is_null("node", "left")),
    ("ret_right", ("then return node.right", "return right;", "return right;",
                   "return node.right;", "return node.right")),
    ("no_right", _is_null("node", "right")),
    ("ret_left", ("then return node.left", "return left;", "return left;",
                  "return node.left;", "return node.left")),
    ("succ_start", ("succ <- node.right", "Node *succ = node->right",
                    "Node* succ = node->right", "Node succ = node.right",
                    "succ = node.right")),
    ("succ_loop", ("while succ.left != null", "while (succ->left != NULL)",
                   "while (succ->left != nullptr)", "while (succ.left != null)",
                   "while succ.left is not None")),
    ("succ_move", _assign("succ", "succ.left")),
    ("copy", _assign("node.value", "succ.value")),
    ("del_succ", ("node.right <- delete(node.right, succ.value)",
                  "deleteNode(node->right, succ->value)",
                  "deleteNode(node->right, succ->value)",
                  "delete(node.right, succ.value)",
                  "delete(node.right, succ.value)")),
    ("ret", ("return node", "return node;", "return node;", "return node;",
             "return node")),
]

# ----------------------------------------------------- Binary tree: insert
CODE["bt_insert"] = {
    "Pseudocode": """procedure insert(root, value)
    node <- Node(value)
    if root = null then return node
    queue <- [root]
    while queue is not empty do
        current <- dequeue(queue)
        if current.left = null then
            current.left <- node
            return root
        enqueue(queue, current.left)
        if current.right = null then
            current.right <- node
            return root
        enqueue(queue, current.right)""",
    "C": """Node *insert(Node *root, int value) {
    Node *node = newNode(value);
    if (root == NULL)
        return node;
    Node *queue[MAX_NODES];
    int head = 0, tail = 0;
    queue[tail++] = root;
    while (head < tail) {
        Node *current = queue[head++];
        if (current->left == NULL) {
            current->left = node;
            return root;
        }
        queue[tail++] = current->left;
        if (current->right == NULL) {
            current->right = node;
            return root;
        }
        queue[tail++] = current->right;
    }
    return root;
}""",
    "C++": """Node* insert(Node* root, int value) {
    Node* node = new Node(value);
    if (root == nullptr)
        return node;
    queue<Node*> q;
    q.push(root);
    while (!q.empty()) {
        Node* current = q.front(); q.pop();
        if (current->left == nullptr) {
            current->left = node;
            return root;
        }
        q.push(current->left);
        if (current->right == nullptr) {
            current->right = node;
            return root;
        }
        q.push(current->right);
    }
    return root;
}""",
    "Java": """Node insert(Node root, int value) {
    Node node = new Node(value);
    if (root == null)
        return node;
    Queue<Node> queue = new LinkedList<>();
    queue.add(root);
    while (!queue.isEmpty()) {
        Node current = queue.poll();
        if (current.left == null) {
            current.left = node;
            return root;
        }
        queue.add(current.left);
        if (current.right == null) {
            current.right = node;
            return root;
        }
        queue.add(current.right);
    }
    return root;
}""",
    "Python": """def insert(root, value):
    node = Node(value)
    if root is None:
        return node
    queue = deque([root])
    while queue:
        current = queue.popleft()
        if current.left is None:
            current.left = node
            return root
        queue.append(current.left)
        if current.right is None:
            current.right = node
            return root
        queue.append(current.right)""",
}
STEPS["bt_insert"] = [
    ("enter", ("procedure insert(", "Node *insert(", "Node* insert(",
               "Node insert(", "def insert(")),
    ("make", _MAKE),
    ("check_empty", _ROOT_NULL),
    ("set_root", ("then return node", "return node;", "return node;",
                  "return node;", "return node")),
    ("init", _QUEUE_INIT), ("loop", _QUEUE_LOOP), ("take", _QUEUE_TAKE),
    ("check_left", _is_null("current", "left")),
    ("link_left", _assign("current.left", "node")),
    ("push_left", _push("current", "left")),
    ("check_right", _is_null("current", "right")),
    ("link_right", _assign("current.right", "node")),
    ("push_right", _push("current", "right")),
]

# ----------------------------------------------------- Binary tree: search
CODE["bt_search"] = {
    "Pseudocode": """procedure search(root, value)
    if root = null then return null
    queue <- [root]
    while queue is not empty do
        current <- dequeue(queue)
        if current.value = value then return current
        if current.left != null then enqueue(queue, current.left)
        if current.right != null then enqueue(queue, current.right)
    return null                    // not in the tree""",
    "C": """Node *search(Node *root, int value) {
    if (root == NULL)
        return NULL;
    Node *queue[MAX_NODES];
    int head = 0, tail = 0;
    queue[tail++] = root;
    while (head < tail) {
        Node *current = queue[head++];
        if (current->value == value)
            return current;
        if (current->left != NULL)
            queue[tail++] = current->left;
        if (current->right != NULL)
            queue[tail++] = current->right;
    }
    return NULL;                   // not in the tree
}""",
    "C++": """Node* search(Node* root, int value) {
    if (root == nullptr)
        return nullptr;
    queue<Node*> q;
    q.push(root);
    while (!q.empty()) {
        Node* current = q.front(); q.pop();
        if (current->value == value)
            return current;
        if (current->left != nullptr)
            q.push(current->left);
        if (current->right != nullptr)
            q.push(current->right);
    }
    return nullptr;                // not in the tree
}""",
    "Java": """Node search(Node root, int value) {
    if (root == null)
        return null;
    Queue<Node> queue = new LinkedList<>();
    queue.add(root);
    while (!queue.isEmpty()) {
        Node current = queue.poll();
        if (current.value == value)
            return current;
        if (current.left != null)
            queue.add(current.left);
        if (current.right != null)
            queue.add(current.right);
    }
    return null;                   // not in the tree
}""",
    "Python": """def search(root, value):
    if root is None:
        return None
    queue = deque([root])
    while queue:
        current = queue.popleft()
        if current.value == value:
            return current
        if current.left is not None:
            queue.append(current.left)
        if current.right is not None:
            queue.append(current.right)
    return None                    # not in the tree""",
}
STEPS["bt_search"] = [
    ("enter", ("procedure search(", "Node *search(", "Node* search(",
               "Node search(", "def search(")),
    ("check_empty", _ROOT_NULL),
    ("empty_ret", ("then return null", "return NULL;", "return nullptr;",
                   "return null;", "return None")),
    ("init", _QUEUE_INIT), ("loop", _QUEUE_LOOP), ("take", _QUEUE_TAKE),
    ("cmp", _compare("current.value", "==", "value")),
    ("found", ("then return current", "return current;", "return current;",
               "return current;", "return current")),
    ("has_left", _has("current", "left")),
    ("push_left", _push("current", "left")),
    ("has_right", _has("current", "right")),
    ("push_right", _push("current", "right")),
    ("not_found", _NOT_FOUND),
]

# ----------------------------------------------------- Binary tree: delete
CODE["bt_delete"] = {
    "Pseudocode": """procedure delete(root, value)
    if root = null then return null
    target <- null, last <- null, parent <- null
    queue <- [(root, null)]                    // each node with its parent
    while queue is not empty do
        (current, par) <- dequeue(queue)
        if current.value = value then target <- current
        last <- current, parent <- par         // the deepest node so far
        if current.left != null then enqueue(queue, (current.left, current))
        if current.right != null then enqueue(queue, (current.right, current))
    if target = null then return root          // not in the tree
    target.value <- last.value                 // the deepest node takes its place
    if parent = null then return null          // it was the only node
    if parent.right = last then
        parent.right <- null
    else
        parent.left <- null
    return root""",
    "C": """Node *deleteNode(Node *root, int value) {
    if (root == NULL)
        return NULL;
    Node *queue[MAX_NODES], *parents[MAX_NODES];
    int head = 0, tail = 0;
    Node *target = NULL, *last = NULL, *parent = NULL;
    queue[tail] = root;
    parents[tail++] = NULL;
    while (head < tail) {
        Node *current = queue[head];
        Node *par = parents[head++];
        if (current->value == value)
            target = current;
        last = current;                      // the deepest node so far
        parent = par;
        if (current->left != NULL) {
            queue[tail] = current->left;
            parents[tail++] = current;
        }
        if (current->right != NULL) {
            queue[tail] = current->right;
            parents[tail++] = current;
        }
    }
    if (target == NULL)
        return root;                         // not in the tree
    target->value = last->value;             // the deepest node takes its place
    if (parent == NULL) {
        free(last);
        return NULL;                         // it was the only node
    }
    if (parent->right == last)
        parent->right = NULL;
    else
        parent->left = NULL;
    free(last);
    return root;
}""",
    "C++": """Node* deleteNode(Node* root, int value) {
    if (root == nullptr)
        return nullptr;
    Node *target = nullptr, *last = nullptr, *parent = nullptr;
    queue<pair<Node*, Node*>> q;             // each node with its parent
    q.push({root, nullptr});
    while (!q.empty()) {
        auto [current, par] = q.front(); q.pop();
        if (current->value == value)
            target = current;
        last = current;                      // the deepest node so far
        parent = par;
        if (current->left != nullptr)
            q.push({current->left, current});
        if (current->right != nullptr)
            q.push({current->right, current});
    }
    if (target == nullptr)
        return root;                         // not in the tree
    target->value = last->value;             // the deepest node takes its place
    if (parent == nullptr) {
        delete last;
        return nullptr;                      // it was the only node
    }
    if (parent->right == last)
        parent->right = nullptr;
    else
        parent->left = nullptr;
    delete last;
    return root;
}""",
    "Java": """Node delete(Node root, int value) {
    if (root == null)
        return null;
    Node target = null, last = null, parent = null;
    Queue<Node> queue = new LinkedList<>();  // each node...
    Queue<Node> parents = new LinkedList<>(); // ...with its parent
    queue.add(root);
    parents.add(null);
    while (!queue.isEmpty()) {
        Node current = queue.poll();
        Node par = parents.poll();
        if (current.value == value)
            target = current;
        last = current;                      // the deepest node so far
        parent = par;
        if (current.left != null) {
            queue.add(current.left);
            parents.add(current);
        }
        if (current.right != null) {
            queue.add(current.right);
            parents.add(current);
        }
    }
    if (target == null)
        return root;                         // not in the tree
    target.value = last.value;               // the deepest node takes its place
    if (parent == null)
        return null;                         // it was the only node
    if (parent.right == last)
        parent.right = null;
    else
        parent.left = null;
    return root;
}""",
    "Python": """def delete(root, value):
    if root is None:
        return None
    target = last = parent = None
    queue = deque([(root, None)])            # each node with its parent
    while queue:
        current, par = queue.popleft()
        if current.value == value:
            target = current
        last, parent = current, par          # the deepest node so far
        if current.left is not None:
            queue.append((current.left, current))
        if current.right is not None:
            queue.append((current.right, current))
    if target is None:
        return root                          # not in the tree
    target.value = last.value                # the deepest node takes its place
    if parent is None:
        return None                          # it was the only node
    if parent.right is last:
        parent.right = None
    else:
        parent.left = None
    return root""",
}
STEPS["bt_delete"] = [
    ("enter", ("procedure delete(", "Node *deleteNode(", "Node* deleteNode(",
               "Node delete(", "def delete(")),
    ("check_empty", _ROOT_NULL),
    ("empty_ret", ("then return null", "return NULL;", "return nullptr;",
                   "return null;", "return None")),
    ("init", ("queue <- [(root, null)]", "queue[tail] = root",
              "q.push({root, nullptr})", "queue.add(root)",
              "queue = deque([(root, None)])")),
    ("loop", _QUEUE_LOOP),
    ("take", ("dequeue(queue)", "Node *current = queue[head]", "q.front()",
              "Node current = queue.poll()", "queue.popleft()")),
    ("cmp", _compare("current.value", "==", "value")),
    ("mark_target", _assign("target", "current")),
    ("track", ("last <- current", "last = current", "last = current",
               "last = current", "last, parent = current, par")),
    ("has_left", _has("current", "left")),
    ("push_left", ("enqueue(queue, (current.left", "queue[tail] = current->left",
                   "q.push({current->left", "queue.add(current.left)",
                   "queue.append((current.left")),
    ("has_right", _has("current", "right")),
    ("push_right", ("enqueue(queue, (current.right",
                    "queue[tail] = current->right", "q.push({current->right",
                    "queue.add(current.right)", "queue.append((current.right")),
    ("not_found_check", ("if target = null", "if (target == NULL)",
                         "if (target == nullptr)", "if (target == null)",
                         "if target is None")),
    ("not_found", _NOT_FOUND),
    ("copy", _assign("target.value", "last.value")),
    ("only_check", ("if parent = null", "if (parent == NULL)",
                    "if (parent == nullptr)", "if (parent == null)",
                    "if parent is None")),
    ("only_ret", ("// it was the only node",) * 4
                 + ("# it was the only node",)),
    ("which", ("if parent.right = last", "if (parent->right == last)",
               "if (parent->right == last)", "if (parent.right == last)",
               "if parent.right is last")),
    ("cut_right", ("parent.right <- null", "parent->right = NULL",
                   "parent->right = nullptr", "parent.right = null",
                   "parent.right = None")),
    ("cut_left", ("parent.left <- null", "parent->left = NULL",
                  "parent->left = nullptr", "parent.left = null",
                  "parent.left = None")),
    ("ret", ("return root", "return root;", "return root;", "return root;",
             "return root")),
]


def line_map(op, language):
  """{step: line number (from 1)} for the operation's listing."""
  lines = CODE[op][language].split("\n")
  i = _ORDER[language]
  out, at = {}, 1
  for step, texts in STEPS[op]:
    at = next(n for n in range(at, len(lines) + 1) if texts[i] in lines[n - 1])
    out[step] = at
  return out


def code_for(op, language):
  return CODE[op][language], line_map(op, language)


# =====================================================================
#  THE OPERATIONS (step generators)
# =====================================================================
def _state(step, message, **more):
  out = {"step": step, "message": message, "marks": {}, "labels": {},
         "badges": {}, "vars": {}}
  out.update(more)
  return out


def _v(node):
  return "None" if node is None else str(node.value)


# --------------------------------------------------------------- traversals
_DFS_NAMES = {"preorder": "pre-order", "inorder": "in-order",
              "postorder": "post-order"}


def dfs_steps(tree, op):
  """Pre-, in- or post-order: a recursive walk; the call stack shows the
  calls still running."""
  parts = _PARTS[op]
  out, badges, stack, done = [], {}, [], set()

  def snap(step, message, current=None, **more):
    marks = {i: "path" for i in stack}
    marks.update({i: "visited" for i in done})
    labels = {}
    if current is not None:
      marks[current.id] = "current"
      labels[current.id] = ["node"]
    return _state(step, message, marks=marks, labels=labels,
                  badges=dict(badges), stack=list(stack), output=list(out),
                  **more)

  def walk(node, who):
    if node is None:
      yield snap("null_ret", f"{who} is None: this call returns at once.",
                 count="Calls")
      return
    stack.append(node.id)
    yield snap("enter", f"{op}({node.value})", node, count="Calls")
    yield snap("check", f"node is {node.value}, not None: keep going.", node)
    for part in parts:
      if part == "visit":
        out.append(node.value)
        done.add(node.id)
        badges[node.id] = str(len(out))
        yield snap("visit", f"Visit {node.value}. Output: "
                            f"{', '.join(map(str, out))}", node,
                   count="Visited")
      else:
        child = getattr(node, part)
        yield snap(part, f"Go {part}: {op}({_v(child)})", node)
        yield from walk(child, f"The {part} child of {node.value}")
    stack.pop()

  if tree.root is None:
    yield snap("enter", f"{op}(None)", count="Calls")
    yield snap("null_ret", "The tree is empty: nothing to visit.",
               kind="error")
    return "The tree is empty."
  yield from walk(tree.root, "root")
  return (f"{_DFS_NAMES[op].capitalize()} done: "
          f"{', '.join(map(str, out))}.")


def levelorder_steps(tree):
  """Level order (breadth-first): a queue holds the nodes waiting their
  turn, so the tree is read level by level, left to right."""
  out, badges, queue, done = [], {}, [], set()

  def snap(step, message, current=None, **more):
    marks = {i: "path" for i in queue}
    marks.update({i: "visited" for i in done})
    labels = {}
    if current is not None:
      marks[current.id] = "current"
      labels[current.id] = ["node"]
    return _state(step, message, marks=marks, labels=labels,
                  badges=dict(badges), queue=list(queue), output=list(out),
                  **more)

  yield snap("enter", "levelOrder(root)", count="Calls")
  yield snap("check", f"Is root None? {'Yes' if tree.root is None else 'No'}.")
  if tree.root is None:
    yield snap("null_ret", "The tree is empty: nothing to visit.",
               kind="error")
    return "The tree is empty."
  nodes = {tree.root.id: tree.root}
  queue.append(tree.root.id)
  yield snap("init", f"The queue starts with the root ({tree.root.value}).")
  while queue:
    yield snap("loop", f"The queue has {len(queue)} node(s): keep going.")
    node = nodes[queue.pop(0)]
    yield snap("take", f"Take {node.value} from the front of the queue.",
               node)
    out.append(node.value)
    done.add(node.id)
    badges[node.id] = str(len(out))
    yield snap("visit", f"Visit {node.value}. Output: "
                        f"{', '.join(map(str, out))}", node, count="Visited")
    for side in ("left", "right"):
      child = getattr(node, side)
      yield snap(f"has_{side}", f"Has {node.value} a {side} child? "
                                f"{'Yes, ' + str(child.value) if child else 'No'}"
                                ".", node)
      if child is not None:
        nodes[child.id] = child
        queue.append(child.id)
        yield snap(f"push_{side}", f"{child.value} joins the back of the "
                                   "queue.", node)
  yield snap("loop", "The queue is empty: every level is done.")
  return f"Level-order done: {', '.join(map(str, out))}."


def height_steps(tree):
  """height(node) = 1 + the taller child's height; an empty tree is -1.
  Each node's badge shows its height once worked out."""
  badges, stack, done = {}, [], set()

  def snap(step, message, current=None, **more):
    marks = {i: "path" for i in stack}
    marks.update({i: "visited" for i in done})
    labels = {}
    if current is not None:
      marks[current.id] = "current"
      labels[current.id] = ["node"]
    return _state(step, message, marks=marks, labels=labels,
                  badges=dict(badges), stack=list(stack), **more)

  def h(node, who):
    if node is None:
      yield snap("null_ret", f"{who} is None: height -1.", count="Calls")
      return -1
    stack.append(node.id)
    yield snap("enter", f"height({node.value})", node, count="Calls")
    yield snap("check", f"node is {node.value}, not None.", node)
    yield snap("left", f"left = height({_v(node.left)})", node)
    left = yield from h(node.left, f"The left child of {node.value}")
    yield snap("right", f"left = {left}. Now right = height({_v(node.right)})",
               node, vars={"left": left})
    right = yield from h(node.right, f"The right child of {node.value}")
    result = 1 + max(left, right)
    badges[node.id] = f"h{result}"
    done.add(node.id)
    yield snap("ret", f"height({node.value}) = 1 + max({left}, {right}) = "
                      f"{result}", node, vars={"left": left, "right": right})
    stack.pop()
    return result

  if tree.root is None:
    yield snap("enter", "height(None)", count="Calls")
    yield snap("null_ret", "The tree is empty: its height is -1.")
    return "The height of an empty tree is -1."
  result = yield from h(tree.root, "root")
  return (f"The height is {result}: the longest path from the root down to "
          f"a leaf has {result} edge{'s' if result != 1 else ''}.")


# --------------------------------------------------------- BST operations
def _pointer(node, name, role="current"):
  if node is None:
    return {}, {}
  return {node.id: role}, {node.id: [name]}


def bst_insert_steps(tree, value):
  """Walk down from the root, left if smaller, right if bigger, and link
  the new node into the first empty spot."""
  node = tree.new_node(value)
  path = []

  def snap(step, message, current=None, **more):
    marks = {i: "path" for i in path}
    labels = {}
    if current is not None:
      marks[current.id] = "current"
      labels[current.id] = ["current"]
    marks.update(more.pop("marks", {}))
    return _state(step, message, marks=marks, labels=labels,
                  vars={"value": value}, **more)

  yield snap("enter", f"insert(root, {value})")
  yield snap("make", f"node = Node({value}): a new node, not in the tree "
                     "yet.")
  yield snap("check_empty", f"Is the tree empty? "
                            f"{'Yes' if tree.root is None else 'No'}.")
  if tree.root is None:
    tree.root = node
    yield snap("set_root", f"{value} becomes the root.",
               marks={node.id: "new"}, new=node.id, count="Changes")
    return f"Inserted {value} as the root."
  current = tree.root
  yield snap("start", f"current = root ({current.value}).", current)
  while True:
    less = value < current.value
    yield snap("cmp_less", f"Is {value} < {current.value}? "
                           f"{'Yes: go left' if less else 'No'}.", current,
               count="Comparisons")
    if less:
      side = "left"
    else:
      greater = value > current.value
      yield snap("cmp_greater", f"Is {value} > {current.value}? "
                                f"{'Yes: go right' if greater else 'No'}.",
                 current, count="Comparisons")
      if not greater:
        yield snap("dup", f"{value} is already in the tree: a BST keeps "
                          "each value once, so nothing changes.", current,
                   kind="error")
        return f"{value} is already in the tree."
      side = "right"
    child = getattr(current, side)
    yield snap(f"check_{side}", f"Is current.{side} None? "
                                f"{'Yes: a free spot' if child is None else 'No, it is ' + str(child.value)}.",
               current)
    if child is None:
      setattr(current, side, node)
      yield snap(f"link_{side}", f"current.{side} = node: {value} is "
                                 f"linked as the {side} child of "
                                 f"{current.value}.", current,
                 new=node.id, count="Changes",
                 marks={**{i: "path" for i in path}, current.id: "current",
                        node.id: "new"})
      return (f"Inserted {value} under {current.value} ({side}), "
              f"{len(path) + 1} level{'s' if path else ''} down.")
    path.append(current.id)
    current = child
    yield snap(f"move_{side}", f"current = current.{side} "
                               f"({current.value}).", current)


def bst_search_steps(tree, value):
  """Compare and go left or right: one path from the root, O(h)."""
  path = []

  def snap(step, message, current=None, role="current", **more):
    marks = {i: "path" for i in path}
    labels = {}
    if current is not None:
      marks[current.id] = role
      labels[current.id] = ["current"]
    return _state(step, message, marks=marks, labels=labels,
                  vars={"value": value}, **more)

  yield snap("enter", f"search(root, {value})")
  current = tree.root
  yield snap("start", f"current = root ({_v(current)}).", current)
  while True:
    yield snap("loop", f"Is current None? "
                       f"{'Yes' if current is None else 'No'}.", current)
    if current is None:
      break
    equal = value == current.value
    yield snap("cmp_eq", f"Is {value} == {current.value}? "
                         f"{'Yes' if equal else 'No'}.", current,
               count="Comparisons")
    if equal:
      yield snap("found", f"Found {value}, {len(path)} level"
                          f"{'s' if len(path) != 1 else ''} down.", current,
                 role="found")
      return f"Found {value} after {len(path) + 1} comparison(s) of values."
    less = value < current.value
    yield snap("cmp_less", f"Is {value} < {current.value}? "
                           f"{'Yes: go left' if less else 'No: go right'}.",
               current, count="Comparisons")
    path.append(current.id)
    side = "left" if less else "right"
    current = getattr(current, side)
    yield snap(f"go_{side}", f"current = current.{side} ({_v(current)}).",
               current)
  yield snap("not_found", f"{value} is not in the tree: the path ran out.",
             kind="error")
  return f"{value} is not in the tree."


def bst_extreme_steps(tree, side):
  """Min: keep going left. Max: keep going right."""
  word = "smallest" if side == "left" else "largest"
  name = "findMin" if side == "left" else "findMax"
  path = []

  def snap(step, message, current=None, role="current", **more):
    marks = {i: "path" for i in path}
    labels = {}
    if current is not None:
      marks[current.id] = role
      labels[current.id] = ["current"]
    return _state(step, message, marks=marks, labels=labels, **more)

  yield snap("enter", f"{name}(root)")
  yield snap("check", f"Is the tree empty? "
                      f"{'Yes' if tree.root is None else 'No'}.")
  if tree.root is None:
    yield snap("empty_ret", "The tree is empty: there is no "
                            f"{word} value.", kind="error")
    return "The tree is empty."
  current = tree.root
  yield snap("start", f"current = root ({current.value}).", current)
  while True:
    nxt = getattr(current, side)
    yield snap("loop", f"Has {current.value} a {side} child? "
                       f"{'Yes' if nxt else 'No'}.", current)
    if nxt is None:
      break
    path.append(current.id)
    current = nxt
    yield snap("move", f"current = current.{side} ({current.value}).",
               current, count="Visited")
  yield snap("ret", f"{current.value} has no {side} child, so it is the "
                    f"{word} value.", current, role="found")
  return f"The {word} value is {current.value}."


def bst_delete_steps(tree, value):
  """Recursive delete with the three cases: no left child, no right child,
  or two children (copy the in-order successor, then delete it)."""
  stack = []
  extra = {}   # marks that last while the delete runs (the node, succ)

  def snap(step, message, current=None, **more):
    marks = {i: "path" for i in stack}
    marks.update(extra)
    labels = {}
    if current is not None:
      marks.setdefault(current.id, "current")
      if marks[current.id] == "path":
        marks[current.id] = "current"
      labels[current.id] = ["node"]
    marks.update(more.pop("marks", {}))
    for node_id, names in more.pop("labels", {}).items():
      labels.setdefault(node_id, []).extend(names)
    more.setdefault("vars", {"value": value})
    return _state(step, message, marks=marks, labels=labels,
                  stack=list(stack), **more)

  def delete(node, value, who):
    if node is None:
      yield snap("enter", f"delete(None, {value})", count="Calls")
      yield snap("null_check", f"{who} is None.")
      yield snap("not_found", f"{value} is not in the tree.", kind="error")
      return None, False
    stack.append(node.id)
    yield snap("enter", f"delete({node.value}, {value})", node,
               count="Calls")
    yield snap("null_check", f"node is {node.value}, not None.", node)
    less = value < node.value
    yield snap("cmp_less", f"Is {value} < {node.value}? "
                           f"{'Yes: go left' if less else 'No'}.", node,
               count="Comparisons")
    if less:
      node.left, ok = yield from delete(node.left, value,
                                        f"The left child of {node.value}")
      yield snap("go_left", f"Back at {node.value}: node.left = "
                            f"{_v(node.left)}.", node,
                 count="Changes" if ok else None)
      stack.pop()
      yield snap("ret", f"return node ({node.value}).", node)
      return node, ok
    greater = value > node.value
    yield snap("cmp_greater", f"Is {value} > {node.value}? "
                              f"{'Yes: go right' if greater else 'No: this is it'}.",
               node, count="Comparisons")
    if greater:
      node.right, ok = yield from delete(node.right, value,
                                         f"The right child of {node.value}")
      yield snap("go_right", f"Back at {node.value}: node.right = "
                             f"{_v(node.right)}.", node,
                 count="Changes" if ok else None)
      stack.pop()
      yield snap("ret", f"return node ({node.value}).", node)
      return node, ok
    # found it
    extra[node.id] = "remove"
    yield snap("no_left", f"Found {value}. Has it no left child? "
                          f"{'Right: none' if node.left is None else 'It has one'}.",
               node)
    if node.left is None:
      stack.pop()
      extra.pop(node.id, None)
      yield snap("ret_right", f"Return its right child ({_v(node.right)}): "
                              f"it takes {value}'s place"
                              + (" (a leaf simply goes)." if node.right is None
                                 else "."), node,
                 marks={node.id: "remove"})
      return node.right, True
    yield snap("no_right", "Has it no right child? "
                           f"{'Right: none' if node.right is None else 'It has one'}.",
               node)
    if node.right is None:
      stack.pop()
      extra.pop(node.id, None)
      yield snap("ret_left", f"Return its left child ({node.left.value}): "
                             f"it takes {value}'s place.", node,
                 marks={node.id: "remove"})
      return node.left, True
    succ = node.right
    extra[succ.id] = "succ"
    yield snap("succ_start", "Two children: the in-order successor (the "
                             "smallest value on the right) will take its "
                             f"place. succ = {succ.value}.", node,
               labels={succ.id: ["succ"]})
    while True:
      more = succ.left is not None
      yield snap("succ_loop", f"Has {succ.value} a left child? "
                              f"{'Yes' if more else 'No'}.", node,
                 labels={succ.id: ["succ"]})
      if not more:
        break
      extra.pop(succ.id, None)
      succ = succ.left
      extra[succ.id] = "succ"
      yield snap("succ_move", f"succ = succ.left ({succ.value}).", node,
                 labels={succ.id: ["succ"]})
    old = node.value
    node.value = succ.value
    extra[node.id] = "new"
    yield snap("copy", f"node.value = succ.value: {old} becomes "
                       f"{succ.value}.", node, labels={succ.id: ["succ"]},
               count="Changes")
    target = succ.value
    extra.pop(succ.id, None)
    node.right, _ok = yield from delete(node.right, target,
                                        f"The right child of {node.value}")
    yield snap("del_succ", f"Back at {node.value}: the old {target} is "
                           "gone from the right subtree.", node,
               count="Changes")
    extra.pop(node.id, None)
    stack.pop()
    yield snap("ret", f"return node ({node.value}).", node)
    return node, True

  tree.root, ok = yield from delete(tree.root, value, "The root")
  if not ok:
    return f"{value} is not in the tree, so nothing was deleted."
  return f"Deleted {value}. The tree is still a binary search tree."


# --------------------------------------------------- Binary tree operations
def bt_insert_steps(tree, value):
  """Level-order insert: the first node (top to bottom, left to right)
  with a free child spot gets the new node. The tree stays complete."""
  node = tree.new_node(value)
  queue = []

  def snap(step, message, current=None, **more):
    marks = {i: "path" for i in queue}
    labels = {}
    if current is not None:
      marks[current.id] = "current"
      labels[current.id] = ["current"]
    marks.update(more.pop("marks", {}))
    return _state(step, message, marks=marks, labels=labels,
                  queue=list(queue), vars={"value": value}, **more)

  yield snap("enter", f"insert(root, {value})")
  yield snap("make", f"node = Node({value}): a new node, not in the tree "
                     "yet.")
  yield snap("check_empty", f"Is the tree empty? "
                            f"{'Yes' if tree.root is None else 'No'}.")
  if tree.root is None:
    tree.root = node
    yield snap("set_root", f"{value} becomes the root.",
               marks={node.id: "new"}, new=node.id, count="Changes")
    return f"Inserted {value} as the root."
  nodes = {tree.root.id: tree.root}
  queue.append(tree.root.id)
  yield snap("init", "The queue starts with the root: look for a free spot "
                     "level by level.")
  while queue:
    yield snap("loop", f"The queue has {len(queue)} node(s).")
    current = nodes[queue.pop(0)]
    yield snap("take", f"Take {current.value} from the front of the queue.",
               current, count="Visited")
    for side in ("left", "right"):
      child = getattr(current, side)
      yield snap(f"check_{side}", f"Is {current.value}'s {side} spot free? "
                                  f"{'Yes' if child is None else 'No, ' + str(child.value) + ' is there'}.",
                 current)
      if child is None:
        setattr(current, side, node)
        yield snap(f"link_{side}", f"current.{side} = node: {value} is the "
                                   f"{side} child of {current.value}.",
                   current, marks={node.id: "new"}, new=node.id,
                   count="Changes")
        return f"Inserted {value} as the {side} child of {current.value}."
      nodes[child.id] = child
      queue.append(child.id)
      yield snap(f"push_{side}", f"{child.value} joins the queue (its spots "
                                 "are checked later).", current)
  return f"Inserted {value}."   # (never reached: a tree always has a spot)


def bt_search_steps(tree, value):
  """No order to follow, so check every node, level by level (BFS)."""
  queue, seen = [], set()

  def snap(step, message, current=None, role="current", **more):
    marks = {i: "visited" for i in seen}
    marks.update({i: "path" for i in queue})
    labels = {}
    if current is not None:
      marks[current.id] = role
      labels[current.id] = ["current"]
    return _state(step, message, marks=marks, labels=labels,
                  queue=list(queue), vars={"value": value}, **more)

  yield snap("enter", f"search(root, {value})")
  yield snap("check_empty", f"Is the tree empty? "
                            f"{'Yes' if tree.root is None else 'No'}.")
  if tree.root is None:
    yield snap("empty_ret", "The tree is empty.", kind="error")
    return "The tree is empty."
  nodes = {tree.root.id: tree.root}
  queue.append(tree.root.id)
  yield snap("init", "The queue starts with the root.")
  while queue:
    yield snap("loop", f"The queue has {len(queue)} node(s).")
    current = nodes[queue.pop(0)]
    yield snap("take", f"Take {current.value} from the front of the queue.",
               current, count="Visited")
    equal = current.value == value
    yield snap("cmp", f"Is {current.value} == {value}? "
                      f"{'Yes' if equal else 'No'}.", current,
               count="Comparisons")
    if equal:
      yield snap("found", f"Found {value} after checking {len(seen) + 1} "
                          "node(s).", current, role="found")
      return f"Found {value} (checked {len(seen) + 1} node(s))."
    seen.add(current.id)
    for side in ("left", "right"):
      child = getattr(current, side)
      yield snap(f"has_{side}", f"Has {current.value} a {side} child? "
                                f"{'Yes, ' + str(child.value) if child else 'No'}.",
                 current)
      if child is not None:
        nodes[child.id] = child
        queue.append(child.id)
        yield snap(f"push_{side}", f"{child.value} joins the queue.",
                   current)
  yield snap("not_found", f"{value} is not in the tree: every node was "
                          "checked.", kind="error")
  return f"{value} is not in the tree (all {len(seen)} nodes checked)."


def bt_delete_steps(tree, value):
  """Find the node (BFS), and keep track of the deepest, last node. The
  deepest node's value moves into the deleted node, and the deepest node
  is removed: the tree stays complete."""
  queue, seen = [], set()
  found = {"target": None, "last": None, "parent": None}

  def snap(step, message, current=None, **more):
    marks = {i: "visited" for i in seen}
    marks.update({i: "path" for i in queue})
    labels = {}
    for name in ("last", "target"):
      node = found[name]
      if node is not None:
        labels.setdefault(node.id, []).append(name)
        marks[node.id] = "remove" if name == "target" else "succ"
    if current is not None:
      marks.setdefault(current.id, "current")
      if marks[current.id] in ("path", "visited"):
        marks[current.id] = "current"
      labels.setdefault(current.id, []).insert(0, "current")
    marks.update(more.pop("marks", {}))
    return _state(step, message, marks=marks, labels=labels,
                  queue=list(queue), vars={"value": value}, **more)

  yield snap("enter", f"delete(root, {value})")
  yield snap("check_empty", f"Is the tree empty? "
                            f"{'Yes' if tree.root is None else 'No'}.")
  if tree.root is None:
    yield snap("empty_ret", "The tree is empty: nothing to delete.",
               kind="error")
    return "The tree is empty."
  nodes = {tree.root.id: tree.root}
  parent_of = {tree.root.id: None}
  queue.append(tree.root.id)
  yield snap("init", "The queue starts with the root (and its parent, "
                     "None).")
  while queue:
    yield snap("loop", f"The queue has {len(queue)} node(s).")
    current = nodes[queue.pop(0)]
    yield snap("take", f"Take {current.value} from the front of the queue.",
               current, count="Visited")
    equal = current.value == value
    yield snap("cmp", f"Is {current.value} == {value}? "
                      f"{'Yes' if equal else 'No'}.", current,
               count="Comparisons")
    if equal:
      found["target"] = current
      yield snap("mark_target", f"target = {current.value}: this is the "
                                "node to delete.", current)
    found["last"] = current
    found["parent"] = parent_of[current.id]
    yield snap("track", f"last = {current.value}: the deepest node so far.",
               current)
    seen.add(current.id)
    for side in ("left", "right"):
      child = getattr(current, side)
      yield snap(f"has_{side}", f"Has {current.value} a {side} child? "
                                f"{'Yes, ' + str(child.value) if child else 'No'}.",
                 current)
      if child is not None:
        nodes[child.id] = child
        parent_of[child.id] = current
        queue.append(child.id)
        yield snap(f"push_{side}", f"{child.value} joins the queue.",
                   current)
  target, last, parent = found["target"], found["last"], found["parent"]
  yield snap("not_found_check", "Every node was checked. Was the value "
                                f"found? {'Yes' if target else 'No'}.")
  if target is None:
    yield snap("not_found", f"{value} is not in the tree.", kind="error")
    return f"{value} is not in the tree, so nothing was deleted."
  old = target.value
  target.value = last.value
  yield snap("copy", f"target.value = last.value: {old} becomes "
                     f"{last.value}, the deepest node's value.",
             count="Changes", marks={target.id: "new", last.id: "remove"})
  yield snap("only_check", f"Is the deepest node the root (parent None)? "
                           f"{'Yes' if parent is None else 'No'}.",
             marks={target.id: "new", last.id: "remove"})
  if parent is None:
    tree.root = None
    yield snap("only_ret", f"It was the only node: the tree is empty now.",
               count="Changes")
    return f"Deleted {value}: the tree is empty now."
  right = parent.right is last
  yield snap("which", f"Is the deepest node {parent.value}'s right child? "
                      f"{'Yes' if right else 'No, the left'}.",
             marks={target.id: "new", last.id: "remove"})
  found["last"] = None
  if right:
    parent.right = None
    yield snap("cut_right", f"parent.right = None: the deepest node is "
                            "removed.", marks={target.id: "new"},
               count="Changes")
  else:
    parent.left = None
    yield snap("cut_left", f"parent.left = None: the deepest node is "
                           "removed.", marks={target.id: "new"},
               count="Changes")
  yield snap("ret", "return root.", marks={target.id: "new"})
  return (f"Deleted {value}: {last.value if old != last.value else 'its'} "
          "value moved up from the deepest node.")


# ---------------------------------------------------------------- dispatch
def operation(tree, op, *args):
  """The step generator of `op` ("insert", "search", "delete", "min",
  "max", "height", or a traversal: "preorder"...) on this tree."""
  bst = tree.kind == "bst"
  if op in _PARTS:
    return dfs_steps(tree, op)
  return {
      "levelorder": lambda: levelorder_steps(tree),
      "height": lambda: height_steps(tree),
      "insert": lambda: (bst_insert_steps if bst else bt_insert_steps)(
          tree, *args),
      "search": lambda: (bst_search_steps if bst else bt_search_steps)(
          tree, *args),
      "delete": lambda: (bst_delete_steps if bst else bt_delete_steps)(
          tree, *args),
      "min": lambda: bst_extreme_steps(tree, "left"),
      "max": lambda: bst_extreme_steps(tree, "right"),
  }[op]()


def listing_for(tree_kind, op):
  """Which code listing (a key of CODE) an operation shows."""
  if op in ("insert", "search", "delete"):
    return ("bst_" if tree_kind == "bst" else "bt_") + op
  if op in ("min", "max"):
    return "bst_" + op
  return op


def traversal_op(name):
  return _TRAVERSAL_OPS[name]


def insert_steps(tree, value):
  return operation(tree, "insert", value)


# =====================================================================
#  Learning extras
# =====================================================================
COUNTERS = ["Visited", "Comparisons", "Calls", "Changes"]


def empty_counts():
  return {name: 0 for name in COUNTERS}


def count_step(counts, state):
  names = state.get("count")
  for name in names if isinstance(names, list) else [names]:
    if name in counts:
      counts[name] += 1


COMPLEXITY = {
    "bt": [("Insert", "O(n)"), ("Search", "O(n)"), ("Delete", "O(n)"),
           ("Traverse", "O(n)"), ("Space", "O(n)")],
    "bst": [("Insert", "O(h)"), ("Search", "O(h)"), ("Delete", "O(h)"),
            ("Min / Max", "O(h)"), ("Traverse", "O(n)"), ("Space", "O(n)")],
}
_ACTIVE = {"insert": "Insert", "search": "Search", "delete": "Delete",
           "min": "Min / Max", "max": "Min / Max", "preorder": "Traverse",
           "inorder": "Traverse", "postorder": "Traverse",
           "levelorder": "Traverse", "height": "Traverse"}
NOTES = {
    ("bt", "insert"): "Insert looks for the first free spot level by level "
                      "with a queue: O(n). The tree stays complete, so its "
                      "height stays about log2 n.",
    ("bt", "search"): "A plain binary tree has no order, so search may have "
                      "to check every node: O(n).",
    ("bt", "delete"): "Delete checks every node (O(n)) to find the value and "
                      "the deepest node, which then fills the gap.",
    ("bst", "insert"): "Insert walks one path down, left or right at each "
                       "node: O(h). h is about log2 n if the tree is "
                       "balanced, but n if values come in sorted order.",
    ("bst", "search"): "Each comparison drops half of what is left (in a "
                       "balanced tree): O(h), like binary search.",
    ("bst", "delete"): "Delete walks down to the node (O(h)); with two "
                       "children it also walks to the successor, still on "
                       "one path: O(h).",
    ("bst", "min"): "The smallest value is the leftmost node: O(h).",
    ("bst", "max"): "The largest value is the rightmost node: O(h).",
    "preorder": "Pre-order: node, left, right. The root comes first, which "
                "is how you would copy a tree. O(n).",
    "inorder": "In-order: left, node, right. On a binary search tree this "
               "lists the values in sorted order. O(n).",
    "postorder": "Post-order: left, right, node. Children come before their "
                 "parent, which is how you would delete a tree. O(n).",
    "levelorder": "Level-order (breadth-first) reads the tree level by "
                  "level with a queue. O(n).",
    "height": "Height visits every node once (O(n)): 1 + the taller "
              "child's height, and -1 for an empty tree.",
}
OVERVIEW = {
    "bt": "A binary tree has no order: inserting fills it level by level, "
          "and search and delete check every node (O(n)). Traversals visit "
          "every node once: O(n).",
    "bst": "A BST keeps left < node < right, so insert, search, delete, min "
           "and max follow one path: O(h), where h is the height (about "
           "log2 n when balanced, n when skewed). Traversals are O(n).",
}


def complexity_rows(kind):
  return COMPLEXITY[kind]


def complexity_note(kind, op=None):
  if op is None:
    return OVERVIEW[kind]
  return NOTES.get((kind, op)) or NOTES.get(op) or OVERVIEW[kind]


def active_row(op):
  return _ACTIVE.get(op)


_EXAMPLE_BST = ("      8\n"
                "     / \\\n"
                "    3   10\n"
                "   / \\\n"
                "  1   6\n")
ABOUT = {
    "bt": dict(
        title="Binary Tree",
        summary="A hierarchy of nodes where each node has at most two "
                "children, left and right. The top node is the root, nodes "
                "with no children are leaves, and the height is the number "
                "of edges on the longest path from the root to a leaf.",
        steps=[
            "Insert: go level by level (a queue) and put the new node in the "
            "first free spot, so the tree stays complete.",
            "Search: there is no order, so check the nodes one by one, level "
            "by level, until the value is found.",
            "Delete: find the node and the deepest node; move the deepest "
            "node's value into it, then remove the deepest node.",
            "Traverse: pre-order (node, left, right), in-order (left, node, "
            "right), post-order (left, right, node) or level-order.",
        ],
        example="insert 1, 2, 3, 4, 5:\n"
                "        1\n"
                "       / \\\n"
                "      2   3\n"
                "     / \\\n"
                "    4   5\n"
                "level-order: 1, 2, 3, 4, 5   height: 2",
        use="Heaps (priority queues) are complete binary trees; expression "
            "trees, decision trees, file systems and Huffman coding are "
            "binary trees too.",
        tips=[
            "A complete tree with n nodes has height about log2 n.",
            "Level-order needs a queue; the other traversals use recursion "
            "(the call stack).",
            "Leaves: nodes with no children. Internal nodes: the rest.",
        ],
    ),
    "bst": dict(
        title="Binary Search Tree",
        summary="A binary tree with an order: every value in a node's left "
                "subtree is smaller and every value in its right subtree is "
                "bigger. So searching is like binary search: each comparison "
                "picks one side.",
        steps=[
            "Search: start at the root; go left if the value is smaller, "
            "right if bigger, stop when equal (found) or at None (not "
            "there).",
            "Insert: search for the value; where the search falls off the "
            "tree, link the new node.",
            "Delete: a leaf just goes; a node with one child is replaced by "
            "that child; a node with two children takes its in-order "
            "successor's value (the smallest on its right), and the "
            "successor is deleted instead.",
            "Min / Max: keep going left (or right) until there is no child.",
        ],
        example=_EXAMPLE_BST + "search 6: 8 -> 3 -> 6 (found)\n"
                               "in-order:  1, 3, 6, 8, 10   (sorted)",
        use="Sorted sets and maps (C++ std::map, Java TreeMap use balanced "
            "BSTs), database indexes, and anything that needs fast search "
            "plus sorted order.",
        tips=[
            "In-order traversal of a BST is always sorted.",
            "Insert values in sorted order and the tree becomes a straight "
            "line: h = n, everything O(n). Balanced trees (AVL, red-black) "
            "prevent that.",
            "No duplicates here: inserting a value that is already there "
            "changes nothing.",
        ],
    ),
}
