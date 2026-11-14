"""Stack logic only: no UI code in this file.

Adapted from the group's Tk prototype (stack_visualizer.py), with an
is_full method added (push calls it, like pop and peek call is_empty).
LANGUAGES[language] is (code text, {step: line number}); the line numbers
are found from the text (see _ARRAY_STEPS).

Steps (numbered after the prototype's Python lines):
    6 push header          11 pop header           16 peek header
    7 if is_full           12 if is_empty          17 if is_empty
    8 return overflow      13 return underflow     18 return "empty"
    9 add the item         14 remove + return top  19 return top item
    21 is_empty header     23 is_full header
    22 return size == 0    24 return size == capacity

Each operation is a generator that yields (step, state) and returns the
final message for the status line. state is:
    {"flash": (index, "push" | "pop" | "peek") or None,
     "message": text for the status line,
     "kind": "error" for overflow / underflow (optional; drawn as a problem),
     "count": the counter this step adds one to (optional; see COUNTERS)}
"""

import random

CAPACITY = 8

# Order shown in the language picker (C comes before C++).
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
COMMENT_MARK = {"Python": "#", "Pseudocode": "//", "C++": "//", "C": "//",
                "Java": "//"}

_ARRAY_CODE = {
    "Pseudocode": """class Stack
    items <- empty list
    capacity <- 8

    procedure push(item)
        if isFull() then
            return "Stack Overflow"
        append item to items

    procedure pop()
        if isEmpty() then
            return "Stack Underflow"
        return remove last item from items

    procedure peek()
        if isEmpty() then
            return "Stack is empty"
        return last item of items

    function isEmpty()
        return size(items) == 0

    function isFull()
        return size(items) == capacity""",
    "C++": """class Stack {
    vector<int> items;
    size_t capacity = 8;

public:
    bool push(int item) {
        if (isFull())
            return false;  // overflow
        items.push_back(item);
        return true;
    }

    bool pop(int& out) {
        if (isEmpty())
            return false;  // underflow
        out = items.back();
        items.pop_back();
        return true;
    }

    bool peek(int& out) {
        if (isEmpty())
            return false;  // empty
        out = items.back();
        return true;
    }

    bool isEmpty() {
        return items.empty();
    }

    bool isFull() {
        return items.size() == capacity;
    }
};""",
    "C": """#define CAPACITY 8

typedef struct {
    int items[CAPACITY];
    int top;   // -1 when empty
} Stack;

int isEmpty(Stack *s) {
    return s->top == -1;
}

int isFull(Stack *s) {
    return s->top == CAPACITY - 1;
}

int push(Stack *s, int item) {
    if (isFull(s))
        return 0;  // overflow
    s->items[++s->top] = item;
    return 1;
}

int pop(Stack *s, int *out) {
    if (isEmpty(s))
        return 0;  // underflow
    *out = s->items[s->top--];
    return 1;
}

int peek(Stack *s, int *out) {
    if (isEmpty(s))
        return 0;  // empty
    *out = s->items[s->top];
    return 1;
}""",
    "Java": """class Stack {
    private ArrayList<Integer> items = new ArrayList<>();
    private int capacity = 8;

    public boolean push(int item) {
        if (isFull())
            return false;  // overflow
        items.add(item);
        return true;
    }

    public Integer pop() {
        if (isEmpty())
            return null;  // underflow
        return items.remove(items.size() - 1);
    }

    public Integer peek() {
        if (isEmpty())
            return null;  // empty
        return items.get(items.size() - 1);
    }

    public boolean isEmpty() {
        return items.isEmpty();
    }

    public boolean isFull() {
        return items.size() == capacity;
    }
}""",
    "Python": """class Stack:
    def __init__(self, capacity=8):
        self.items = []
        self.capacity = capacity

    def push(self, item):
        if self.is_full():
            return "Stack Overflow"
        self.items.append(item)

    def pop(self):
        if self.is_empty():
            return "Stack Underflow"
        return self.items.pop()

    def peek(self):
        if self.is_empty():
            return "Stack is empty"
        return self.items[-1]

    def is_empty(self):
        return len(self.items) == 0

    def is_full(self):
        return len(self.items) == self.capacity""",
}

