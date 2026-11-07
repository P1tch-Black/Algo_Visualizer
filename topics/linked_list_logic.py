"""Linked list logic only: no UI code in this file.

Adapted from the group's Tk prototype (linked_list_visualizer.py). The code
listings below are copied from it unchanged:

  * PYTHON_SOURCE is real Python. It is executed below, so the Python code
    shown in the app is exactly the code that runs.
  * The Pseudocode, C, C++ and Java listings are for display. The app always
    runs on the Python classes.

What this file adds for the Flet page:
  * code_for(mode, language)  -> (code text, {method: (first, last line)})
  * operation step generators (insert / delete / search). Each yields a dict:
        {"method": name highlighted in the code panel,
         "marks":  {node index: "visited" | "current" | "found" | "new" | "delete"},
         "message": text for the status line,
         "count":  the counter this step adds one to (optional; see COUNTERS),
         "kind":   "error" when the value isn't found (optional)}
    The list itself is only changed at the right step, so stopping an
    operation half way leaves the list as it was.
"""

import functools
import re

# =====================================================================
#  DATA STRUCTURES (from the prototype, unchanged)
# =====================================================================
PYTHON_SOURCE = r'''class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class DoublyNode:
    def __init__(self, data):
        self.data = data
        self.prev = None
        self.next = None


class SinglyLinkedList:
    def __init__(self):
        self.head = None
        self.size = 0

    def insert(self, position, data):
        # Insert `data` so that it ends up at index `position` (0 .. size)
        if not 0 <= position <= self.size:
            raise IndexError("invalid position")
        new_node = Node(data)
        if position == 0:                      # new head
            new_node.next = self.head
            self.head = new_node
        else:                                  # walk to the node before `position`
            prev = self.head
            for _ in range(position - 1):
                prev = prev.next
            new_node.next = prev.next
            prev.next = new_node
        self.size += 1

    def delete_at(self, position):
        # Delete the node located at index `position` (0 .. size-1)
        if not 0 <= position < self.size:
            raise IndexError("invalid position")
        if position == 0:
            self.head = self.head.next
        else:
            prev = self.head
            for _ in range(position - 1):
                prev = prev.next
            prev.next = prev.next.next         # unlink the target node
        self.size -= 1

    def delete_value(self, data):
        # Delete the first node that holds `data`; return True if deleted
        index = self.search_value(data)
        if index == -1:
            return False
        self.delete_at(index)
        return True

    def search_value(self, data):
        # Return the index of the first node holding `data`, or -1
        current = self.head
        index = 0
        while current is not None:
            if current.data == data:
                return index
            current = current.next
            index += 1
        return -1

    def get_at(self, position):
        # Return the data stored at index `position`
        if not 0 <= position < self.size:
            raise IndexError("invalid position")
        current = self.head
        for _ in range(position):
            current = current.next
        return current.data

    def to_list(self):
        # Walk the whole list and collect the data
        result = []
        current = self.head
        while current is not None:
            result.append(current.data)
            current = current.next
        return result


class DoublyLinkedList:
    def __init__(self):
        self.head = None
        self.tail = None
        self.size = 0

    def insert(self, position, data):
        # Insert `data` so that it ends up at index `position` (0 .. size)
        if not 0 <= position <= self.size:
            raise IndexError("invalid position")
        new_node = DoublyNode(data)
        if self.head is None:                  # empty list
            self.head = self.tail = new_node
        elif position == 0:                    # new head
            new_node.next = self.head
            self.head.prev = new_node
            self.head = new_node
        elif position == self.size:            # new tail (no walking needed)
            new_node.prev = self.tail
            self.tail.next = new_node
            self.tail = new_node
        else:                                  # walk to the node now at `position`
            current = self.head
            for _ in range(position):
                current = current.next
            new_node.prev = current.prev
            new_node.next = current
            current.prev.next = new_node
            current.prev = new_node
        self.size += 1

    def delete_at(self, position):
        # Delete the node located at index `position` (0 .. size-1)
        if not 0 <= position < self.size:
            raise IndexError("invalid position")
        if self.size == 1:
            self.head = self.tail = None
        elif position == 0:                    # remove the head
            self.head = self.head.next
            self.head.prev = None
        elif position == self.size - 1:        # remove the tail
            self.tail = self.tail.prev
            self.tail.next = None
        else:                                  # unlink a middle node
            current = self.head
            for _ in range(position):
                current = current.next
            current.prev.next = current.next
            current.next.prev = current.prev
        self.size -= 1

    def delete_value(self, data):
        # Delete the first node that holds `data`; return True if deleted
        index = self.search_value(data)
        if index == -1:
            return False
        self.delete_at(index)
        return True

    def search_value(self, data):
        # Return the index of the first node holding `data`, or -1
        current = self.head
        index = 0
        while current is not None:
            if current.data == data:
                return index
            current = current.next
            index += 1
        return -1

    def get_at(self, position):
        # Return the data at index `position`, starting from the nearer end
        if not 0 <= position < self.size:
            raise IndexError("invalid position")
        if position < self.size // 2:
            current = self.head
            for _ in range(position):
                current = current.next
        else:
            current = self.tail
            for _ in range(self.size - 1 - position):
                current = current.prev
        return current.data

    def to_list(self):
        # Walk the whole list and collect the data
        result = []
        current = self.head
        while current is not None:
            result.append(current.data)
            current = current.next
        return result


class CircularLinkedList:
    def __init__(self):
        self.head = None
        self.size = 0

    def insert(self, position, data):
        # Insert `data` so that it ends up at index `position` (0 .. size)
        if not 0 <= position <= self.size:
            raise IndexError("invalid position")
        new_node = Node(data)
        if self.head is None:                  # empty list: node points to itself
            new_node.next = new_node
            self.head = new_node
        elif position == 0:                    # new head: find tail first
            tail = self.head
            while tail.next is not self.head:
                tail = tail.next
            new_node.next = self.head
            tail.next = new_node               # tail points back to the new head
            self.head = new_node
        else:                                  # walk to the node before `position`
            prev = self.head
            for _ in range(position - 1):
                prev = prev.next
            new_node.next = prev.next
            prev.next = new_node
        self.size += 1

    def delete_at(self, position):
        # Delete the node located at index `position` (0 .. size-1)
        if not 0 <= position < self.size:
            raise IndexError("invalid position")
        if position == 0:
            if self.head.next is self.head:    # only one node left
                self.head = None
            else:                              # find tail, then skip the old head
                tail = self.head
                while tail.next is not self.head:
                    tail = tail.next
                tail.next = self.head.next
                self.head = self.head.next
        else:
            prev = self.head
            for _ in range(position - 1):
                prev = prev.next
            prev.next = prev.next.next         # unlink the target node
        self.size -= 1

    def delete_value(self, data):
        # Delete the first node that holds `data`; return True if deleted
        index = self.search_value(data)
        if index == -1:
            return False
        self.delete_at(index)
        return True

    def search_value(self, data):
        # Return the index of the first node holding `data`, or -1
        if self.head is None:
            return -1
        current = self.head
        for index in range(self.size):         # at most one full circle
            if current.data == data:
                return index
            current = current.next
        return -1

    def get_at(self, position):
        # Return the data stored at index `position`
        if not 0 <= position < self.size:
            raise IndexError("invalid position")
        current = self.head
        for _ in range(position):
            current = current.next
        return current.data

    def to_list(self):
        # Walk exactly one full circle and collect the data
        result = []
        current = self.head
        for _ in range(self.size):
            result.append(current.data)
            current = current.next
        return result
'''

# Run the text above so the app uses exactly the code it displays.
_PY_NS = {}
exec(compile(PYTHON_SOURCE, "<linked_list_source>", "exec"), _PY_NS)
Node = _PY_NS["Node"]
DoublyNode = _PY_NS["DoublyNode"]
SinglyLinkedList = _PY_NS["SinglyLinkedList"]
DoublyLinkedList = _PY_NS["DoublyLinkedList"]
CircularLinkedList = _PY_NS["CircularLinkedList"]

# class name -> its source text (split at every top-level "class ")
PY_CLASS_TEXT = {}
for _chunk in re.split(r"(?m)^(?=class )", PYTHON_SOURCE):
  _m = re.match(r"class (\w+)", _chunk)
  if _m:
    PY_CLASS_TEXT[_m.group(1)] = _chunk.rstrip()


# =====================================================================
#  THE SAME LISTS IN OTHER LANGUAGES (display only, from the prototype)
# =====================================================================
LANG_ORDER = ["Pseudocode", "C++", "C", "Java", "Python"]
# "to_list" is the traversal: to_list() in the Python classes, traverse() in
# the other languages.
METHODS = ("insert", "delete_at", "delete_value", "search_value", "get_at",
           "to_list")
MODE_TYPES = {                     # mode -> (node type, list type)
    "single": ("Node", "SinglyLinkedList"),
    "double": ("DoublyNode", "DoublyLinkedList"),
    "circular": ("Node", "CircularLinkedList"),
}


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


