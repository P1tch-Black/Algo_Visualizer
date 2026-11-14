"""Queue logic only: no UI code in this file.

Adapted from the group's Tk prototype (queue_visualizer.py). The Queue class
and the code listings are copied from it unchanged:

  * PYTHON_SOURCE is real Python. It is executed below, so the Python code
    shown in the app is exactly the code that runs.
  * The Pseudocode, C, C++ and Java listings are for display.

Like the prototype, only the line(s) being executed are highlighted:
    "check": the guard line (e.g. `if self.is_full():`)
    "fail":  the guard line plus the line that reports the error
    "act":   the line(s) that do the work

Each operation is a generator. It yields dicts:
    {"method": "enqueue" | "dequeue" | "peek",
     "part": "check" | "fail" | "act",
     "marks": {slot index: "new" | "remove" | "peek"},
     "message": text for the status line,
     "count": name of the counter this step adds one to (optional),
     "kind": "error" for overflow / underflow (optional; drawn as a problem)}

Learning extras (the strip under the drawing)
---------------------------------------------
  COUNTERS     the counters shown, in order. A step with "count": name adds
               one to that counter, so going back a step (the page replays
               the operations) gives the same numbers.
  COMPLEXITY   {operation: (Big-O, why)} plus SPACE, shown for the
               operation that is running.
"""

import re

# =====================================================================
#  DATA STRUCTURE (from the prototype, unchanged)
# =====================================================================
PYTHON_SOURCE = """class Queue:
    def __init__(self, capacity):
        self.items = []                        # the array that holds the data
        self.capacity = capacity

    def is_empty(self):
        return len(self.items) == 0

    def is_full(self):
        return len(self.items) == self.capacity

    def enqueue(self, data):
        # Add `data` at the REAR (end) of the queue
        if self.is_full():
            raise OverflowError("queue is full")
        self.items.append(data)

    def dequeue(self):
        # Remove and return the FRONT (first) item
        if self.is_empty():
            raise IndexError("queue is empty")
        return self.items.pop(0)

    def peek(self):
        # Look at the FRONT item without removing it
        if self.is_empty():
            raise IndexError("queue is empty")
        return self.items[0]

    def size(self):
        return len(self.items)"""

_NS = {}
exec(compile(PYTHON_SOURCE, "<queue_source>", "exec"), _NS)
Queue = _NS["Queue"]


# =====================================================================
#  THE SAME QUEUE IN OTHER LANGUAGES (display only, from the prototype)
# =====================================================================
LANG_ORDER = ["Pseudocode", "C++", "C", "Java", "Python"]
METHODS = ("is_empty", "is_full", "enqueue", "dequeue", "peek", "size")


def _assemble(blocks):
  """[(method name or None, text), ...] -> (full text, {method: (first line, last line)})"""
  lines, ranges = [], {}
  for name, text in blocks:
    if lines:
      lines.append("")
    start = len(lines) + 1
    lines.extend(text.split("\n"))
    if name:
      ranges[name] = (start, len(lines))
  return "\n".join(lines), ranges


_PSEUDO = [
    (None, """class Queue(capacity)
    items <- empty array                       // the array that holds the data
    capacity <- capacity"""),
    ("is_empty", """    procedure is_empty()
        return length(items) = 0"""),
    ("is_full", """    procedure is_full()
        return length(items) = capacity"""),
    ("enqueue", """    procedure enqueue(data)
        // Add data at the REAR (end) of the queue
        if is_full() then error "queue is full"
        append data to items"""),
    ("dequeue", """    procedure dequeue()
        // Remove and return the FRONT (first) item
        if is_empty() then error "queue is empty"
        front <- items[0]
        remove items[0] and shift the rest one step left
        return front"""),
    ("peek", """    procedure peek()
        // Look at the FRONT item without removing it
        if is_empty() then error "queue is empty"
        return items[0]"""),
    ("size", """    procedure size()
        return length(items)"""),
]