# Where each step is: (the method's first line, the text on the step's
# line), per language (Pseudocode, C, C++, Java, Python). The step's line
# is the first one with that text after the method's first line (None: the
# first line itself).
_ARRAY_HEADERS = {
    "push": ("procedure push", "int push(", "bool push(", "boolean push(",
             "def push"),
    "pop": ("procedure pop", "int pop(", "bool pop(", "Integer pop(",
            "def pop"),
    "peek": ("procedure peek", "int peek(", "bool peek(", "Integer peek(",
             "def peek"),
    "is_empty": ("function isEmpty", "int isEmpty(", "bool isEmpty()",
                 "boolean isEmpty()", "def is_empty"),
    "is_full": ("function isFull", "int isFull(", "bool isFull()",
                "boolean isFull()", "def is_full"),
}
_EMPTY_CHECK = ("if isEmpty()", "if (isEmpty(s))", "if (isEmpty())",
                "if (isEmpty())", "if self.is_empty()")
_ARRAY_STEPS = {
    6: ("push", None),
    7: ("push", ("if isFull()", "if (isFull(s))", "if (isFull())",
                 "if (isFull())", "if self.is_full()")),
    8: ("push", ('"Stack Overflow"', "// overflow", "// overflow",
                 "// overflow", '"Stack Overflow"')),
    9: ("push", ("append item", "s->items[++s->top]", "items.push_back",
                 "items.add(item)", "self.items.append")),
    11: ("pop", None),
    12: ("pop", _EMPTY_CHECK),
    13: ("pop", ('"Stack Underflow"', "// underflow", "// underflow",
                 "// underflow", '"Stack Underflow"')),
    14: ("pop", ("return remove last", "*out = s->items[s->top--]",
                 "items.pop_back()", "return items.remove(",
                 "return self.items.pop()")),
    16: ("peek", None),
    17: ("peek", _EMPTY_CHECK),
    18: ("peek", ('"Stack is empty"', "// empty", "// empty", "// empty",
                  '"Stack is empty"')),
    19: ("peek", ("return last item", "*out = s->items[s->top]",
                  "out = items.back()", "return items.get(",
                  "return self.items[-1]")),
    21: ("is_empty", None),
    22: ("is_empty", ("return size(items) == 0", "return s->top == -1",
                      "return items.empty()", "return items.isEmpty()",
                      "return len(self.items) == 0")),
    23: ("is_full", None),
    24: ("is_full", ("return size(items) == capacity",
                     "return s->top == CAPACITY - 1",
                     "return items.size() == capacity",
                     "return items.size() == capacity",
                     "return len(self.items) == self.capacity")),
}
_ORDER = {"Pseudocode": 0, "C": 1, "C++": 2, "Java": 3, "Python": 4}


def _find_lines(text, headers, steps, language):
  """{step: line number} from the (method, texts) tables above."""
  lines = text.split("\n")
  i = _ORDER[language]
  out = {}
  for step, (method, texts) in steps.items():
    header = next(n for n, line in enumerate(lines, 1)
                  if headers[method][i] in line)
    out[step] = header if texts is None else next(
        n for n, line in enumerate(lines, 1)
        if n > header and texts[i] in line)
  return out


LANGUAGES = {language: (text, _find_lines(text, _ARRAY_HEADERS, _ARRAY_STEPS,
                                          language))
             for language, text in _ARRAY_CODE.items()}
assert set(LANGUAGE_NAMES) == set(LANGUAGES)


def random_value():
  return str(random.randint(1, 99))


def push_steps(items, value):
  """Push `value` onto `items` (a Python list, top = last)."""
  yield 6, {"flash": None, "message": f"push({value})"}
  yield 7, {"flash": None, "message": "Is the stack full?"}
  yield 23, {"flash": None, "message": "is_full()"}
  full = len(items) >= CAPACITY
  yield 24, {"flash": None,
             "message": f"It holds {len(items)} of {CAPACITY}, so it is "
                        f"{'full' if full else 'not full'}."}
  if full:
    yield 8, {"flash": None, "count": "Overflows", "kind": "error",
              "message": "Stack Overflow! The stack is full."}
    return "Stack Overflow! The stack is full, so nothing was pushed."
  items.append(value)
  yield 9, {"flash": (len(items) - 1, "push"), "count": "Pushes",
            "message": f"Not full, so {value} goes on top."}
  return f"Pushed {value}. Size = {len(items)}"


