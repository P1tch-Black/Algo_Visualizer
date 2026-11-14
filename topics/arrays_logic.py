"""Array logic only: no UI code in this file.

A fixed-capacity array, the way C and Java arrays work: CAPACITY slots in a
row, of which the first `size` are in use. Reading or writing a slot by its
index is one step (O(1)); inserting or deleting in the middle shifts every
value after it one slot over (O(n)); searching for a value checks the slots
one by one (O(n)).

Each operation is a generator over an ArrayModel. It changes the model as
the real code would, and yields one dict per line of code:
    {"step": a key of the listings' line map (see line_map),
     "marks": {slot: "compare" | "found" | "new" | "write" | "remove" |
               "visit"},
     "pointers": {name: slot} (i, index: drawn under the slots),
     "vars": {name: value} (shown above the array: i, value...),
     "moved": (from slot, to slot) when a value was just copied over,
     "message": the status line,
     "count": a counter this step adds one to (optional),
     "kind": "error" for an out-of-range index or a full array (optional)}
The generator's return value is the final message.
"""

import random

CAPACITY = 12
DEFAULT_SIZE = 6
VALUE_RANGE = (-999, 9999)   # what fits in a slot
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
COMMENT_MARK = {"Python": "#", "Pseudocode": "//", "C++": "//", "C": "//",
                "Java": "//"}


class ArrayModel:
  """CAPACITY slots; the first `size` hold the array's values. Slots past
  the size are None (the drawing shows them empty)."""

  def __init__(self, values=()):
    values = list(values)[:CAPACITY]
    self.data = values + [None] * (CAPACITY - len(values))
    self.size = len(values)

  def values(self):
    return self.data[:self.size]

  def copy(self):
    return ArrayModel(self.values())


def random_values(count):
  return [random.randint(1, 99) for _ in range(count)]


def parse_int(text):
  """A whole number from text, or None."""
  try:
    return int(str(text).strip())
  except (TypeError, ValueError):
    return None


# =====================================================================
#  THE CODE (shown in the code panel)
# =====================================================================
PYTHON = """class Array:
    def __init__(self, capacity):
        self.data = [None] * capacity   # fixed number of slots
        self.capacity = capacity
        self.size = 0                   # slots in use

    def get(self, index):
        if index < 0 or index >= self.size:
            raise IndexError("index out of range")
        return self.data[index]

    def set(self, index, value):
        if index < 0 or index >= self.size:
            raise IndexError("index out of range")
        self.data[index] = value

    def insert(self, index, value):
        if self.size == self.capacity:
            raise OverflowError("array is full")
        if index < 0 or index > self.size:
            raise IndexError("index out of range")
        for i in range(self.size, index, -1):
            self.data[i] = self.data[i - 1]   # shift right
        self.data[index] = value
        self.size += 1

    def delete(self, index):
        if index < 0 or index >= self.size:
            raise IndexError("index out of range")
        value = self.data[index]
        for i in range(index, self.size - 1):
            self.data[i] = self.data[i + 1]   # shift left
        self.size -= 1
        return value

    def search(self, value):
        for i in range(self.size):
            if self.data[i] == value:
                return i
        return -1

    def traverse(self):
        for i in range(self.size):
            print(self.data[i])"""

PSEUDOCODE = """CAPACITY <- 12
data <- array of CAPACITY slots
size <- 0                        // slots in use

procedure get(index)
    if index < 0 or index >= size then
        error "index out of range"
    return data[index]

procedure set(index, value)
    if index < 0 or index >= size then
        error "index out of range"
    data[index] <- value

procedure insert(index, value)
    if size = CAPACITY then
        error "array is full"
    if index < 0 or index > size then
        error "index out of range"
    for i <- size down to index + 1 do
        data[i] <- data[i - 1]   // shift right
    data[index] <- value
    size <- size + 1

procedure delete(index)
    if index < 0 or index >= size then
        error "index out of range"
    value <- data[index]
    for i <- index to size - 2 do
        data[i] <- data[i + 1]   // shift left
    size <- size - 1
    return value

procedure search(value)
    for i <- 0 to size - 1 do
        if data[i] = value then
            return i
    return -1

procedure traverse()
    for i <- 0 to size - 1 do
        visit(data[i])"""