_CPP = [
    (None, """class Queue {
public:
    vector<int> items;                         // the array that holds the data
    int capacity;

    Queue(int capacity) : capacity(capacity) {}"""),
    ("is_empty", """    bool isEmpty() {
        return items.size() == 0;
    }"""),
    ("is_full", """    bool isFull() {
        return (int)items.size() == capacity;
    }"""),
    ("enqueue", """    void enqueue(int data) {
        // Add data at the REAR (end) of the queue
        if (isFull())
            throw overflow_error("queue is full");
        items.push_back(data);
    }"""),
    ("dequeue", """    int dequeue() {
        // Remove and return the FRONT (first) item
        if (isEmpty())
            throw underflow_error("queue is empty");
        int front = items.front();
        items.erase(items.begin());            // everything shifts one step left
        return front;
    }"""),
    ("peek", """    int peek() {
        // Look at the FRONT item without removing it
        if (isEmpty())
            throw underflow_error("queue is empty");
        return items.front();
    }"""),
    ("size", """    int size() {
        return items.size();
    }"""),
    (None, "};"),
]

_C = [
    (None, """#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    int *items;                              // the array that holds the data
    int count;
    int capacity;
} Queue;

void queue_init(Queue *q, int capacity) {
    q->items = malloc(capacity * sizeof(int));
    q->count = 0;
    q->capacity = capacity;
}"""),
    ("is_empty", """bool is_empty(Queue *q) {
    return q->count == 0;
}"""),
    ("is_full", """bool is_full(Queue *q) {
    return q->count == q->capacity;
}"""),
    ("enqueue", """bool enqueue(Queue *q, int data) {
    // Add data at the REAR (end) of the queue
    if (is_full(q))
        return false;                          // overflow
    q->items[q->count++] = data;
    return true;
}"""),
    ("dequeue", """bool dequeue(Queue *q, int *out) {
    // Remove and return the FRONT (first) item
    if (is_empty(q))
        return false;                          // underflow
    *out = q->items[0];
    for (int i = 1; i < q->count; i++)
        q->items[i - 1] = q->items[i];         // shift everything left
    q->count--;
    return true;
}"""),
    ("peek", """bool peek(Queue *q, int *out) {
    // Look at the FRONT item without removing it
    if (is_empty(q))
        return false;                          // underflow
    *out = q->items[0];
    return true;
}"""),
    ("size", """int size(Queue *q) {
    return q->count;
}"""),
]

_JAVA = [
    (None, """class Queue {
    ArrayList<Integer> items = new ArrayList<>();   // the array that holds the data
    int capacity;

    Queue(int capacity) {
        this.capacity = capacity;
    }"""),
    ("is_empty", """    boolean isEmpty() {
        return items.size() == 0;
    }"""),
    ("is_full", """    boolean isFull() {
        return items.size() == capacity;
    }"""),
    ("enqueue", """    void enqueue(int data) {
        // Add data at the REAR (end) of the queue
        if (isFull())
            throw new IllegalStateException("queue is full");
        items.add(data);
    }"""),
    ("dequeue", """    int dequeue() {
        // Remove and return the FRONT (first) item
        if (isEmpty())
            throw new NoSuchElementException("queue is empty");
        return items.remove(0);                // everything shifts one step left
    }"""),
    ("peek", """    int peek() {
        // Look at the FRONT item without removing it
        if (isEmpty())
            throw new NoSuchElementException("queue is empty");
        return items.get(0);
    }"""),
    ("size", """    int size() {
        return items.size();
    }"""),
    (None, "}"),
]

OTHER_CODE = {   # OTHER_CODE[language] -> (text, {method: (first line, last line)})
    "Pseudocode": _assemble(_PSEUDO),
    "C++": _assemble(_CPP),
    "C": _assemble(_C),
    "Java": _assemble(_JAVA),
}

COMMENT_TOKEN = {"Python": "#", "Pseudocode": "//", "C++": "//", "C": "//", "Java": "//"}

# Which line is the "check" (guard) of each method, in every language.
CHECK_PATTERN = {
    "enqueue": r"is_?[fF]ull",
    "dequeue": r"is_?[eE]mpty",
    "peek": r"is_?[eE]mpty",
}


def parse_value(text):
  """'42' -> 42 (int); anything else stays a string."""
  text = text.strip()
  try:
    return int(text)
  except ValueError:
    return text


# =====================================================================
#  ADDED FOR THE FLET PAGE
# =====================================================================
# Order shown in the language picker (C comes before C++).
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
assert set(LANGUAGE_NAMES) == set(LANG_ORDER)
COMMENT_MARK = COMMENT_TOKEN