def _check_empty(items, header_step, header_message):
  yield header_step, {"flash": None, "message": header_message}
  yield header_step + 1, {"flash": None, "message": "Is the stack empty?"}
  yield 21, {"flash": None, "message": "is_empty()"}
  verdict = "so it is empty" if not items else "so it is not empty"
  yield 22, {"flash": None,
             "message": f"The size is {len(items)}, {verdict}."}


def is_empty_steps(items):
  """is_empty() on its own: is the size 0?"""
  yield 21, {"flash": None, "message": "is_empty()"}
  empty = not items
  yield 22, {"flash": None, "count": "Checks",
             "message": f"len(items) == 0? The size is {len(items)}, so "
                        f"it returns {empty}."}
  return (f"is_empty() returned {empty}: "
          + ("pop and peek would underflow." if empty
             else f"there {'is' if len(items) == 1 else 'are'} {len(items)} "
                  f"item{'s' if len(items) != 1 else ''} to pop."))


def is_full_steps(items):
  """is_full() on its own: is every slot used?"""
  yield 23, {"flash": None, "message": "is_full()"}
  full = len(items) >= CAPACITY
  yield 24, {"flash": None, "count": "Checks",
             "message": f"len(items) == capacity? {len(items)} == "
                        f"{CAPACITY}, so it returns {full}."}
  return (f"is_full() returned {full}: "
          + ("a push would overflow." if full
             else f"{CAPACITY - len(items)} more push"
                  f"{'es' if CAPACITY - len(items) != 1 else ''} fit."))


def pop_steps(items):
  """Remove and return the top item."""
  yield from _check_empty(items, 11, "pop()")
  if not items:
    yield 13, {"flash": None, "count": "Underflows", "kind": "error",
               "message": "Stack Underflow! The stack is empty."}
    return "Stack Underflow! The stack is empty, so nothing was popped."
  top = len(items) - 1
  yield 14, {"flash": (top, "pop"), "count": "Pops",
             "message": f"Remove the top item ({items[top]})."}
  value = items.pop()
  return f"Popped {value}. Size = {len(items)}"


def peek_steps(items):
  """Look at the top item without removing it."""
  yield from _check_empty(items, 16, "peek()")
  if not items:
    yield 18, {"flash": None, "count": "Underflows", "kind": "error",
               "message": "Stack is empty. Nothing to peek."}
    return "Stack is empty. Nothing to peek."
  top = len(items) - 1
  yield 19, {"flash": (top, "peek"), "count": "Peeks",
             "message": f"The top item is {items[top]}."}
  return f"Top element is {items[top]} (the stack is unchanged)."


# ---------------------------------------------------------------------
#  Learning extras (the strip under the drawing)
# ---------------------------------------------------------------------
# A step whose state has "count": name adds one to that counter. Going
# back a step replays the operations, so the counts always match.
COUNTERS = ["Pushes", "Pops", "Peeks", "Checks", "Overflows",
            "Underflows"]   # Checks: is_empty() / is_full() on their own

COMPLEXITY = {
    "push": ("O(1)", "Push appends at the end of the list (the top), and the "
                     "capacity check is one comparison: O(1)."),
    "pop": ("O(1)", "Pop removes the last item: O(1). Nothing else moves, "
                    "unlike a list-based queue's dequeue, which shifts every item."),
    "peek": ("O(1)", "Peek just reads items[-1]: O(1)."),
    "is_empty": ("O(1)", "is_empty compares the size with 0: O(1)."),
    "is_full": ("O(1)", "is_full compares the size with the capacity: "
                        "O(1)."),
}
SPACE = "O(n)"
OVERVIEW = ("Every stack operation works only at the top, so push, pop and peek "
            "are all O(1). Space is O(n) for n items (here at most 8).")


