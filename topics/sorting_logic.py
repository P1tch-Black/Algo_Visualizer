"""Sorting logic only: no UI code in this file.

Adapted from the group's Tk prototypes (bubble_sort_visualizer.py,
selection_sort_visualizer.py, insertion_sort_visualizer.py and the merge sort
counting, radix and quick sort prototypes). To add another algorithm,
write a generator like the ones below, add its code listings, and register it
in ALGORITHMS at the bottom. The Sorting page picks it up automatically.

The generator contract
----------------------
    def my_sort(a):            # sorts the list `a` IN PLACE
        state = {"pair": None, "swap": False, "sorted_from": None}
        ...
        yield step_number, state

  step_number   logical step, used to highlight a line of code. Each language
                needs a line map, either a list (line_map[step - 1] is the
                1-based line for that step) or a dict ({step: line}). A line
                can also be a (first, last) tuple to highlight several lines.
  state["pair"]         (i, j) indices being compared/swapped, or None
  state["swap"]         True right after a swap (the pair is drawn red)
  state["sorted_from"]  indices >= this value are in their final place, or None

Optional keys (use any that fit the algorithm):
  state["sorted_to"]    indices < this value are in their final place
  state["marks"]        {index: color name} for bars that need their own color,
                        e.g. {i: "active", j: "comparing"}. Color names are the
                        keys of STATE_COLORS in neo_ui.py. Later entries win.
  state["message"]      text for the status line, e.g. "Comparing 5 and 3"
  state["lift"]         {"index": i, "value": v} draws value v lifted above
                        an empty slot at position i (Insertion Sort's key).
                        The entry needs "lift": True so the page leaves room.

Each ALGORITHMS entry can also give a "legend": a list of (color name, label)
pairs shown at the top right of the page while that algorithm is selected,
and "values": (lowest, highest for Random, highest the user may type) when the
algorithm needs a different range of numbers than DEFAULT_VALUES.

Counting and Radix Sort also fill these keys, drawn as extra panels
("view": "counting"):
  state["count"]        the count array (a list), or None before it exists
  state["count_idx"]    index of the count cell being updated, or None
  state["output"]       the output array (None marks an empty slot)
  state["out_marks"]    {index: color name} for the output bars
  state["digit"]        Radix: the place being sorted (1, 10, 100...); that
                        digit is colored inside every number
  state["title"]        Radix: replaces the input panel's title for a while
The entry can rename the three panels with "titles": (input, count, output)
and caption the count cells with "count_caption", e.g. "digit {i}".

Learning extras (shown in the strip under the bars)
---------------------------------------------------
  "counters"    the live counts, in the order they are shown:
                [(name, {step: rule, ...}), ...]
                Every time the generator yields one of those steps the count
                goes up by one. A rule is True (always count it) or a
                function of the state that says whether this one counts,
                e.g. only real swaps, not "already in place".
  "complexity"  {"best", "average", "worst", "space": Big-O text,
                 "stable": True / False, "why": one or two plain sentences}

The counts come only from the steps, so going back a step (the page replays
the run up to the step before) gives exactly the same numbers.
"""

import random
import re


def _shifted(line_map, by):
  """The same line map with every line number moved down by `by` (for a
  listing that starts with `by` extra lines, e.g. a function prototype)."""
  def move(t):
    return (t[0] + by, t[1] + by) if isinstance(t, tuple) else t + by
  if isinstance(line_map, dict):
    return {step: move(t) for step, t in line_map.items()}
  return [move(t) for t in line_map]


