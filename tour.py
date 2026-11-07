"""The first-run tour: a short walkthrough of AlgoLens, in 8 steps.

It opens by itself the first time the app starts (main.py remembers that it
was shown), and again from Help (?) or Home's "Take the tour".

Each step is a card over the dimmed app:
    [=====-------]  Step 3 of 8                              Skip tour
    [ a small live picture of that part of the app                     ]
    Title
    One or two sentences.
    o o ● o o o o o                            [ Back ]  [ Next  → ]
The picture is built from the app's own look (a mini dock, a code panel
with a moving highlight, bars that swap...), and a gentle loop animates it.
Keys: → / Enter next, ← back, Esc skip.

Usage (main.py):
    overlay, show, hide, is_open, key = build_tour(on_done, start_topic)
    page.overlay.append(overlay)
    await show()            # from the first step
    await key("arrowright") # forwards a key while it is open
on_done() is called when the tour is finished or skipped; start_topic() when
the last step's "Start with Arrays" is pressed.
"""

import asyncio

import flet as ft

import neo_ui
import palette
from neo_ui import STATE_COLORS

FADE_MS = 220
SLIDE_MS = 320
TICK = 0.9          # seconds between the pictures' animation steps
CARD_W = 640
PICTURE_H = 212
SCRIM = "#80000000"  # dims the app behind the card (50%)
PASTEL = STATE_COLORS["default"]
INK = neo_ui.INK_ON_PASTEL