# "About the stack" (the (i) card).
ABOUT = dict(
    title="Stack (LIFO)",
    summary="A Last In, First Out collection: you can only add or remove at "
            "the top, like a stack of plates. The last item pushed is the "
            "first one popped.",
    steps=[
        "Push: if the stack is full it overflows; otherwise put the item on "
        "top.",
        "Pop: if the stack is empty it underflows; otherwise remove the top "
        "item and return it.",
        "Peek: look at the top item without removing it.",
        "is_empty: the stack is empty when its size is 0. is_full: it is "
        "full when its size equals the capacity.",
    ],
    example="push 4, push 7, push 2  ->  [4, 7, 2]   (top = 2)\n"
            "pop                     ->  returns 2, [4, 7]\n"
            "peek                    ->  returns 7, still [4, 7]",
    use="Undo / redo, the browser's Back button, checking matching brackets, "
        "evaluating expressions, and the call stack that runs every "
        "function call (recursion).",
    tips=[
        "Check is_empty before pop or peek, or you get an underflow.",
        "A fixed-size stack must check if it is full before a push: that is "
        "where the name \"stack overflow\" comes from.",
        "Every operation is O(1), because it only ever touches the top.",
    ],
)


def empty_counts():
  return {name: 0 for name in COUNTERS}


def count_step(counts, state):
  """Add one to the counter this step names, if any."""
  name = (state or {}).get("count")
  if name in counts:
    counts[name] += 1


def complexity_rows():
  return [("Push", COMPLEXITY["push"][0]), ("Pop", COMPLEXITY["pop"][0]),
          ("Peek", COMPLEXITY["peek"][0]), ("Space", SPACE)]


# =====================================================================
#  The same stack as a LINKED LIST (the "Linked List" implementation)
# =====================================================================
# Each item is a node; `top` points to the newest one and each node's next
# points to the one under it. Push and pop only touch the top node, so both
# are O(1), and there is no capacity: it only runs out when memory does.
IMPLEMENTATIONS = ["Array", "Linked List"]
LINKED_LIMIT = 10   # nodes the drawing has room for (not a real limit)

LINKED_LANGUAGES = {
    "Pseudocode": """node Node
    data
    next

class LinkedStack
    top <- null          // the node on top
    size <- 0

    procedure push(item)
        node <- Node(item)
        node.next <- top
        top <- node
        size <- size + 1

    procedure pop()
        if isEmpty() then
            return "Stack Underflow"
        item <- top.data
        top <- top.next
        size <- size - 1
        return item

    procedure peek()
        if isEmpty() then
            return "Stack is empty"
        return top.data

    function isEmpty()
        return top = null

    function isFull()
        return false         // nodes are made as needed: never full""",
    "C": """#include <stdlib.h>

typedef struct Node {
    int data;
    struct Node *next;
} Node;

typedef struct {
    Node *top;   // NULL when empty
    int size;
} LinkedStack;

int isEmpty(LinkedStack *s) {
    return s->top == NULL;
}

int isFull(LinkedStack *s) {
    return 0;   // nodes are made as needed: never full
}

void push(LinkedStack *s, int item) {
    Node *node = malloc(sizeof(Node));
    node->data = item;
    node->next = s->top;
    s->top = node;
    s->size++;
}

int pop(LinkedStack *s, int *out) {
    if (isEmpty(s))
        return 0;  // underflow
    Node *old = s->top;
    *out = old->data;
    s->top = old->next;
    free(old);
    s->size--;
    return 1;
}

int peek(LinkedStack *s, int *out) {
    if (isEmpty(s))
        return 0;  // empty
    *out = s->top->data;
    return 1;
}""",
    "C++": """struct Node {
    int data;
    Node* next;
};

class LinkedStack {
    Node* top = nullptr;   // the node on top
    int size = 0;

public:
    void push(int item) {
        Node* node = new Node{item, nullptr};
        node->next = top;
        top = node;
        size++;
    }

    bool pop(int& out) {
        if (isEmpty())
            return false;  // underflow
        Node* old = top;
        out = old->data;
        top = old->next;
        delete old;
        size--;
        return true;
    }

    bool peek(int& out) {
        if (isEmpty())
            return false;  // empty
        out = top->data;
        return true;
    }

    bool isEmpty() {
        return top == nullptr;
    }

    bool isFull() {
        return false;   // nodes are made as needed: never full
    }
};""",
    "Java": """class Node {
    int data;
    Node next;

    Node(int data) {
        this.data = data;
    }
}

class LinkedStack {
    private Node top = null;   // the node on top
    private int size = 0;

    public void push(int item) {
        Node node = new Node(item);
        node.next = top;
        top = node;
        size++;
    }

    public Integer pop() {
        if (isEmpty())
            return null;  // underflow
        int item = top.data;
        top = top.next;
        size--;
        return item;
    }

    public Integer peek() {
        if (isEmpty())
            return null;  // empty
        return top.data;
    }

    public boolean isEmpty() {
        return top == null;
    }

    public boolean isFull() {
        return false;   // nodes are made as needed: never full
    }
}""",
    "Python": """class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedStack:
    def __init__(self):
        self.top = None      # the node on top
        self.size = 0

    def push(self, item):
        node = Node(item)
        node.next = self.top
        self.top = node
        self.size += 1

    def pop(self):
        if self.is_empty():
            return "Stack Underflow"
        item = self.top.data
        self.top = self.top.next
        self.size -= 1
        return item

    def peek(self):
        if self.is_empty():
            return "Stack is empty"
        return self.top.data

    def is_empty(self):
        return self.top is None

    def is_full(self):
        return False         # nodes are made as needed: never full""",
}
assert set(LANGUAGE_NAMES) == set(LINKED_LANGUAGES)