# ---------------------------------------------------------------- pseudocode
_PS_DELETE_VALUE = """    procedure delete_value(data)
        index <- search_value(data)
        if index = -1 then return false
        delete_at(index)
        return true"""

_PS_SEARCH = """    procedure search_value(data)
        current <- head
        index <- 0
        while current != null do
            if current.data = data then return index
            current <- current.next
            index <- index + 1
        return -1"""

_PS_GET_AT = """    procedure get_at(position)
        if position < 0 or position >= size then error
        current <- head
        repeat position times
            current <- current.next
        return current.data"""

_PS_TRAVERSE = """    procedure traverse()
        current <- head
        while current != null do
            visit current.data
            current <- current.next"""

_PS = {
    "head": {
        "single": "node Node\n    data\n    next\n\nclass {L}\n    head <- null\n    size <- 0",
        "double": "node DoublyNode\n    data\n    prev\n    next\n\nclass {L}\n    head <- null\n    tail <- null\n    size <- 0",
        "circular": "node Node\n    data\n    next\n\nclass {L}\n    head <- null\n    size <- 0",
    },
    "insert": {
        "single": """    procedure insert(position, data)
        if position < 0 or position > size then error
        new_node <- Node(data)
        if position = 0 then                   // new head
            new_node.next <- head
            head <- new_node
        else                                   // walk to the node before position
            prev <- head
            repeat position - 1 times
                prev <- prev.next
            new_node.next <- prev.next
            prev.next <- new_node
        size <- size + 1""",
        "double": """    procedure insert(position, data)
        if position < 0 or position > size then error
        new_node <- DoublyNode(data)
        if head = null then                    // empty list
            head <- new_node
            tail <- new_node
        else if position = 0 then              // new head
            new_node.next <- head
            head.prev <- new_node
            head <- new_node
        else if position = size then           // new tail (no walking needed)
            new_node.prev <- tail
            tail.next <- new_node
            tail <- new_node
        else                                   // walk to the node now at position
            current <- head
            repeat position times
                current <- current.next
            new_node.prev <- current.prev
            new_node.next <- current
            current.prev.next <- new_node
            current.prev <- new_node
        size <- size + 1""",
        "circular": """    procedure insert(position, data)
        if position < 0 or position > size then error
        new_node <- Node(data)
        if head = null then                    // empty list: node points to itself
            new_node.next <- new_node
            head <- new_node
        else if position = 0 then              // new head: find tail first
            tail <- head
            while tail.next != head do
                tail <- tail.next
            new_node.next <- head
            tail.next <- new_node              // tail points back to the new head
            head <- new_node
        else                                   // walk to the node before position
            prev <- head
            repeat position - 1 times
                prev <- prev.next
            new_node.next <- prev.next
            prev.next <- new_node
        size <- size + 1""",
    },
    "delete_at": {
        "single": """    procedure delete_at(position)
        if position < 0 or position >= size then error
        if position = 0 then
            head <- head.next
        else
            prev <- head
            repeat position - 1 times
                prev <- prev.next
            prev.next <- prev.next.next        // unlink the target node
        size <- size - 1""",
        "double": """    procedure delete_at(position)
        if position < 0 or position >= size then error
        if size = 1 then
            head <- null
            tail <- null
        else if position = 0 then              // remove the head
            head <- head.next
            head.prev <- null
        else if position = size - 1 then       // remove the tail
            tail <- tail.prev
            tail.next <- null
        else                                   // unlink a middle node
            current <- head
            repeat position times
                current <- current.next
            current.prev.next <- current.next
            current.next.prev <- current.prev
        size <- size - 1""",
        "circular": """    procedure delete_at(position)
        if position < 0 or position >= size then error
        if position = 0 then
            if head.next = head then           // only one node left
                head <- null
            else                               // find tail, then skip the old head
                tail <- head
                while tail.next != head do
                    tail <- tail.next
                tail.next <- head.next
                head <- head.next
        else
            prev <- head
            repeat position - 1 times
                prev <- prev.next
            prev.next <- prev.next.next        // unlink the target node
        size <- size - 1""",
    },
    "delete_value": {m: _PS_DELETE_VALUE for m in MODE_TYPES},
    "search_value": {
        "single": _PS_SEARCH,
        "double": _PS_SEARCH,
        "circular": """    procedure search_value(data)
        if head = null then return -1
        current <- head
        for index <- 0 to size - 1 do          // at most one full circle
            if current.data = data then return index
            current <- current.next
        return -1""",
    },
    "get_at": {
        "single": _PS_GET_AT,
        "double": """    procedure get_at(position)
        if position < 0 or position >= size then error
        if position < size div 2 then
            current <- head
            repeat position times
                current <- current.next
        else
            current <- tail
            repeat size - 1 - position times
                current <- current.prev
        return current.data""",
        "circular": _PS_GET_AT,
    },
    "to_list": {
        "single": _PS_TRAVERSE,
        "double": _PS_TRAVERSE,
        "circular": """    procedure traverse()
        current <- head
        repeat size times                      // exactly one full circle
            visit current.data
            current <- current.next""",
    },
}

# ----------------------------------------------------------------------- C++
_CPP_DELETE_VALUE = """    bool deleteValue(int data) {
        int index = searchValue(data);
        if (index == -1)
            return false;
        deleteAt(index);
        return true;
    }"""

_CPP_SEARCH = """    int searchValue(int data) {
        {N}* current = head;
        int index = 0;
        while (current != nullptr) {
            if (current->data == data)
                return index;
            current = current->next;
            index++;
        }
        return -1;
    }"""

_CPP_GET_AT = """    int getAt(int position) {
        if (position < 0 || position >= size)
            throw out_of_range("invalid position");
        {N}* current = head;
        for (int i = 0; i < position; i++)
            current = current->next;
        return current->data;
    }"""

_CPP_TRAVERSE = """    void traverse() {
        {N}* current = head;
        while (current != nullptr) {
            cout << current->data << " ";
            current = current->next;
        }
    }"""

_CPP_HEAD_SINGLE = """struct Node {
    int data;
    Node* next;
    Node(int d) : data(d), next(nullptr) {}
};

class {L} {
public:
    Node* head = nullptr;
    int size = 0;"""

_CPP = {
    "head": {
        "single": _CPP_HEAD_SINGLE,
        "double": """struct DoublyNode {
    int data;
    DoublyNode* prev;
    DoublyNode* next;
    DoublyNode(int d) : data(d), prev(nullptr), next(nullptr) {}
};

class {L} {
public:
    DoublyNode* head = nullptr;
    DoublyNode* tail = nullptr;
    int size = 0;""",
        "circular": _CPP_HEAD_SINGLE,
    },
    "insert": {
        "single": """    void insert(int position, int data) {
        if (position < 0 || position > size)
            throw out_of_range("invalid position");
        Node* newNode = new Node(data);
        if (position == 0) {                   // new head
            newNode->next = head;
            head = newNode;
        } else {                               // walk to the node before position
            Node* prev = head;
            for (int i = 0; i < position - 1; i++)
                prev = prev->next;
            newNode->next = prev->next;
            prev->next = newNode;
        }
        size++;
    }""",
        "double": """    void insert(int position, int data) {
        if (position < 0 || position > size)
            throw out_of_range("invalid position");
        DoublyNode* newNode = new DoublyNode(data);
        if (head == nullptr) {                 // empty list
            head = tail = newNode;
        } else if (position == 0) {            // new head
            newNode->next = head;
            head->prev = newNode;
            head = newNode;
        } else if (position == size) {         // new tail (no walking needed)
            newNode->prev = tail;
            tail->next = newNode;
            tail = newNode;
        } else {                               // walk to the node now at position
            DoublyNode* current = head;
            for (int i = 0; i < position; i++)
                current = current->next;
            newNode->prev = current->prev;
            newNode->next = current;
            current->prev->next = newNode;
            current->prev = newNode;
        }
        size++;
    }""",
        "circular": """    void insert(int position, int data) {
        if (position < 0 || position > size)
            throw out_of_range("invalid position");
        Node* newNode = new Node(data);
        if (head == nullptr) {                 // empty list: node points to itself
            newNode->next = newNode;
            head = newNode;
        } else if (position == 0) {            // new head: find tail first
            Node* tail = head;
            while (tail->next != head)
                tail = tail->next;
            newNode->next = head;
            tail->next = newNode;              // tail points back to the new head
            head = newNode;
        } else {                               // walk to the node before position
            Node* prev = head;
            for (int i = 0; i < position - 1; i++)
                prev = prev->next;
            newNode->next = prev->next;
            prev->next = newNode;
        }
        size++;
    }""",
    },
    "delete_at": {
        "single": """    void deleteAt(int position) {
        if (position < 0 || position >= size)
            throw out_of_range("invalid position");
        Node* target;
        if (position == 0) {
            target = head;
            head = head->next;
        } else {
            Node* prev = head;
            for (int i = 0; i < position - 1; i++)
                prev = prev->next;
            target = prev->next;
            prev->next = target->next;         // unlink the target node
        }
        delete target;
        size--;
    }""",
        "double": """    void deleteAt(int position) {
        if (position < 0 || position >= size)
            throw out_of_range("invalid position");
        DoublyNode* target;
        if (size == 1) {
            target = head;
            head = tail = nullptr;
        } else if (position == 0) {            // remove the head
            target = head;
            head = head->next;
            head->prev = nullptr;
        } else if (position == size - 1) {     // remove the tail
            target = tail;
            tail = tail->prev;
            tail->next = nullptr;
        } else {                               // unlink a middle node
            target = head;
            for (int i = 0; i < position; i++)
                target = target->next;
            target->prev->next = target->next;
            target->next->prev = target->prev;
        }
        delete target;
        size--;
    }""",
        "circular": """    void deleteAt(int position) {
        if (position < 0 || position >= size)
            throw out_of_range("invalid position");
        Node* target;
        if (position == 0) {
            target = head;
            if (head->next == head) {          // only one node left
                head = nullptr;
            } else {                           // find tail, then skip the old head
                Node* tail = head;
                while (tail->next != head)
                    tail = tail->next;
                tail->next = head->next;
                head = head->next;
            }
        } else {
            Node* prev = head;
            for (int i = 0; i < position - 1; i++)
                prev = prev->next;
            target = prev->next;
            prev->next = target->next;         // unlink the target node
        }
        delete target;
        size--;
    }""",
    },
    "delete_value": {m: _CPP_DELETE_VALUE for m in MODE_TYPES},
    "search_value": {
        "single": _CPP_SEARCH,
        "double": _CPP_SEARCH,
        "circular": """    int searchValue(int data) {
        if (head == nullptr)
            return -1;
        Node* current = head;
        for (int index = 0; index < size; index++) {   // at most one full circle
            if (current->data == data)
                return index;
            current = current->next;
        }
        return -1;
    }""",
    },
    "get_at": {
        "single": _CPP_GET_AT,
        "double": """    int getAt(int position) {
        if (position < 0 || position >= size)
            throw out_of_range("invalid position");
        DoublyNode* current;
        if (position < size / 2) {
            current = head;
            for (int i = 0; i < position; i++)
                current = current->next;
        } else {
            current = tail;
            for (int i = 0; i < size - 1 - position; i++)
                current = current->prev;
        }
        return current->data;
    }""",
        "circular": _CPP_GET_AT,
    },
    "to_list": {
        "single": _CPP_TRAVERSE,
        "double": _CPP_TRAVERSE,
        "circular": """    void traverse() {
        Node* current = head;
        for (int i = 0; i < size; i++) {       // exactly one full circle
            cout << current->data << " ";
            current = current->next;
        }
    }""",
    },
}