MAX_CAPACITY = 12
DEFAULT_CAPACITY = 8


def _python_code():
  """The Python class plus where each method starts and ends (same
    parsing as the prototype)."""
  text = PYTHON_SOURCE
  lines = text.split("\n")
  ranges = {}
  for i, line in enumerate(lines):
    m = re.match(r"    def (\w+)\(", line)
    if not m:
      continue
    j = i
    while j + 1 < len(lines) and (
        lines[j + 1].strip() == ""
        or len(lines[j + 1]) - len(lines[j + 1].lstrip()) > 4
    ):
      j += 1
    while lines[j].strip() == "":
      j -= 1
    if not m.group(1).startswith("__"):
      ranges[m.group(1)] = (i + 1, j + 1)  # 1-based lines
  return text, ranges


def _compute_steps(text, ranges, language):
  """For each method, the exact lines of each step (same rules as the
    prototype): check, fail and act."""
  marker = COMMENT_TOKEN[language]
  lines = text.split("\n")

  def usable(n):
    t = lines[n - 1].strip()
    return bool(t) and t != "}" and not t.startswith(marker)

  steps = {}
  for name, (s, e) in ranges.items():
    body = [n for n in range(s + 1, e + 1) if usable(n)]  # skip the signature
    info = {"check": [], "fail": [], "act": body}
    pattern = CHECK_PATTERN.get(name)
    if pattern:
      cond = next((n for n in body if re.search(pattern, lines[n - 1])), None)
      if cond is not None:
        fail = [cond]
        t = lines[cond - 1].rstrip()
        if (t.endswith(":") or t.endswith(")")) and cond + 1 in body:
          fail.append(cond + 1)  # the throw / return line
        info["check"] = [cond]
        info["fail"] = fail
        info["act"] = [n for n in body if n > fail[-1]]
    steps[name] = info
  return steps


def code_for(language):
  """(code text, {method: {"check": [...], "fail": [...], "act": [...]}})"""
  if language == "Python":
    text, ranges = _python_code()
  else:
    text, ranges = OTHER_CODE[language]
  return text, _compute_steps(text, ranges, language)


# ---------------------------------------------------------------------
#  Operation steps (same order and messages as the prototype)
# ---------------------------------------------------------------------
def enqueue_steps(queue, value):
  """Add `value` at the REAR."""
  if queue.is_full():
    yield {"method": "enqueue", "part": "fail", "count": "Overflows",
           "kind": "error",
           "marks": {i: "remove" for i in range(queue.size())},
           "message": f"OVERFLOW: the queue is full ({queue.capacity}/"
                      f"{queue.capacity}). Dequeue something first."}
    return
  yield {"method": "enqueue", "part": "check", "marks": {},
         "message": f"Checking is_full()... not full, adding {value} at the REAR."}
  queue.enqueue(value)
  yield {"method": "enqueue", "part": "act", "count": "Enqueues",
         "marks": {queue.size() - 1: "new"},
         "message": f"Enqueued {value} at index {queue.size() - 1} (now the REAR). "
                    f"Size is {queue.size()}."}


def dequeue_steps(queue):
  """Remove the FRONT item."""
  if queue.is_empty():
    yield {"method": "dequeue", "part": "fail", "marks": {},
           "count": "Underflows", "kind": "error",
           "message": "UNDERFLOW: the queue is empty, nothing to dequeue."}
    return
  yield {"method": "dequeue", "part": "check", "marks": {0: "remove"},
         "message": f"Removing the FRONT item ({queue.peek()})..."}
  value = queue.dequeue()
  yield {"method": "dequeue", "part": "act", "marks": {},
         "count": "Dequeues",
         "message": f"Dequeued {value}. Every other item moved one step toward "
                    f"the front. Size is {queue.size()}."}