# ---------------------------------------------------------------------------
# Bubble Sort code, per language: (code text, line numbers for steps 1..10)
#
# Logical steps:
#    1 function header         6 if arr[j] > arr[j+1]
#    2 n = length              7 swap the pair
#    3 outer for loop          8 swapped = true
#    4 swapped = false         9 if not swapped
#    5 inner for loop         10 break
# ---------------------------------------------------------------------------
BUBBLE_CODE = {
    "Pseudocode": (
        """procedure bubbleSort(arr)
    n <- length(arr)
    for i from 0 to n - 2
        swapped <- false
        for j from 0 to n - i - 2
            if arr[j] > arr[j + 1] then
                swap arr[j] and arr[j + 1]
                swapped <- true
            end if
        end for
        if not swapped then
            break
        end if
    end for
end procedure""",
        [1, 2, 3, 4, 5, 6, 7, 8, 11, 12],
    ),
    "C++": (
        """void bubbleSort(vector<int>& arr) {
    int n = arr.size();
    for (int i = 0; i < n - 1; i++) {
        bool swapped = false;
        for (int j = 0; j < n - i - 1; j++) {
            if (arr[j] > arr[j + 1]) {
                swap(arr[j], arr[j + 1]);
                swapped = true;
            }
        }
        if (!swapped)
            break;
    }
}""",
        [1, 2, 3, 4, 5, 6, 7, 8, 11, 12],
    ),
    "C": (
        """void bubbleSort(int arr[], int n) {
    for (int i = 0; i < n - 1; i++) {
        int swapped = 0;
        for (int j = 0; j < n - i - 1; j++) {
            if (arr[j] > arr[j + 1]) {
                int t = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = t;
                swapped = 1;
            }
        }
        if (!swapped)
            break;
    }
}""",
        [1, 1, 2, 3, 4, 5, 6, 9, 12, 13],
    ),
    "Java": (
        """static void bubbleSort(int[] arr) {
    int n = arr.length;
    for (int i = 0; i < n - 1; i++) {
        boolean swapped = false;
        for (int j = 0; j < n - i - 1; j++) {
            if (arr[j] > arr[j + 1]) {
                int t = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = t;
                swapped = true;
            }
        }
        if (!swapped)
            break;
    }
}""",
        [1, 2, 3, 4, 5, 6, 7, 10, 13, 14],
    ),
    "Python": (
        """def bubble_sort(arr):
    n = len(arr)
    for i in range(n - 1):
        swapped = False
        for j in range(n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
        if not swapped:
            break""",
        [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    ),
}

# Order shown in the language picker (C comes before C++).
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
assert set(LANGUAGE_NAMES) == set(BUBBLE_CODE)


def bubble_sort(a):
  """Bubble sort as a step generator (see the contract at the top)."""
  n = len(a)
  state = {"pair": None, "swap": False, "sorted_from": None}
  yield 1, state
  yield 2, state
  for i in range(n - 1):
    state["sorted_from"] = n - i
    state["swap"] = False
    state["message"] = f"Pass {i + 1}: bubbling the largest value to the end"
    yield 3, state
    swapped = False
    yield 4, state
    for j in range(n - i - 1):
      state["pair"] = (j, j + 1)
      state["pointers"] = {"j": j, "j+1": j + 1}
      state["swap"] = False
      state["message"] = f"Comparing {a[j]} and {a[j + 1]}"
      yield 5, state
      yield 6, state
      if a[j] > a[j + 1]:
        a[j], a[j + 1] = a[j + 1], a[j]
        state["swap"] = True
        state["message"] = f"{a[j + 1]} > {a[j]}, so they swap"
        yield 7, state
        swapped = True
        yield 8, state
        state["swap"] = False
    state["pair"] = None
    state["pointers"] = {}
    state["swap"] = False
    state["message"] = f"End of pass {i + 1}"
    yield 9, state
    if not swapped:
      state["message"] = "No swaps in that pass, so the array is sorted"
      yield 10, state
      break


# ---------------------------------------------------------------------------
# Selection Sort code, per language: (code text, line numbers for steps 1..8)
#
# Logical steps:
#   1 function header        5 inner for loop (j)
#   2 n = length             6 if arr[j] < arr[min]
#   3 outer for loop (i)     7 min = j
#   4 min = i                8 swap arr[i] with arr[min]
# ---------------------------------------------------------------------------
SELECTION_CODE = {
    "Pseudocode": (
        """procedure selectionSort(arr)
    n <- length(arr)
    for i from 0 to n - 2
        minIdx <- i
        for j from i + 1 to n - 1
            if arr[j] < arr[minIdx] then
                minIdx <- j
            end if
        end for
        swap arr[i] and arr[minIdx]
    end for
end procedure""",
        [1, 2, 3, 4, 5, 6, 7, 10],
    ),
    "C++": (
        """void selectionSort(vector<int>& arr) {
    int n = arr.size();
    for (int i = 0; i < n - 1; i++) {
        int minIdx = i;
        for (int j = i + 1; j < n; j++) {
            if (arr[j] < arr[minIdx]) {
                minIdx = j;
            }
        }
        swap(arr[i], arr[minIdx]);
    }
}""",
        [1, 2, 3, 4, 5, 6, 7, 10],
    ),
    "C": (
        """void selectionSort(int arr[], int n) {
    for (int i = 0; i < n - 1; i++) {
        int minIdx = i;
        for (int j = i + 1; j < n; j++) {
            if (arr[j] < arr[minIdx]) {
                minIdx = j;
            }
        }
        int t = arr[i];
        arr[i] = arr[minIdx];
        arr[minIdx] = t;
    }
}""",
        [1, 1, 2, 3, 4, 5, 6, 9],
    ),
    "Java": (
        """static void selectionSort(int[] arr) {
    int n = arr.length;
    for (int i = 0; i < n - 1; i++) {
        int minIdx = i;
        for (int j = i + 1; j < n; j++) {
            if (arr[j] < arr[minIdx]) {
                minIdx = j;
            }
        }
        int t = arr[i];
        arr[i] = arr[minIdx];
        arr[minIdx] = t;
    }
}""",
        [1, 2, 3, 4, 5, 6, 7, 10],
    ),
    "Python": (
        """def selection_sort(arr):
    n = len(arr)
    for i in range(n - 1):
        min_idx = i
        for j in range(i + 1, n):
            if arr[j] < arr[min_idx]:
                min_idx = j
        arr[i], arr[min_idx] = arr[min_idx], arr[i]""",
        [1, 2, 3, 4, 5, 6, 7, 8],
    ),
}
assert set(LANGUAGE_NAMES) == set(SELECTION_CODE)


def selection_sort(a):
  """Selection sort as a step generator (see the contract at the top).

  Colors: the slot being filled (i) is blue, the bar being scanned (j) is
  yellow, the smallest value found so far is purple, the sorted part is green.
  """
  n = len(a)
  state = {"sorted_to": 0, "marks": {}, "message": "Starting selection sort"}

  def mark(i=None, j=None, m=None):
    marks = {}
    if i is not None:
      marks[i] = "active"
    if j is not None:
      marks[j] = "comparing"
    if m is not None:
      marks[m] = "pivot"  # drawn last, so the minimum always shows
    state["marks"] = marks
    state["pointers"] = {name: at for name, at in
                         (("i", i), ("j", j), ("min_idx", m))
                         if at is not None}

  yield 1, state
  yield 2, state
  for i in range(n - 1):
    mark(i=i)
    state["message"] = f"Finding the smallest value for position {i}"
    yield 3, state
    min_idx = i
    mark(i=i, m=min_idx)
    state["message"] = f"Smallest so far: {a[min_idx]}"
    yield 4, state
    for j in range(i + 1, n):
      mark(i=i, j=j, m=min_idx)
      state["message"] = f"Checking {a[j]} against the smallest so far ({a[min_idx]})"
      yield 5, state
      yield 6, state
      if a[j] < a[min_idx]:
        min_idx = j
        mark(i=i, m=min_idx)
        state["message"] = f"{a[min_idx]} is the new smallest"
        yield 7, state
    a[i], a[min_idx] = a[min_idx], a[i]
    state["sorted_to"] = i + 1
    state["swapped"] = min_idx != i   # for the Swaps counter
    mark()
    if min_idx == i:
      state["message"] = f"{a[i]} is already in place at position {i}"
    else:
      state["message"] = f"Swapped {a[i]} into position {i}"
    yield 8, state


# ---------------------------------------------------------------------------
# Insertion Sort code, per language: (code text, line numbers for steps 1..8)
#
# Logical steps:
#   1 function header      5 while-loop condition
#   2 outer for loop       6 shift element right
#   3 key = arr[i]         7 move j left
#   4 j = i - 1            8 place key into its slot
# ---------------------------------------------------------------------------
INSERTION_CODE = {
    "Pseudocode": (
        """procedure insertionSort(arr)
    for i from 1 to length(arr) - 1
        key <- arr[i]
        j <- i - 1
        while j >= 0 and arr[j] > key
            arr[j + 1] <- arr[j]
            j <- j - 1
        end while
        arr[j + 1] <- key
    end for
end procedure""",
        [1, 2, 3, 4, 5, 6, 7, 9],
    ),
    "C++": (
        """void insertionSort(vector<int>& arr) {
    int n = arr.size();
    for (int i = 1; i < n; i++) {
        int key = arr[i];
        int j = i - 1;
        while (j >= 0 && arr[j] > key) {
            arr[j + 1] = arr[j];
            j--;
        }
        arr[j + 1] = key;
    }
}""",
        [1, 3, 4, 5, 6, 7, 8, 10],
    ),
    "C": (
        """void insertionSort(int arr[], int n) {
    for (int i = 1; i < n; i++) {
        int key = arr[i];
        int j = i - 1;
        while (j >= 0 && arr[j] > key) {
            arr[j + 1] = arr[j];
            j--;
        }
        arr[j + 1] = key;
    }
}""",
        [1, 2, 3, 4, 5, 6, 7, 9],
    ),
    "Java": (
        """static void insertionSort(int[] arr) {
    int n = arr.length;
    for (int i = 1; i < n; i++) {
        int key = arr[i];
        int j = i - 1;
        while (j >= 0 && arr[j] > key) {
            arr[j + 1] = arr[j];
            j--;
        }
        arr[j + 1] = key;
    }
}""",
        [1, 3, 4, 5, 6, 7, 8, 10],
    ),
    "Python": (
        """def insertion_sort(arr):
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key""",
        [1, 2, 3, 4, 5, 6, 7, 8],
    ),
}
assert set(LANGUAGE_NAMES) == set(INSERTION_CODE)


def insertion_sort(a):
  """Insertion sort as a step generator (see the contract at the top).

  The key is lifted out of the row (red) and floats above the empty slot
  while bigger values shift right; the bar being compared (j) is yellow and
  the sorted part on the left is green.
  """
  n = len(a)
  state = {"sorted_to": None, "marks": {}, "lift": None,
           "message": "Starting insertion sort"}
  yield 1, state
  for i in range(1, n):
    state["sorted_to"] = i  # everything left of i is already sorted
    state["marks"] = {i: "swapping"}
    state["pointers"] = {"i": i}
    state["lift"] = None
    state["message"] = f"Inserting {a[i]} into the sorted part on the left"
    yield 2, state
    key = a[i]
    hole = i
    state["lift"] = {"index": hole, "value": key}
    state["message"] = f"Lift {key} out, leaving a gap at position {hole}"
    yield 3, state
    j = i - 1
    state["marks"] = {hole: "swapping", j: "comparing"}
    state["pointers"] = {"i": i, "j": j}
    state["message"] = f"Start comparing at position {j}"
    yield 4, state
    while True:
      # Step 5 is also shown when j runs off the start, which compares
      # nothing: "compared" tells the Comparisons counter which is which.
      state["compared"] = j >= 0
      if j >= 0 and a[j] > key:
        state["message"] = f"Is {a[j]} > {key}? Yes"
        yield 5, state
        a[j + 1] = a[j]
        hole = j
        state["lift"] = {"index": hole, "value": key}
        state["marks"] = {hole: "swapping"}
        state["message"] = f"{a[j + 1]} shifts right into the gap"
        yield 6, state
        j -= 1
        if j >= 0:
          state["marks"] = {hole: "swapping", j: "comparing"}
        # (j = -1 is off the start: only i shows)
        state["pointers"] = {"i": i, "j": j} if j >= 0 else {"i": i}
        state["message"] = "Move one step left"
        yield 7, state
      else:
        if j >= 0:
          state["message"] = f"Is {a[j]} > {key}? No, so {key} goes after it"
        else:
          state["message"] = f"Reached the start, so {key} goes first"
        yield 5, state
        break
    a[j + 1] = key
    state["lift"] = None
    state["marks"] = {}
    state["pointers"] = {"j+1": j + 1}
    state["sorted_to"] = i + 1
    state["message"] = f"Placed {key} at position {j + 1}"
    yield 8, state


# ---------------------------------------------------------------------------
# Merge Sort code, per language: (code text, {step: line or (first, last)})
#
# Step ids: 1-7 are merge_sort(), 10-29 are merge().
#    1 merge_sort call          10 copy left half      18 else branch
#    2 if lo >= hi              11 copy right half     19 arr[k] = right[j]
#    3 return                   12 i = j = 0           20 j++
#    4 mid = (lo + hi) / 2      13 k = lo              21 k++
#    5 sort left half           14 while both halves   22-25 left leftovers
#    6 sort right half          15 if left <= right    26-29 right leftovers
#    7 merge the halves         16 arr[k] = left[i]
#                               17 i++
# ---------------------------------------------------------------------------
_SAME_LINES = {i: i for i in list(range(1, 8)) + list(range(10, 30))}

MERGE_CODE = {
    "Pseudocode": (
        """procedure MergeSort(arr, lo, hi)
    if lo >= hi then
        return
    mid <- (lo + hi) div 2
    MergeSort(arr, lo, mid)
    MergeSort(arr, mid + 1, hi)
    Merge(arr, lo, mid, hi)

procedure Merge(arr, lo, mid, hi)
    left <- copy of arr[lo..mid]
    right <- copy of arr[mid+1..hi]
    i <- 0, j <- 0
    k <- lo
    while i < length(left) and j < length(right) do
        if left[i] <= right[j] then
            arr[k] <- left[i]
            i <- i + 1
        else
            arr[k] <- right[j]
            j <- j + 1
        k <- k + 1
    while i < length(left) do
        arr[k] <- left[i]
        i <- i + 1
        k <- k + 1
    while j < length(right) do
        arr[k] <- right[j]
        j <- j + 1
        k <- k + 1""",
        dict(_SAME_LINES),
    ),
    "C": (
        """void merge(int arr[], int lo, int mid, int hi);

void mergeSort(int arr[], int lo, int hi) {
    if (lo >= hi)
        return;
    int mid = (lo + hi) / 2;
    mergeSort(arr, lo, mid);
    mergeSort(arr, mid + 1, hi);
    merge(arr, lo, mid, hi);
}

void merge(int arr[], int lo, int mid, int hi) {
    int nl = mid - lo + 1, nr = hi - mid;
    int *left = malloc(nl * sizeof(int));
    memcpy(left, &arr[lo], nl * sizeof(int));
    int *right = malloc(nr * sizeof(int));
    memcpy(right, &arr[mid + 1], nr * sizeof(int));
    int i = 0, j = 0, k = lo;
    while (i < nl && j < nr) {
        if (left[i] <= right[j]) {
            arr[k] = left[i];
            i++;
        } else {
            arr[k] = right[j];
            j++;
        }
        k++;
    }
    while (i < nl) {
        arr[k] = left[i];
        i++;
        k++;
    }
    while (j < nr) {
        arr[k] = right[j];
        j++;
        k++;
    }
    free(left);
    free(right);
}""",
        _shifted(
            {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7,
             10: (12, 13), 11: (14, 15), 12: 16, 13: 16, 14: 17, 15: 18,
             16: 19, 17: 20, 18: 21, 19: 22, 20: 23, 21: 25, 22: 27, 23: 28,
             24: 29, 25: 30, 26: 32, 27: 33, 28: 34, 29: 35},
            2),   # 2: the prototype and the blank line at the top
    ),
    "C++": (
        """void merge(vector<int>& arr, int lo, int mid, int hi);

void mergeSort(vector<int>& arr, int lo, int hi) {
    if (lo >= hi)
        return;
    int mid = (lo + hi) / 2;
    mergeSort(arr, lo, mid);
    mergeSort(arr, mid + 1, hi);
    merge(arr, lo, mid, hi);
}

void merge(vector<int>& arr, int lo, int mid, int hi) {
    vector<int> left(arr.begin() + lo, arr.begin() + mid + 1);
    vector<int> right(arr.begin() + mid + 1, arr.begin() + hi + 1);
    size_t i = 0, j = 0;
    int k = lo;
    while (i < left.size() && j < right.size()) {
        if (left[i] <= right[j]) {
            arr[k] = left[i];
            i++;
        } else {
            arr[k] = right[j];
            j++;
        }
        k++;
    }
    while (i < left.size()) {
        arr[k] = left[i];
        i++;
        k++;
    }
    while (j < right.size()) {
        arr[k] = right[j];
        j++;
        k++;
    }
}""",
        _shifted(
            {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7,
             10: 11, 11: 12, 12: 13, 13: 14, 14: 15, 15: 16, 16: 17, 17: 18,
             18: 19, 19: 20, 20: 21, 21: 23, 22: 25, 23: 26, 24: 27, 25: 28,
             26: 30, 27: 31, 28: 32, 29: 33},
            2),   # 2: the prototype and the blank line at the top
    ),
    "Java": (
        """static void mergeSort(int[] arr, int lo, int hi) {
    if (lo >= hi)
        return;
    int mid = (lo + hi) / 2;
    mergeSort(arr, lo, mid);
    mergeSort(arr, mid + 1, hi);
    merge(arr, lo, mid, hi);
}

static void merge(int[] arr, int lo, int mid, int hi) {
    int[] left = Arrays.copyOfRange(arr, lo, mid + 1);
    int[] right = Arrays.copyOfRange(arr, mid + 1, hi + 1);
    int i = 0, j = 0;
    int k = lo;
    while (i < left.length && j < right.length) {
        if (left[i] <= right[j]) {
            arr[k] = left[i];
            i++;
        } else {
            arr[k] = right[j];
            j++;
        }
        k++;
    }
    while (i < left.length) {
        arr[k] = left[i];
        i++;
        k++;
    }
    while (j < right.length) {
        arr[k] = right[j];
        j++;
        k++;
    }
}""",
        {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7,
         10: 11, 11: 12, 12: 13, 13: 14, 14: 15, 15: 16, 16: 17, 17: 18,
         18: 19, 19: 20, 20: 21, 21: 23, 22: 25, 23: 26, 24: 27, 25: 28,
         26: 30, 27: 31, 28: 32, 29: 33},
    ),
    "Python": (
        """def merge_sort(arr, lo, hi):
    if lo >= hi:
        return
    mid = (lo + hi) // 2
    merge_sort(arr, lo, mid)
    merge_sort(arr, mid + 1, hi)
    merge(arr, lo, mid, hi)

def merge(arr, lo, mid, hi):
    left = arr[lo:mid + 1]
    right = arr[mid + 1:hi + 1]
    i = j = 0
    k = lo
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            arr[k] = left[i]
            i += 1
        else:
            arr[k] = right[j]
            j += 1
        k += 1
    while i < len(left):
        arr[k] = left[i]
        i += 1
        k += 1
    while j < len(right):
        arr[k] = right[j]
        j += 1
        k += 1""",
        dict(_SAME_LINES),
    ),
}
assert set(LANGUAGE_NAMES) == set(MERGE_CODE)


def merge_sort(a):
  """Merge sort as a step generator (see the contract at the top).

  Colors: the left half of the current range is blue, the right half purple.
  While merging, the part already merged turns green and the value just
  written is red. Bars outside the current range stay in the default color.
  """

  def colors(lo, hi, mid=None, k=None, placed=None):
    marks = {}
    for x in range(lo, hi + 1):
      marks[x] = "active" if mid is None or x <= mid else "pivot"
    if k is not None:
      for x in range(lo, k):
        marks[x] = "sorted"
    if placed is not None:
      marks[placed] = "swapping"
    return marks

  def state(message, lo, hi, mid=None, k=None, placed=None):
    pointers = {"lo": lo, "hi": hi}
    if k is None and mid is not None:
      pointers["mid"] = mid
    if k is not None and k <= hi:   # (k = hi + 1 once the range is done)
      pointers["k"] = k
    return {"marks": colors(lo, hi, mid, k, placed), "message": message,
            "pointers": pointers}

  def sort(lo, hi):
    yield 1, state(f"merge_sort(lo={lo}, hi={hi})", lo, hi)
    if lo >= hi:
      yield 2, state(f"Just one value ({a[lo]}): already sorted", lo, hi)
      yield 3, state("Return", lo, hi)
      return
    mid = (lo + hi) // 2
    yield 4, state(f"Split at mid = {mid}", lo, hi, mid)
    yield 5, state(f"Sort the left half ({lo}..{mid})", lo, hi, mid)
    yield from sort(lo, mid)
    yield 6, state(f"Sort the right half ({mid + 1}..{hi})", lo, hi, mid)
    yield from sort(mid + 1, hi)
    yield 7, state(f"Merge {lo}..{mid} with {mid + 1}..{hi}", lo, hi, mid)
    yield from merge(lo, mid, hi)

  def merge(lo, mid, hi):
    yield 10, state(f"Copy the left half: {a[lo:mid + 1]}", lo, hi, mid)
    left = a[lo:mid + 1]
    yield 11, state(f"Copy the right half: {a[mid + 1:hi + 1]}", lo, hi, mid)
    right = a[mid + 1:hi + 1]
    i = j = 0
    k = lo
    yield 12, state("i = j = 0", lo, hi, mid, k)
    yield 13, state(f"k = {lo}", lo, hi, mid, k)
    while i < len(left) and j < len(right):
      yield 14, state("Both halves still have values", lo, hi, mid, k)
      yield 15, state(f"Compare {left[i]} <= {right[j]}", lo, hi, mid, k)
      if left[i] <= right[j]:
        a[k] = left[i]
        yield 16, state(f"Place {left[i]} from the left half", lo, hi, mid, k, k)
        i += 1
        yield 17, state("i += 1", lo, hi, mid, k, k)
      else:
        yield 18, state(f"{right[j]} is smaller, take from the right", lo, hi, mid, k)
        a[k] = right[j]
        yield 19, state(f"Place {right[j]} from the right half", lo, hi, mid, k, k)
        j += 1
        yield 20, state("j += 1", lo, hi, mid, k, k)
      k += 1
      yield 21, state("k += 1", lo, hi, mid, k)
    while i < len(left):
      yield 22, state("Left half has values left over", lo, hi, mid, k)
      a[k] = left[i]
      yield 23, state(f"Place {left[i]} from the left half", lo, hi, mid, k, k)
      i += 1
      yield 24, state("i += 1", lo, hi, mid, k, k)
      k += 1
      yield 25, state("k += 1", lo, hi, mid, k)
    while j < len(right):
      yield 26, state("Right half has values left over", lo, hi, mid, k)
      a[k] = right[j]
      yield 27, state(f"Place {right[j]} from the right half", lo, hi, mid, k, k)
      j += 1
      yield 28, state("j += 1", lo, hi, mid, k, k)
      k += 1
      yield 29, state("k += 1", lo, hi, mid, k)

  if a:
    yield from sort(0, len(a) - 1)


# ---------------------------------------------------------------------------
# Counting Sort code, per language: (code text, {step: line or (first, last)})
#
# Steps:
#    1 function header        6 prefix-sum loop        10 count[x] -= 1
#    2 find max_val           7 count[i] += count[i-1] 11 output[count[x]] = x
#    3 create count array     8 create output array    12 copy-back loop
#    4 loop over input        9 loop from the end      13 arr[i] = output[i]
#    5 count[x] += 1
# ---------------------------------------------------------------------------
COUNTING_CODE = {
    "Pseudocode": (
        """procedure CountingSort(arr)
    max_val <- maximum of arr
    count <- array of zeros, size max_val + 1
    for each x in arr do
        count[x] <- count[x] + 1
    for i <- 1 to max_val do
        count[i] <- count[i] + count[i - 1]
    output <- array of size length(arr)
    for each x in arr, from last to first do
        count[x] <- count[x] - 1
        output[count[x]] <- x
    for i <- 0 to length(arr) - 1 do
        arr[i] <- output[i]
end procedure""",
        {i: i for i in range(1, 14)},
    ),
    "C": (
        """void countingSort(int arr[], int n) {
    int maxVal = arr[0];
    for (int i = 1; i < n; i++)
        if (arr[i] > maxVal) maxVal = arr[i];
    int *count = calloc(maxVal + 1, sizeof(int));
    for (int i = 0; i < n; i++)
        count[arr[i]]++;
    for (int i = 1; i <= maxVal; i++)
        count[i] += count[i - 1];
    int *output = malloc(n * sizeof(int));
    for (int j = n - 1; j >= 0; j--) {
        int x = arr[j];
        count[x]--;
        output[count[x]] = x;
    }
    for (int i = 0; i < n; i++)
        arr[i] = output[i];
    free(count);
    free(output);
}""",
        {1: 1, 2: (2, 4), 3: 5, 4: 6, 5: 7, 6: 8, 7: 9, 8: 10,
         9: 12, 10: 13, 11: 14, 12: 16, 13: 17},
    ),
    "C++": (
        """void countingSort(vector<int>& arr) {
    int maxVal = *max_element(arr.begin(), arr.end());
    vector<int> count(maxVal + 1, 0);
    for (int x : arr)
        count[x]++;
    for (int i = 1; i <= maxVal; i++)
        count[i] += count[i - 1];
    vector<int> output(arr.size());
    for (int j = arr.size() - 1; j >= 0; j--) {
        int x = arr[j];
        count[x]--;
        output[count[x]] = x;
    }
    for (size_t i = 0; i < arr.size(); i++)
        arr[i] = output[i];
}""",
        {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8,
         9: 10, 10: 11, 11: 12, 12: 14, 13: 15},
    ),
    "Java": (
        """static void countingSort(int[] arr) {
    int maxVal = Arrays.stream(arr).max().getAsInt();
    int[] count = new int[maxVal + 1];
    for (int x : arr)
        count[x]++;
    for (int i = 1; i <= maxVal; i++)
        count[i] += count[i - 1];
    int[] output = new int[arr.length];
    for (int j = arr.length - 1; j >= 0; j--) {
        int x = arr[j];
        count[x]--;
        output[count[x]] = x;
    }
    for (int i = 0; i < arr.length; i++)
        arr[i] = output[i];
}""",
        {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8,
         9: 10, 10: 11, 11: 12, 12: 14, 13: 15},
    ),
    "Python": (
        """def counting_sort(arr):
    max_val = max(arr)
    count = [0] * (max_val + 1)
    for x in arr:
        count[x] += 1
    for i in range(1, len(count)):
        count[i] += count[i - 1]
    output = [0] * len(arr)
    for x in reversed(arr):
        count[x] -= 1
        output[count[x]] = x
    for i in range(len(arr)):
        arr[i] = output[i]""",
        {i: i for i in range(1, 14)},
    ),
}
assert set(LANGUAGE_NAMES) == set(COUNTING_CODE)


def counting_sort(a):
  """Counting sort as a step generator (see the contract at the top).

  Three panels: the input bars (the value being read is yellow), the count
  array (the cell being updated is blue) and the output bars (the value just
  placed is red). In the last phase the values are copied back into the
  input, which turns green from the left.
  """
  n = len(a)
  state = {"marks": {}, "sorted_to": None, "count": None, "count_idx": None,
           "output": None, "out_marks": {}, "message": "counting_sort(arr)"}
  yield 1, state
  max_val = max(a)
  state["message"] = f"The largest value is {max_val}"
  yield 2, state
  count = [0] * (max_val + 1)
  state["count"] = count
  state["message"] = f"Make a count array with {max_val + 1} slots (0..{max_val})"
  yield 3, state

  # Phase 1: count how many times each value appears
  for idx, x in enumerate(a):
    state["marks"] = {idx: "comparing"}
    state["count_idx"] = x
    state["message"] = f"Read {x}"
    yield 4, state
    count[x] += 1
    state["message"] = f"count[{x}] += 1  ->  {count[x]}"
    yield 5, state
  state["marks"] = {}
  state["count_idx"] = None

  # Phase 2: running totals (how many values are <= i)
  for i in range(1, len(count)):
    state["count_idx"] = i
    state["message"] = f"i = {i}"
    yield 6, state
    count[i] += count[i - 1]
    state["message"] = f"count[{i}] = {count[i]}  ({count[i]} values are <= {i})"
    yield 7, state
  state["count_idx"] = None

  output = [None] * n
  state["output"] = output
  state["message"] = "Make an empty output array"
  yield 8, state

  # Phase 3: place each value, walking backwards to keep it stable
  for idx in range(n - 1, -1, -1):
    x = a[idx]
    state["marks"] = {idx: "comparing"}
    state["count_idx"] = x
    state["out_marks"] = {}
    state["message"] = f"Next from the end: {x}"
    yield 9, state
    count[x] -= 1
    state["message"] = f"count[{x}] -= 1  ->  {count[x]}"
    yield 10, state
    output[count[x]] = x
    state["out_marks"] = {count[x]: "swapping"}
    state["message"] = f"Put {x} at output[{count[x]}]"
    yield 11, state
  state["marks"] = {}
  state["count_idx"] = None
  state["out_marks"] = {}

  # Phase 4: copy the output back into the input
  for i in range(n):
    state["out_marks"] = {i: "comparing"}
    state["message"] = f"i = {i}"
    yield 12, state
    a[i] = output[i]
    state["sorted_to"] = i + 1
    state["message"] = f"arr[{i}] = {output[i]}"
    yield 13, state


# ---------------------------------------------------------------------------
# Radix Sort (LSD) code, per language: (code text, {step: line or range})
#
# Step ids: 1-6 are radix_sort(), 8-22 are counting_sort_by_digit().
#    1 radix_sort call        8 counting_sort_by_digit call   15-16 running totals
#    2 find max_val           9 n = length                    17 loop from the end
#    3 exp = 1               10 output array                  18 digit of arr[j]
#    4 while max // exp > 0  11 count = 10 zeros              19 count[digit] -= 1
#    5 sort by this digit    12 loop over input               20 output[..] = arr[j]
#    6 exp *= 10             13 digit = (x // exp) % 10       21-22 copy back
#                            14 count[digit] += 1
# ---------------------------------------------------------------------------
_RADIX_IDS = list(range(1, 7)) + list(range(8, 23))
_RADIX_CPP_MAP = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6,
                  8: 10, 9: 11, 10: 12, 11: 13, 12: 14, 13: 15, 14: 16,
                  15: 18, 16: 19, 17: 20, 18: 21, 19: 22, 20: 23, 21: 25, 22: 26}