# ---------------------------------------------------------------------- Java
# Most Java methods are the C++ ones with Java syntax; delete_at differs
# (the garbage collector frees nodes) and the class headers are written out.
def _java(text):
  text = text.replace("->", ".").replace("nullptr", "null").replace("bool ", "boolean ")
  text = re.sub(r"(\w*Node|\{N\})\* ", r"\1 ", text)
  return text.replace("throw out_of_range(", "throw new IndexOutOfBoundsException(")


_JAVA_HEAD_SINGLE = """class Node {
    int data;
    Node next;

    Node(int data) {
        this.data = data;
    }
}

class {L} {
    Node head;
    int size;"""

_JAVA_DELETE_AT_HEAD = """    void deleteAt(int position) {
        if (position < 0 || position >= size)
            throw new IndexOutOfBoundsException("invalid position");
"""

_JAVA = {key: {m: _java(t) for m, t in per_mode.items()} for key, per_mode in _CPP.items()}
_JAVA["head"] = {
    "single": _JAVA_HEAD_SINGLE,
    "double": """class DoublyNode {
    int data;
    DoublyNode prev, next;

    DoublyNode(int data) {
        this.data = data;
    }
}

class {L} {
    DoublyNode head, tail;
    int size;""",
    "circular": _JAVA_HEAD_SINGLE,
}
_JAVA["delete_at"] = {
    "single": _JAVA_DELETE_AT_HEAD + """        if (position == 0) {
            head = head.next;
        } else {
            Node prev = head;
            for (int i = 0; i < position - 1; i++)
                prev = prev.next;
            prev.next = prev.next.next;        // unlink the target node
        }
        size--;
    }""",
    "double": _JAVA_DELETE_AT_HEAD + """        if (size == 1) {
            head = tail = null;
        } else if (position == 0) {            // remove the head
            head = head.next;
            head.prev = null;
        } else if (position == size - 1) {     // remove the tail
            tail = tail.prev;
            tail.next = null;
        } else {                               // unlink a middle node
            DoublyNode current = head;
            for (int i = 0; i < position; i++)
                current = current.next;
            current.prev.next = current.next;
            current.next.prev = current.prev;
        }
        size--;
    }""",
    "circular": _JAVA_DELETE_AT_HEAD + """        if (position == 0) {
            if (head.next == head) {           // only one node left
                head = null;
            } else {                           // find tail, then skip the old head
                Node tail = head;
                while (tail.next != head)
                    tail = tail.next;
                tail.next = head.next;
                head = head.next;
            }
        } else {
            Node prev = head;
            for (int i = 0; i < position - 1; i++)
                prev = prev.next;
            prev.next = prev.next.next;        // unlink the target node
        }
        size--;
    }""",
}
_JAVA_TRAVERSE = """    void traverse() {
        {N} current = head;
        while (current != null) {
            System.out.print(current.data + " ");
            current = current.next;
        }
    }"""
_JAVA["to_list"] = {
    "single": _JAVA_TRAVERSE,
    "double": _JAVA_TRAVERSE,
    "circular": """    void traverse() {
        Node current = head;
        for (int i = 0; i < size; i++) {       // exactly one full circle
            System.out.print(current.data + " ");
            current = current.next;
        }
    }""",
}

# ------------------------------------------------------------------------- C
# delete_value() calls search_value(), which comes later, so C needs its
# prototype up front.
_C_SEARCH_PROTOTYPE = "\n\nint search_value({L} *list, int data);"

_C_TRAVERSE = """void traverse({L} *list) {
    {N} *current = list->head;
    while (current != NULL) {
        printf("%d ", current->data);
        current = current->next;
    }
}"""

_C_HEAD_SINGLE = """#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct Node {
    int data;
    struct Node *next;
} Node;

typedef struct {
    Node *head;
    int size;
} {L};""" + _C_SEARCH_PROTOTYPE

_C_DELETE_VALUE = """bool delete_value({L} *list, int data) {
    int index = search_value(list, data);
    if (index == -1)
        return false;
    delete_at(list, index);
    return true;
}"""

_C_SEARCH = """int search_value({L} *list, int data) {
    {N} *current = list->head;
    int index = 0;
    while (current != NULL) {
        if (current->data == data)
            return index;
        current = current->next;
        index++;
    }
    return -1;
}"""

_C_GET_AT = """bool get_at({L} *list, int position, int *out) {
    if (position < 0 || position >= list->size)
        return false;
    {N} *current = list->head;
    for (int i = 0; i < position; i++)
        current = current->next;
    *out = current->data;
    return true;
}"""