def peek_steps(queue):
  """Read the FRONT item without removing it."""
  if queue.is_empty():
    yield {"method": "peek", "part": "fail", "marks": {},
           "count": "Underflows", "kind": "error",
           "message": "The queue is empty - there is nothing to peek at."}
    return
  yield {"method": "peek", "part": "check", "marks": {},
         "message": "Checking is_empty()... not empty, reading the FRONT item."}
  value = queue.peek()
  message = f"Peek: the FRONT item is {value}. It was NOT removed."
  yield {"method": "peek", "part": "act", "marks": {0: "peek"},
         "count": "Peeks", "message": message}
  yield {"method": "peek", "part": "act", "marks": {}, "message": message}


def is_empty_steps(queue):
  """is_empty() on its own."""
  n = queue.size()
  empty = queue.is_empty()
  yield {"method": "is_empty", "part": "act", "marks": {},
         "count": "Checks",
         "message": f"is_empty(): len(items) == 0? The size is {n}, so it "
                    f"returns {empty}"
                    + (" (dequeue and peek would underflow)." if empty
                       else ".")}


def is_full_steps(queue):
  """is_full() on its own."""
  n, cap = queue.size(), queue.capacity
  full = queue.is_full()
  yield {"method": "is_full", "part": "act", "count": "Checks",
         "marks": {i: "remove" for i in range(n)} if full else {},
         "message": f"is_full(): len(items) == capacity? {n} == {cap}, so "
                    f"it returns {full}"
                    + (" (an enqueue would overflow)." if full
                       else f" ({cap - n} more can join).")}


# ---------------------------------------------------------------------
#  Learning extras
# ---------------------------------------------------------------------
COUNTERS = ["Enqueues", "Dequeues", "Peeks", "Checks", "Overflows",
            "Underflows"]   # Checks: is_empty() / is_full() on their own

COMPLEXITY = {
    "enqueue": ("O(1)", "Enqueue appends at the rear, so nothing else moves: O(1)."),
    "dequeue": ("O(n)", "Dequeue is O(n) here: items.pop(0) shifts every other "
                        "item one step toward the front. A circular buffer (or "
                        "Python's collections.deque) makes it O(1)."),
    "peek": ("O(1)", "Peek just reads items[0]: O(1)."),
    "is_empty": ("O(1)", "is_empty compares the size with 0: O(1)."),
    "is_full": ("O(1)", "is_full compares the size with the capacity: "
                        "O(1)."),
}
SPACE = "O(n)"
OVERVIEW = ("Enqueue and Peek are O(1). Dequeue is O(n) in this list-based "
            "queue because the remaining items shift forward; a circular "
            "buffer or collections.deque makes it O(1). Space is O(n) for n items.")


# "About the queue" (the (i) card).
ABOUT = dict(
    title="Queue (FIFO)",
    summary="A First In, First Out collection: items join at the rear and "
            "leave from the front, like a line at a counter. The first item "
            "enqueued is the first one dequeued.",
    steps=[
        "Enqueue: if the queue is full it overflows; otherwise add the item "
        "at the rear.",
        "Dequeue: if the queue is empty it underflows; otherwise remove the "
        "front item and return it. Everyone else moves one place forward.",
        "Peek: read the front item without removing it.",
        "size, is_empty and is_full tell how many items there are.",
    ],
    example="enqueue 4, 7, 2  ->  front [4, 7, 2] rear\n"
            "dequeue          ->  returns 4, [7, 2]\n"
            "peek             ->  returns 7, still [7, 2]",
    use="Anything served in arrival order: print jobs, keyboard and network "
        "buffers, task scheduling, and breadth-first search (BFS) in graphs.",
    tips=[
        "This array version shifts every item on dequeue (O(n)). A circular "
        "buffer (front and rear indexes that wrap around) or Python's "
        "collections.deque makes it O(1).",
        "Stack or queue? A stack takes the newest item, a queue the oldest.",
        "Check is_empty before dequeue or peek, and is_full before enqueue.",
    ],
)


def empty_counts():
  return {name: 0 for name in COUNTERS}


def count_step(counts, state):
  """Add one to the counter this step names, if any."""
  name = state.get("count")
  if name in counts:
    counts[name] += 1


def complexity_rows():
  """[(label, Big-O), ...] for the strip."""
  return [("Enqueue", COMPLEXITY["enqueue"][0]),
          ("Dequeue", COMPLEXITY["dequeue"][0]),
          ("Peek", COMPLEXITY["peek"][0]),
          ("Space", SPACE)]