def _icon(name, fallback="CIRCLE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


def _key_cap(text):
  box = ft.Container(
      content=ft.Text(text, size=12, weight=ft.FontWeight.BOLD,
                      color=neo_ui.PRESSED_TEXT, no_wrap=True),
      padding=ft.Padding.symmetric(horizontal=10, vertical=4),
      border_radius=8)
  neo_ui.make_inset(box)
  return box


def _pill(text, icon=None, active=False, size=13):
  """A small raised chip (like the app's buttons and switches)."""
  items = []
  if icon:
    items.append(ft.Icon(_icon(icon), size=size + 3,
                         color=neo_ui.PRESSED_TEXT if active
                         else neo_ui.TEXT_PRIMARY))
  items.append(ft.Text(text, size=size, weight=ft.FontWeight.W_600,
                       color=neo_ui.PRESSED_TEXT if active
                       else neo_ui.TEXT_PRIMARY, no_wrap=True))
  box = ft.Container(
      content=ft.Row(items, spacing=6, tight=True),
      padding=ft.Padding.symmetric(horizontal=12, vertical=7),
      border_radius=16,
      animate=ft.Animation(260, ft.AnimationCurve.EASE_OUT))
  if active:
    neo_ui.make_inset(box)
  else:
    neo_ui.make_raised(box, 3, 6)
  return box


def _set_pill(box, active):
  """Light one pill of a group (pressed in, red text) or put it back."""
  row = box.content
  for part in row.controls:
    part.color = neo_ui.PRESSED_TEXT if active else neo_ui.TEXT_PRIMARY
  if active:
    neo_ui.make_inset(box)
  else:
    box.gradient = None
    box.border = None
    neo_ui.make_raised(box, 3, 6)


# =====================================================================
#  The pictures: each returns (control, tick) — tick() moves its
#  animation one step (None: a still picture)
# =====================================================================
def _welcome(logo=None):
  plate = ft.Container(
      content=ft.Text("AL", size=30, weight=ft.FontWeight.W_900,
                      color=palette.MAROON_FIXED),
      width=86, height=86, border_radius=43, alignment=ft.Alignment(0, 0),
      bgcolor="#F6EFE4", scale=1,
      animate_scale=ft.Animation(700, ft.AnimationCurve.EASE_IN_OUT))
  if logo:
    plate.content = ft.Image(src=logo, width=70, height=70)
  plate.shadow = neo_ui.raised_shadow(5, 12)
  name = ft.Row([ft.Text("Algo", size=34, weight=ft.FontWeight.BOLD,
                         color=neo_ui.TEXT_PRIMARY),
                 ft.Text("Lens", size=34, weight=ft.FontWeight.BOLD,
                         color=neo_ui.PRESSED_TEXT)], spacing=0, tight=True)
  pills = ft.Row([_pill("Watch", "PLAY_CIRCLE_OUTLINE_ROUNDED"),
                  _pill("Read the code", "CODE_ROUNDED"),
                  _pill("Practice", "TUNE_ROUNDED")], spacing=10, tight=True)
  view = ft.Row([plate, ft.Column([name, pills], spacing=10, tight=True)],
                spacing=24, alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER)
  state = {"big": False}

  def tick():
    state["big"] = not state["big"]
    plate.scale = 1.06 if state["big"] else 1
  return view, tick


def _topics(topics):
  chips = [_pill(name, None, size=12.5) for name, _icon_ in topics]
  for chip, (_name, icon) in zip(chips, topics):
    chip.content.controls.insert(0, ft.Icon(icon, size=15,
                                            color=neo_ui.TEXT_PRIMARY))
  rail = ft.Container(
      content=ft.Column(
          [ft.Icon(icon, size=16, color=palette.RAIL_CREAM)
           for _n, icon in topics], spacing=8, tight=True,
          horizontal_alignment=ft.CrossAxisAlignment.CENTER),
      bgcolor=neo_ui.RAIL_COLOR, border_radius=16,
      padding=ft.Padding.symmetric(horizontal=11, vertical=11))
  view = ft.Row(
      [rail, ft.Container(width=8),
       ft.Row(chips, wrap=True, spacing=8, run_spacing=8, width=420)],
      alignment=ft.MainAxisAlignment.CENTER,
      vertical_alignment=ft.CrossAxisAlignment.CENTER)
  state = {"at": 0}
  _set_pill(chips[0], True)

  def tick():
    _set_pill(chips[state["at"]], False)
    state["at"] = (state["at"] + 1) % len(chips)
    _set_pill(chips[state["at"]], True)
  return view, tick


def _switch():
  rows = [["Bubble", "Selection", "Merge", "Quick"],
          ["Array", "Linked List"],
          ["Binary Tree", "Binary Search Tree"]]
  groups = []
  for options in rows:
    chips = [_pill(o, size=12.5) for o in options]
    track = ft.Container(content=ft.Row(chips, spacing=4, tight=True),
                         padding=4, border_radius=20)
    neo_ui.make_inset(track)
    groups.append((track, chips))
  labels = ["Sorting", "Stacks & Queues", "Trees"]
  view = ft.Column(
      [ft.Row([ft.Container(ft.Text(lbl, size=12, color=neo_ui.TEXT_MUTED,
                                    weight=ft.FontWeight.W_600), width=120,
                            alignment=ft.Alignment(1, 0)), track],
              spacing=14, alignment=ft.MainAxisAlignment.CENTER)
       for lbl, (track, _c) in zip(labels, groups)],
      spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
      alignment=ft.MainAxisAlignment.CENTER)
  state = {"at": [0, 0, 0], "group": 0}
  for _track, chips in groups:
    _set_pill(chips[0], True)

  def tick():
    g = state["group"]
    chips = groups[g][1]
    _set_pill(chips[state["at"][g]], False)
    state["at"][g] = (state["at"][g] + 1) % len(chips)
    _set_pill(chips[state["at"][g]], True)
    state["group"] = (g + 1) % len(groups)
  return view, tick


def _dock():
  field = ft.Container(
      content=ft.Text("42", size=13, color=neo_ui.TEXT_PRIMARY),
      width=90, padding=ft.Padding.symmetric(horizontal=12, vertical=8),
      border_radius=14)
  neo_ui.make_inset(field)
  buttons = [_pill("Insert", "ADD_ROUNDED"), _pill("Delete", "REMOVE_ROUNDED"),
             _pill("Search", "SEARCH_ROUNDED")]
  shuffle = _pill("", "SHUFFLE_ROUNDED")
  dock = ft.Container(
      content=ft.Row([field] + buttons + [shuffle], spacing=10, tight=True,
                     vertical_alignment=ft.CrossAxisAlignment.CENTER),
      padding=ft.Padding.symmetric(horizontal=14, vertical=10),
      border_radius=26)
  neo_ui.make_raised(dock, 5, 12)
  hint = ft.Text("type a value  →  pick an operation", size=12,
                 italic=True, color=neo_ui.TEXT_MUTED)
  view = ft.Column([dock, hint], spacing=14,
                   horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                   alignment=ft.MainAxisAlignment.CENTER)
  state = {"at": -1, "values": ["42", "7", "15", "99"]}

  def tick():
    if state["at"] >= 0:
      _set_pill(buttons[state["at"]], False)
    state["at"] = (state["at"] + 1) % len(buttons)
    _set_pill(buttons[state["at"]], True)
    field.content.value = state["values"][state["at"] % len(state["values"])]
  return view, tick


def _playback():
  values = [5, 2, 8, 3, 6, 1]
  step = 34
  bars = [ft.Container(width=26, height=12 + v * 11, left=i * step, bottom=0,
                       bgcolor=PASTEL, border_radius=ft.BorderRadius.only(
                           top_left=5, top_right=5),
                       animate_position=ft.Animation(
                           380, ft.AnimationCurve.EASE_IN_OUT))
          for i, v in enumerate(values)]
  chart = ft.Stack(bars, width=step * len(values), height=110)
  play = ft.Container(
      content=ft.Icon(_icon("PLAY_ARROW_ROUNDED"), size=26,
                      color=palette.CREAM_ON_MAROON),
      width=52, height=52, border_radius=26, alignment=ft.Alignment(0, 0),
      bgcolor=neo_ui.ACCENT)
  play.shadow = neo_ui.raised_shadow(4, 10)

  def round_btn(icon):
    b = ft.Container(content=ft.Icon(_icon(icon), size=18,
                                     color=neo_ui.TEXT_PRIMARY),
                     width=36, height=36, border_radius=18,
                     alignment=ft.Alignment(0, 0))
    neo_ui.make_raised(b, 3, 6)
    return b
  controls = ft.Row([round_btn("RESTART_ALT_ROUNDED"), play,
                     round_btn("SKIP_PREVIOUS_ROUNDED"),
                     round_btn("SKIP_NEXT_ROUNDED")], spacing=12, tight=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER)
  keys = ft.Row([_key_cap("Space"), ft.Text("play / pause", size=12,
                                            color=neo_ui.TEXT_MUTED),
                 _key_cap("→"), ft.Text("step", size=12,
                                        color=neo_ui.TEXT_MUTED),
                 _key_cap("←"), ft.Text("back", size=12,
                                        color=neo_ui.TEXT_MUTED)],
                spacing=8, tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER)
  view = ft.Row([chart, ft.Container(width=26),
                 ft.Column([controls, keys], spacing=16, tight=True)],
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER)
  state = {"j": 0, "phase": 0}

  def tick():
    # one bubble sort step: compare (yellow), then swap if needed
    j = state["j"]
    for bar in bars:
      bar.bgcolor = PASTEL
    if state["phase"] == 0:
      bars[j].bgcolor = bars[j + 1].bgcolor = STATE_COLORS["comparing"]
      state["phase"] = 1
      return
    if values[j] > values[j + 1]:
      values[j], values[j + 1] = values[j + 1], values[j]
      bars[j], bars[j + 1] = bars[j + 1], bars[j]
      bars[j].left, bars[j + 1].left = j * step, (j + 1) * step
      bars[j].bgcolor = bars[j + 1].bgcolor = STATE_COLORS["swapping"]
    state["phase"] = 0
    state["j"] = j + 1 if j + 2 < len(values) else 0
    if state["j"] == 0 and values == sorted(values):
      # sorted: new heights for the next round (the bars stay in place)
      values[:] = [5, 2, 8, 3, 6, 1]
      for bar, v in zip(bars, values):
        bar.height = 12 + v * 11
  return view, tick


def _code():
  lines = ["def bubble_sort(arr):", "    n = len(arr)",
           "    for i in range(n - 1):", "        for j in range(n - i - 1):",
           "            if arr[j] > arr[j + 1]:",
           "                arr[j], arr[j + 1] = arr[j + 1], arr[j]"]
  rows = []
  for n, text in enumerate(lines, 1):
    rows.append(ft.Container(
        content=ft.Row([ft.Text(str(n), size=11, color=neo_ui.TEXT_MUTED,
                                width=16, font_family="Consolas"),
                        ft.Text(text, size=12, font_family="Consolas",
                                color=neo_ui.TEXT_PRIMARY, no_wrap=True)],
                       spacing=10, tight=True),
        padding=ft.Padding.symmetric(horizontal=8, vertical=1),
        border_radius=5,
        animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT)))
  box = ft.Container(content=ft.Column(rows, spacing=0, tight=True),
                     padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                     border_radius=12, width=460)
  neo_ui.make_inset(box)
  langs = ft.Row([_pill(n, size=11) for n in ("Pseudocode", "C", "C++",
                                              "Java", "Python")],
                 spacing=4, tight=True)
  _set_pill(langs.controls[-1], True)
  view = ft.Column([langs, box], spacing=8,
                   horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                   alignment=ft.MainAxisAlignment.CENTER)
  path = [0, 1, 2, 3, 4, 5, 3, 4, 2]
  state = {"at": 0}

  def tick():
    for row in rows:
      row.bgcolor = None
      row.content.controls[1].color = neo_ui.TEXT_PRIMARY
    row = rows[path[state["at"]]]
    row.bgcolor = "#26C0504D"
    row.content.controls[1].color = neo_ui.PRESSED_TEXT
    state["at"] = (state["at"] + 1) % len(path)
  tick()
  return view, tick