_C = {
    "head": {
        "single": _C_HEAD_SINGLE,
        "double": """#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct DoublyNode {
    int data;
    struct DoublyNode *prev;
    struct DoublyNode *next;
} DoublyNode;

typedef struct {
    DoublyNode *head;
    DoublyNode *tail;
    int size;
} {L};""" + _C_SEARCH_PROTOTYPE,
        "circular": _C_HEAD_SINGLE,
    },
    "insert": {
        "single": """bool insert({L} *list, int position, int data) {
    if (position < 0 || position > list->size)
        return false;                          // invalid position
    {N} *new_node = calloc(1, sizeof({N}));
    new_node->data = data;
    if (position == 0) {                       // new head
        new_node->next = list->head;
        list->head = new_node;
    } else {                                   // walk to the node before position
        {N} *prev = list->head;
        for (int i = 0; i < position - 1; i++)
            prev = prev->next;
        new_node->next = prev->next;
        prev->next = new_node;
    }
    list->size++;
    return true;
}""",
        "double": """bool insert({L} *list, int position, int data) {
    if (position < 0 || position > list->size)
        return false;                          // invalid position
    {N} *new_node = calloc(1, sizeof({N}));
    new_node->data = data;
    if (list->head == NULL) {                  // empty list
        list->head = list->tail = new_node;
    } else if (position == 0) {                // new head
        new_node->next = list->head;
        list->head->prev = new_node;
        list->head = new_node;
    } else if (position == list->size) {       // new tail (no walking needed)
        new_node->prev = list->tail;
        list->tail->next = new_node;
        list->tail = new_node;
    } else {                                   // walk to the node now at position
        {N} *current = list->head;
        for (int i = 0; i < position; i++)
            current = current->next;
        new_node->prev = current->prev;
        new_node->next = current;
        current->prev->next = new_node;
        current->prev = new_node;
    }
    list->size++;
    return true;
}""",
        "circular": """bool insert({L} *list, int position, int data) {
    if (position < 0 || position > list->size)
        return false;                          // invalid position
    {N} *new_node = calloc(1, sizeof({N}));
    new_node->data = data;
    if (list->head == NULL) {                  // empty list: node points to itself
        new_node->next = new_node;
        list->head = new_node;
    } else if (position == 0) {                // new head: find tail first
        {N} *tail = list->head;
        while (tail->next != list->head)
            tail = tail->next;
        new_node->next = list->head;
        tail->next = new_node;                 // tail points back to the new head
        list->head = new_node;
    } else {                                   // walk to the node before position
        {N} *prev = list->head;
        for (int i = 0; i < position - 1; i++)
            prev = prev->next;
        new_node->next = prev->next;
        prev->next = new_node;
    }
    list->size++;
    return true;
}""",
    },
    "delete_at": {
        "single": """bool delete_at({L} *list, int position) {
    if (position < 0 || position >= list->size)
        return false;
    {N} *target;
    if (position == 0) {
        target = list->head;
        list->head = target->next;
    } else {
        {N} *prev = list->head;
        for (int i = 0; i < position - 1; i++)
            prev = prev->next;
        target = prev->next;
        prev->next = target->next;             // unlink the target node
    }
    free(target);
    list->size--;
    return true;
}""",
        "double": """bool delete_at({L} *list, int position) {
    if (position < 0 || position >= list->size)
        return false;
    {N} *target;
    if (list->size == 1) {
        target = list->head;
        list->head = list->tail = NULL;
    } else if (position == 0) {                // remove the head
        target = list->head;
        list->head = target->next;
        list->head->prev = NULL;
    } else if (position == list->size - 1) {   // remove the tail
        target = list->tail;
        list->tail = target->prev;
        list->tail->next = NULL;
    } else {                                   // unlink a middle node
        target = list->head;
        for (int i = 0; i < position; i++)
            target = target->next;
        target->prev->next = target->next;
        target->next->prev = target->prev;
    }
    free(target);
    list->size--;
    return true;
}""",
        "circular": """bool delete_at({L} *list, int position) {
    if (position < 0 || position >= list->size)
        return false;
    {N} *target;
    if (position == 0) {
        target = list->head;
        if (target->next == target) {          // only one node left
            list->head = NULL;
        } else {                               // find tail, then skip the old head
            {N} *tail = list->head;
            while (tail->next != list->head)
                tail = tail->next;
            tail->next = list->head->next;
            list->head = list->head->next;
        }
    } else {
        {N} *prev = list->head;
        for (int i = 0; i < position - 1; i++)
            prev = prev->next;
        target = prev->next;
        prev->next = target->next;             // unlink the target node
    }
    free(target);
    list->size--;
    return true;
}""",
    },
    "delete_value": {m: _C_DELETE_VALUE for m in MODE_TYPES},
    "search_value": {
        "single": _C_SEARCH,
        "double": _C_SEARCH,
        "circular": """int search_value({L} *list, int data) {
    if (list->head == NULL)
        return -1;
    {N} *current = list->head;
    for (int index = 0; index < list->size; index++) {   // at most one full circle
        if (current->data == data)
            return index;
        current = current->next;
    }
    return -1;
}""",
    },
    "get_at": {
        "single": _C_GET_AT,
        "double": """bool get_at({L} *list, int position, int *out) {
    if (position < 0 || position >= list->size)
        return false;
    {N} *current;
    if (position < list->size / 2) {
        current = list->head;
        for (int i = 0; i < position; i++)
            current = current->next;
    } else {
        current = list->tail;
        for (int i = 0; i < list->size - 1 - position; i++)
            current = current->prev;
    }
    *out = current->data;
    return true;
}""",
        "circular": _C_GET_AT,
    },
    "to_list": {
        "single": _C_TRAVERSE,
        "double": _C_TRAVERSE,
        "circular": """void traverse({L} *list) {
    {N} *current = list->head;
    for (int i = 0; i < list->size; i++) {    // exactly one full circle
        printf("%d ", current->data);
        current = current->next;
    }
}""",
    },
}

_PARTS = {"Pseudocode": (_PS, None), "C++": (_CPP, "};"), "C": (_C, None), "Java": (_JAVA, "}")}


def _build_other_languages():
  out = {}
  for lang, (parts, footer) in _PARTS.items():
    out[lang] = {}
    for mode, (node_t, list_t) in MODE_TYPES.items():
      blocks = [(None, parts["head"][mode])]
      blocks += [(m, parts[m][mode]) for m in METHODS]
      if footer:
        blocks.append((None, footer))
      blocks = [(n, t.replace("{N}", node_t).replace("{L}", list_t)) for n, t in blocks]
      out[lang][mode] = _assemble(blocks)
  return out


OTHER_CODE = _build_other_languages()   # OTHER_CODE[language][mode] -> (text, method ranges)


# =====================================================================
#  ADDED FOR THE FLET PAGE
# =====================================================================
# Order shown in the language picker (C comes before C++).
LANGUAGE_NAMES = ["Pseudocode", "C", "C++", "Java", "Python"]
assert set(LANGUAGE_NAMES) == set(LANG_ORDER)

# Chip name -> (mode key used by the listings, list class)
TYPES = {
    "Singly": ("single", SinglyLinkedList),
    "Doubly": ("double", DoublyLinkedList),
    "Circular": ("circular", CircularLinkedList),
}
COMMENT_MARK = {"Python": "#", "Pseudocode": "//", "C++": "//", "C": "//",
                "Java": "//"}

MAX_NODES = 20
DEFAULT_NODES = 6


def parse_value(text):
  """'42' -> 42 (int); anything else stays a string."""
  text = text.strip()
  try:
    return int(text)
  except ValueError:
    return text


def shorten(value, limit=6):
  """Keep long text values from overflowing a node (the full value stays in the list)."""
  s = str(value)
  return s if len(s) <= limit else s[:limit - 1] + "~"


def build_list(mode, values):
  """A new list of the given mode ("single", "double", "circular")."""
  list_cls = {m: cls for m, cls in TYPES.values()}[mode]
  lst = list_cls()
  for i, v in enumerate(values):
    lst.insert(i, v)
  return lst


def random_values(count):
  import random
  return random.sample(range(1, 100), max(0, min(MAX_NODES, int(count))))


def _python_code(mode):
  """The Python classes for a mode, plus where each method starts and ends
    (same parsing as the prototype)."""
  node_name, list_name = MODE_TYPES[mode]
  text = PY_CLASS_TEXT[node_name] + "\n\n\n" + PY_CLASS_TEXT[list_name]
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


def code_for(mode, language):
  """(code text, {method name: (first line, last line)}) for the panel."""
  if language == "Python":
    return _python_code(mode)
  return OTHER_CODE[language][mode]


# ---------------------------------------------------------------------
#  Operation steps
# ---------------------------------------------------------------------
# Each operation replays its code one statement at a time on a small model
# of the pointers (a _Scene), and yields a snapshot after each statement:
#     {"method": the method running,
#      "line":   which statement (a key; code_line() finds it in any language),
#      "message", "marks", "count" (optional), "kind" (optional),
#      "scene":  the pointers right now (see _Scene.state)}
# The page draws the scene, so you see the new node made, its links set,
# and the old links move, in the same order as the code. The real list is
# only changed at the last step, so stopping half way leaves it as it was.
class _Scene:
  """Nodes are numbered by their place in the list (0, 1, ...); the node an
  insert creates is "new". next / prev map a node to the node it points to
  (None = null)."""

  def __init__(self, values, mode):
    n = len(values)
    self.values = list(values)
    self.next = {i: (i + 1 if i < n - 1 else (0 if mode == "circular"
                                              else None))
                 for i in range(n)}
    self.prev = ({i: (i - 1 if i else None) for i in range(n)}
                 if mode == "double" else {})
    self.head = 0 if n else None
    self.tail = (n - 1 if n else None) if mode == "double" else None
    self.new = None        # {"value": v, "gap": position it goes to}
    self.ptr = {}          # pointer variable name -> node, e.g. prev -> 2
    self.gone = set()      # nodes cut out of the list (being deleted)
    self.marks = {}        # node -> color role
    self.loop = None       # (counter name, value, how many times)

  def val(self, node):
    if node is None:
      return "None"
    return self.new["value"] if node == "new" else self.values[node]

  def mark(self, node, role):
    """Color a node, but never over the node being deleted: it stays red
    while a pointer walks past (or onto) it."""
    if self.marks.get(node) != "delete":
      self.marks[node] = role

  def make_new(self, value, gap, name="new_node"):
    self.new = {"value": value, "gap": gap}
    self.next["new"] = None
    if self.prev or not self.values:
      self.prev["new"] = None
    self.ptr[name] = "new"
    self.marks["new"] = "new"

  def state(self, method, line, message, hot=(), count=None, kind=None):
    """A snapshot. hot: the pointer(s) this statement just set, as
    (node, "next" | "prev" | "head" | "tail")."""
    out = {"method": method, "line": line, "message": message,
           "marks": dict(self.marks),
           "scene": {"values": list(self.values),
                     "new": dict(self.new) if self.new else None,
                     "next": dict(self.next), "prev": dict(self.prev),
                     "head": self.head, "tail": self.tail,
                     "pointers": dict(self.ptr),
                     "gone": sorted(self.gone, key=str),
                     "hot": [tuple(h) for h in hot],
                     "loop": self.loop}}
    if count:
      out["count"] = count
    if kind:
      out["kind"] = kind
    return out