C = """#define CAPACITY 12

typedef struct {
    int data[CAPACITY];
    int size;                  /* slots in use */
} Array;

bool get(Array *a, int index, int *out) {
    if (index < 0 || index >= a->size)
        return false;          // index out of range
    *out = a->data[index];
    return true;
}

bool set(Array *a, int index, int value) {
    if (index < 0 || index >= a->size)
        return false;          // index out of range
    a->data[index] = value;
    return true;
}

bool insert(Array *a, int index, int value) {
    if (a->size == CAPACITY)
        return false;          // array is full
    if (index < 0 || index > a->size)
        return false;          // index out of range
    for (int i = a->size; i > index; i--)
        a->data[i] = a->data[i - 1];   // shift right
    a->data[index] = value;
    a->size++;
    return true;
}

bool delete_at(Array *a, int index, int *out) {
    if (index < 0 || index >= a->size)
        return false;          // index out of range
    *out = a->data[index];
    for (int i = index; i < a->size - 1; i++)
        a->data[i] = a->data[i + 1];   // shift left
    a->size--;
    return true;
}

int search(Array *a, int value) {
    for (int i = 0; i < a->size; i++)
        if (a->data[i] == value)
            return i;
    return -1;
}

void traverse(Array *a) {
    for (int i = 0; i < a->size; i++)
        printf("%d ", a->data[i]);
}"""

CPP = """const int CAPACITY = 12;

class Array {
    int data[CAPACITY];
    int size = 0;              // slots in use

public:
    int get(int index) {
        if (index < 0 || index >= size)
            throw std::out_of_range("index out of range");
        return data[index];
    }

    void set(int index, int value) {
        if (index < 0 || index >= size)
            throw std::out_of_range("index out of range");
        data[index] = value;
    }

    void insert(int index, int value) {
        if (size == CAPACITY)
            throw std::overflow_error("array is full");
        if (index < 0 || index > size)
            throw std::out_of_range("index out of range");
        for (int i = size; i > index; i--)
            data[i] = data[i - 1];     // shift right
        data[index] = value;
        size++;
    }

    int remove(int index) {
        if (index < 0 || index >= size)
            throw std::out_of_range("index out of range");
        int value = data[index];
        for (int i = index; i < size - 1; i++)
            data[i] = data[i + 1];     // shift left
        size--;
        return value;
    }

    int search(int value) {
        for (int i = 0; i < size; i++)
            if (data[i] == value)
                return i;
        return -1;
    }

    void traverse() {
        for (int i = 0; i < size; i++)
            std::cout << data[i] << " ";
    }
};"""

JAVA = """class Array {
    static final int CAPACITY = 12;
    int[] data = new int[CAPACITY];
    int size = 0;              // slots in use

    int get(int index) {
        if (index < 0 || index >= size)
            throw new IndexOutOfBoundsException("index out of range");
        return data[index];
    }

    void set(int index, int value) {
        if (index < 0 || index >= size)
            throw new IndexOutOfBoundsException("index out of range");
        data[index] = value;
    }

    void insert(int index, int value) {
        if (size == CAPACITY)
            throw new IllegalStateException("array is full");
        if (index < 0 || index > size)
            throw new IndexOutOfBoundsException("index out of range");
        for (int i = size; i > index; i--)
            data[i] = data[i - 1];     // shift right
        data[index] = value;
        size++;
    }

    int remove(int index) {
        if (index < 0 || index >= size)
            throw new IndexOutOfBoundsException("index out of range");
        int value = data[index];
        for (int i = index; i < size - 1; i++)
            data[i] = data[i + 1];     // shift left
        size--;
        return value;
    }

    int search(int value) {
        for (int i = 0; i < size; i++)
            if (data[i] == value)
                return i;
        return -1;
    }

    void traverse() {
        for (int i = 0; i < size; i++)
            System.out.print(data[i] + " ");
    }
}"""

