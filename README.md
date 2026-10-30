# AlgoLens — Algo_Visualizer

> **DSA Final Project** · An interactive data structures and algorithms visualizer, built with Python and [Flet](https://flet.dev).

AlgoLens lets you watch algorithms run one step at a time. Each step is drawn on screen while the matching line of code lights up beside it, so you can see *what* the algorithm does and *why*. The app has a soft, neomorphic design in maroon and cream, with a dark mode.

---

## ✨ Features

- **Animated splash screen:** the logo pops in and the ribbon unfolds while the topics load behind it.
- **Step-by-step playback:** one Play/Pause button (like a music player), plus Step, Step back and Reset, with a speed slider.
- **Live code panel:** the current line is highlighted as the algorithm runs. Switch between **Pseudocode, C, C++, Java and Python**, and zoom the code from 80% to 160%.
- **Learning strip:** live counters (comparisons, swaps, edges checked…) and the time and space complexity of each algorithm, with a short note on why.
- **Resizable layout:** drag the divider between the drawing and the code panel; double-click it to reset.
- **Your own input:** type your own values or generate random ones.
- **Light and dark themes:** switch with one click.
- **Collapsible sidebar:** hover to see the icons, click the logo to pin the full menu.
- **Remembers your setup:** theme, last page, speed and code language are saved between sessions.
- **About page:** the project, our adviser, and a Meet the Team section with photos.

## 📚 Topics Covered

| Topic | What you can do |
|---|---|
| **Sorting** | Bubble, Selection, Insertion, Merge, Counting, Radix and Quick Sort, with count/output panels for Counting and Radix |
| **Linked List** | Singly, Doubly and Circular lists: insert, delete and search by value or position |
| **Stacks** | Push, Pop, Peek and Clear on a fixed-size stack |
| **Queues** | Enqueue, Dequeue, Peek and Clear, with an adjustable capacity |
| **Trees** | Build a Binary Search Tree and run Pre-order, In-order and Post-order traversals |
| **Graphs** | Dijkstra's shortest paths, plus Prim's and Kruskal's minimum spanning trees, on one weighted graph |

## ⌨️ Keyboard Shortcuts

On the topic pages (ignored while typing in a text box, except the code zoom keys):

| Key | Action |
|---|---|
| `Space` | Play / pause |
| `→` | Next step |
| `←` | Step back |
| `R` | Reset |
| `Enter` | Run the main action of a text box (Push, Insert, Create…) |
| `Ctrl` + `+` / `Ctrl` + `−` | Bigger / smaller code (`Ctrl` + `0` resets) |
| `?` or `F1` | Open the help card |
| `Esc` | Close the help card |

## 🚀 Getting Started

### Requirements
- Python 3.10 or newer
- Flet

### Install and run
```bash
git clone https://github.com/P1tch-Black/Algo_Visualizer.git
cd Algo_Visualizer
pip install flet
python main.py
```

On macOS, use `pip3` and `python3`.

## 🗂️ Project Structure

```
Algo_Visualizer/
├── main.py              # App window, sidebar, page navigation, keyboard shortcuts
├── splash.py            # Animated splash (loading) screen
├── home_page.py         # Welcome screen with topic cards
├── about_page.py        # About page, Meet the Team and the help card
├── neo_ui.py            # Neomorphic UI components (cards, buttons, sliders…)
├── theme.py             # Light/dark palettes and the theme switch
├── Images/              # Logo, app icon and splash picture
│   └── about/           # Team photo and member photos
├── docs/                # Research paper and project documentation
└── topics/
    ├── __init__.py      # List of topics shown in the sidebar
    ├── code_panel.py    # Shared live code panel
    ├── sorting.py       + sorting_logic.py
    ├── linked_list.py   + linked_list_logic.py
    ├── stacks.py        + stacks_logic.py
    ├── queues.py        + queues_logic.py
    ├── trees.py         + trees_logic.py
    └── graphs.py        + dijkstra_logic.py, graphs_logic.py
```

Each topic has two files. The `*_logic.py` file holds the algorithm and produces one step at a time. The matching page file draws those steps and wires up the controls. Graphs has two logic files: `dijkstra_logic.py` for shortest paths and `graphs_logic.py` for Prim's and Kruskal's.

### Adding a new topic
1. Create `topics/your_topic_logic.py`, with a generator that `yield`s each step.
2. Create `topics/your_topic.py`, with `NAME`, `ICON`, `CONFIG` and a `build(page)` function.
3. Add it to the `TOPICS` list in `topics/__init__.py`.

## 📄 Documentation

Our research paper and project documentation are in the [`docs`](docs/) folder.

## 👥 Team

**Adviser:** Engr. Godofredo L. Jipus Jr.

| Name | Role |
|---|---|
| **Dave John T. Ferras** | Project Lead · Lead Frontend Developer, UI/UX Design & Integration |
| **Vensiel A. Rabaya** | Brand Identity Designer · Logo, App Icon & Visual Identity |
| **Dyanna Rose O. Laurencio** | Frontend Developer · Splash Screen Design & Animation |
| **Eleija A. Ganal** | Backend Lead · Sorting Algorithms & Queue Operations |
| **Alexa Thea S. Deleña** | Backend Developer · Linear Data Structures (Linked List & Stacks) |
| **Ralph Vincent F. Fuerzas** | Backend Developer · Graph & Tree Algorithms (Dijkstra's, Prim's, Kruskal's & Traversals) |
| **Drew Justin A. Bantan** | QA Lead · Functional Testing & Quality Control |
| **Rud Christian P. Tiu** | QA / QC Tester · Functional Testing & Quality Control |
| **Aron R. Jorda** | QA / QC Tester · Functional Testing & Quality Control |
| **Missie B. Tulo** | Documentation Lead · Research Paper & Project Documentation |

## ⚖️ License

Released under the [MIT License](LICENSE).

---

<sub>Made for our Data Structures and Algorithms course · BSCpE 2-1 · S.Y. 2026–2027.</sub>