# =====================================================================
#  The same queue as a LINKED LIST (the "Linked List" implementation)
# =====================================================================
# front points to the oldest node (dequeue there), rear to the newest
# (enqueue there), and each node's next points to the one behind it. Both
# ends are reached through a pointer, so enqueue AND dequeue are O(1): no
# shifting, unlike the array version.
IMPLEMENTATIONS = ["Array", "Linked List"]
LINKED_LIMIT = 10   # nodes the drawing has room for (not a real limit)

LINKED_LANGUAGES = {
    "Pseudocode": """node Node
    data
    next

class LinkedQueue
    front <- null        // dequeue here
    rear <- null         // enqueue here
    size <- 0

    procedure enqueue(data)
        node <- Node(data)
        if rear = null then
            front <- node
            rear <- node
        else
            rear.next <- node
            rear <- node
        size <- size + 1

    procedure dequeue()
        if front = null then error "queue is empty"
        node <- front
        front <- node.next
        if front = null then
            rear <- null
        size <- size - 1
        return node.data

    procedure peek()
        if front = null then error "queue is empty"
        return front.data

    function isEmpty()
        return front = null

    function isFull()
        return false         // nodes are made as needed: never full""",
    "C": """#include <stdbool.h>
#include <stdlib.h>

typedef struct Node {
    int data;
    struct Node *next;
} Node;

typedef struct {
    Node *front;   // dequeue here
    Node *rear;    // enqueue here
    int size;
} LinkedQueue;

void enqueue(LinkedQueue *q, int data) {
    Node *node = malloc(sizeof(Node));
    node->data = data;
    node->next = NULL;
    if (q->rear == NULL) {
        q->front = q->rear = node;
    } else {
        q->rear->next = node;
        q->rear = node;
    }
    q->size++;
}

bool dequeue(LinkedQueue *q, int *out) {
    if (q->front == NULL)
        return false;                // underflow
    Node *node = q->front;
    q->front = node->next;
    if (q->front == NULL)
        q->rear = NULL;
    q->size--;
    *out = node->data;
    free(node);
    return true;
}

bool peek(LinkedQueue *q, int *out) {
    if (q->front == NULL)
        return false;                // underflow
    *out = q->front->data;
    return true;
}

bool isEmpty(LinkedQueue *q) {
    return q->front == NULL;
}

bool isFull(LinkedQueue *q) {
    return false;   // nodes are made as needed: never full
}""",
    "C++": """struct Node {
    int data;
    Node* next;
};

class LinkedQueue {
    Node* front = nullptr;   // dequeue here
    Node* rear = nullptr;    // enqueue here
    int size = 0;

public:
    void enqueue(int data) {
        Node* node = new Node{data, nullptr};
        if (rear == nullptr) {
            front = rear = node;
        } else {
            rear->next = node;
            rear = node;
        }
        size++;
    }

    int dequeue() {
        if (front == nullptr)
            throw underflow_error("queue is empty");
        Node* node = front;
        front = node->next;
        if (front == nullptr)
            rear = nullptr;
        size--;
        int data = node->data;
        delete node;
        return data;
    }

    int peek() {
        if (front == nullptr)
            throw underflow_error("queue is empty");
        return front->data;
    }

    bool isEmpty() {
        return front == nullptr;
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

class LinkedQueue {
    Node front = null;   // dequeue here
    Node rear = null;    // enqueue here
    int size = 0;

    void enqueue(int data) {
        Node node = new Node(data);
        if (rear == null) {
            front = rear = node;
        } else {
            rear.next = node;
            rear = node;
        }
        size++;
    }

    int dequeue() {
        if (front == null)
            throw new NoSuchElementException("queue is empty");
        Node node = front;
        front = node.next;
        if (front == null)
            rear = null;
        size--;
        return node.data;
    }

    int peek() {
        if (front == null)
            throw new NoSuchElementException("queue is empty");
        return front.data;
    }

    boolean isEmpty() {
        return front == null;
    }

    boolean isFull() {
        return false;   // nodes are made as needed: never full
    }
}""",
    "Python": """class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedQueue:
    def __init__(self):
        self.front = None    # dequeue here
        self.rear = None     # enqueue here
        self.size = 0

    def enqueue(self, data):
        node = Node(data)
        if self.rear is None:          # empty: the node is front and rear
            self.front = self.rear = node
        else:
            self.rear.next = node      # link it after the old rear
            self.rear = node
        self.size += 1

    def dequeue(self):
        if self.front is None:
            raise IndexError("queue is empty")
        node = self.front
        self.front = node.next
        if self.front is None:         # that was the last node
            self.rear = None
        self.size -= 1
        return node.data

    def peek(self):
        if self.front is None:
            raise IndexError("queue is empty")
        return self.front.data

    def is_empty(self):
        return self.front is None

    def is_full(self):
        return False         # nodes are made as needed: never full""",
}
assert set(LANGUAGE_NAMES) == set(LINKED_LANGUAGES)