LISTINGS = {"Pseudocode": PSEUDOCODE, "C": C, "C++": CPP, "Java": JAVA,
            "Python": PYTHON}

# Each method's first line, per language.
_HEADERS = {
    "get": {"Pseudocode": "procedure get(", "C": "bool get(",
            "C++": "int get(", "Java": "int get(", "Python": "def get("},
    "set": {"Pseudocode": "procedure set(", "C": "bool set(",
            "C++": "void set(", "Java": "void set(", "Python": "def set("},
    "insert": {"Pseudocode": "procedure insert(", "C": "bool insert(",
               "C++": "void insert(", "Java": "void insert(",
               "Python": "def insert("},
    "delete": {"Pseudocode": "procedure delete(", "C": "bool delete_at(",
               "C++": "int remove(", "Java": "int remove(",
               "Python": "def delete("},
    "search": {"Pseudocode": "procedure search(", "C": "int search(",
               "C++": "int search(", "Java": "int search(",
               "Python": "def search("},
    "traverse": {"Pseudocode": "procedure traverse(", "C": "void traverse(",
                 "C++": "void traverse(", "Java": "void traverse(",
                 "Python": "def traverse("},
}

# step: (method, text on its line (the first line after the method's header
# that has it), {language: other text}). None: the header line itself.
_LOOP_0 = {"Pseudocode": "for i <- 0", "Python": "for i in range(self.size)"}
_STEPS = {
    "get_def": ("get", None, {}),
    "get_check": ("get", "index < 0", {}),
    "get_fail": ("get", "index out of range", {}),
    "get_ret": ("get", "return data[index]",
                {"C": "*out = a->data[index]",
                 "Python": "return self.data[index]"}),
    "set_def": ("set", None, {}),
    "set_check": ("set", "index < 0", {}),
    "set_fail": ("set", "index out of range", {}),
    "set_write": ("set", "data[index] = value",
                  {"Pseudocode": "data[index] <- value"}),
    "ins_def": ("insert", None, {}),
    "ins_full": ("insert", "== CAPACITY",
                 {"Pseudocode": "if size = CAPACITY",
                  "Python": "if self.size == self.capacity"}),
    "ins_overflow": ("insert", "array is full", {}),
    "ins_check": ("insert", "index < 0", {}),
    "ins_fail": ("insert", "index out of range", {}),
    "ins_loop": ("insert", "i > index",
                 {"Pseudocode": "down to",
                  "Python": "range(self.size, index, -1)"}),
    "ins_shift": ("insert", "[i - 1]", {}),
    "ins_write": ("insert", "[index] = value",
                  {"Pseudocode": "data[index] <- value"}),
    "ins_size": ("insert", "size++",
                 {"Pseudocode": "size <- size + 1",
                  "Python": "self.size += 1"}),
    "del_def": ("delete", None, {}),
    "del_check": ("delete", "index < 0", {}),
    "del_fail": ("delete", "index out of range", {}),
    "del_take": ("delete", "int value = data[index]",
                 {"Pseudocode": "value <- data[index]",
                  "C": "*out = a->data[index]",
                  "Python": "value = self.data[index]"}),
    "del_loop": ("delete", "for (int i = index;",
                 {"Pseudocode": "for i <- index to",
                  "Python": "range(index, self.size - 1)"}),
    "del_shift": ("delete", "[i + 1]", {}),
    "del_size": ("delete", "size--",
                 {"Pseudocode": "size <- size - 1",
                  "Python": "self.size -= 1"}),
    "del_ret": ("delete", "return value", {"C": "return true"}),
    "srch_def": ("search", None, {}),
    "srch_loop": ("search", "for (int i = 0", _LOOP_0),
    "srch_cmp": ("search", "== value", {"Pseudocode": "= value then"}),
    "srch_found": ("search", "return i", {}),
    "srch_none": ("search", "return -1", {}),
    "trav_def": ("traverse", None, {}),
    "trav_loop": ("traverse", "for (int i = 0", _LOOP_0),
    "trav_visit": ("traverse", "std::cout",
                   {"Pseudocode": "visit(", "C": "printf(",
                    "Java": "System.out.print(", "Python": "print("}),
}