def _walk(sc, method, name, steps, start_line, loop_line, step_line,
          backward=False):
  """`name = head` (or tail), then `steps` times `name = name.next` (or
  .prev): the walking pointer moves one node per step, with the loop
  counter i shown as it counts."""
  start = sc.tail if backward else sc.head
  sc.ptr[name] = start
  sc.mark(start, "current")
  end = "tail" if backward else "head"
  yield sc.state(method, start_line,
                 f"{name} = {end}: {name} starts at {sc.val(start)}.",
                 count="Nodes visited")
  link = "prev" if backward else "next"
  for i in range(steps + 1):
    sc.loop = ("i", i, steps)
    if i == steps:
      done = ("the loop is done" if steps else
              "so the loop doesn't run at all")
      yield sc.state(method, loop_line,
                     f"i = {i} of {steps}: {done}; {name} is at "
                     f"{sc.val(sc.ptr[name])}.")
      break
    yield sc.state(method, loop_line,
                   f"i = {i} of {steps}: move {name} one node on.")
    sc.mark(sc.ptr[name], "visited")
    here = (sc.prev if backward else sc.next)[sc.ptr[name]]
    sc.ptr[name] = here
    sc.mark(here, "current")
    yield sc.state(method, step_line,
                   f"{name} = {name}.{link}: {name} moves to {sc.val(here)}.",
                   hot=[(name, "ptr")], count="Nodes visited")
  sc.loop = None


def _walk_to_tail(sc, method):
  """Circular lists: `tail = head`, then follow next until it points back
  to the head."""
  sc.ptr["tail"] = sc.head
  sc.mark(sc.head, "current")
  yield sc.state(method, "tail_head",
                 f"tail = head: start at {sc.val(sc.head)} and look for the "
                 "node that points back to the head.", count="Nodes visited")
  while True:
    t = sc.ptr["tail"]
    if sc.next[t] == sc.head:
      yield sc.state(method, "tail_loop",
                     f"tail.next is the head: {sc.val(t)} is the tail.")
      return
    yield sc.state(method, "tail_loop",
                   f"tail.next is {sc.val(sc.next[t])}, not the head: keep "
                   "going.")
    sc.mark(t, "visited")
    sc.ptr["tail"] = sc.next[t]
    sc.mark(sc.ptr["tail"], "current")
    yield sc.state(method, "advance_tail",
                   f"tail = tail.next: tail moves to {sc.val(sc.ptr['tail'])}.",
                   hot=[("tail", "ptr")], count="Nodes visited")


def _check(sc, method, ok_text):
  return sc.state(method, "check", f"Is the position valid? {ok_text}")


def insert_steps(lst, mode, pos, value):
  """Insert `value` at index `pos` (0 .. size), statement by statement."""
  n = lst.size
  sc = _Scene(lst.to_list(), mode)
  m = "insert"
  yield _check(sc, m, f"{pos} is between 0 and {n}, so yes.")
  sc.make_new(value, pos)
  yield sc.state(m, "create",
                 f"new_node = Node({value}): a new node is made. It isn't "
                 "linked to anything yet.")

  if mode == "single":
    yield sc.state(m, "if_head", f"position == 0? {_yes(pos == 0)}.")
    if pos == 0:
      sc.next["new"] = sc.head
      yield sc.state(m, "link_new_head",
                     f"new_node.next = head: the new node points to "
                     f"{sc.val(sc.head)}" + (", the old first node."
                                              if n else " (the list is empty)."),
                     hot=[("new", "next")])
      sc.head = "new"
      yield sc.state(m, "set_head",
                     "head = new_node: the new node is now the first node.",
                     hot=[(None, "head")])
    else:
      yield from _link_after_prev(sc, m, pos)

  elif mode == "double":
    yield sc.state(m, "if_empty", f"Is the list empty? {_yes(n == 0)}.")
    if n == 0:
      sc.head = sc.tail = "new"
      yield sc.state(m, "set_both", "head = tail = new_node: the only node "
                     "is both the first and the last.",
                     hot=[(None, "head"), (None, "tail")])
    else:
      yield sc.state(m, "if_head", f"position == 0? {_yes(pos == 0)}.")
      if pos == 0:
        sc.next["new"] = sc.head
        yield sc.state(m, "link_new_head", "new_node.next = head: the new "
                       f"node points forward to {sc.val(sc.head)}.",
                       hot=[("new", "next")])
        sc.prev[sc.head] = "new"
        yield sc.state(m, "head_prev", f"head.prev = new_node: "
                       f"{sc.val(sc.head)} points back to the new node.",
                       hot=[(sc.head, "prev")])
        sc.head = "new"
        yield sc.state(m, "set_head", "head = new_node: the new node is now "
                       "the first node.", hot=[(None, "head")])
      else:
        yield sc.state(m, "if_tail", f"position == size ({n})? "
                       f"{_yes(pos == n)}.")
        if pos == n:
          sc.prev["new"] = sc.tail
          yield sc.state(m, "new_prev_tail", "new_node.prev = tail: the new "
                         f"node points back to {sc.val(sc.tail)}.",
                         hot=[("new", "prev")])
          sc.next[sc.tail] = "new"
          yield sc.state(m, "tail_next", f"tail.next = new_node: "
                         f"{sc.val(sc.tail)} points forward to the new node.",
                         hot=[(sc.tail, "next")])
          sc.tail = "new"
          yield sc.state(m, "set_tail", "tail = new_node: the new node is "
                         "now the last node. No walking was needed.",
                         hot=[(None, "tail")])
        else:
          yield from _walk(sc, m, "current", pos, "cur_head", "loop_pos",
                           "advance_cur")
          c = sc.ptr["current"]
          before = sc.prev[c]
          sc.prev["new"] = before
          yield sc.state(m, "new_prev", "new_node.prev = current.prev: the "
                         f"new node points back to {sc.val(before)}.",
                         hot=[("new", "prev")])
          sc.next["new"] = c
          yield sc.state(m, "new_next", "new_node.next = current: the new "
                         f"node points forward to {sc.val(c)}.",
                         hot=[("new", "next")])
          sc.next[before] = "new"
          yield sc.state(m, "prev_next", "current.prev.next = new_node: "
                         f"{sc.val(before)} now points forward to the new "
                         "node.", hot=[(before, "next")])
          sc.prev[c] = "new"
          yield sc.state(m, "cur_prev", "current.prev = new_node: "
                         f"{sc.val(c)} now points back to the new node. "
                         "It is linked in both directions.",
                         hot=[(c, "prev")])

  else:   # circular
    yield sc.state(m, "if_empty", f"Is the list empty? {_yes(n == 0)}.")
    if n == 0:
      sc.next["new"] = "new"
      yield sc.state(m, "self_loop", "new_node.next = new_node: with one "
                     "node, the circle is the node pointing to itself.",
                     hot=[("new", "next")])
      sc.head = "new"
      yield sc.state(m, "set_head_empty", "head = new_node.",
                     hot=[(None, "head")])
    else:
      yield sc.state(m, "if_head", f"position == 0? {_yes(pos == 0)}.")
      if pos == 0:
        yield from _walk_to_tail(sc, m)
        t = sc.ptr["tail"]
        sc.next["new"] = sc.head
        yield sc.state(m, "link_new_head", "new_node.next = head: the new "
                       f"node points to {sc.val(sc.head)}.",
                       hot=[("new", "next")])
        sc.next[t] = "new"
        yield sc.state(m, "tail_next", f"tail.next = new_node: the tail "
                       f"({sc.val(t)}) now points to the new node, closing "
                       "the circle.", hot=[(t, "next")])
        sc.head = "new"
        yield sc.state(m, "set_head", "head = new_node: the new node is the "
                       "first node.", hot=[(None, "head")])
      else:
        yield from _link_after_prev(sc, m, pos)

  lst.insert(pos, value)
  yield {"method": m, "line": "size", "marks": {pos: "new"},
         "count": "Inserts",
         "message": f"size += 1: {value} is in at position {pos}. "
                    f"The list has {lst.size} node(s)."}


def _link_after_prev(sc, m, pos):
  """Walk prev to the node before `pos`, then link the new node in after
  it (singly and circular lists)."""
  yield from _walk(sc, m, "prev", pos - 1, "prev_head", "loop_prev",
                   "advance_prev")
  p = sc.ptr["prev"]
  after = sc.next[p]
  sc.next["new"] = after
  yield sc.state(m, "link_new", f"new_node.next = prev.next: the new node "
                 f"points to {sc.val(after)}, the node after prev. Now two "
                 "nodes point there.", hot=[("new", "next")])
  sc.next[p] = "new"
  yield sc.state(m, "link_prev", f"prev.next = new_node: {sc.val(p)} now "
                 "points to the new node instead, so the new node is in the "
                 "chain.", hot=[(p, "next")])


