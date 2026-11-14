# AlgoLens — Algo_Visualizer

> **DSA Final Project** · An interactive data structures and algorithms visualizer, built with Python and [Flet](https://flet.dev).

AlgoLens lets you watch algorithms run one step at a time. Each step is drawn on screen while the matching line of code lights up beside it, so you can see *what* the algorithm does and *why*. The app has a soft, neomorphic design in maroon and cream, with a dark mode.

---

## 📥 Download

**[Download the latest version](https://github.com/P1tch-Black/Algo_Visualizer/releases/latest)** for Windows 10 / 11 (64-bit).

1. On the release page, under **Assets**, download **`AlgoLens-Setup-<version>.exe`**.
2. Run it and follow the steps. AlgoLens gets a Start Menu shortcut (and a desktop icon if you want one).
3. To remove it later: **Settings → Apps → AlgoLens → Uninstall**.

No Python or other software is needed. The installer isn't digitally signed, so Windows may show *"Windows protected your PC"* the first time: click **More info → Run anyway**.

To run AlgoLens from the source code instead (any OS), see [Getting Started](#-getting-started).

## ✨ Features

- **Animated splash screen:** the logo spins in, the ribbon unfolds and the name types itself in, while a glowing progress bar and the topic chips show each topic loading (plus a tip and a live mini bubble sort).
- **First-run tour:** an 8-step walkthrough with live illustrations opens the first time AlgoLens starts; take it again anytime from Help (?) or Home.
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
| **Arrays** | Access, Update, Insert, Delete and Search on a fixed-size array, with the shifting shown slot by slot (Play alone traverses it) |
| **Sorting** | Bubble, Selection, Insertion, Merge, Counting, Radix and Quick Sort, with count/output panels for Counting and Radix |
| **Linked List** | Singly, Doubly and Circular lists: traverse (just press Play), insert, delete and search by value or position |
| **Stacks** | Push, Pop, Peek and Clear, built on an array or a linked list |
| **Queues** | Enqueue, Dequeue, Peek and Clear, built on an array (adjustable capacity) or a linked list |
| **Trees** | Binary Tree (level-order insert, BFS search, delete with the deepest node) and Binary Search Tree (insert, search, delete with all three cases, min / max), plus height and Pre-, In-, Post- and Level-order traversals, with the queue and the call stack shown |
| **Graphs** | BFS and DFS (with the queue / call stack), Dijkstra's shortest paths, and Prim's and Kruskal's minimum spanning trees, on the classic graph or a random one (Random, Nodes slider) that you can edit (A-D 7 adds an edge); see it as an adjacency list or matrix too |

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

These steps run AlgoLens from the source code, for development. To just use the app on Windows, see [Download](#-download).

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
├── palette.py           # Every shared color: the light and dark themes
├── theme.py             # Switches the whole app between light and dark
├── installer.iss        # Inno Setup script for the Windows installer
├── Images/              # Logo, app icon and splash picture
│   └── about/           # Team photo and member photos
├── docs/                # Research paper and project documentation
├── tests/               # Automated tests (see "Running the tests")
└── topics/
    ├── __init__.py      # List of topics shown in the sidebar
    ├── code_panel.py    # Shared live code panel
    ├── arrays.py        + arrays_logic.py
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

## 🧪 Running the tests

From the project folder:

```bash
python -m unittest
```

They take a few seconds and open no window. They check that:

- every algorithm gives the right answer (compared with simple reference versions),
- every step highlights a real line of code, and the C / C++ listings declare each function before calling it,
- every page builds and every button works, including bad input,
- switching to dark mode and back restores every color.

Run them before you push a change.

## 📦 Building the Windows installer

For team members making a new release. Do this on Windows, from the project folder, on the latest `main`.

**1. One-time setup.** Install [Inno Setup 7](https://jrsoftware.org/isdl.php) and Python 3.13 (`py install 3.13`), then make a separate packaging environment:

```powershell
py -3.13 -m venv .venv-build
.venv-build\Scripts\python -m pip install "flet[all]==1.0.4" pyinstaller
```

Use the same Flet version as the project. Python 3.13 is used because some packaging tools don't have ready-made builds for newer Python versions yet.

**2. Package the app** (change the two version numbers):

```powershell
.venv-build\Scripts\flet pack main.py --onedir --name AlgoLens --icon Images\app_icon2.ico --add-data "Images;Images" --product-name "AlgoLens" --product-version "1.0.1" --file-version "1.0.1.0" --file-description "AlgoLens - Data Structures & Algorithms Visualizer" --company-name "The AlgoLens Team" --copyright "Copyright (c) 2026 The AlgoLens Team" -y
```

This makes `dist\AlgoLens\AlgoLens.exe`. Run it and check the splash, the About photos and dark mode before going on.

**3. Build the installer.** Set `AppVersion` at the top of `installer.iss` to the same version, open the file in Inno Setup 7 and choose **Compile** (`Ctrl` + `F9`). The installer appears as `installer\AlgoLens-Setup-<version>.exe`.

**4. Release it.** Tag the version (`git tag -a v1.0.1 -m "AlgoLens v1.0.1"` and `git push origin v1.0.1`), then on GitHub draft a new release from that tag, click **Generate release notes**, attach the installer and publish.

The `build/`, `dist/`, `installer/` and `.venv-build/` folders are ignored by git.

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