RADIX_CODE = {
    "Pseudocode": (
        """procedure RadixSort(arr)
    max_val <- maximum of arr
    exp <- 1
    while max_val div exp > 0 do
        CountingSortByDigit(arr, exp)
        exp <- exp * 10

procedure CountingSortByDigit(arr, exp)
    n <- length(arr)
    output <- array of size n
    count <- array of 10 zeros
    for each x in arr do
        digit <- (x div exp) mod 10
        count[digit] <- count[digit] + 1
    for i <- 1 to 9 do
        count[i] <- count[i] + count[i - 1]
    for each x in arr, from last to first do
        digit <- (x div exp) mod 10
        count[digit] <- count[digit] - 1
        output[count[digit]] <- x
    for i <- 0 to n - 1 do
        arr[i] <- output[i]""",
        {i: i for i in _RADIX_IDS},
    ),
    "C": (
        """void counting_sort_by_digit(int arr[], int n, int exp);

void radix_sort(int arr[], int n) {
    int max_val = arr[0];
    for (int i = 1; i < n; i++)
        if (arr[i] > max_val) max_val = arr[i];
    int exp = 1;
    while (max_val / exp > 0) {
        counting_sort_by_digit(arr, n, exp);
        exp *= 10;
    }
}

void counting_sort_by_digit(int arr[], int n, int exp) {
    int *output = malloc(n * sizeof(int));
    int count[10] = {0};
    for (int k = 0; k < n; k++) {
        int digit = (arr[k] / exp) % 10;
        count[digit]++;
    }
    for (int i = 1; i < 10; i++)
        count[i] += count[i - 1];
    for (int j = n - 1; j >= 0; j--) {
        int digit = (arr[j] / exp) % 10;
        count[digit]--;
        output[count[digit]] = arr[j];
    }
    for (int i = 0; i < n; i++)
        arr[i] = output[i];
    free(output);
}""",
        _shifted(
            {1: 1, 2: (2, 4), 3: 5, 4: 6, 5: 7, 6: 8,
             8: 12, 9: 12, 10: 13, 11: 14, 12: 15, 13: 16, 14: 17,
             15: 19, 16: 20, 17: 21, 18: 22, 19: 23, 20: 24, 21: 26, 22: 27},
            2),   # 2: the prototype and the blank line at the top
    ),
    "C++": (
        """void countingSortByDigit(vector<int>& arr, int exp);

void radixSort(vector<int>& arr) {
    int maxVal = *max_element(arr.begin(), arr.end());
    int exp = 1;
    while (maxVal / exp > 0) {
        countingSortByDigit(arr, exp);
        exp *= 10;
    }
}

void countingSortByDigit(vector<int>& arr, int exp) {
    int n = arr.size();
    vector<int> output(n);
    int count[10] = {0};
    for (int x : arr) {
        int digit = (x / exp) % 10;
        count[digit]++;
    }
    for (int i = 1; i < 10; i++)
        count[i] += count[i - 1];
    for (int j = n - 1; j >= 0; j--) {
        int digit = (arr[j] / exp) % 10;
        count[digit]--;
        output[count[digit]] = arr[j];
    }
    for (int i = 0; i < n; i++)
        arr[i] = output[i];
}""",
        _shifted(_RADIX_CPP_MAP, 2),   # 2: the prototype and the blank line
    ),
    "Java": (
        """static void radixSort(int[] arr) {
    int maxVal = Arrays.stream(arr).max().getAsInt();
    int exp = 1;
    while (maxVal / exp > 0) {
        countingSortByDigit(arr, exp);
        exp *= 10;
    }
}

static void countingSortByDigit(int[] arr, int exp) {
    int n = arr.length;
    int[] output = new int[n];
    int[] count = new int[10];
    for (int x : arr) {
        int digit = (x / exp) % 10;
        count[digit]++;
    }
    for (int i = 1; i < 10; i++)
        count[i] += count[i - 1];
    for (int j = n - 1; j >= 0; j--) {
        int digit = (arr[j] / exp) % 10;
        count[digit]--;
        output[count[digit]] = arr[j];
    }
    for (int i = 0; i < n; i++)
        arr[i] = output[i];
}""",
        dict(_RADIX_CPP_MAP),
    ),
    "Python": (
        """def radix_sort(arr):
    max_val = max(arr)
    exp = 1
    while max_val // exp > 0:
        counting_sort_by_digit(arr, exp)
        exp *= 10

def counting_sort_by_digit(arr, exp):
    n = len(arr)
    output = [0] * n
    count = [0] * 10
    for x in arr:
        digit = (x // exp) % 10
        count[digit] += 1
    for i in range(1, 10):
        count[i] += count[i - 1]
    for x in reversed(arr):
        digit = (x // exp) % 10
        count[digit] -= 1
        output[count[digit]] = x
    for i in range(n):
        arr[i] = output[i]""",
        {i: i for i in _RADIX_IDS},
    ),
}
assert set(LANGUAGE_NAMES) == set(RADIX_CODE)