def _yes(flag):
  return "Yes" if flag else "No"


def delete_at_steps(lst, mode, pos, method="delete_at"):
  """Delete the node at index `pos` (0 .. size-1), statement by
  statement."""
  n = lst.size
  value = lst.get_at(pos)
  sc = _Scene(lst.to_list(), mode)
  m = method
  sc.marks[pos] = "delete"   # red from the start: this is the one that goes
  yield _check(sc, m, f"{pos} is between 0 and {n - 1}, so yes. The node at "
               f"position {pos} ({value}) is the one to delete.")

  def cut(node):
    sc.gone.add(node)
    sc.marks[node] = "delete"

  if mode == "single":
    yield sc.state(m, "if_head", f"position == 0? {_yes(pos == 0)}.")
    if pos == 0:
      old = sc.head
      sc.head = sc.next[old]
      cut(old)
      yield sc.state(m, "head_skip", f"head = head.next: the head moves to "
                     f"{sc.val(sc.head)}. Nothing points to {value} any "
                     "more.", hot=[(None, "head")])
    else:
      yield from _unlink_after_prev(sc, m, pos, cut)

  elif mode == "double":
    yield sc.state(m, "if_one", f"size == 1? {_yes(n == 1)}.")
    if n == 1:
      cut(0)
      sc.head = sc.tail = None
      yield sc.state(m, "clear_both", "head = tail = None: the list is now "
                     "empty.", hot=[(None, "head"), (None, "tail")])
    else:
      yield sc.state(m, "if_head", f"position == 0? {_yes(pos == 0)}.")
      if pos == 0:
        old = sc.head
        sc.head = sc.next[old]
        cut(old)
        yield sc.state(m, "head_next", f"head = head.next: the head moves to "
                       f"{sc.val(sc.head)}.", hot=[(None, "head")])
        sc.prev[sc.head] = None
        yield sc.state(m, "head_prev_none", f"head.prev = None: "
                       f"{sc.val(sc.head)} no longer points back to {value}.",
                       hot=[(sc.head, "prev")])
      else:
        yield sc.state(m, "if_last", f"position == size - 1? "
                       f"{_yes(pos == n - 1)}.")
        if pos == n - 1:
          old = sc.tail
          sc.tail = sc.prev[old]
          cut(old)
          yield sc.state(m, "tail_back", f"tail = tail.prev: the tail moves "
                         f"back to {sc.val(sc.tail)}.", hot=[(None, "tail")])
          sc.next[sc.tail] = None
          yield sc.state(m, "tail_next_none", f"tail.next = None: "
                         f"{sc.val(sc.tail)} no longer points to {value}.",
                         hot=[(sc.tail, "next")])
        else:
          yield from _walk(sc, m, "current", pos, "cur_head", "loop_pos",
                           "advance_cur")
          c = sc.ptr["current"]
          before, after = sc.prev[c], sc.next[c]
          sc.next[before] = after
          cut(c)
          yield sc.state(m, "bypass_next", "current.prev.next = current.next: "
                         f"{sc.val(before)} now points forward past {value}, "
                         f"to {sc.val(after)}.", hot=[(before, "next")])
          sc.prev[after] = before
          yield sc.state(m, "bypass_prev", "current.next.prev = current.prev: "
                         f"{sc.val(after)} now points back past {value}, to "
                         f"{sc.val(before)}. {value} is out of both chains.",
                         hot=[(after, "prev")])

  else:   # circular
    yield sc.state(m, "if_head", f"position == 0? {_yes(pos == 0)}.")
    if pos == 0:
      yield sc.state(m, "if_one", f"Is it the only node (head.next is head)? "
                     f"{_yes(n == 1)}.")
      if n == 1:
        cut(0)
        sc.head = None
        yield sc.state(m, "clear", "head = None: the list is now empty.",
                       hot=[(None, "head")])
      else:
        yield from _walk_to_tail(sc, m)
        t = sc.ptr["tail"]
        old = sc.head
        sc.next[t] = sc.next[old]
        yield sc.state(m, "tail_skip", f"tail.next = head.next: the tail "
                       f"({sc.val(t)}) now points past {value}, to "
                       f"{sc.val(sc.next[old])}.", hot=[(t, "next")])
        sc.head = sc.next[old]
        cut(old)
        yield sc.state(m, "head_next", f"head = head.next: the head moves to "
                       f"{sc.val(sc.head)}. {value} is out of the circle.",
                       hot=[(None, "head")])
    else:
      yield from _unlink_after_prev(sc, m, pos, cut)

  lst.delete_at(pos)
  yield {"method": m, "line": "size_dec", "marks": {}, "count": "Deletes",
         "message": f"size -= 1: {value} is gone from position {pos}. "
                    f"The list has {lst.size} node(s)."}


def _unlink_after_prev(sc, m, pos, cut):
  """Walk prev to the node before `pos`, then make it skip the target."""
  yield from _walk(sc, m, "prev", pos - 1, "prev_head", "loop_prev",
                   "advance_prev")
  p = sc.ptr["prev"]
  target = sc.next[p]
  sc.marks[target] = "delete"
  after = sc.next[target]
  sc.next[p] = after
  cut(target)
  yield sc.state(m, "unlink", f"prev.next = prev.next.next: {sc.val(p)} now "
                 f"points past {sc.val(target)}, straight to "
                 f"{sc.val(after)}. Nothing points to {sc.val(target)} any "
                 "more.", hot=[(p, "next")])


def _search(sc, mode, value, method="search_value"):
  """search_value's loop. Returns the index found, or -1."""
  m = method
  if mode == "circular":
    yield sc.state(m, "if_empty", "Is the list empty? No.")
  sc.ptr["current"] = sc.head
  sc.mark(sc.head, "current")
  yield sc.state(m, "cur_head", f"current = head: start at "
                 f"{sc.val(sc.head)}.", count="Nodes visited")
  if mode != "circular":
    yield sc.state(m, "index0", "index = 0.")
  n = len(sc.values)
  index = 0
  while True:
    cur = sc.ptr["current"]
    if mode == "circular":
      if index == n:
        break
      sc.loop = ("index", index, n)
      yield sc.state(m, "for_index", f"index = {index} (at most one full "
                     "circle).")
    else:
      sc.loop = ("index", index, None)
      if cur is None:
        yield sc.state(m, "while", "current is None: the end of the list.")
        break
      yield sc.state(m, "while", "current is not None: keep looking.")
    hit = sc.values[cur] == value
    yield sc.state(m, "compare", f"current.data == {value}? "
                   f"{sc.val(cur)}: {_yes(hit)}.")
    if hit:
      sc.marks[cur] = "found"
      sc.loop = None
      yield sc.state(m, "found", f"return index: found at position {index}.")
      return index
    sc.mark(cur, "visited")
    nxt = sc.next[cur]
    sc.ptr["current"] = nxt
    if nxt is not None and not (mode == "circular" and index == n - 1):
      sc.mark(nxt, "current")
    yield sc.state(m, "advance_cur", f"current = current.next: move to "
                   f"{sc.val(nxt)}.", hot=[("current", "ptr")],
                   count="Nodes visited" if nxt is not None else None)
    index += 1
    if mode != "circular":
      yield sc.state(m, "index_inc", f"index += 1: index = {index}.")
  sc.loop = None
  sc.ptr.pop("current", None)
  end = ("came back around to the head" if mode == "circular"
         else "reached None")
  yield sc.state(m, "not_found", f"return -1: {value} isn't in the list "
                 f"(checked all {n} node(s) and {end}).")
  return -1


def search_value_steps(lst, mode, value):
  """Find the first node holding `value`."""
  sc = _Scene(lst.to_list(), mode)
  idx = yield from _search(sc, mode, value)
  if idx == -1:
    yield {"method": "search_value", "line": "not_found", "marks": {},
           "count": "Not found", "kind": "error",
           "message": _not_found(lst, mode, value)}
  else:
    yield {"method": "search_value", "line": "found", "marks": {idx: "found"},
           "count": "Found", "message": f"Found {value} at position {idx}."}


def delete_value_steps(lst, mode, value):
  """Delete the first node holding `value`: search, then delete_at."""
  sc = _Scene(lst.to_list(), mode)
  m = "delete_value"
  yield sc.state(m, "dv_search", f"index = search_value({value}): first, "
                 "find it.")
  idx = yield from _search(sc, mode, value)
  if idx != -1:
    sc.marks[idx] = "delete"   # found: this is the node delete_at removes
  yield sc.state(m, "dv_check", f"index == -1? {_yes(idx == -1)}."
                 + (f" {value} is at position {idx}, so delete it."
                    if idx != -1 else ""))
  if idx == -1:
    yield {"method": m, "line": "dv_check", "marks": {},
           "count": "Not found", "kind": "error",
           "message": _not_found(lst, mode, value)}
    return
  yield sc.state(m, "dv_delete", f"delete_at({idx}): delete the node at "
                 f"position {idx}.")
  yield from delete_at_steps(lst, mode, idx)
  yield {"method": m, "line": "dv_true", "marks": {},
         "message": f"return True: deleted {value} (it was at position "
                    f"{idx}). The list has {lst.size} node(s)."}