# Where each step is in each listing: (the method it is in, a piece of text
# of its line). The line is the first one holding that text after the
# method's first line, so the same text can appear in two methods.
_HEADERS = {   # step -> (Pseudocode, C, C++, Java, Python) method headers
    "push": ("procedure push", "void push(", "void push(", "void push(",
             "def push"),
    "pop": ("procedure pop", "int pop(", "bool pop(", "Integer pop(",
            "def pop"),
    "peek": ("procedure peek", "int peek(", "bool peek(", "Integer peek(",
             "def peek"),
    "is_empty": ("function isEmpty", "int isEmpty(", "bool isEmpty()",
                 "boolean isEmpty", "def is_empty"),
    "is_full": ("function isFull", "int isFull(", "bool isFull()",
                "boolean isFull", "def is_full"),
}
_LINKED_STEPS = {   # step: (method, (Pseudocode, C, C++, Java, Python) text)
    "push_def": ("push", None),
    "create": ("push", ("node <- Node(item)", "Node *node = malloc",
                        "Node* node = new Node", "Node node = new Node",
                        "node = Node(item)")),
    "link": ("push", ("node.next <- top", "node->next = s->top",
                      "node->next = top", "node.next = top",
                      "node.next = self.top")),
    "set_top": ("push", ("top <- node", "s->top = node", "top = node;",
                         "top = node;", "self.top = node")),
    "size_inc": ("push", ("size <- size + 1", "s->size++", "size++",
                          "size++", "self.size += 1")),
    "pop_def": ("pop", None),
    "pop_check": ("pop", ("if isEmpty()", "if (isEmpty(s))", "if (isEmpty())",
                          "if (isEmpty())", "if self.is_empty()")),
    "underflow": ("pop", ('return "Stack Underflow"', "// underflow",
                          "// underflow", "// underflow",
                          'return "Stack Underflow"')),
    "take": ("pop", ("item <- top.data", "*out = old->data",
                     "out = old->data", "int item = top.data",
                     "item = self.top.data")),
    "unlink": ("pop", ("top <- top.next", "s->top = old->next",
                       "top = old->next", "top = top.next",
                       "self.top = self.top.next")),
    "size_dec": ("pop", ("size <- size - 1", "s->size--", "size--", "size--",
                         "self.size -= 1")),
    "return_item": ("pop", ("return item", "return 1;", "return true;",
                            "return item;", "return item")),
    "peek_def": ("peek", None),
    "peek_check": ("peek", ("if isEmpty()", "if (isEmpty(s))",
                            "if (isEmpty())", "if (isEmpty())",
                            "if self.is_empty()")),
    "empty": ("peek", ('return "Stack is empty"', "// empty", "// empty",
                       "// empty", 'return "Stack is empty"')),
    "read_top": ("peek", ("return top.data", "*out = s->top->data",
                          "out = top->data", "return top.data",
                          "return self.top.data")),
    "isempty_def": ("is_empty", None),
    "isempty_ret": ("is_empty", ("return top = null", "return s->top == NULL",
                                 "return top == nullptr", "return top == null",
                                 "return self.top is None")),
    "isfull_def": ("is_full", None),
    "isfull_ret": ("is_full", ("return false", "return 0;", "return false;",
                               "return false;", "return False")),
}
_LANG_INDEX = {"Pseudocode": 0, "C": 1, "C++": 2, "Java": 3, "Python": 4}