def _extras():
  def counter(label, value):
    box = ft.Container(
        content=ft.Row([ft.Text(label, size=12, color=neo_ui.TEXT_MUTED),
                        ft.Text(str(value), size=12,
                                weight=ft.FontWeight.BOLD,
                                color=neo_ui.TEXT_PRIMARY)],
                       spacing=6, tight=True),
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        border_radius=14)
    neo_ui.make_raised(box, 3, 6)
    return box
  counters = [counter("Comparisons", 12), counter("Swaps", 5)]
  big_o = ft.Container(
      content=ft.Row([ft.Text("Worst", size=12, color=neo_ui.TEXT_MUTED),
                      ft.Text("O(n²)", size=12, weight=ft.FontWeight.BOLD,
                              color=neo_ui.PRESSED_TEXT)],
                     spacing=6, tight=True),
      padding=ft.Padding.symmetric(horizontal=12, vertical=6),
      border_radius=14)
  neo_ui.make_raised(big_o, 3, 6)

  def labelled(icon, text):
    b = ft.Container(content=ft.Icon(_icon(icon), size=20,
                                     color=neo_ui.TEXT_PRIMARY),
                     width=42, height=42, border_radius=21,
                     alignment=ft.Alignment(0, 0))
    neo_ui.make_raised(b, 3, 7)
    return ft.Column([b, ft.Text(text, size=11, color=neo_ui.TEXT_MUTED)],
                     spacing=6, tight=True,
                     horizontal_alignment=ft.CrossAxisAlignment.CENTER)
  view = ft.Column(
      [ft.Row(counters + [big_o], spacing=10, tight=True),
       ft.Row([labelled("INFO_OUTLINE_ROUNDED", "About it"),
               labelled("HELP_OUTLINE_ROUNDED", "Shortcuts"),
               labelled("DARK_MODE_ROUNDED", "Dark mode")],
              spacing=34, tight=True)],
      spacing=22, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
      alignment=ft.MainAxisAlignment.CENTER)
  state = {"n": 12}

  def tick():
    state["n"] += 1
    counters[0].content.controls[1].value = str(state["n"])
    counters[1].content.controls[1].value = str(5 + state["n"] // 3 - 4)
  return view, tick


def _ready():
  icon = ft.Container(
      content=ft.Icon(_icon("ROCKET_LAUNCH_ROUNDED", "CHECK_CIRCLE_ROUNDED"),
                      size=46, color=palette.CREAM_ON_MAROON),
      width=96, height=96, border_radius=48, alignment=ft.Alignment(0, 0),
      bgcolor=neo_ui.ACCENT, scale=1, offset=ft.Offset(0, 0),
      animate_offset=ft.Animation(700, ft.AnimationCurve.EASE_IN_OUT))
  icon.shadow = neo_ui.raised_shadow(5, 14)
  view = ft.Row([icon], alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER)
  state = {"up": False}

  def tick():
    state["up"] = not state["up"]
    icon.offset = ft.Offset(0, -0.08 if state["up"] else 0)
  return view, tick


# =====================================================================
#  The steps
# =====================================================================
def _steps(topics, first_topic, logo=None):
  return [
      dict(title="Welcome to AlgoLens!",
           body="Learn data structures and algorithms by watching them run, "
                "one step at a time, with the code right beside them. This "
                "quick tour shows you around: it takes less than a minute.",
           picture=lambda: _welcome(logo)),
      dict(title="Pick a topic",
           body=f"There are {len(topics)} topics, from Arrays to Graphs. "
                "Open one from a Home card or the red sidebar (hover the "
                f"logo on a topic page to bring it back). {first_topic} is a "
                "great place to start.",
           picture=lambda: _topics(topics)),
      dict(title="Choose what to explore",
           body="At the top of each page, a switch picks the algorithm or "
                "the kind of structure: Bubble, Merge or Quick sort; a stack "
                "built on an array or a linked list; a binary tree or a BST.",
           picture=_switch),
      dict(title="Give it some data",
           body="The dock at the bottom holds the operations. Type a value "
                "(or an index), then press Insert, Push, Search... Random "
                "makes new data, and a slider sets the size.",
           picture=_dock),
      dict(title="Play it, step by step",
           body="Press Play to watch, and Pause to stop. Step moves one step "
                "forward and Step back goes back one, so you can study any "
                "moment. Speed makes it faster or slower.",
           picture=_playback),
      dict(title="Follow the code",
           body="While it runs, the line of code doing the work lights up. "
                "Switch between Pseudocode, C, C++, Java and Python at any "
                "time; Ctrl + and Ctrl - make the code bigger or smaller.",
           picture=_code),
      dict(title="Learn as you go",
           body="Counters and Big-O under the drawing show how much work "
                "was done. The (i) button explains the algorithm, ? lists "
                "every shortcut, and the moon switches to dark mode.",
           picture=_extras),
      dict(title="You're all set!",
           body="Have fun exploring. Try your own data, step back and "
                "forth, and compare the algorithms. You can take this tour "
                "again anytime from the ? Help card.",
           picture=_ready),
  ]


TRACK_W = 300   # the progress bar at the top of the card


def build_tour(on_done=None, start_topic=None, topics=(), first_topic="Arrays",
               logo=None):
  """Returns (overlay, show, hide, is_open, key). See the module docstring."""
  steps = _steps(list(topics), first_topic, logo)
  state = {"open": False, "at": 0, "tick": None, "token": 0}

  # ---------------------------------------------------------- the parts
  progress = ft.Container(width=0, height=4, border_radius=2,
                          bgcolor=neo_ui.ACCENT,
                          animate=ft.Animation(SLIDE_MS,
                                               ft.AnimationCurve.EASE_OUT))
  track = ft.Container(content=progress, width=TRACK_W, height=4,
                       border_radius=2, alignment=ft.Alignment(-1, 0),
                       bgcolor="#26808080")
  counter = ft.Text("", size=12, weight=ft.FontWeight.W_600,
                    color=neo_ui.TEXT_MUTED)
  skip = ft.Container(
      content=ft.Text("Skip tour", size=12.5, weight=ft.FontWeight.W_600,
                      color=neo_ui.TEXT_MUTED),
      padding=ft.Padding.symmetric(horizontal=10, vertical=4),
      border_radius=12, tooltip="Close the tour  (Esc)")
  neo_ui.hand_cursor(skip)

  picture_box = ft.Container(height=PICTURE_H, border_radius=18,
                             alignment=ft.Alignment(0, 0),
                             padding=ft.Padding.symmetric(horizontal=16))
  neo_ui.make_inset(picture_box)
  title = ft.Text("", size=24, weight=ft.FontWeight.W_800,
                  color=neo_ui.TEXT_PRIMARY)
  body = ft.Text("", size=14.5, color=neo_ui.TEXT_PRIMARY,
                 style=ft.TextStyle(height=1.45))
  words = ft.Container(content=ft.Column([title, body], spacing=8,
                                         tight=True),
                       height=118, offset=ft.Offset(0, 0), opacity=1,
                       animate_offset=ft.Animation(
                           SLIDE_MS, ft.AnimationCurve.EASE_OUT_CUBIC),
                       animate_opacity=ft.Animation(
                           SLIDE_MS, ft.AnimationCurve.EASE_OUT))
  dots = ft.Row([], spacing=8, tight=True)

  def button(text, primary, icon=None):
    label = ft.Text(text, size=14, weight=ft.FontWeight.W_600,
                    color=palette.CREAM_ON_MAROON if primary
                    else neo_ui.TEXT_PRIMARY)
    parts = [label]
    if icon:
      parts.append(ft.Icon(_icon(icon), size=18,
                           color=palette.CREAM_ON_MAROON if primary
                           else neo_ui.TEXT_PRIMARY))
    box = ft.Container(
        content=ft.Row(parts, spacing=6, tight=True,
                       alignment=ft.MainAxisAlignment.CENTER),
        padding=ft.Padding.symmetric(horizontal=20, vertical=11),
        border_radius=22, ink=True)
    neo_ui.make_raised(box, 4, 10)
    if primary:
      box.bgcolor = neo_ui.ACCENT
    neo_ui.add_press_effect(box, lambda: neo_ui.raised_shadow(4, 10),
                            lambda: neo_ui.raised_shadow(6, 14))
    out = neo_ui.hand_cursor(box)
    out.data = label   # (set_text changes it)
    return out

  back_btn = button("Back", False)
  next_btn = button("Next", True, "ARROW_FORWARD_ROUNDED")
  explore_btn = button("Explore on my own", False)

  card = neo_ui.neo_card(
      ft.Column(
          [ft.Row([track, ft.Container(width=12), counter,
                   ft.Container(expand=True), skip],
                  vertical_alignment=ft.CrossAxisAlignment.CENTER),
           picture_box,
           words,
           ft.Row([dots, ft.Container(expand=True), explore_btn, back_btn,
                   next_btn], spacing=10,
                  vertical_alignment=ft.CrossAxisAlignment.CENTER)],
          spacing=18, tight=True),
      padding=28, radius=24, width=CARD_W)
  card.on_click = lambda e: None    # clicks on the card don't close it
  card.shadow = neo_ui.floating_shadow()
  card.scale = 0.94
  card.animate_scale = ft.Animation(FADE_MS + 120,
                                    ft.AnimationCurve.EASE_OUT_BACK)

  overlay = ft.Container(
      content=card, alignment=ft.Alignment(0, 0), bgcolor=SCRIM, padding=30,
      left=0, top=0, right=0, bottom=0, visible=False, opacity=0,
      animate_opacity=ft.Animation(FADE_MS, ft.AnimationCurve.EASE_OUT))

  def safe_update():
    try:
      overlay.update()
    except Exception:
      pass

  # ------------------------------------------------------------ drawing
  def set_text(btn, text):
    btn.data.value = text

  def paint(direction=0):
    i, n = state["at"], len(steps)
    step = steps[i]
    picture, state["tick"] = step["picture"]()
    picture_box.content = picture
    title.value, body.value = step["title"], step["body"]
    counter.value = f"Step {i + 1} of {n}"
    progress.width = TRACK_W * (i + 1) / n
    last = i == n - 1
    back_btn.visible = i > 0
    explore_btn.visible = last
    skip.opacity = 0 if last else 1   # (kept, so the card keeps its height)
    skip.disabled = last
    set_text(next_btn, f"Start with {first_topic}" if last
             else "Let's go" if i == 0 else "Next")
    dots.controls = []
    for k in range(n):
      dot = ft.Container(
          width=22 if k == i else 8, height=8, border_radius=4,
          bgcolor=neo_ui.ACCENT if k == i else "#40808080",
          animate=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_OUT),
          tooltip=steps[k]["title"])
      dot.on_click = (lambda e, k=k: go(k))
      neo_ui.hand_cursor(dot)
      dots.controls.append(dot)
    if direction:   # the words slide in from the side they come from
      words.animate_offset = None
      words.offset = ft.Offset(0.06 * direction, 0)
      words.opacity = 0

  async def settle_words():
    await asyncio.sleep(0.03)
    words.animate_offset = ft.Animation(SLIDE_MS,
                                        ft.AnimationCurve.EASE_OUT_CUBIC)
    words.offset = ft.Offset(0, 0)
    words.opacity = 1
    safe_update()

  def go(index):
    if not 0 <= index < len(steps) or index == state["at"]:
      return
    direction = 1 if index > state["at"] else -1
    state["at"] = index
    paint(direction)
    safe_update()
    _spawn(settle_words)

  # ---------------------------------------------------- the animation loop
  page_ref = {"page": None}

  def _spawn(coro):
    page = page_ref["page"] or getattr(overlay, "page", None)
    try:
      page.run_task(coro)
    except Exception:
      pass

  async def animate():
    token = state["token"]
    while state["open"] and state["token"] == token:
      await asyncio.sleep(TICK)
      if not (state["open"] and state["token"] == token):
        return
      tick = state["tick"]
      if tick:
        try:
          tick()
        except Exception:
          pass
        safe_update()

  # ------------------------------------------------------- open / close
  async def show(at=0):
    state["at"] = at
    paint()
    words.offset, words.opacity = ft.Offset(0, 0), 1
    state["open"] = True
    state["token"] += 1
    overlay.visible = True
    card.scale = 0.94
    safe_update()
    await asyncio.sleep(0.02)
    overlay.opacity = 1
    card.scale = 1
    safe_update()
    _spawn(animate)

  async def hide(finished=False):
    if not state["open"]:
      return
    state["open"] = False
    state["token"] += 1
    overlay.opacity = 0
    card.scale = 0.96
    safe_update()
    await asyncio.sleep(FADE_MS / 1000)
    if not state["open"]:
      overlay.visible = False
      safe_update()
    if on_done:
      on_done()

  async def next_step(e=None):
    if state["at"] == len(steps) - 1:
      await hide(finished=True)
      if start_topic:
        start_topic()
    else:
      go(state["at"] + 1)

  def back_step(e=None):
    go(state["at"] - 1)

  async def close(e=None):
    await hide()

  next_btn.on_click = next_step
  back_btn.on_click = back_step
  explore_btn.on_click = close
  skip.on_click = close

  async def key(name):
    """A key pressed while the tour is open."""
    if name in ("arrowright", "enter", "numpadenter"):
      await next_step()
    elif name == "arrowleft":
      back_step()
    elif name == "escape":
      await close()

  def attach(page):
    page_ref["page"] = page

  overlay.data = {"attach": attach, "go": go, "state": state,
                  "steps": steps}   # (for the tests)
  return overlay, show, hide, lambda: state["open"], key