def line_map(language):
  """{step: line number (from 1)} for the listing in `language`."""
  lines = LISTINGS[language].split("\n")
  out = {}
  for step, (method, text, other) in _STEPS.items():
    header = next(n for n, line in enumerate(lines, 1)
                  if _HEADERS[method][language] in line)
    text = other.get(language, text)
    if text is None:
      out[step] = header
    else:
      out[step] = next(n for n, line in enumerate(lines, 1)
                       if n > header and text in line)
  return out


def code_for(language):
  return LISTINGS[language], line_map(language)


# =====================================================================
#  THE OPERATIONS (step generators)
# =====================================================================
def _step(step, message, marks=None, pointers=None, variables=None, **more):
  out = {"step": step, "message": message, "marks": marks or {},
         "pointers": pointers or {}, "vars": variables or {}}
  out.update(more)
  return out


def _out_of_range(a, method, index, high, fail):
  """The bounds check shared by get / set / insert / delete. Yields its
  steps; returns True when the index is out of range."""
  ok = 0 <= index <= high
  where = {"index": index} if 0 <= index < CAPACITY else {}
  yield _step(f"{method}_check",
              f"Is index {index} out of range (0 to {high})? "
              f"{'No' if ok else 'Yes'}.",
              pointers=where, variables={"index": index, "size": a.size})
  if not ok:
    yield _step(fail, f"Index {index} is out of range: the valid indexes "
                      f"are 0 to {high}." if high >= 0 else
                      f"Index {index} is out of range: the array is empty.",
                pointers=where, variables={"index": index, "size": a.size},
                kind="error", count="Errors")
  return not ok


def get_steps(a, index):
  """Read data[index]: one step, however big the array is."""
  yield _step("get_def", f"get({index})",
              variables={"index": index, "size": a.size})
  if (yield from _out_of_range(a, "get", index, a.size - 1, "get_fail")):
    return f"get({index}) failed: index out of range."
  value = a.data[index]
  yield _step("get_ret", f"data[{index}] is {value}: read straight from its "
                         "slot, with no searching. That is O(1).",
              marks={index: "found"}, pointers={"index": index},
              variables={"index": index, "value": value}, count="Reads")
  return f"get({index}) returned {value}."


def set_steps(a, index, value):
  """Write data[index] = value."""
  yield _step("set_def", f"set({index}, {value})",
              variables={"index": index, "value": value, "size": a.size})
  if (yield from _out_of_range(a, "set", index, a.size - 1, "set_fail")):
    return f"set({index}, {value}) failed: index out of range."
  old = a.data[index]
  a.data[index] = value
  yield _step("set_write", f"data[{index}] = {value}: {old} is replaced. "
                           "O(1), like reading.",
              marks={index: "write"}, pointers={"index": index},
              variables={"index": index, "value": value}, count="Writes",
              wrote=index)
  return f"data[{index}] is now {value} (it was {old})."