def _linked_line_map(language):
  lines = LINKED_LANGUAGES[language].split("\n")
  i = _LANG_INDEX[language]
  out = {}
  for step, (method, texts) in _LINKED_STEPS.items():
    header = next(n for n, line in enumerate(lines, 1)
                  if _HEADERS[method][i] in line)
    if texts is None:
      out[step] = header
      continue
    out[step] = next(n for n, line in enumerate(lines, 1)
                     if n > header and texts[i] in line)
  return out


def code_for(implementation, language):
  """(code text, {step: line number}) for the code panel."""
  if implementation == "Linked List":
    return LINKED_LANGUAGES[language], _linked_line_map(language)
  return LANGUAGES[language]


def linked_push_steps(items, value):
  """Push onto the linked stack. `items` holds the values bottom to top
  (the last one is the top node). A step's state adds, for the drawing:
      "pending": a node made but not yet on the stack, "linked": its next
      already points to the old top, "detached": a node just taken off."""
  top = items[-1] if items else None
  yield "push_def", {"flash": None, "message": f"push({value})"}
  yield "create", {"flash": None, "pending": value, "linked": False,
                   "message": f"node = Node({value}): a new node is made. Its "
                              "next is None for now."}
  yield "link", {"flash": None, "pending": value, "linked": True,
                 "hot": "pending",
                 "message": f"node.next = top: the new node points to the old "
                            f"top ({'None' if top is None else top})."}
  items.append(value)
  yield "set_top", {"flash": (len(items) - 1, "push"), "count": "Pushes",
                    "hot": "top",
                    "message": f"top = node: {value} is the new top. No "
                               "capacity to check: a linked stack just grows."}
  yield "size_inc", {"flash": (len(items) - 1, "push"),
                     "message": f"size += 1: size is {len(items)}."}
  return f"Pushed {value}. Size = {len(items)}"


def _linked_check_empty(items, method, check_step):
  yield method + "_def", {"flash": None, "message": f"{method}()"}
  yield check_step, {"flash": None, "message": "Is the stack empty?"}
  yield "isempty_def", {"flash": None, "message": "is_empty()"}
  verdict = "so it is empty" if not items else "so it is not empty"
  yield "isempty_ret", {"flash": None,
                        "message": "top is "
                                   + ("None" if not items else str(items[-1]))
                                   + f", {verdict}."}


def linked_pop_steps(items):
  """Pop the top node of the linked stack."""
  yield from _linked_check_empty(items, "pop", "pop_check")
  if not items:
    yield "underflow", {"flash": None, "count": "Underflows", "kind": "error",
                        "message": "Stack Underflow! The stack is empty."}
    return "Stack Underflow! The stack is empty, so nothing was popped."
  value = items[-1]
  yield "take", {"flash": (len(items) - 1, "pop"),
                 "message": f"item = top.data: remember {value}."}
  items.pop()
  below = items[-1] if items else None
  yield "unlink", {"flash": None, "detached": value, "count": "Pops",
                   "hot": "top",
                   "message": f"top = top.next: the top moves down to "
                              f"{'None' if below is None else below}. The old "
                              "top node is no longer on the stack."}
  yield "size_dec", {"flash": None, "detached": value,
                     "message": f"size -= 1: size is {len(items)}."}
  yield "return_item", {"flash": None, "detached": value,
                        "message": f"return item: {value}."}
  return f"Popped {value}. Size = {len(items)}"


