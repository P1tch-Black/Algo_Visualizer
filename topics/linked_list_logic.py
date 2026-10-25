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
         "count":  the counter this step adds one to (optional; see COUNTERS)}
    The list itself is only changed at the right step, so stopping an
    operation half way leaves the list as it was.
"""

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
METHODS = ("insert", "delete_at", "delete_value", "search_value", "get_at")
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

# ------------------------------------------------------------------------- C
_C_HEAD_SINGLE = """typedef struct Node {
    int data;
    struct Node *next;
} Node;

typedef struct {
    Node *head;
    int size;
} {L};"""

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
        "double": """typedef struct DoublyNode {
    int data;
    struct DoublyNode *prev;
    struct DoublyNode *next;
} DoublyNode;

typedef struct {
    DoublyNode *head;
    DoublyNode *tail;
    int size;
} {L};""",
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
def _walk(lst, method, path, purpose):
    """Visit the node indices in `path` one by one."""
    values = lst.to_list()
    for k, idx in enumerate(path):
        marks = {i: "visited" for i in path[:k]}
        marks[idx] = "current"
        yield {"method": method, "marks": marks, "count": "Nodes visited",
               "message": f"{purpose}  Now at position {idx} (value {values[idx]})."}


def _not_found(lst, mode, value):
    end = ("came back around to the head" if mode == "circular"
           else "reached None at the end of the list")
    return f"{value} was not found: checked all {lst.size} node(s) and {end}."


def insert_steps(lst, mode, pos, value):
    """Insert `value` at index `pos` (0 .. size)."""
    n = lst.size
    if n == 0:
        path = []
        intro = ("The list is empty, so the new node becomes the head"
                 + (" and points to itself." if mode == "circular" else "."))
    elif mode == "single":
        if pos == 0:
            path = []
            intro = "Inserting at the head: new_node.next = head, then head = new_node."
        else:
            path = list(range(pos))
            intro = f"Walking to the node at position {pos - 1} (the one before the new node)."
    elif mode == "double":
        if pos == 0:
            path = [0]
            intro = "Inserting at the head: new_node.next = head, head.prev = new_node."
        elif pos == n:
            path = [n - 1]
            intro = "Inserting at the end: the tail pointer gives direct access, no walking."
        else:
            path = list(range(pos + 1))
            intro = f"Walking to the node currently at position {pos}."
    else:  # circular
        if pos == 0:
            path = list(range(n))
            intro = "Inserting at the head: walking to the tail so it can point to the new head."
        else:
            path = list(range(pos))
            intro = f"Walking to the node at position {pos - 1} (the one before the new node)."
    yield {"method": "insert", "marks": {}, "message": intro}
    yield from _walk(lst, "insert", path, "Walking...")
    lst.insert(pos, value)
    yield {"method": "insert", "marks": {pos: "new"}, "count": "Inserts",
           "message": f"Inserted {value} at position {pos}. List size is now {lst.size}."}


def _delete_path(mode, pos, n):
    if mode == "single":
        return [0] if pos == 0 else list(range(pos + 1))
    if mode == "double":
        if pos == 0:
            return [0]
        if pos == n - 1:
            return [n - 1]
        return list(range(pos + 1))
    if pos == 0 and n > 1:  # circular: the tail must be found first
        return list(range(n))
    return list(range(pos + 1))


def delete_at_steps(lst, mode, pos):
    """Delete the node at index `pos` (0 .. size-1)."""
    value = lst.get_at(pos)
    yield {"method": "delete_at", "marks": {},
           "message": f"Walking to position {pos} to delete it."}
    yield from _walk(lst, "delete_at", _delete_path(mode, pos, lst.size),
                     f"Looking for position {pos}.")
    yield {"method": "delete_at", "marks": {pos: "delete"},
           "message": f"Unlinking the node at position {pos} (value {value})."}
    lst.delete_at(pos)
    yield {"method": "delete_at", "marks": {}, "count": "Deletes",
           "message": f"Deleted the node at position {pos}. List size is now {lst.size}."}


def delete_value_steps(lst, mode, value):
    """Delete the first node holding `value`."""
    idx = lst.search_value(value)
    yield {"method": "delete_value", "marks": {},
           "message": f"Searching for {value} to delete it."}
    if idx == -1:
        yield from _walk(lst, "delete_value", list(range(lst.size)),
                         f"Looking for {value}.")
        yield {"method": "delete_value", "marks": {}, "count": "Not found",
               "message": _not_found(lst, mode, value)}
        return
    yield from _walk(lst, "delete_value", list(range(idx + 1)),
                     f"Looking for {value}.")
    yield {"method": "delete_value", "marks": {idx: "delete"},
           "message": f"Found {value} at position {idx}. Unlinking it."}
    lst.delete_value(value)
    yield {"method": "delete_value", "marks": {}, "count": "Deletes",
           "message": f"Deleted {value} (it was at position {idx}). List size is now {lst.size}."}


def search_value_steps(lst, mode, value):
    """Find the first node holding `value`."""
    idx = lst.search_value(value)
    yield {"method": "search_value", "marks": {},
           "message": f"Searching for {value}, starting at the head."}
    if idx == -1:
        yield from _walk(lst, "search_value", list(range(lst.size)),
                         f"Looking for {value}.")
        yield {"method": "search_value", "marks": {}, "count": "Not found",
               "message": _not_found(lst, mode, value)}
        return
    yield from _walk(lst, "search_value", list(range(idx + 1)),
                     f"Looking for {value}.")
    yield {"method": "search_value", "marks": {idx: "found"}, "count": "Found",
           "message": f"Found {value} at position {idx}."}


def get_at_steps(lst, mode, pos):
    """Read the value at index `pos`."""
    n = lst.size
    if mode == "double" and pos >= n // 2:
        path = list(range(n - 1, pos - 1, -1))
        intro = f"Position {pos} is closer to the tail: walking backwards with prev."
    else:
        path = list(range(pos + 1))
        intro = f"Walking to position {pos}."
    yield {"method": "get_at", "marks": {}, "message": intro}
    yield from _walk(lst, "get_at", path, f"Looking for position {pos}.")
    yield {"method": "get_at", "marks": {pos: "found"}, "count": "Found",
           "message": f"Position {pos} holds the value {lst.get_at(pos)}."}


def describe(lst, mode):
    """One-line text version of the list, e.g. head -> 3 -> 9 -> None."""
    nodes = lst.to_list()
    body = " -> ".join(map(str, nodes))
    if mode == "single":
        return "head -> " + (body + " -> None" if nodes else "None")
    if mode == "double":
        return "None <-> " + (" <-> ".join(map(str, nodes)) + " <-> None"
                              if nodes else "None")
    return "head -> " + (body + f" -> (back to {nodes[0]})" if nodes else "None")


# ---------------------------------------------------------------------
#  Learning extras (the strip under the drawing)
# ---------------------------------------------------------------------
# A step with "count": name adds one to that counter. Going back a step
# replays the operations, so the counts always match what is on screen.
COUNTERS = ["Nodes visited", "Inserts", "Deletes", "Found", "Not found"]

# Method -> the label shown in the complexity strip.
OPERATION = {"insert": "Insert", "delete_at": "Delete", "delete_value": "Delete",
             "search_value": "Search", "get_at": "Access"}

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
    return [("Insert", "O(n)"), ("Delete", "O(n)"), ("Search", "O(n)"),
            ("Access", "O(n)"), ("Space", "O(n)")]


def why(method, mode):
    """The note for this operation on this list type (or the overview)."""
    return WHY.get((method, mode)) or WHY.get((method, None)) or OVERVIEW