def get_at_steps(lst, mode, pos):
  """Read the value at index `pos`."""
  n = lst.size
  sc = _Scene(lst.to_list(), mode)
  m = "get_at"
  yield _check(sc, m, f"{pos} is between 0 and {n - 1}, so yes.")
  if mode == "double":
    front = pos < n // 2
    yield sc.state(m, "if_half", f"position < size // 2 ({n // 2})? "
                   f"{_yes(front)}: start from the "
                   f"{'head' if front else 'tail'}.")
    if front:
      yield from _walk(sc, m, "current", pos, "cur_head", "loop_pos",
                       "advance_cur")
    else:
      yield from _walk(sc, m, "current", n - 1 - pos, "cur_tail", "loop_back",
                       "advance_back", backward=True)
  else:
    yield from _walk(sc, m, "current", pos, "cur_head", "loop_pos",
                     "advance_cur")
  sc.marks[sc.ptr["current"]] = "found"
  yield {"method": m, "line": "return_data", "marks": {pos: "found"},
         "count": "Found",
         "message": f"return current.data: position {pos} holds "
                    f"{lst.get_at(pos)}."}


def traverse_steps(lst, mode):
  """Visit every node once, from the head (what Play does when no
  operation was picked). The list doesn't change."""
  n = lst.size
  sc = _Scene(lst.to_list(), mode)
  m = "to_list"
  if n == 0:
    yield {"method": m, "line": "cur_head", "marks": {},
           "message": "The list is empty (head = None), so there is nothing "
                      "to traverse. Insert a node first."}
    return
  yield sc.state(m, "result_init", "Start the traversal at the head.")
  sc.ptr["current"] = sc.head
  sc.marks[sc.head] = "current"
  yield sc.state(m, "cur_head", f"current = head: start at "
                 f"{sc.val(sc.head)}.", count="Nodes visited")
  seen = []
  for i in range(n + (0 if mode == "circular" else 1)):
    cur = sc.ptr["current"]
    if mode == "circular":
      sc.loop = ("i", i, n)
      yield sc.state(m, "for_size", f"i = {i} of {n}: one full circle is "
                     f"{n} node(s).")
    elif cur is None:
      yield sc.state(m, "while", "current is None: the end of the list.")
      break
    else:
      yield sc.state(m, "while", "current is not None: keep going.")
    seen.append(sc.values[cur])
    yield sc.state(m, "visit", f"Visit {sc.val(cur)}. So far: "
                   f"{' -> '.join(map(str, seen))}.")
    sc.marks[cur] = "visited"
    nxt = sc.next[cur]
    sc.ptr["current"] = nxt
    if nxt is not None and len(seen) < n:
      sc.marks[nxt] = "current"
    yield sc.state(m, "advance_cur", f"current = current.next: move to "
                   f"{sc.val(nxt)}.", hot=[("current", "ptr")],
                   count="Nodes visited" if nxt is not None and len(seen) < n
                   else None)
  if mode == "circular":
    sc.loop = ("i", n, n)
    yield sc.state(m, "for_size", f"i = {n} of {n}: back at the head, so "
                   "the loop ends.")
  sc.loop = None
  sc.ptr.pop("current", None)
  values = " -> ".join(map(str, lst.to_list()))
  end = ("back at the head, so it stops" if mode == "circular"
         else "next is None, so it stops")
  yield {"method": m, "line": "return_result",
         "marks": {i: "visited" for i in range(n)},
         "message": f"Traversal done: visited all {n} node(s) ({values}); "
                    f"{end}."}


def _not_found(lst, mode, value):
  end = ("came back around to the head" if mode == "circular"
         else "reached None at the end of the list")
  return f"{value} was not found: checked all {lst.size} node(s) and {end}."


# ---------------------------------------------------------------------
#  Which code line each step is on
# ---------------------------------------------------------------------
# A step names its statement with a key ("create", "link_prev", ...). These
# patterns find that statement in any language's listing, inside the method
# that is running. A key listed in _AFTER is searched for after another
# statement, where the same text appears in two branches (e.g. head =
# new_node in the empty-list branch and in the new-head branch).
_A = r"\s*(?:=|<-)\s*"          # assignment: = or <-
_D = r"(?:\.|->)"                # member access: . or ->
_NEW = r"new_?[nN]ode"
_NULL = r"(?:None|NULL|nullptr|null)"
_OWN = r"(?:self\.|list->)?"     # self.head, list->head or head
_LINE_PATTERNS = {
    "check": r"position\s*<\s*0|not 0 <= position",
    "create": _NEW + _A + r"(?:new\b|calloc|\w*Node\()",
    "if_head": r"\b(?:el)?if\b.*position\s*==?\s*0\b",   # if / elif
    "if_empty": r"head\s*(?:is|==|=)\s*" + _NULL,
    "if_one": r"size\s*==?\s*1\b|(?:head|target)" + _D + r"next\s*(?:is|==|=)\s*"
              + _OWN + r"(?:head|target)\b",
    "if_tail": r"position\s*==?\s*" + _OWN + r"size\b(?!\s*-)",
    "if_last": r"position\s*==?\s*" + _OWN + r"size\s*-\s*1",
    "if_half": r"position\s*<\s*" + _OWN + r"size\s*(?://|/|div)\s*2",
    "link_new_head": _NEW + _D + "next" + _A + _OWN + r"head\b",
    "set_head": r"^" + _OWN + "head" + _A + _NEW + r";?$",
    "set_head_empty": r"^" + _OWN + "head" + _A + _NEW + r";?$",
    "set_both": r"head" + _A + _OWN + "tail" + _A + _NEW + r"|^head <- new_node$",
    "head_prev": _OWN + "head" + _D + "prev" + _A + _NEW,
    "new_prev_tail": _NEW + _D + "prev" + _A + _OWN + r"tail\b",
    "tail_next": r"tail" + _D + "next" + _A + _NEW,
    "set_tail": r"^" + _OWN + "tail" + _A + _NEW + r";?$",
    "self_loop": _NEW + _D + "next" + _A + _NEW,
    "prev_head": r"\bprev" + _A + _OWN + r"head;?$",
    "loop_prev": r"position - 1",
    "advance_prev": r"\bprev" + _A + r"prev" + _D + r"next;?$",
    "link_new": _NEW + _D + "next" + _A + r"prev" + _D + "next",
    "link_prev": r"\bprev" + _D + "next" + _A + _NEW,
    "cur_head": r"\b(?:current|target)" + _A + _OWN + r"head;?$",
    "cur_tail": r"\bcurrent" + _A + _OWN + r"tail;?$",
    "loop_pos": r"range\(position\)|i < position;|repeat position times",
    "loop_back": r"size - 1 - position",
    "advance_cur": r"\b(?:current|target)" + _A + r"(?:current|target)" + _D
                   + r"next;?$",
    "advance_back": r"\bcurrent" + _A + r"current" + _D + r"prev;?$",
    "new_prev": _NEW + _D + "prev" + _A + r"current" + _D + "prev",
    "new_next": _NEW + _D + "next" + _A + r"current;?$",
    "prev_next": r"current" + _D + "prev" + _D + "next" + _A + _NEW,
    "cur_prev": r"^current" + _D + "prev" + _A + _NEW,
    "tail_head": r"\btail" + _A + _OWN + r"head;?$",
    "tail_loop": r"while.*tail" + _D + "next",
    "advance_tail": r"\btail" + _A + r"tail" + _D + r"next;?$",
    "size": r"size\s*\+=|size\+\+|size <- size \+ 1",
    "size_dec": r"size\s*-=|size--|size <- size - 1",
    "head_skip": _OWN + "head" + _A + r"(?:" + _OWN + "head|target)" + _D
                 + r"next;?$",
    "head_next": _OWN + "head" + _A + r"(?:" + _OWN + "head|target)" + _D
                 + r"next;?$",
    "head_prev_none": r"head" + _D + "prev" + _A + _NULL,
    "tail_back": _OWN + "tail" + _A + r"(?:" + _OWN + "tail|target)" + _D
                 + r"prev;?$",
    "tail_next_none": r"tail" + _D + "next" + _A + _NULL,
    "clear_both": r"head" + _A + _OWN + "tail" + _A + _NULL
                  + r"|^head <- null$",
    "clear": r"^" + _OWN + "head" + _A + _NULL + r";?$",
    "bypass_next": r"(?:current|target)" + _D + "prev" + _D + "next" + _A
                   + r"(?:current|target)" + _D + "next",
    "bypass_prev": r"(?:current|target)" + _D + "next" + _D + "prev" + _A
                   + r"(?:current|target)" + _D + "prev",
    "unlink": r"\bprev" + _D + "next" + _A + r"(?:prev" + _D + "next" + _D
              + "next|target" + _D + "next)",
    "tail_skip": r"tail" + _D + "next" + _A + _OWN + "head" + _D + "next",
    "index0": r"\bindex" + _A + r"0\b",
    "for_index": r"\bfor\b.*\bindex\b",
    "while": r"while.*current",
    "compare": r"current" + _D + r"data\s*==?\s*data",
    "found": r"return index",
    "index_inc": r"index\s*\+=|index\+\+|index <- index \+ 1",
    "not_found": r"return -1",
    "return_data": r"return current" + _D + "data|out = current->data",
    "dv_search": r"\bindex" + _A + r".*search_?[vV]alue",
    "dv_check": r"index\s*==?\s*-1",
    "dv_delete": r"delete_?[aA]t\(",
    "dv_true": r"return [Tt]rue",
    "result_init": r"result\s*=\s*\[\]",
    "for_size": r"range\(self\.size\)|i < " + _OWN + r"size;|repeat size times",
    "visit": r"result\.append|cout|printf|System\.out|visit ",
    "return_result": r"return result",
}
_AFTER = {   # key: the statement(s) it comes after (same text elsewhere)
    "set_head": ("if_head",), "set_head_empty": ("if_empty",),
    "set_both": ("if_empty",), "set_tail": ("if_tail",),
    "clear_both": ("if_one",), "clear": ("if_one",),
    "cur_head": ("if_tail", "if_last"), "not_found": ("advance_cur",),
    "head_next": ("if_head",),
}
# Statements that only some languages write out (e.g. Python's result = []
# in to_list): elsewhere the step simply shows no line.
OPTIONAL_LINES = {"result_init", "return_result"}