def insert_steps(a, index, value):
  """Insert value at index: shift data[index:] one slot right first."""
  yield _step("ins_def", f"insert({index}, {value})",
              variables={"index": index, "value": value, "size": a.size})
  full = a.size == CAPACITY
  yield _step("ins_full", f"Is the array full ({a.size} of {CAPACITY} "
                          f"slots used)? {'Yes' if full else 'No'}.",
              variables={"size": a.size, "capacity": CAPACITY})
  if full:
    yield _step("ins_overflow", "The array is full: there is no free slot, "
                                "and a fixed array can't grow.",
                kind="error", count="Errors",
                marks={i: "remove" for i in range(a.size)})
    return f"insert({index}, {value}) failed: the array is full."
  if (yield from _out_of_range(a, "ins", index, a.size, "ins_fail")):
    return f"insert({index}, {value}) failed: index out of range."
  for i in range(a.size, index, -1):
    yield _step("ins_loop", f"i = {i}: slot {i} needs the value on its left.",
                pointers={"i": i, "index": index},
                variables={"i": i, "index": index, "value": value})
    a.data[i] = a.data[i - 1]
    yield _step("ins_shift", f"data[{i}] = data[{i - 1}]: {a.data[i]} moves "
                             "one slot right.",
                marks={i: "write", i - 1: "compare"},
                pointers={"i": i, "index": index},
                variables={"i": i, "index": index, "value": value},
                moved=(i - 1, i), count="Shifts")
  shifted = a.size - index
  a.data[index] = value
  yield _step("ins_write", f"data[{index}] = {value}: the slot is free now "
                           f"({shifted} value{'s' if shifted != 1 else ''} "
                           "moved to make room).",
              marks={index: "new"}, pointers={"index": index},
              variables={"index": index, "value": value}, count="Writes",
              wrote=index)
  a.size += 1
  yield _step("ins_size", f"size += 1: size is {a.size}.",
              marks={index: "new"}, variables={"size": a.size})
  return f"Inserted {value} at index {index}. Size is {a.size}."


def delete_steps(a, index):
  """Delete data[index]: shift everything after it one slot left."""
  yield _step("del_def", f"delete({index})",
              variables={"index": index, "size": a.size})
  if (yield from _out_of_range(a, "del", index, a.size - 1, "del_fail")):
    return f"delete({index}) failed: index out of range."
  value = a.data[index]
  yield _step("del_take", f"value = data[{index}]: remember {value}.",
              marks={index: "remove"}, pointers={"index": index},
              variables={"index": index, "value": value}, count="Reads")
  for i in range(index, a.size - 1):
    yield _step("del_loop", f"i = {i}: slot {i} takes the value on its "
                            "right.",
                pointers={"i": i, "index": index},
                variables={"i": i, "value": value})
    a.data[i] = a.data[i + 1]
    yield _step("del_shift", f"data[{i}] = data[{i + 1}]: {a.data[i]} moves "
                             "one slot left.",
                marks={i: "write", i + 1: "compare"},
                pointers={"i": i, "index": index},
                variables={"i": i, "value": value},
                moved=(i + 1, i), count="Shifts")
  a.size -= 1
  a.data[a.size] = None   # (the code leaves it; it is past the size now)
  yield _step("del_size", f"size -= 1: size is {a.size}. The last slot is "
                          "free again.",
              variables={"size": a.size, "value": value})
  yield _step("del_ret", f"return value: {value}.",
              variables={"value": value})
  return f"Deleted {value} from index {index}. Size is {a.size}."


def search_steps(a, value):
  """Linear search: compare the slots one by one, left to right."""
  yield _step("srch_def", f"search({value})", variables={"value": value})
  for i in range(a.size):
    yield _step("srch_loop", f"i = {i}", pointers={"i": i},
                variables={"i": i, "value": value})
    found = a.data[i] == value
    yield _step("srch_cmp", f"Is data[{i}] ({a.data[i]}) == {value}? "
                            f"{'Yes' if found else 'No'}.",
                marks={i: "compare"}, pointers={"i": i},
                variables={"i": i, "value": value}, count="Comparisons")
    if found:
      yield _step("srch_found", f"Found {value} at index {i}.",
                  marks={i: "found"}, pointers={"i": i},
                  variables={"i": i, "value": value})
      return f"search({value}) returned {i}."
  yield _step("srch_none", f"{value} is not in the array (every slot was "
                           "checked).", variables={"value": value},
              kind="error")
  return f"search({value}) returned -1: not found."


