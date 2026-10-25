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
     "count": name of the counter this step adds one to (optional)}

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
    (None, """typedef struct {
    int *items;                                // the array that holds the data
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
               "count": "Underflows",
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
               "count": "Underflows",
               "message": "The queue is empty - there is nothing to peek at."}
        return
    yield {"method": "peek", "part": "check", "marks": {},
           "message": "Checking is_empty()... not empty, reading the FRONT item."}
    value = queue.peek()
    message = f"Peek: the FRONT item is {value}. It was NOT removed."
    yield {"method": "peek", "part": "act", "marks": {0: "peek"},
           "count": "Peeks", "message": message}
    yield {"method": "peek", "part": "act", "marks": {}, "message": message}


# ---------------------------------------------------------------------
#  Learning extras
# ---------------------------------------------------------------------
COUNTERS = ["Enqueues", "Dequeues", "Peeks", "Overflows", "Underflows"]

COMPLEXITY = {
    "enqueue": ("O(1)", "Enqueue appends at the rear, so nothing else moves: O(1)."),
    "dequeue": ("O(n)", "Dequeue is O(n) here: items.pop(0) shifts every other "
                        "item one step toward the front. A circular buffer (or "
                        "Python's collections.deque) makes it O(1)."),
    "peek": ("O(1)", "Peek just reads items[0]: O(1)."),
}
SPACE = "O(n)"
OVERVIEW = ("Enqueue and Peek are O(1). Dequeue is O(n) in this list-based "
            "queue because the remaining items shift forward; a circular "
            "buffer or collections.deque makes it O(1). Space is O(n) for n items.")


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