def code_line(mode, language, method, key):
  """The 1-based line of statement `key` of `method` in this listing, or
  None. See _LINE_PATTERNS."""
  return _code_line(mode, language, method, key)


@functools.lru_cache(maxsize=None)
def _code_line(mode, language, method, key):
  text, ranges = code_for(mode, language)
  if method not in ranges or key not in _LINE_PATTERNS:
    return None
  lines = text.split("\n")
  first, last = ranges[method]

  mark = COMMENT_MARK[language]   # (Python's // is division, not a comment)

  def find(pattern, start):
    for number in range(start, last + 1):
      if re.search(pattern, lines[number - 1].split(mark)[0].strip()):
        return number
    return None

  start = first + 1
  for anchor in _AFTER.get(key, ()):
    found = find(_LINE_PATTERNS[anchor], start)
    if found:
      start = found + 1
      break
  return find(_LINE_PATTERNS[key], start) or find(_LINE_PATTERNS[key],
                                                  first + 1)


# ---------------------------------------------------------------------
#  Learning extras (the strip under the drawing)
# ---------------------------------------------------------------------
# A step with "count": name adds one to that counter. Going back a step
# replays the operations, so the counts always match what is on screen.
COUNTERS = ["Nodes visited", "Inserts", "Deletes", "Found", "Not found"]

# Method -> the label shown in the complexity strip.
OPERATION = {"insert": "Insert", "delete_at": "Delete", "delete_value": "Delete",
             "search_value": "Search", "get_at": "Access",
             "to_list": "Traverse"}

# (method, mode) -> why. A mode of None means "every list type".
WHY = {
    ("insert", "single"): "Insert walks to the node before the position: O(n). "
                          "At the head it is O(1), because no walking is needed.",
    ("insert", "double"): "O(n) in the middle, but O(1) at the head or the tail: "
                          "the list keeps a tail pointer.",
    ("insert", "circular"): "O(n): even inserting at the head walks all the way "
                            "to the tail, so the tail can point back to the new head.",
    ("delete_at", "single"): "Delete walks to the node before the target: O(n). "
                             "Deleting the head is O(1).",
    ("delete_at", "double"): "O(n) in the middle, O(1) at the head or the tail "
                             "(prev pointers plus a tail pointer).",
    ("delete_at", "circular"): "O(n): deleting the head walks to the tail to "
                               "re-link the circle.",
    ("delete_value", None): "Delete by value is O(n): it has to search for the "
                            "value first, one node at a time.",
    ("search_value", None): "Search is O(n): a linked list has no index, so it "
                            "checks the nodes one by one from the head.",
    ("get_at", "single"): "Access is O(n): it follows next pointers from the head, "
                          "unlike an array's O(1) index.",
    ("get_at", "double"): "Access is O(n), but a doubly linked list starts from "
                          "whichever end is closer, so at most n/2 steps.",
    ("get_at", "circular"): "Access is O(n): it follows next pointers from the "
                            "head, unlike an array's O(1) index.",
    ("to_list", None): "Traversal is O(n): it visits each of the n nodes once, "
                       "following next pointers from the head.",
    ("to_list", "circular"): "Traversal is O(n): it visits each node once. A "
                             "circular list never reaches None, so it counts "
                             "size nodes (one full circle) and stops.",
}
# "About this list type" (the (i) card), one per mode.
ABOUT = {
    "single": dict(
        title="Singly Linked List",
        summary="A chain of nodes. Each node holds its data and a pointer, "
                "next, to the following node. The list only keeps a head "
                "pointer, and the last node's next is None.",
        steps=[
            "Traverse: start at head and follow next until it is None.",
            "Insert at position p: walk to node p - 1, point the new node at "
            "its next, then point node p - 1 at the new node. At the head no "
            "walking is needed.",
            "Delete at position p: walk to node p - 1 and set its next to "
            "next.next, so the target node is skipped.",
            "Search: check the nodes one by one, starting at the head.",
        ],
        example="head -> 7 -> 2 -> 9 -> None\n"
                "insert 5 at position 1:\n"
                "  new.next = node7.next      (5 -> 2)\n"
                "  node7.next = new           (7 -> 5)\n"
                "head -> 7 -> 5 -> 2 -> 9 -> None",
        use="When you often add or remove at the front (stacks, undo "
            "history), or don't know the size in advance. An array is "
            "better when you need fast access by index.",
        tips=[
            "Re-link in the right order: set new.next first, or the rest of "
            "the list is lost.",
            "There is no way back: to delete a node you need the node before "
            "it.",
            "Reaching position i takes i steps (O(n)), not O(1) like an "
            "array.",
        ],
    ),
    "double": dict(
        title="Doubly Linked List",
        summary="Like a singly linked list, but every node also points back to "
                "the node before it (prev), and the list keeps both a head and "
                "a tail. You can walk it in both directions.",
        steps=[
            "Traverse forward with next from head, or backward with prev "
            "from tail.",
            "Insert or delete at the head or the tail: O(1), no walking "
            "needed.",
            "Insert in the middle: point the new node at both neighbours, "
            "then point both neighbours at it (4 pointer changes).",
            "Access by position: walk from whichever end is closer.",
        ],
        example="None <- 7 <-> 2 <-> 9 -> None\n"
                "delete 2:\n"
                "  node7.next = node9\n"
                "  node9.prev = node7\n"
                "None <- 7 <-> 9 -> None",
        use="When you move both ways or remove nodes you already hold: "
            "browser back / forward history, music players, LRU caches and "
            "text editors.",
        tips=[
            "Every change has to fix next AND prev: forgetting prev is the "
            "classic bug.",
            "Uses more memory: one extra pointer per node.",
            "Keep head and tail right for the empty and one-node cases.",
        ],
    ),
    "circular": dict(
        title="Circular Linked List",
        summary="A singly linked list whose last node points back to the "
                "head instead of None, so the nodes form a loop.",
        steps=[
            "Traverse: follow next for size nodes (or until you are back at "
            "the head). There is no None to stop at.",
            "Insert at the head: the tail must point to the new head, so walk "
            "to the tail first (unless you keep a tail pointer).",
            "Delete the head: re-link the tail to the new head the same way.",
            "With one node, it points to itself.",
        ],
        example="head -> 7 -> 2 -> 9 -> (back to 7)\n"
                "insert 5 at the head:\n"
                "  new.next = node7,  node9.next = new,  head = new\n"
                "head -> 5 -> 7 -> 2 -> 9 -> (back to 5)",
        use="Things that go round and round: round-robin CPU scheduling, "
            "turns in a game, a playlist on repeat, circular buffers.",
        tips=[
            "A loop that waits for None never ends: count size nodes or stop "
            "at the head.",
            "Keeping a tail pointer (tail.next is the head) makes inserting "
            "at both ends O(1).",
            "Empty means head = None; a one-node list points to itself.",
        ],
    ),
}

OVERVIEW = ("Linked lists make links cheap but finding things slow: changing the "
            "links at a node you already hold is O(1), but reaching a position "
            "or a value takes O(n) steps from the head. Space is O(n).")


def empty_counts():
  return {name: 0 for name in COUNTERS}


def count_step(counts, state):
  """Add one to the counter this step names, if any."""
  name = state.get("count")
  if name in counts:
    counts[name] += 1


def complexity_rows():
  return [("Traverse", "O(n)"), ("Insert", "O(n)"), ("Delete", "O(n)"),
          ("Search", "O(n)"), ("Access", "O(n)"), ("Space", "O(n)")]


def why(method, mode):
  """The note for this operation on this list type (or the overview)."""
  return WHY.get((method, mode)) or WHY.get((method, None)) or OVERVIEW