# Where each step is: (method, (Pseudocode, C, C++, Java, Python) text,
# optionally the step it comes after); the first line holding the text after
# the method's first line (or after that step, where the same text also
# appears earlier, e.g. "rear = node" inside "front = rear = node").
_HEADERS = {
    "enqueue": ("procedure enqueue", "void enqueue(", "void enqueue(",
                "void enqueue(", "def enqueue"),
    "dequeue": ("procedure dequeue", "bool dequeue(", "int dequeue()",
                "int dequeue()", "def dequeue"),
    "peek": ("procedure peek", "bool peek(", "int peek()", "int peek()",
             "def peek"),
    "is_empty": ("function isEmpty", "bool isEmpty(", "bool isEmpty()",
                 "boolean isEmpty()", "def is_empty"),
    "is_full": ("function isFull", "bool isFull(", "bool isFull()",
                "boolean isFull()", "def is_full"),
}
_LINKED_STEPS = {
    "enq_def": ("enqueue", None),
    "create": ("enqueue", ("node <- Node(data)", "Node *node = malloc",
                           "Node* node = new Node", "Node node = new Node",
                           "node = Node(data)")),
    "if_empty": ("enqueue", ("if rear = null", "if (q->rear == NULL)",
                             "if (rear == nullptr)", "if (rear == null)",
                             "if self.rear is None")),
    "set_both": ("enqueue", ("front <- node", "q->front = q->rear = node",
                             "front = rear = node", "front = rear = node",
                             "self.front = self.rear = node")),
    "link_rear": ("enqueue", ("rear.next <- node", "q->rear->next = node",
                              "rear->next = node", "rear.next = node",
                              "self.rear.next = node")),
    "set_rear": ("enqueue", ("rear <- node", "q->rear = node",
                             "rear = node", "rear = node",
                             "self.rear = node"), "link_rear"),
    "size_inc": ("enqueue", ("size <- size + 1", "q->size++", "size++",
                             "size++", "self.size += 1")),
    "deq_def": ("dequeue", None),
    "deq_check": ("dequeue", ("if front = null", "if (q->front == NULL)",
                              "if (front == nullptr)", "if (front == null)",
                              "if self.front is None")),
    "deq_fail": ("dequeue", ('error "queue is empty"', "// underflow",
                             'underflow_error("queue is empty")',
                             'NoSuchElementException("queue is empty")',
                             'raise IndexError("queue is empty")')),
    "take": ("dequeue", ("node <- front", "Node *node = q->front",
                         "Node* node = front", "Node node = front",
                         "node = self.front")),
    "move_front": ("dequeue", ("front <- node.next", "q->front = node->next",
                               "front = node->next", "front = node.next",
                               "self.front = node.next")),
    "if_now_empty": ("dequeue", ("if front = null", "if (q->front == NULL)",
                                 "if (front == nullptr)", "if (front == null)",
                                 "if self.front is None"), "move_front"),
    "clear_rear": ("dequeue", ("rear <- null", "q->rear = NULL",
                               "rear = nullptr", "rear = null",
                               "self.rear = None")),
    "size_dec": ("dequeue", ("size <- size - 1", "q->size--", "size--",
                             "size--", "self.size -= 1")),
    "return_data": ("dequeue", ("return node.data", "*out = node->data",
                                "int data = node->data", "return node.data",
                                "return node.data")),
    "peek_def": ("peek", None),
    "peek_check": ("peek", ("if front = null", "if (q->front == NULL)",
                            "if (front == nullptr)", "if (front == null)",
                            "if self.front is None")),
    "peek_fail": ("peek", ('error "queue is empty"', "// underflow",
                           'underflow_error("queue is empty")',
                           'NoSuchElementException("queue is empty")',
                           'raise IndexError("queue is empty")')),
    "read_front": ("peek", ("return front.data", "*out = q->front->data",
                            "return front->data", "return front.data",
                            "return self.front.data")),
    "isempty_def": ("is_empty", None),
    "isempty_ret": ("is_empty", ("return front = null",
                                 "return q->front == NULL",
                                 "return front == nullptr",
                                 "return front == null",
                                 "return self.front is None")),
    "isfull_def": ("is_full", None),
    "isfull_ret": ("is_full", ("return false", "return false;",
                               "return false;", "return false;",
                               "return False")),
}
_LANG_INDEX = {"Pseudocode": 0, "C": 1, "C++": 2, "Java": 3, "Python": 4}