PLACE_NAMES = {1: "ones", 10: "tens", 100: "hundreds", 1000: "thousands"}


def radix_sort(a):
  """Radix sort (least significant digit first) as a step generator.

  Each pass is a counting sort on one digit: the input panel's title says
  which pass is running, that digit is colored inside every number, the 10
  digit buckets fill up, and the output array is copied back into the input.
  """
  n = len(a)
  state = {"marks": {}, "count": None, "count_idx": None, "output": None,
           "out_marks": {}, "digit": None, "title": None,
           "message": "radix_sort(arr)"}
  yield 1, state
  max_val = max(a)
  state["message"] = f"The largest value is {max_val}"
  yield 2, state
  exp = 1
  state["message"] = "exp = 1  (start with the ones digit)"
  yield 3, state
  pass_no = 0
  while True:
    keep_going = max_val // exp > 0
    state["message"] = (f"{max_val} // {exp} = {max_val // exp}, so "
                        + ("keep going" if keep_going else "stop"))
    yield 4, state
    if not keep_going:
      break
    pass_no += 1
    place = PLACE_NAMES.get(exp, f"{exp}s")
    state["digit"] = exp
    state["title"] = f"Input array (arr) - pass {pass_no}: sorting by the {place} digit"
    state["message"] = f"Sort by the {place} digit"
    yield 5, state
    yield from _sort_by_digit(a, exp, state)
    exp *= 10
    state["count"] = None
    state["output"] = None
    state["marks"] = {}
    state["out_marks"] = {}
    state["message"] = f"exp = {exp}"
    yield 6, state
  state["digit"] = None
  state["title"] = None


