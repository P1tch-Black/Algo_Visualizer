# AlgoLens — Algo_Visualizer

> **DSA Final Project** · An interactive data structures and algorithms visualizer, built with Python and [Flet](https://flet.dev).

AlgoLens lets you watch algorithms run one step at a time. Each step is drawn on screen while the matching line of code lights up beside it, so you can see *what* the algorithm does and *why*. The app has a soft, neomorphic design in maroon and cream, with a dark mode.

---

## ✨ Features

- **Step-by-step playback:** Play, Pause, Step and Reset buttons, with a speed slider.
- **Live code panel:** the current line is highlighted as the algorithm runs. Switch between **Pseudocode, C, C++, Java and Python**.
- **Resizable layout:** drag the divider between the drawing and the code panel; double-click it to reset.
- **Your own input:** type your own values or generate random ones.
- **Light and dark themes:** switch with one click.
- **Collapsible sidebar:** hover to see the icons, click the logo to pin the full menu.

## 📚 Topics Covered

| Topic | What you can do |
|---|---|
| **Sorting** | Bubble, Selection, Insertion, Merge, Counting, Radix and Quick Sort, with count/output panels for Counting and Radix |
| **Linked List** | Singly, Doubly and Circular lists: insert, delete and search by value or position |
| **Stacks** | Push, Pop, Peek and Clear on a fixed-size stack |
| **Queues** | Enqueue, Dequeue, Peek and Clear, with an adjustable capacity |
| **Trees** | Build a Binary Search Tree and run Pre-order, In-order and Post-order traversals |
| **Dijkstra's** | Find shortest paths on preset or random weighted graphs, with a live distance table |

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

## 🗂️ Project Structure

```
Algo_Visualizer/
├── main.py              # App window, sidebar, page navigation
├── home_page.py         # Welcome screen with topic cards
├── neo_ui.py            # Neomorphic UI components (cards, buttons, sliders…)
├── theme.py             # Light/dark palettes and the theme switch
├── Images/              # Logo and app icon
└── topics/
    ├── __init__.py      # List of topics shown in the sidebar
    ├── code_panel.py    # Shared live code panel
    ├── sorting.py       + sorting_logic.py
    ├── linked_list.py   + linked_list_logic.py
    ├── stacks.py        + stacks_logic.py
    ├── queues.py        + queues_logic.py
    ├── trees.py         + trees_logic.py
    └── dijkstra.py      + dijkstra_logic.py
```

Each topic has two files. The `*_logic.py` file holds the algorithm and produces one step at a time. The matching page file draws those steps and wires up the controls.

### Adding a new topic
1. Create `topics/your_topic_logic.py`, with a generator that `yield`s each step.
2. Create `topics/your_topic.py`, with `NAME`, `ICON`, `CONFIG` and a `build(page)` function.
3. Add it to the `TOPICS` list in `topics/__init__.py`.

## 👥 Team

| Name | Role |
|---|---|
| **Dave John Ferras** | Lead Frontend Developer · UI/UX Design & Integration |
| **Vensiel Rabaya** | Frontend Developer · Brand Identity & Splash Screen Design |
| **Dyanna Rose Laurencio** | Frontend Developer · Brand Identity & Splash Screen Design |
| **Alexa Thea Delana** | Backend Developer · Linear Data Structures (Linked List & Stacks) |
| **Ralph Vincent Fuerzas** | Backend Developer · Graph & Tree Algorithms (Dijkstra's & Traversals) |
| **Eleija Ganal** | Backend Developer · Sorting Algorithms & Queue Operations |
| **Josh Nolasco** | Technical Writer · Project Documentation |
| **Missie Tulo** | Technical Writer · Project Documentation |
| **Rud Christian Tiu** | QA / QC Tester · Functional Testing & Quality Control |
| **Aron Jorda** | QA / QC Tester · Functional Testing & Quality Control |
| **Drew Justin Bantan** | QA / QC Tester · Functional Testing & Quality Control |

---

<sub>Made for our Data Structures and Algorithms course.</sub>