def linked_line_map(language):
  """{step: line number} of the linked queue listing in `language`."""
  lines = LINKED_LANGUAGES[language].split("\n")
  i = _LANG_INDEX[language]
  out = {}
  for step, (method, texts, *after) in _LINKED_STEPS.items():
    header = next(n for n, line in enumerate(lines, 1)
                  if _HEADERS[method][i] in line)
    if texts is None:
      out[step] = header
      continue
    start = out[after[0]] if after else header
    out[step] = next(n for n, line in enumerate(lines, 1)
                     if n > start and texts[i] in line)
  return out


def linked_enqueue_steps(items, value):
  """Enqueue at the rear of the linked queue. `items` holds the values
  front to rear. Steps are dicts like the array version's, with "line" (a
  step of linked_line_map) instead of method / part, plus for the drawing:
  "pending" (a node not yet linked in), "linked", "detached"."""
  rear = items[-1] if items else None
  yield {"line": "enq_def", "marks": {}, "message": f"enqueue({value})"}
  yield {"line": "create", "marks": {}, "pending": value,
         "message": f"node = Node({value}): a new node, not linked yet."}
  yield {"line": "if_empty", "marks": {}, "pending": value,
         "message": f"Is rear None (the queue empty)? "
                    f"{'Yes' if not items else 'No'}."}
  if not items:
    items.append(value)
    yield {"line": "set_both", "marks": {0: "new"}, "count": "Enqueues",
           "hot": "both",
           "message": f"front = rear = node: {value} is the only node, so it "
                      "is both the front and the rear."}
  else:
    yield {"line": "link_rear", "marks": {}, "pending": value, "linked": True,
           "hot": "pending",
           "message": f"rear.next = node: the old rear ({rear}) now points "
                      "to the new node."}
    items.append(value)
    yield {"line": "set_rear", "marks": {len(items) - 1: "new"},
           "count": "Enqueues", "hot": "rear",
           "message": f"rear = node: {value} is the new rear. Nothing had to "
                      "move: O(1)."}
  yield {"line": "size_inc", "marks": {len(items) - 1: "new"},
         "message": f"size += 1: size is {len(items)}."}


def linked_dequeue_steps(items):
  """Dequeue from the front of the linked queue."""
  yield {"line": "deq_def", "marks": {}, "message": "dequeue()"}
  yield {"line": "deq_check", "marks": {},
         "message": f"Is front None? {'Yes' if not items else 'No'}."}
  if not items:
    yield {"line": "deq_fail", "marks": {}, "count": "Underflows",
           "kind": "error",
           "message": "UNDERFLOW: the queue is empty, nothing to dequeue."}
    return
  value = items[0]
  yield {"line": "take", "marks": {0: "remove"}, "node": True,
         "message": f"node = front: hold on to the front node ({value})."}
  items.pop(0)
  yield {"line": "move_front", "marks": {}, "detached": value, "hot": "front",
         "count": "Dequeues",
         "message": f"front = node.next: the front moves on to "
                    f"{items[0] if items else 'None'}. Nothing else moves: "
                    "O(1)."}
  yield {"line": "if_now_empty", "marks": {}, "detached": value,
         "message": f"Is front None now? {'Yes' if not items else 'No'}."}
  if not items:
    yield {"line": "clear_rear", "marks": {}, "detached": value,
           "hot": "rear",
           "message": "rear = None: that was the last node, so the rear "
                      "pointer is cleared too."}
  yield {"line": "size_dec", "marks": {}, "detached": value,
         "message": f"size -= 1: size is {len(items)}."}
  yield {"line": "return_data", "marks": {},
         "message": f"Dequeued {value}. Size is {len(items)}."}