def _sort_by_digit(a, exp, state):
  """One counting-sort pass on the digit at place `exp`."""
  n = len(a)
  state["message"] = f"counting_sort_by_digit(arr, exp={exp})"
  yield 8, state
  state["message"] = f"n = {n}"
  yield 9, state
  output = [None] * n
  state["output"] = output
  state["message"] = "Make an empty output array"
  yield 10, state
  count = [0] * 10
  state["count"] = count
  state["message"] = "Make 10 digit buckets (0 to 9)"
  yield 11, state

  for idx, x in enumerate(a):
    state["marks"] = {idx: "comparing"}
    state["count_idx"] = None
    state["message"] = f"Read {x}"
    yield 12, state
    d = (x // exp) % 10
    state["count_idx"] = d
    state["message"] = f"digit = ({x} // {exp}) % 10 = {d}"
    yield 13, state
    count[d] += 1
    state["message"] = f"count[{d}] += 1  ->  {count[d]}"
    yield 14, state
  state["marks"] = {}
  state["count_idx"] = None

  for i in range(1, 10):
    state["count_idx"] = i
    state["message"] = f"i = {i}"
    yield 15, state
    count[i] += count[i - 1]
    state["message"] = f"count[{i}] = {count[i]}  ({count[i]} values have digit <= {i})"
    yield 16, state
  state["count_idx"] = None

  for idx in range(n - 1, -1, -1):
    x = a[idx]
    state["marks"] = {idx: "comparing"}
    state["count_idx"] = None
    state["out_marks"] = {}
    state["message"] = f"Next from the end: {x}"
    yield 17, state
    d = (x // exp) % 10
    state["count_idx"] = d
    state["message"] = f"digit = ({x} // {exp}) % 10 = {d}"
    yield 18, state
    count[d] -= 1
    state["message"] = f"count[{d}] -= 1  ->  {count[d]}"
    yield 19, state
    output[count[d]] = x
    state["out_marks"] = {count[d]: "swapping"}
    state["message"] = f"Put {x} at output[{count[d]}]"
    yield 20, state
  state["marks"] = {}
  state["count_idx"] = None
  state["out_marks"] = {}

  for i in range(n):
    state["out_marks"] = {i: "comparing"}
    state["marks"] = {}
    state["message"] = f"i = {i}"
    yield 21, state
    a[i] = output[i]
    state["marks"] = {i: "swapping"}
    state["message"] = f"arr[{i}] = {output[i]}"
    yield 22, state
  state["marks"] = {}
  state["out_marks"] = {}


# ---------------------------------------------------------------------------
# Quick Sort (Lomuto partition) code, per language: (code text, line numbers
# for steps 1..15)
#
# Steps:
#    1 quick_sort header          8 pivot = arr[high]
#    2 if low < high              9 i = low - 1
#    3 p = partition(...)        10 for j in low..high-1
#    4 sort left part            11 if arr[j] <= pivot
#    5 sort right part           12 i += 1
#    6 end of quick_sort body    13 swap arr[i], arr[j]
#    7 partition header          14 put pivot in place
#                                15 return i + 1
# ---------------------------------------------------------------------------
_QUICK_BRACE_MAP = [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15, 18, 19]

QUICK_CODE = {
    "Pseudocode": (
        """procedure quickSort(arr, low, high)
    if low < high then
        p <- partition(arr, low, high)
        quickSort(arr, low, p - 1)
        quickSort(arr, p + 1, high)
    end if
end procedure

function partition(arr, low, high)
    pivot <- arr[high]
    i <- low - 1
    for j from low to high - 1
        if arr[j] <= pivot then
            i <- i + 1
            swap arr[i] and arr[j]
        end if
    end for
    swap arr[i + 1] and arr[high]
    return i + 1
end function""",
        list(_QUICK_BRACE_MAP),
    ),
    "C": (
        """int partition(int arr[], int low, int high);

void quickSort(int arr[], int low, int high) {
    if (low < high) {
        int p = partition(arr, low, high);
        quickSort(arr, low, p - 1);
        quickSort(arr, p + 1, high);
    }
}

int partition(int arr[], int low, int high) {
    int pivot = arr[high];
    int i = low - 1;
    for (int j = low; j < high; j++) {
        if (arr[j] <= pivot) {
            i++;
            int t = arr[i]; arr[i] = arr[j]; arr[j] = t;
        }
    }
    int t = arr[i + 1]; arr[i + 1] = arr[high]; arr[high] = t;
    return i + 1;
}""",
        _shifted(_QUICK_BRACE_MAP, 2),   # 2: the prototype and the blank line
    ),
    "C++": (
        """int partition(vector<int>& arr, int low, int high);

void quickSort(vector<int>& arr, int low, int high) {
    if (low < high) {
        int p = partition(arr, low, high);
        quickSort(arr, low, p - 1);
        quickSort(arr, p + 1, high);
    }
}

int partition(vector<int>& arr, int low, int high) {
    int pivot = arr[high];
    int i = low - 1;
    for (int j = low; j < high; j++) {
        if (arr[j] <= pivot) {
            i++;
            swap(arr[i], arr[j]);
        }
    }
    swap(arr[i + 1], arr[high]);
    return i + 1;
}""",
        _shifted(_QUICK_BRACE_MAP, 2),   # 2: the prototype and the blank line
    ),
    "Java": (
        """static void quickSort(int[] arr, int low, int high) {
    if (low < high) {
        int p = partition(arr, low, high);
        quickSort(arr, low, p - 1);
        quickSort(arr, p + 1, high);
    }
}

static int partition(int[] arr, int low, int high) {
    int pivot = arr[high];
    int i = low - 1;
    for (int j = low; j < high; j++) {
        if (arr[j] <= pivot) {
            i++;
            int t = arr[i]; arr[i] = arr[j]; arr[j] = t;
        }
    }
    int t = arr[i + 1]; arr[i + 1] = arr[high]; arr[high] = t;
    return i + 1;
}""",
        list(_QUICK_BRACE_MAP),
    ),
    "Python": (
        """def quick_sort(arr, low, high):
    if low < high:
        p = partition(arr, low, high)
        quick_sort(arr, low, p - 1)
        quick_sort(arr, p + 1, high)

def partition(arr, low, high):
    pivot = arr[high]
    i = low - 1
    for j in range(low, high):
        if arr[j] <= pivot:
            i += 1
            arr[i], arr[j] = arr[j], arr[i]
    arr[i + 1], arr[high] = arr[high], arr[i + 1]
    return i + 1""",
        [1, 2, 3, 4, 5, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15],
    ),
}
assert set(LANGUAGE_NAMES) == set(QUICK_CODE)


def quick_sort(a):
  """Quick sort (last value as pivot) as a step generator.

  Colors: the range being partitioned is blue, the pivot purple, the bar
  being scanned (j) yellow, the boundary of the "<= pivot" part (i) red, and
  every pivot that has reached its final place turns green.
  """
  placed = set()  # positions that are final

  def state(message, low=None, high=None, pivot=None, i=None, j=None,
            swapped=False, p=None):
    # swapped: two values really traded places (for the Swaps counter)
    marks = {}
    if low is not None:
      for x in range(low, high + 1):
        marks[x] = "active"
    for x in placed:
      marks[x] = "sorted"
    if i is not None and low is not None and i >= low:
      marks[i] = "swapping"
    if j is not None:
      marks[j] = "comparing"
    if pivot is not None:
      marks[pivot] = "pivot"
    # the pointers below the bars, named as in the code
    pointers = {}
    if low is not None and pivot is None and low <= high:
      pointers.update(low=low, high=high)
    if pivot is not None:
      pointers["high" if pivot == high else "i+1"] = pivot
    if i is not None and low is not None and i >= low:
      pointers["i"] = i
    if j is not None:
      pointers["j"] = j
    if p is not None:
      pointers = {"p": p}
    return {"marks": marks, "message": message, "swapped": swapped,
            "pointers": pointers}

  def sort(low, high):
    if low >= high:
      if low == high:
        placed.add(low)
        msg = f"quick_sort({low}, {high}): one value, already in place"
      else:
        msg = f"quick_sort({low}, {high}): nothing to sort"
      yield 1, state(msg)
      return
    yield 1, state(f"quick_sort(low={low}, high={high})", low, high)
    yield 2, state(f"{low} < {high}, so partition this range", low, high)
    p = yield from partition(low, high)
    placed.add(p)
    yield 3, state(f"p = {p}: {a[p]} is in its final place", low, high, p=p)
    yield 4, state(f"Sort the left part ({low}..{p - 1})", low, p - 1)
    yield from sort(low, p - 1)
    yield 5, state(f"Sort the right part ({p + 1}..{high})", p + 1, high)
    yield from sort(p + 1, high)

  def partition(low, high):
    pivot = a[high]
    yield 8, state(f"Pivot = {pivot} (the last value)", low, high, pivot=high)
    i = low - 1
    yield 9, state(f"i = {i} (nothing is <= {pivot} yet)", low, high, pivot=high, i=i)
    for j in range(low, high):
      yield 10, state(f"j = {j}: look at {a[j]}", low, high, pivot=high, i=i, j=j)
      small = a[j] <= pivot
      yield 11, state(f"Is {a[j]} <= {pivot}? " + ("Yes" if small else "No"),
                      low, high, pivot=high, i=i, j=j)
      if small:
        i += 1
        yield 12, state(f"i = {i}", low, high, pivot=high, i=i, j=j)
        a[i], a[j] = a[j], a[i]
        msg = (f"Swap {a[j]} and {a[i]}" if i != j
               else f"{a[i]} is already on the left side")
        yield 13, state(msg, low, high, pivot=high, i=i, j=j,
                        swapped=i != j)
    a[i + 1], a[high] = a[high], a[i + 1]
    if i + 1 == high:
      msg = f"The pivot {pivot} is already at position {i + 1}"
    else:
      msg = f"Put the pivot {pivot} at position {i + 1}"
    yield 14, state(msg, low, high, pivot=i + 1, swapped=i + 1 != high)
    yield 15, state(f"Return {i + 1}", low, high, pivot=i + 1)
    return i + 1

  if a:
    yield from sort(0, len(a) - 1)


# ---------------------------------------------------------------------------
# Counter rules (see "Learning extras" at the top)
# ---------------------------------------------------------------------------
# These read flags the generators set, never the message text, so
# rewording a message can't change a count.
def _real_swap(state):
  """Selection / Quick: count a swap only when two values really trade
  places (not "already in place / already on the left side")."""
  return bool(state.get("swapped"))


def _real_compare(state):
  """Insertion: step 5 is also shown when j runs off the start, which
  compares nothing."""
  return bool(state.get("compared"))


def empty_counts(info):
  """{counter name: 0} in display order, for an ALGORITHMS entry."""
  return {name: 0 for name, _ in (info or {}).get("counters", [])}


def count_step(info, counts, step, state):
  """Add this yielded step to `counts` (a dict from empty_counts)."""
  for name, rules in (info or {}).get("counters", []):
    rule = rules.get(step)
    if rule is True or (callable(rule) and rule(state)):
      counts[name] += 1


def complexity_rows(info):
  """[(label, value), ...] for the complexity strip, plus the note."""
  c = (info or {}).get("complexity")
  if not c:
    return [], None
  rows = [("Best", c["best"]), ("Average", c["average"]),
          ("Worst", c["worst"]), ("Space", c["space"]),
          ("Stable", "Yes" if c["stable"] else "No")]
  return rows, c["why"]


# ---------------------------------------------------------------------------
# Registry: the Sorting page looks algorithms up here by their chip name.
# ---------------------------------------------------------------------------
ALGORITHMS = {
    "Bubble": {
        "counters": [
            ("Comparisons", {6: True}),
            ("Swaps", {7: True}),
            ("Passes", {3: True}),
        ],
        "complexity": {
            "best": "O(n)", "average": "O(n²)", "worst": "O(n²)",
            "space": "O(1)", "stable": True,
            "why": "Each pass compares neighbours and carries the largest value "
                   "to the end: up to n − 1 passes of up to n − 1 comparisons. "
                   "A pass with no swaps stops early, so a sorted array takes "
                   "just one pass (the O(n) best case).",
        },
        "steps": bubble_sort,
        "code": BUBBLE_CODE,
        "legend": [
            ("default", "Unsorted"),
            ("comparing", "Comparing"),
            ("swapping", "Swapping"),
            ("sorted", "Sorted"),
        ],
    },
    "Selection": {
        "counters": [
            ("Comparisons", {6: True}),
            ("Swaps", {8: _real_swap}),
            ("Passes", {3: True}),
        ],
        "complexity": {
            "best": "O(n²)", "average": "O(n²)", "worst": "O(n²)",
            "space": "O(1)", "stable": False,
            "why": "It always scans the whole unsorted part to find the "
                   "smallest value, even when the array is already sorted, so "
                   "every case is O(n²). It makes at most n − 1 swaps.",
        },
        "steps": selection_sort,
        "code": SELECTION_CODE,
        "legend": [
            ("default", "Unsorted"),
            ("active", "Slot to fill (i)"),
            ("comparing", "Scanning (j)"),
            ("pivot", "Smallest so far"),
            ("sorted", "Sorted"),
        ],
    },
    "Insertion": {
        "counters": [
            ("Comparisons", {5: _real_compare}),
            ("Shifts", {6: True}),
            ("Insertions", {8: True}),
        ],
        "complexity": {
            "best": "O(n)", "average": "O(n²)", "worst": "O(n²)",
            "space": "O(1)", "stable": True,
            "why": "Each value moves left past the bigger values before it. A "
                   "sorted array needs no shifts (O(n)); a reversed one shifts "
                   "every value all the way to the front (O(n²)).",
        },
        "steps": insertion_sort,
        "code": INSERTION_CODE,
        "lift": True,  # leave room above the floor for the lifted key
        "legend": [
            ("default", "Unsorted"),
            ("swapping", "Key (held aside)"),
            ("comparing", "Comparing (j)"),
            ("sorted", "Sorted part"),
        ],
    },
    "Merge": {
        "counters": [
            ("Comparisons", {15: True}),
            ("Writes", {16: True, 19: True, 23: True, 27: True}),
            ("Merges", {7: True}),
        ],
        "complexity": {
            "best": "O(n log n)", "average": "O(n log n)",
            "worst": "O(n log n)", "space": "O(n)", "stable": True,
            "why": "The array is halved about log₂ n times, and every level "
                   "merges all n values. The halves are copied while merging, "
                   "which is the O(n) extra space.",
        },
        "steps": merge_sort,
        "code": MERGE_CODE,
        "legend": [
            ("default", "Outside range"),
            ("active", "Left half"),
            ("pivot", "Right half"),
            ("sorted", "Merged"),
            ("swapping", "Just placed"),
        ],
    },
    "Counting": {
        "counters": [
            ("Reads", {4: True, 9: True}),
            ("Count updates", {5: True, 7: True, 10: True}),
            ("Writes", {11: True, 13: True}),
        ],
        "complexity": {
            "best": "O(n + k)", "average": "O(n + k)", "worst": "O(n + k)",
            "space": "O(n + k)", "stable": True,
            "why": "No comparisons at all: one pass counts the n values, one "
                   "pass runs over the k counts (k = the largest value), and "
                   "one pass places the values. Fast when k is small.",
        },
        "steps": counting_sort,
        "code": COUNTING_CODE,
        "view": "counting",    # draws the count and output arrays too
        "values": (0, 15, 30),  # small numbers, so the count array stays short
        "legend": [
            ("default", "Value"),
            ("comparing", "Reading"),
            ("active", "Count being updated"),
            ("swapping", "Just placed"),
            ("sorted", "Copied back"),
        ],
    },
    "Radix": {
        "counters": [
            ("Passes", {5: True}),
            ("Digit reads", {13: True, 18: True}),
            ("Writes", {20: True, 22: True}),
        ],
        "complexity": {
            "best": "O(d·(n + b))", "average": "O(d·(n + b))",
            "worst": "O(d·(n + b))", "space": "O(n + b)", "stable": True,
            "why": "One stable counting sort per digit: d passes (d = digits in "
                   "the largest value), each over the n values and b = 10 "
                   "buckets. No values are ever compared with each other.",
        },
        "steps": radix_sort,
        "code": RADIX_CODE,
        "view": "counting",       # same three panels as Counting Sort
        "values": (0, 999, 999),  # up to three digits: ones, tens, hundreds
        "titles": ("Input array (arr)", "Digit buckets (count[d])",
                   "Output array"),
        "count_caption": "digit {i}",
        "legend": [
            ("default", "Value"),
            ("comparing", "Reading"),
            ("active", "Bucket being updated"),
            ("swapping", "Just placed / copied"),
            ("digit", "Current digit"),  # a sample digit (see sorting.py)
        ],
    },
    "Quick": {
        "counters": [
            ("Comparisons", {11: True}),
            ("Swaps", {13: _real_swap, 14: _real_swap}),
            ("Partitions", {8: True}),
        ],
        "complexity": {
            "best": "O(n log n)", "average": "O(n log n)", "worst": "O(n²)",
            "space": "O(log n)", "stable": False,
            "why": "A good pivot splits the range in half, giving about log₂ n "
                   "levels of n work. With the last value as the pivot, an "
                   "already sorted array splits 0 / n − 1 every time: the O(n²) "
                   "worst case. The space is the recursion.",
        },
        "steps": quick_sort,
        "code": QUICK_CODE,
        "legend": [
            ("default", "Outside range"),
            ("active", "Current range"),
            ("pivot", "Pivot"),
            ("comparing", "Scanning (j)"),
            ("swapping", "Boundary (i)"),
            ("sorted", "In final place"),
        ],
    },
}

# ---------------------------------------------------------------------------
# "About this algorithm" (the (i) card): what it is, how it works, a worked
# example, when to use it, and the points worth remembering. The complexity
# section of the card comes from "complexity" above.
# ---------------------------------------------------------------------------
ABOUT = {
    "Bubble": dict(
        title="Bubble Sort",
        summary="Repeatedly walks through the list and swaps neighbours that "
                "are in the wrong order. After each pass the largest value "
                "left has \"bubbled\" to the end, so the sorted part grows "
                "from the right.",
        steps=[
            "Compare the first two values; swap them if the left one is "
            "bigger.",
            "Move one place right and repeat, up to the end of the unsorted "
            "part.",
            "The largest value is now at the end: it is in its final place.",
            "Repeat for the rest. If a whole pass makes no swaps, the list is "
            "sorted, so stop early.",
        ],
        example="[5, 3, 8, 1]\n"
                "Pass 1: 5>3 swap, 5<8 ok, 8>1 swap   ->  [3, 5, 1, 8]\n"
                "Pass 2: 3<5 ok, 5>1 swap             ->  [3, 1, 5, 8]\n"
                "Pass 3: 3>1 swap                     ->  [1, 3, 5, 8]",
        use="Teaching, and very small or almost-sorted lists (the early stop "
            "makes a sorted list take one pass). Too slow for large data.",
        tips=[
            "Stable: equal values keep their order, because only strictly "
            "bigger values are swapped (>, not >=).",
            "After pass k the last k values are final, so each pass can stop "
            "one place earlier.",
            "Without the \"swapped\" check even a sorted list costs O(n²).",
        ],
    ),
    "Selection": dict(
        title="Selection Sort",
        summary="Keeps a sorted part on the left and an unsorted part on the "
                "right. Each pass selects the smallest value in the unsorted "
                "part and swaps it into the next slot of the sorted part.",
        steps=[
            "Start with slot i = 0.",
            "Scan from i to the end, remembering where the smallest value "
            "is.",
            "Swap that smallest value into slot i.",
            "Move to slot i + 1 and repeat until one value is left.",
        ],
        example="[5, 3, 8, 1]\n"
                "i=0: smallest is 1, swap with 5   ->  [1, 3, 8, 5]\n"
                "i=1: smallest is 3, already there ->  [1, 3, 8, 5]\n"
                "i=2: smallest is 5, swap with 8   ->  [1, 3, 5, 8]",
        use="When writing to memory is expensive (for example flash storage): "
            "it makes at most n - 1 swaps. Otherwise insertion sort is "
            "usually the better simple sort.",
        tips=[
            "Always about n²/2 comparisons, even on a sorted list: it cannot "
            "stop early.",
            "Not stable: the long swap can jump a value past an equal one "
            "([2a, 2b, 1] becomes [1, 2b, 2a]).",
            "At most n - 1 swaps, the fewest of the simple sorts.",
        ],
    ),
    "Insertion": dict(
        title="Insertion Sort",
        summary="Builds the sorted list one value at a time, like sorting "
                "playing cards in your hand: take the next value and slide it "
                "left into its place among the ones already sorted.",
        steps=[
            "The first value on its own is sorted.",
            "Take the next value (the key) out of the row.",
            "Shift every bigger value of the sorted part one place right.",
            "Drop the key into the gap that is left.",
            "Repeat for every value.",
        ],
        example="[5, 3, 8, 1]\n"
                "key 3: shift 5            ->  [3, 5, 8, 1]\n"
                "key 8: nothing is bigger  ->  [3, 5, 8, 1]\n"
                "key 1: shift 8, 5 and 3   ->  [1, 3, 5, 8]",
        use="Small lists and nearly sorted data, where it is very fast. Real "
            "sorts use it for small pieces: Python's Timsort, and C++'s "
            "std::sort for short ranges.",
        tips=[
            "Stable and in place (O(1) extra space).",
            "Its work grows with the number of pairs that are out of order: 0 "
            "for a sorted list, n(n - 1)/2 for a reversed one.",
            "It shifts instead of swapping: each step moves one value one "
            "place, and the key is written only once, at the end.",
        ],
    ),
    "Merge": dict(
        title="Merge Sort",
        summary="Divide and conquer: split the list in half, sort each half "
                "(by splitting it again), then merge the two sorted halves "
                "into one sorted list.",
        steps=[
            "A range with one value is already sorted.",
            "Split the range at the middle.",
            "Sort the left half, then the right half, the same way "
            "(recursion).",
            "Merge: compare the first values of the two halves, copy the "
            "smaller one, and repeat until both halves are used up.",
        ],
        example="[5, 3, 8, 1]\n"
                "split:        [5, 3]   [8, 1]\n"
                "sort halves:  [3, 5]   [1, 8]\n"
                "merge:        1 (right), 3, 5 (left), 8  ->  [1, 3, 5, 8]",
        use="When you need a guaranteed O(n log n) and a stable sort: sorting "
            "linked lists, sorting files too big for memory, and stable "
            "library sorts.",
        tips=[
            "Always O(n log n): the order of the input doesn't matter.",
            "Needs O(n) extra memory for the copied halves, unlike quick "
            "sort.",
            "Stable, because on a tie the merge takes from the left half "
            "(<=).",
        ],
    ),
    "Counting": dict(
        title="Counting Sort",
        summary="Never compares two values. It counts how many times each "
                "value appears, turns the counts into positions, then puts "
                "every value straight into its place.",
        steps=[
            "Find the largest value k and make a count array of k + 1 "
            "zeros.",
            "For each value x, add 1 to count[x].",
            "Make running totals (count[i] += count[i - 1]): count[x] is now "
            "one past the last position for x.",
            "Walk the input from the end: decrease count[x] and write x at "
            "output[count[x]].",
            "Copy the output back into the list.",
        ],
        example="[3, 1, 3, 0]\n"
                "count of 0..3:   [1, 1, 0, 2]\n"
                "running totals:  [1, 2, 2, 4]\n"
                "from the end:    0 -> slot 0, 3 -> slot 3,\n"
                "                 1 -> slot 1, 3 -> slot 2\n"
                "output:          [0, 1, 3, 3]",
        use="Whole numbers in a small range, like grades 0 to 100 or ages. "
            "It is also the step radix sort runs for each digit.",
        tips=[
            "O(n + k): great when k (the largest value) is small, wasteful "
            "when it is huge: sorting [1, 1000000] needs a million counters.",
            "Only works for whole numbers 0 and up (or keys you can turn into "
            "them).",
            "Walking the input backwards in the placing step is what keeps "
            "it stable.",
        ],
    ),
    "Radix": dict(
        title="Radix Sort (LSD)",
        summary="Sorts numbers one digit at a time, starting with the ones "
                "digit. Each pass is a stable counting sort on that digit; "
                "after the last digit, the list is fully sorted.",
        steps=[
            "Find the largest value, to know how many digits to sort by.",
            "Sort every number by its ones digit (a stable counting sort with "
            "buckets 0 to 9).",
            "Sort by the tens digit, then the hundreds, and so on.",
            "Stop after the largest value's highest digit.",
        ],
        example="[170, 45, 75, 90]\n"
                "by ones:      [170, 90, 45, 75]\n"
                "by tens:      [45, 170, 75, 90]\n"
                "by hundreds:  [45, 75, 90, 170]",
        use="Many whole numbers (or fixed-length keys such as IDs, dates or "
            "postal codes) with a few digits each; then it beats any "
            "comparison sort.",
        tips=[
            "Every pass must be stable, or the order from the earlier digits "
            "is lost.",
            "Time is O(d · (n + 10)) for d digits: numbers ten times bigger "
            "only add one pass.",
            "Negative numbers need extra care (for example, sort them "
            "separately).",
        ],
    ),
    "Quick": dict(
        title="Quick Sort",
        summary="Divide and conquer: pick a pivot, move the smaller values to "
                "its left and the bigger ones to its right (partition), then "
                "sort each side the same way. After a partition the pivot is "
                "in its final place.",
        steps=[
            "Pick the last value of the range as the pivot.",
            "Partition: scan the range; each value <= pivot is swapped into "
            "the front part.",
            "Swap the pivot just after the front part: it is now in its "
            "final position p.",
            "Quick sort the part before p and the part after p.",
        ],
        example="[5, 3, 8, 1, 4]   pivot = 4\n"
                "partition:   [3, 1, 4, 5, 8]   (4 is in its final place)\n"
                "left [3, 1] -> [1, 3],  right [5, 8] stays\n"
                "result:      [1, 3, 4, 5, 8]",
        use="The usual choice for sorting in memory: very fast in practice "
            "and in place. C++'s std::sort (introsort) is built on it.",
        tips=[
            "A bad pivot ruins it: with the last value as pivot, an already "
            "sorted list gives O(n²). A random or median-of-three pivot "
            "avoids that.",
            "Not stable.",
            "Uses O(log n) extra memory for the recursion when the splits "
            "are balanced.",
        ],
    ),
}
for _name, _about in ABOUT.items():
  ALGORITHMS[_name]["about"] = _about

# Shown for algorithms that aren't connected yet.
DEFAULT_LEGEND = [
    ("default", "Unsorted"),
    ("comparing", "Comparing"),
    ("swapping", "Swapping"),
    ("sorted", "Sorted"),
]


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------
# The Size slider's range, and the most numbers Create accepts. Past about
# 30 bars the numbers get too small to read and the bars too thin.
MIN_SIZE, MAX_SIZE = 5, 30
MAX_VALUE = 999

# (lowest value, highest value for Random or None, highest value the user may
# type). None means "distinct values that grow with the size", like the
# prototypes. An algorithm can override this with "values" in ALGORITHMS.
DEFAULT_VALUES = (0, None, MAX_VALUE)


def random_array(size, low=1, high=None):
  """Random values for a new array.

  With no `high`: distinct values, like the prototypes. With `high`: any
  values from low to high, repeats allowed (what Counting Sort wants)."""
  size = max(2, int(size))
  if high is None:
    return random.sample(range(5, 5 + max(size, 5) * 3), size)
  return [random.randint(low, high) for _ in range(size)]


def parse_numbers(text, low=0, high=MAX_VALUE):
  """Turns '5, 3, 8 1' into [5, 3, 8, 1]. Raises ValueError with a message
  that is safe to show to the user."""
  parts = [p for p in re.split(r"[\s,;]+", text.strip()) if p]
  if not parts:
    raise ValueError("Type some numbers first, e.g. 5, 3, 8, 1")
  try:
    values = [int(p) for p in parts]
  except ValueError:
    raise ValueError("Use whole numbers separated by commas")
  if len(values) < 2 or len(values) > MAX_SIZE:
    raise ValueError(f"Enter between 2 and {MAX_SIZE} numbers")
  if any(v < low or v > high for v in values):
    raise ValueError(f"Numbers must be between {low} and {high}")
  return values