def traverse_steps(a):
  """Visit every value from index 0 to size - 1."""
  yield _step("trav_def", "traverse()", variables={"size": a.size})
  for i in range(a.size):
    yield _step("trav_loop", f"i = {i}", pointers={"i": i},
                variables={"i": i})
    yield _step("trav_visit", f"Visit data[{i}] = {a.data[i]}.",
                marks={**{k: "visit" for k in range(i)}, i: "compare"},
                pointers={"i": i}, variables={"i": i}, count="Reads")
  if a.size:
    yield _step("trav_loop", "The loop is done: every value was visited.",
                marks={k: "visit" for k in range(a.size)},
                variables={"size": a.size})
  shown = ", ".join(str(v) for v in a.values()) or "nothing (it is empty)"
  return f"Traversal done: {shown}."


OPERATIONS = {"get": get_steps, "set": set_steps, "insert": insert_steps,
              "delete": delete_steps, "search": search_steps,
              "traverse": traverse_steps}


# =====================================================================
#  Learning extras
# =====================================================================
COUNTERS = ["Reads", "Writes", "Shifts", "Comparisons", "Errors"]


def empty_counts():
  return {name: 0 for name in COUNTERS}


def count_step(counts, state):
  name = state.get("count")
  if name in counts:
    counts[name] += 1


COMPLEXITY = {
    "get": ("Access", "O(1)", "Access is O(1): the slot's address is start "
            "+ index x slot size, so any index is one step away."),
    "set": ("Update", "O(1)", "Update is O(1) for the same reason: write "
            "straight into data[index]."),
    "insert": ("Insert", "O(n)", "Insert is O(n): every value from the index "
               "to the end shifts one slot right first (none at the end, so "
               "appending is O(1))."),
    "delete": ("Delete", "O(n)", "Delete is O(n): every value after the "
               "index shifts one slot left to close the gap."),
    "search": ("Search", "O(n)", "Linear search is O(n): in the worst case "
               "every slot is compared. (A sorted array allows binary "
               "search: O(log n).)"),
    "traverse": ("Traverse", "O(n)", "Traversal visits each of the n values "
                 "once: O(n)."),
}
SPACE = "O(n)"
OVERVIEW = ("Arrays are fast to read and write by index (O(1)) but slow to "
            "insert or delete in the middle (O(n) shifts). Search is O(n) "
            "unless the array is sorted. Space is O(n), and a fixed array "
            "can't grow past its capacity.")


def complexity_rows():
  return [(label, big_o) for label, big_o, _why in COMPLEXITY.values()
          if label != "Traverse"] + [("Space", SPACE)]


ABOUT = dict(
    title="Array",
    summary="A row of slots side by side in memory, each with an index from "
            "0. Because the slots are the same size and contiguous, the "
            "computer jumps to any index directly: that is what makes "
            "arrays the fastest structure to read by position.",
    steps=[
        "Access / Update: check the index is from 0 to size - 1, then read "
        "or write data[index] directly.",
        "Insert at an index: if the array is full it fails; otherwise shift "
        "every value from the end down to the index one slot right, write "
        "the value, and add one to size.",
        "Delete at an index: remember data[index], shift every value after "
        "it one slot left, and take one from size.",
        "Search: compare data[0], data[1], ... with the value until it is "
        "found (return its index) or the end is reached (return -1).",
    ],
    example="data = [4, 7, 2]\n"
            "insert(1, 9)  ->  [4, 9, 7, 2]   (7 and 2 shift right)\n"
            "delete(0)     ->  [9, 7, 2]      (all shift left)\n"
            "get(2)        ->  2              (one step)",
    use="Anywhere you read by position or loop over everything: lookup "
        "tables, images (pixels), buffers, and the storage behind lists, "
        "stacks, queues, heaps and hash tables.",
    tips=[
        "Indexes run from 0 to size - 1. Index size is valid only for "
        "insert (it appends at the end).",
        "Inserting or deleting at the end is cheap (no shifting); at the "
        "front it shifts everything.",
        "Need to grow? A dynamic array (Python list, Java ArrayList, C++ "
        "vector) copies into a bigger array when it fills up.",
    ],
)