def linked_peek_steps(items):
  """Look at the top node without removing it."""
  yield from _linked_check_empty(items, "peek", "peek_check")
  if not items:
    yield "empty", {"flash": None, "count": "Underflows", "kind": "error",
                    "message": "Stack is empty. Nothing to peek."}
    return "Stack is empty. Nothing to peek."
  yield "read_top", {"flash": (len(items) - 1, "peek"), "count": "Peeks",
                     "message": f"return top.data: the top item is "
                                f"{items[-1]}."}
  return f"Top element is {items[-1]} (the stack is unchanged)."


def linked_is_empty_steps(items):
  """is_empty() on its own: is top None?"""
  yield "isempty_def", {"flash": None, "message": "is_empty()"}
  empty = not items
  yield "isempty_ret", {"flash": None, "count": "Checks", "hot": "top",
                        "message": "top is None? top is "
                                   + ("None" if empty else str(items[-1]))
                                   + f", so it returns {empty}."}
  return (f"is_empty() returned {empty}: "
          + ("pop and peek would underflow." if empty
             else f"top points to {items[-1]}."))


def linked_is_full_steps(items):
  """is_full() on its own: a linked stack is never full."""
  yield "isfull_def", {"flash": None, "message": "is_full()"}
  yield "isfull_ret", {"flash": None, "count": "Checks",
                       "message": "return False: a push just makes a new "
                                  "node, so a linked stack never fills up "
                                  "(until the computer runs out of memory)."}
  return ("is_full() returned False: there is no capacity to reach, unlike "
          "the array stack.")


def steps_for(implementation, kind):
  """The step generator of one operation in one implementation."""
  if implementation == "Linked List":
    return {"push": linked_push_steps, "pop": linked_pop_steps,
            "peek": linked_peek_steps, "is_empty": linked_is_empty_steps,
            "is_full": linked_is_full_steps}[kind]
  return {"push": push_steps, "pop": pop_steps, "peek": peek_steps,
          "is_empty": is_empty_steps, "is_full": is_full_steps}[kind]


LINKED_COMPLEXITY = {
    "push": ("O(1)", "Push makes a node and points it at the old top: a "
                     "couple of pointer changes, O(1), and no capacity check."),
    "pop": ("O(1)", "Pop moves top to the next node: O(1)."),
    "peek": ("O(1)", "Peek reads top.data: O(1)."),
    "is_empty": ("O(1)", "is_empty checks whether top is None: O(1)."),
    "is_full": ("O(1)", "is_full just returns False: a linked stack has no "
                        "capacity, so it never fills up."),
}
LINKED_OVERVIEW = ("As a linked list, every operation still only touches the "
                   "top node, so push, pop and peek are O(1). Unlike the "
                   "array, it never fills up; each node costs one extra "
                   "pointer of memory. Space is O(n).")

LINKED_ABOUT = dict(
    title="Stack as a Linked List",
    summary="The same LIFO stack, built from nodes instead of an array: top "
            "points to the newest node, and each node's next points to the "
            "one below it. The bottom node's next is None.",
    steps=[
        "Push: make a node, point its next at the current top, then make it "
        "the new top.",
        "Pop: if top is None the stack underflows; otherwise remember "
        "top.data, move top to top.next, and return the value.",
        "Peek: read top.data without moving anything.",
        "is_empty: the stack is empty when top is None. is_full is "
        "always False: there is no capacity to fill.",
    ],
    example="push 4, push 7      top -> [7] -> [4] -> None\n"
            "push 2              top -> [2] -> [7] -> [4] -> None\n"
            "pop  (returns 2)    top -> [7] -> [4] -> None",
    use="When you don't know how big the stack will get: no fixed capacity "
        "and no resizing. The call stack of many interpreters and undo "
        "histories work this way.",
    tips=[
        "Link before you move: set node.next = top first, or the rest of the "
        "stack is lost.",
        "No overflow, but every node needs extra memory for its pointer.",
        "Same O(1) as the array stack; the array is faster in practice "
        "because its items sit next to each other in memory.",
    ],
)