def linked_peek_steps(items):
  """Read the front node's data."""
  yield {"line": "peek_def", "marks": {}, "message": "peek()"}
  yield {"line": "peek_check", "marks": {},
         "message": f"Is front None? {'Yes' if not items else 'No'}."}
  if not items:
    yield {"line": "peek_fail", "marks": {}, "count": "Underflows",
           "kind": "error",
           "message": "The queue is empty - there is nothing to peek at."}
    return
  yield {"line": "read_front", "marks": {0: "peek"}, "count": "Peeks",
         "message": f"return front.data: the front item is {items[0]}. It "
                    "was NOT removed."}


def linked_is_empty_steps(items):
  """is_empty() on its own: is front None?"""
  yield {"line": "isempty_def", "marks": {}, "message": "is_empty()"}
  empty = not items
  yield {"line": "isempty_ret", "marks": {} if empty else {0: "peek"},
         "count": "Checks",
         "message": "front is None? front is "
                    + ("None" if empty else str(items[0]))
                    + f", so it returns {empty}."}


def linked_is_full_steps(items):
  """is_full() on its own: a linked queue is never full."""
  yield {"line": "isfull_def", "marks": {}, "message": "is_full()"}
  yield {"line": "isfull_ret", "marks": {}, "count": "Checks",
         "message": "return False: an enqueue just makes a new node, so a "
                    "linked queue never fills up (unlike the array queue)."}


LINKED_COMPLEXITY = {
    "enqueue": ("O(1)", "Enqueue links the new node after rear and moves "
                        "rear: O(1), and the queue never fills up."),
    "dequeue": ("O(1)", "Dequeue just moves front to the next node: O(1). "
                        "Nothing shifts, unlike the array queue's O(n)."),
    "peek": ("O(1)", "Peek reads front.data: O(1)."),
    "is_empty": ("O(1)", "is_empty checks whether front is None: O(1)."),
    "is_full": ("O(1)", "is_full just returns False: a linked queue has no "
                        "capacity, so it never fills up."),
}
LINKED_OVERVIEW = ("With front and rear pointers, both ends are one step "
                   "away: enqueue, dequeue and peek are all O(1). That fixes "
                   "the array queue's O(n) dequeue. Space is O(n), plus one "
                   "pointer per node.")

LINKED_ABOUT = dict(
    title="Queue as a Linked List",
    summary="The same FIFO queue, built from nodes: front points to the "
            "oldest node, rear to the newest, and each node's next points to "
            "the one that joined after it.",
    steps=[
        "Enqueue: make a node; if the queue is empty it becomes both front "
        "and rear, otherwise link it after rear (rear.next = node) and move "
        "rear to it.",
        "Dequeue: if front is None the queue underflows; otherwise take the "
        "front node and move front to front.next. If front became None, set "
        "rear to None too.",
        "Peek: read front.data.",
    ],
    example="enqueue 4, 7    front -> [4] -> [7] <- rear\n"
            "enqueue 2       front -> [4] -> [7] -> [2] <- rear\n"
            "dequeue (4)     front -> [7] -> [2] <- rear",
    use="Queues that must never be full and must stay fast at both ends: "
        "task schedulers, message queues, breadth-first search.",
    tips=[
        "Forgetting rear = None when the last node leaves is the classic "
        "bug: rear would still point at a removed node.",
        "Enqueue at the rear, dequeue at the front: the other way round, "
        "dequeue would have to walk to the node before the rear (O(n)).",
        "Everything is O(1), at the cost of one extra pointer per node.",
    ],
)


def linked_steps(kind, items, *args):
  return {"enqueue": linked_enqueue_steps, "dequeue": linked_dequeue_steps,
          "peek": linked_peek_steps, "is_empty": linked_is_empty_steps,
          "is_full": linked_is_full_steps}[kind](items, *args)
