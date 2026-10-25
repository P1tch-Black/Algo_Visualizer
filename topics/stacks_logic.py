"""Stack logic only: no UI code in this file.

Adapted from the group's Tk prototype (stack_visualizer.py). The code
listings are copied from it unchanged; LANGUAGES[language] is
(code text, {step: line number}).

Steps (numbered after the Python version's lines):
    6 push header          11 pop header           16 peek header
    7 if stack is full     12 if is_empty          17 if is_empty
    8 return overflow      13 return underflow     18 return "empty"
    9 add the item         14 remove + return top  19 return top item
                                                   21 is_empty header
                                                   22 return size == 0

Each operation is a generator that yields (step, state) and returns the
final message for the status line. state is:
    {"flash": (index, "push" | "pop" | "peek") or None,
     "message": text for the status line,
     "count": the counter this step adds one to (optional; see COUNTERS)}
"""

import random

CAPACITY = 8

# Order shown in the language picker (C comes before C++).
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
COMMENT_MARK = {"Python": "#", "Pseudocode": "//", "C++": "//", "C": "//",
                "Java": "//"}

LANGUAGES = {
    "Pseudocode": (
        """class Stack
    items <- empty list
    capacity <- 8

    procedure push(item)
        if size(items) >= capacity then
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
        return size(items) == 0""",
        # Fixed: the prototype's numbers here were one line too high up
        # (e.g. the "is it full" step highlighted "procedure push").
        {6: 5, 7: 6, 8: 7, 9: 8,
         11: 10, 12: 11, 13: 12, 14: 13,
         16: 15, 17: 16, 18: 17, 19: 18,
         21: 20, 22: 21},
    ),
    "C++": (
        """class Stack {
    vector<int> items;
    size_t capacity = 8;

public:
    bool push(int item) {
        if (items.size() >= capacity)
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
};""",
        {6: 6, 7: 7, 8: 8, 9: 9,
         11: 13, 12: 14, 13: 15, 14: 17,
         16: 21, 17: 22, 18: 23, 19: 24,
         21: 28, 22: 29},
    ),
    "C": (
        """#define CAPACITY 8

typedef struct {
    int items[CAPACITY];
    int top;   // -1 when empty
} Stack;

int isEmpty(Stack *s) {
    return s->top == -1;
}

int push(Stack *s, int item) {
    if (s->top >= CAPACITY - 1)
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
        {6: 12, 7: 13, 8: 14, 9: 15,
         11: 19, 12: 20, 13: 21, 14: 22,
         16: 26, 17: 27, 18: 28, 19: 29,
         21: 8, 22: 9},
    ),
    "Java": (
        """class Stack {
    private ArrayList<Integer> items = new ArrayList<>();
    private int capacity = 8;

    public boolean push(int item) {
        if (items.size() >= capacity)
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
}""",
        {6: 5, 7: 6, 8: 7, 9: 8,
         11: 12, 12: 13, 13: 14, 14: 15,
         16: 18, 17: 19, 18: 20, 19: 21,
         21: 24, 22: 25},
    ),
    "Python": (
        """class Stack:
    def __init__(self, capacity=8):
        self.items = []
        self.capacity = capacity

    def push(self, item):
        if len(self.items) >= self.capacity:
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
        return len(self.items) == 0""",
        {6: 6, 7: 7, 8: 8, 9: 9,
         11: 11, 12: 12, 13: 13, 14: 14,
         16: 16, 17: 17, 18: 18, 19: 19,
         21: 21, 22: 22},
    ),
}
assert set(LANGUAGE_NAMES) == set(LANGUAGES)


def random_value():
  return str(random.randint(1, 99))


def push_steps(items, value):
  """Push `value` onto `items` (a Python list, top = last)."""
  yield 6, {"flash": None, "message": f"push({value})"}
  yield 7, {"flash": None,
            "message": f"Is the stack full? It holds {len(items)} of {CAPACITY}."}
  if len(items) >= CAPACITY:
    yield 8, {"flash": None, "count": "Overflows",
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


def pop_steps(items):
  """Remove and return the top item."""
  yield from _check_empty(items, 11, "pop()")
  if not items:
    yield 13, {"flash": None, "count": "Underflows",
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
    yield 18, {"flash": None, "count": "Underflows",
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
COUNTERS = ["Pushes", "Pops", "Peeks", "Overflows", "Underflows"]

COMPLEXITY = {
    "push": ("O(1)", "Push appends at the end of the list (the top), and the "
                     "capacity check is one comparison: O(1)."),
    "pop": ("O(1)", "Pop removes the last item: O(1). Nothing else moves, "
                    "unlike a list-based queue's dequeue, which shifts every item."),
    "peek": ("O(1)", "Peek just reads items[-1]: O(1)."),
}
SPACE = "O(n)"
OVERVIEW = ("Every stack operation works only at the top, so push, pop and peek "
            "are all O(1). Space is O(n) for n items (here at most 8).")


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
